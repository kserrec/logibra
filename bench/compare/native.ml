(* Private driver. Construct the request from independently supplied inputs. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

let text k j = member k j |> to_string
let strings k j = member k j |> to_list |> List.map to_string
let statement = function
  | `List [`String "count"; `Int n; `String body] -> Numerical.count n body
  | `List [`String "exactly"; `Int n; `String body] -> Numerical.exactly n body
  | _ -> invalid_arg "statement"

let request j =
  match text "task" j with
  | "classes" -> Signed_find {source=text "source" j; query=text "query" j;
                              limit=Derive.default_max_work}
  | "routes" ->
      let rules = member "rules" j |> to_list |> List.map (fun r ->
          Rule_syntax.{body=strings "body" r; head=text "head" r}) in
      Selection (text "source" j, rules, strings "conditions" j, strings "columns" j)
  | "counts" -> Numerical_exact {
      premises=member "premises" j |> to_list |> List.map statement;
      goal=statement (member "goal" j)}
  | _ -> invalid_arg "task"

let replay j =
  let expected = match member "expected" j with `Null -> None | x -> Some (request x) in
  let max_work = member "limit" j |> to_int_option in
  match Evidence.replay ?expected ?max_work (text "wire" j) with
  | Ok _ -> "verified"
  | Error Different_request -> "different"
  | Error Invalid -> "invalid"
  | Error Limit -> "limit"
  | Error Incompatible -> "incompatible"
  | Error (Failure f) -> failwith f.message

let selection source rules conditions columns =
  let program = Result.get_ok (Runtime.compile source) in
  match Support_query.select ~rules program conditions ~columns with
  | Error f -> `Assoc ["status", `String (Safe.kind_name f.kind)]
  | Ok selection ->
      let row = List.hd selection.rows in
      let check = List.hd row.checks in
      let ids = List.filter_map (fun (s : Support.step) ->
          match s.reason with
          | Applied a when List.mem s.id check.support || List.mem s.id check.opposition ->
              Some (`Int a.rule_id)
          | _ -> None) selection.evidence.steps in
      if List.length selection.rows <> 1 || List.length row.checks <> 1 then
        invalid_arg "single-case policy expected";
      `Assoc ["status", `String "ok"; "state", `String (Support.name check.state);
              "ids", `List ids; "work", `Int selection.work]

let policy input =
  match request input with
  | Selection (source, rules, conditions, columns) -> selection source rules conditions columns
  | _ -> invalid_arg "selection expected"

let () =
  try while true do
    let j = J.from_string (read_line ()) in
    match member "mode" j with
    | `String "policy" -> print_endline (J.to_string (policy j))
    | _ -> print_endline (replay j)
  done with End_of_file -> ()
