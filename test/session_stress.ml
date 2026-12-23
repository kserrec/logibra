(* Explicit workload. Keep timing and heap measurements out of CI assertions. *)
open Tfl
module S = Session

let rules = Rule_syntax.[
  {body=["±?x+A"];head="±?x+B"};
  {body=["±?x+B"];head="±?x+A"}]
let constraints = [["±?x+B"];["±?x+A";"±?x−A"]]
let scan ?max_work s = S.integrity ?max_work ~rules s constraints
let get = function Ok x -> x | Error e -> failwith e.Safe.message
let compile text = Result.get_ok (S.compile text)
let edit s op = Result.get_ok (S.apply s op)

let live_bytes () =
  Gc.full_major ();
  (Gc.stat ()).live_words * (Sys.word_size / 8)

let stress () =
  let base = "@object a*\n@object long*\n@term A\n@term B\n±a*−A\n" in
  let source = base ^ "-- start\n" in
  let current = ref (compile source) in
  let saved = ref [] in
  let retired = Weak.create 128 in
  let prior = Weak.create 1 in
  let ok_scan p = get (Integrity.check ~rules p constraints) in
  let batch i =
    let change op =
      let s = edit !current op in
      current := s;
      let r = get (scan s) in
      if r.coverage <> Complete then failwith "incomplete closure";
      r
    in
    let note = Printf.sprintf "-- revision %d" i in
    (* The preceding cycle ended with a warmed index. Only a comment
       changes here, so the successor can inherit that index. *)
    let check_release = i mod 1000 = 1 in
    if check_release then Weak.set prior 0 (Some (S.runtime !current));
    let clear = change (Replace (6,note)) in
    if check_release then (
      Gc.full_major ();
      if Weak.check prior 0 then failwith "inherited index retained an old program");
    let one = change (Add "±a*+A") in
    let two = change (Add "±a*+long*") in
    if i mod 1000 < 128 then (
      let slot = i mod 1000 in
      Weak.set retired slot (Some (S.runtime !current));
      saved := !current :: !saved);
    let last = change (Retract 8) in
    let gone = change (Retract 7) in
    if one <> last || clear <> gone ||
       List.map (fun (r:Integrity.report) -> List.length r.violations)
         [clear;one;two] <> [0;2;4] then failwith "cycle or alias survived a retraction";
    if S.source !current <> base ^ note ^ "\n" then failwith "unexpected source";
    let partial = get (scan ~max_work:(gone.work-1) !current) in
    if partial.checked <> gone.total-1 || partial.coverage=Complete then
      failwith "work cutoff";
    (match scan ~max_work:1 !current with
     | Error {kind=Resource_limit;_} -> () | _ -> failwith "early refusal");
    if i mod 100 = 0 then (
      let fresh = Result.get_ok (Runtime.compile (base ^ note ^ "\n")) in
      if ok_scan fresh <> get (scan !current) then failwith "recovery")
  in
  let start = Sys.time () in
  for i = 0 to 19_999 do
    batch i;
    if i mod 1000 = 999 then (
      let kept = live_bytes () in
      List.iter (fun s ->
          if List.length (get (scan s)).violations <> 4 then failwith "saved branch") !saved;
      saved := [];
      let after = live_bytes () in
      for slot=0 to Weak.length retired-1 do
        if Weak.check retired slot then failwith "retained discarded program"
      done;
      Printf.printf "edits %d, live bytes retaining 128 versions %d, after release %d\n%!"
        ((i+1)*5) kept after)
  done;
  Printf.printf "100000 edits, 20000 partial scans, 20000 refusals, %.3f CPU seconds\n%!"
    (Sys.time () -. start)

(* Pair the same UTF-8 validation and request on both paths. Alternate
   measurement order so the first runner does not always pay warmup costs. *)
let measure label ~count fresh incremental =
  let sample run =
    Gc.full_major ();
    let allocated = Gc.allocated_bytes () and start = Sys.time () in
    for i=1 to count do ignore (Sys.opaque_identity (run i)) done;
    let cpu = (Sys.time () -. start) *. 1e6 /. float count in
    cpu, (Gc.allocated_bytes () -. allocated) /. float count in
  let samples = Array.init 9 (fun i ->
      if i mod 2=0 then let a = sample fresh in a, sample incremental
      else let b = sample incremental in sample fresh,b) in
  let median f =
    let values = Array.map f samples in
    Array.sort Float.compare values;
    values.(4) in
  Printf.printf "%s: fresh/session %.1f/%.1f us, %.0f/%.0f allocated bytes per operation\n%!"
    label (median (fun (a,_) -> fst a)) (median (fun (_,b) -> fst b))
    (median (fun (a,_) -> snd a)) (median (fun (_,b) -> snd b))

let compare_edits label ~size ~rules ~first ~second =
  let rows = ["@term A";"@term B";"@term C"] @
             List.init size (fun n -> Printf.sprintf "±n%d*+A" n) in
  let prefix = String.concat "\n" rows ^ "\n" in
  let last = List.length rows + 1 in
  let value i = if i mod 2 = 0 then first else second in
  let fresh i =
    let loaded = Result.get_ok (Source_file.compile ~path:"<session>" (prefix ^ value i)) in
    get (Integrity.check ~rules (Source_file.runtime loaded) constraints) in
  let current = ref (compile (prefix ^ first)) in
  let incremental i =
    current := edit !current (Replace (last,value i));
    get (S.integrity ~rules !current constraints) in
  (* End on the first value so the first timed edit changes it. *)
  for i=0 to 4 do
    if fresh i <> incremental i then failwith ("different report for " ^ label)
  done;
  measure label ~count:(if size<10 then 100 else 12) fresh incremental

let () =
  stress ();
  let toggle label size rules =
    compare_edits label ~size ~rules ~first:"±n0*+C" ~second:"±n0*−C" in
  toggle "tiny, no rules" 2 [];
  toggle "100 names, no rules" 100 [];
  toggle "independent fact" 100 rules;
  compare_edits "changed domain" ~size:100 ~rules ~first:"±u*+C" ~second:"±v*+C";
  compare_edits "changed duplicate" ~size:100 ~rules ~first:"±n0*+A" ~second:"±n0*−A";
  compare_edits "comment" ~size:100 ~rules ~first:"-- one" ~second:"-- two"
