(* Private reader for the fixed comparison fixtures. No new TFL syntax. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

let ok = function Ok v -> v | Error f -> failwith f.Safe.message
let text name json = member name json |> to_string
let compile source = match Runtime.compile source with
  | Ok p -> p
  | Error (f::_) -> failwith f.message
  | Error [] -> failwith "No compiler diagnostic"

let classes input =
  let source = text "source" input and query = text "query" input in
  let limit = Derive.default_max_work in
  let result = ok (Runtime.Signed.find ~max_work:limit (compile source) query) in
  if result.coverage <> Complete then failwith "Incomplete classification";
  let answer = List.map (fun (row:Runtime.Signed.binding) ->
      let verdict = Answer_policy.verdict row.evidence.result.answer in
      fst row.candidate.key, `String (Runtime.answer_verdict_name verdict)) result.rows in
  `Assoc answer, result.spent, Signed_find {source;query;limit}, Signed_rows result

let solve source =
  let input = J.from_string source in
  match text "task" input with
  | "classes" -> classes input
  | _ -> failwith "Unexpected fixture"

let record request evidence =
  let checked = Result.get_ok (Evidence.check request evidence) in
  let wire = Result.get_ok (Evidence.export checked) in
  ignore (Result.get_ok (Evidence.replay ~expected:request wire));
  if Evidence.replay ~expected:request ~max_work:1 wire <> Error Evidence.Limit then
    failwith "Short replay budget should withhold the answer";
  wire

let () =
  let source = input_line stdin in
  let answer,work,request,evidence = solve source in
  let sample () =
    let start = Unix.gettimeofday () in
    let batch = Array.init 20 (fun _ -> let a,_,_,_ = solve source in a) in
    let elapsed = Unix.gettimeofday () -. start in
    if elapsed <= 0. || not (Array.for_all ((=) answer) batch) then failwith "Invalid sample";
    `Float (elapsed *. 1000. /. 20.) in
  let extra = match Array.to_list Sys.argv with
    | [_] -> []
    | [_;"check"] -> ["record", `String (record request evidence)]
    | [_;"batch"] -> ["samples", `List (List.init 9 (fun _ -> sample ()))]
    | _ -> failwith "Unexpected mode" in
  J.to_channel stdout (`Assoc (("answer",answer)::("work",`Int work)::extra));
  print_newline ()
