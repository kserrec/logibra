(* Only the disposable before/after observers link this client. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util
module Trace = Cancel_trace

let require b what = if not b then failwith what
let checked = function Ok x -> x | Error _ -> failwith "expected success"
let strings j = to_list j |> List.map to_string
let parse = Notation.parse_proposition
let props ps = List.map parse ps
let output j = print_endline (J.to_string j)
let display (c : Decide.cancellation) =
  let text p = `String (Notation.print_proposition p) in
  `List [text c.particular; `List (List.map (fun (u,k) -> `List [text u;`Int k]) c.universals)]

let direct j =
  let cap = member "cap" j |> to_int in
  let input = member "props" j |> strings |> props in
  Trace.reset cap;
  let found = Decide.find_cancellation input in
  let report = Trace.snapshot () in
  output (`List [(match found with None -> `Null | Some c -> display c); report])

let legacy j =
  let premises = member "premises" j |> strings and goal = member "goal" j |> to_string in
  let request = Legacy_argument {premises;goal} in
  let wire = read_line () in
  let run f =
    Trace.reset Decide.cancellation_node_budget;
    let value = checked (f ()) in
    value,Trace.snapshot () in
  let answer,stats = run (fun () -> Safe.check ~premises ~conclusion:goal) in
  let proof = Argument_result answer in
  let check max_work = Evidence.check ~max_work request proof in
  let replay max_work = Evidence.replay ~max_work ~expected:request wire in
  let exported r = require (checked (Evidence.export r)=wire) "changed evidence" in
  let limit = Derive.default_max_work in
  let verified,verify_stats = run (fun () -> check limit) in
  let replayed,replay_stats = run (fun () -> replay limit) in
  exported verified;
  exported replayed;
  require (stats=verify_stats && stats=replay_stats) "legacy charges or search differ";
  let spent = List.fold_left (+) 0 !(Trace.charges) in
  let ps = props premises and q = parse goal in
  let solve max_work = Decide.check_argument ~max_work ps q in
  require (try ignore (solve (spent-1)); false with
           | Derive.Work_limit_exceeded n -> n=spent-1) "short ordinary work";
  require (solve spent=answer && solve (spent+1)=answer) "ordinary work boundary";
  require (check (limit-1)=Error Evidence.Limit && replay (limit-1)=Error Evidence.Limit)
    "short saved work";
  let changed = Legacy_argument {premises=[];goal} in
  require (Evidence.replay ~expected:changed wire=Error Evidence.Different_request) "request";
  let invalid = member "damaged" j |> to_int in
  for _ = 1 to invalid do
    require (Evidence.replay ~expected:request (read_line ())=Error Evidence.Invalid) "mutation"
  done;
  exported (checked (check (limit+1)));
  exported (checked (replay (limit+1)));
  output stats

let () =
  require (Decide.cancellation_node_budget=500_000) "default cap";
  let handle = if Sys.argv.(1)="direct" then direct else legacy in
  let rec loop () = match read_line () with
    | line -> handle (J.from_string line); loop ()
    | exception End_of_file -> () in
  loop ()
