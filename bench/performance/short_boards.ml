(* Compared byte for byte across builds, never read back as OCaml values. *)
open Tfl
open Ast

let emit x = Marshal.to_channel stdout x [Marshal.No_sharing]
let prop text = Infer.canon_prop (Notation.parse_proposition text)
let seeds = List.init 16 (fun i -> prop (Printf.sprintf "−Pad%d+Dummy%d" i i))

let board premises rules hit limit =
  let work_budget = Derive.create_work_budget ~limit () in
  let setup push =
    List.iter (fun p -> emit (push p "premise" [], work_budget.remaining))
      (seeds @ premises @ premises) in
  let visit i (l : Derive.sat_line) seen =
    if l.key <> Notation.print_proposition l.s_prop || seen l.key <> Some i then
      failwith "bad insertion key";
    emit (i, l, work_budget.remaining);
    if i = hit then Some i else None in
  (match Derive.saturate ~work_budget ~size_cap:24 ~max_lines:56 ?rules setup visit with
   | lines, stop ->
       let last = Array.length lines - 1 in
       emit (lines, stop, Derive.extract lines [last] None, work_budget.remaining)
   | exception Derive.Work_limit_exceeded n -> emit (n, work_budget.remaining));
  limit - work_budget.remaining

(* Find two distinct signed terms sharing a slot, without assuming a
   particular OCaml hash. Use different names and the same predicate. *)
let collision () =
  let slots = Hashtbl.create 512 in
  let rec loop i =
    let p = prop (Printf.sprintf "−Var%d+Base" i) in
    let h = Hashtbl.hash p.subject mod 512 in
    match Hashtbl.find_opt slots h with
    | Some q -> [p; q; p]
    | None -> Hashtbl.add slots h p; loop (i+1) in
  loop 0

let exceptional () =
  let atom name = Atom {name; singular=false} in
  let base = prop "−X+Base" in
  let insert push p = emit (push p "raw" []) in
  let setup push =
    List.iter (insert push) (seeds @ collision ());
    List.iter (fun n -> insert push
      {base with subject=Infer.st Minus (atom (String.make n 'a'))}) [252;253;254;2048];
    let bad s = Infer.st Plus (atom (s ^ "\xff")) in
    (match insert push {subject=bad "a"; predicate=bad "bbb"} with
     | exception Notation.Parse_error {pos;end_pos;message} -> emit (pos,end_pos,message)
     | () -> failwith "accepted malformed names");
    let level = {base.subject with level=1} in
    let typed = {base with subject=Infer.st Minus (PropTerm (Inner_term (Compound [level])))} in
    let old = Notation.superscripts.(1) in
    Fun.protect ~finally:(fun () -> Notation.superscripts.(1) <- old)
      (fun () -> insert push typed; Notation.superscripts.(1) <- "²"; insert push typed) in
  let visit _ (l : Derive.sat_line) _ =
    if l.key <> Notation.print_proposition l.s_prop then failwith "stale insertion";
    None in
  emit (Derive.saturate ~max_lines:1 ~size_cap:24 setup visit)

let () =
  exceptional ();
  let inputs = [
    ["−A+B"; "−A+C"; "−A+D"; "−A+E"; "−B+A"; "+A+B"];
    ["−A+B"; "+S+(+A+A−C)"; "−B+(R+A)"; "−B+[+A+B]"; "−A+\"a b\""];
    ["±Ada*+A"; "−A+(R₂₁±Ada*)"; "−A+B"; "−A−C"; "+A+D"; "−(−(R±Ada*))+A"];
    ["−A+(+B+B+C)"; "−B+(+D+E)"; "−D+(−(R−B))"; "+A−[Q]"];
    ["−X+Y"; "−X+(+Z−A)"; "−X+(R+Y)"; "−X+\"" ^ String.make 600 'a' ^ " z\""]
  ] in
  List.iter (fun texts ->
    let premises = List.map prop texts in
    List.iter (fun rules ->
      List.iter (fun hit ->
        let go = board premises rules hit in
        let cost = go Derive.default_max_work in
        if cost >= Derive.default_max_work then failwith "need exact control";
        List.iter (fun limit -> ignore (go limit)) [1;cost-1;cost;cost+1])
        [23; -1])
      [None; Some ["Add"]; Some ["DON"]; Some ["DON";"Add"]; Some []])
    inputs
