(* Run explicitly with dune exec test/session_workload.exe. No elapsed
   time is a pass/fail threshold. Compare complete records before timing. *)
open Tfl
let rules = Rule_syntax.[
  { body=["±?x+Reader"]; head="±?x+Flag" };
  { body=["±?x+Flag"]; head="±?x+Reader" };
  { body=["±?x+Book"]; head="±?x+Seen" }]
let cs = [["±?x+Flag";"±?x−Flag"];["±?x+Seen"]]
let prefix = String.concat "\n" (["@term Flag";"@term Seen";"@term Book";"±a0*−Flag"]
  @ List.init 100 (fun i -> Printf.sprintf "±a%d*+Reader" i)) ^ "\n"
let fact i = if i mod 2=0 then "±a1*+Book" else "±a1*−Book"
let source = prefix ^ fact 0
let ok = function Ok x -> x | Error d -> failwith d.Safe.message
let measure name n f =
  let times = Array.init 9 (fun _ ->
      Gc.full_major ();
      let start = Sys.time () in
      for i=1 to n do f i done;
      (Sys.time () -. start) *. 1e6 /. float n) in
  Array.sort compare times;
  Printf.printf "%s %.2f us\n%!" name times.(4)

let () =
  let start = Result.get_ok (Session.compile source) in
  let program = Session.runtime start in
  let fresh ?max_work p = Integrity.check ?max_work ~rules p cs in
  let live ?max_work s = Session.integrity ?max_work ~rules s cs in
  let line = List.length (String.split_on_char '\n' source) in
  let replace s i = Result.get_ok (Session.apply s (Replace (line,fact i))) in
  let rebuild i = Result.get_ok (Runtime.compile (prefix ^ fact i)) in
  let current = ref start in
  let proof r = Runtime_json.to_string (`Assoc (Support_view.proof r.Integrity.evidence)) in
  for i=0 to 1 do
    current := replace !current i;
    let p = rebuild i in
    let r = ok (fresh p) in
    let counts = Array.make 3 0 in
    List.iter (fun max_work ->
        let result = live ~max_work !current in
        if result <> fresh ~max_work p then failwith "session differs from fresh";
        let k = match result with
          | Ok {coverage=Complete;_} -> 0
          | Ok {coverage=Incomplete _;_} -> 1
          | Error {kind=Resource_limit;_} -> 2
          | Error e -> failwith e.message in
        counts.(k) <- counts.(k)+1) [r.work;r.work-1;1];
    if counts <> [|1;1;1|] then failwith "coverage changed";
    let bytes = proof r in
    if bytes <> proof (ok (live !current)) then failwith "different JSON proof";
    Printf.printf "%s: %d complete, %d partial, %d refused, %d violations, \
                   %d work, %d steps, %d JSON evidence bytes\n%!"
      (fact i) counts.(0) counts.(1) counts.(2) (List.length r.violations) r.work
      (List.length r.evidence.steps) (String.length bytes)
  done;
  ignore (ok (live start));
  measure "fresh scan" 30 (fun _ -> ignore (ok (fresh program)));
  measure "repeat session scan" 30 (fun _ -> ignore (ok (live start)));
  measure "recompile and scan" 30 (fun i -> ignore (ok (fresh (rebuild i))));
  measure "replace and scan" 30 (fun i ->
      current := replace !current i; ignore (ok (live !current)));
  let facts = String.concat "\n" (List.init 12 (fun i -> Printf.sprintf "±a%d*+Reader" i)) in
  let check s = ok (Session.check_consistency s) in
  let session = Result.get_ok (Session.compile facts) in
  let expected = check session in
  let note i = if i mod 2=0 then "-- one" else "-- two" in
  let s = ref (Result.get_ok (Session.apply session (Add (note 0)))) in
  measure "recompile and check consistency" 10 (fun i ->
      let p = Result.get_ok (Runtime.compile (facts ^ "\n" ^ note i)) in
      if ok (Runtime.check_consistency p) <> expected then failwith "fresh consistency");
  measure "edit comment and check consistency" 10 (fun i ->
      s := Result.get_ok (Session.apply !s (Replace (13,note i)));
      if check !s <> expected then failwith "session consistency")
