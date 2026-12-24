open Harness
open Tfl
module Replay = Signed_replay

let run limit f =
  let b = Derive.create_work_budget ~limit () in
  let result = try Some (f b) with Derive.Work_limit_exceeded _ -> None in
  result, limit - b.remaining

let count = ref 0
let compare_models sources =
  let premises = List.map Notation.parse_proposition sources in
  let budget () = Derive.create_work_budget () in
  let compiled = Result.get_ok (Signed_terms.compile (budget ()) premises) in
  let vocab = Signed_terms.vocabulary compiled in
  let witness = match Signed_terms.consistency (budget ()) compiled with
    | Model rows -> rows | Closed _ -> failwith "need a satisfiable program" in
  let index = Option.get (Replay.index_model (budget ()) vocab premises witness) in
  let width = List.length vocab.atoms in
  let inspect rows =
    incr count;
    let direct b = Replay.check b vocab premises None (Model rows) in
    let build b = Option.is_some (Replay.index_model b vocab premises rows) in
    let reuse b = Replay.check_model b index rows in
    let expected,cost = run Derive.default_max_work direct in
    check (expected<>None) "unbounded control";
    List.iter (fun f ->
        check (run cost f = (expected,cost)) "changed model validation or charge";
        if cost>1 then check (run (cost-1) f = (None,cost-1)) "one short must exhaust")
      [direct;build;reuse]
  in
  (* Every ordered two-row membership matrix, including repeated fixed
     names and missing owners. Labels can occupy several rows. *)
  let row mask =
    List.init width Fun.id
    |> List.filter_map (fun i -> if mask land (1 lsl i)=0 then None else Some (i+1)) in
  let rows = List.init (1 lsl width) row in
  List.iter (fun x -> List.iter (fun y -> inspect [x;y]) rows) rows;
  List.iter inspect [witness; []; [[0]]; [[-1]]; [[width+1]]; [[1;1]]; [[2;1]];
                     List.init (width+List.length sources+2) (fun _ -> [])]

let () =
  test "indexed replay preserves truth, work and rejection of malformed models" (fun () ->
      List.iter compare_models [
        ["±a*+A";"±b*−A";"−A+B"];
        ["+A+B";"−B−C"];
        ["+A−B";"−C+A"];
        ["±A*+A";"±X'−B"];
        ["±a*+(+A−B)";"−A+C"];
        ["±\"読者\"*−A";"±b*+b*"];
        []]);
  test "both rule evaluators reject zero before starting a round" (fun () ->
      List.iter (fun indexed ->
          match Rule_engine.ask_using ~indexed ~max_work:0 ~source:"±a*+A"
                  ~rules:[] ~goal:"±a*+A" () with
          | Error {kind=Resource_limit;_} -> ()
          | _ -> failwith "zero allowance") [true;false]);
  Printf.printf "%d model comparisons\n" !count;
  finish "model index"
