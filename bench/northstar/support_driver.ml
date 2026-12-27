(* Private, synchronous adapter for one translated order at a time.
   Canonical evidence is a separate line, never parsed and reprinted as JSON. *)
open Tfl
module J = Yojson.Basic
open J.Util

exception Stop of string * string

let fail (f : Safe.failure) = raise (Stop (Safe.kind_name f.kind, f.message))
let checked = function
  | Ok x -> x
  | Error (Evidence.Failure f) -> fail f
  | Error Limit -> raise (Stop ("resource_limit", "evidence limit"))
  | Error Different_request -> raise (Stop ("different_request", "request mismatch"))
  | Error Incompatible -> raise (Stop ("incompatible", "evidence schema"))
  | Error Invalid -> raise (Stop ("invalid", "evidence rejected"))

let handle j =
  let times = ref [] and phase = ref "prepare" in
  let timed name f =
    phase := name;
    let start = Sys.time () in
    Fun.protect f ~finally:(fun () ->
        let us = int_of_float ((Sys.time () -. start) *. 1e6 +. 0.5) in
        times := (name, `Int us) :: !times) in
  let text k j = member k j |> to_string in
  let source = text "source" j and goal = text "goal" j in
  let rules = member "rules" j |> to_list |> List.map (fun r ->
      Rule_syntax.{body = member "body" r |> to_list |> List.map to_string;
                   head = text "head" r}) in
  let request = Evidence_data.Support {source; goal; rules} in
  let max_work = member "limit" j |> to_int_option in
  let replay = member "replay" j = `Bool true in
  let wire = if replay then read_line () else "" in
  let solve () =
    if replay then (
      let record = timed "replay" (fun () ->
          checked (Evidence.replay_detailed ?max_work ~expected:request wire)) in
      match Evidence.evidence record with
      | Support_report r -> r, None
      | _ -> raise (Stop ("invalid", "wrong operation"))
    ) else (
      let program = timed "compile" (fun () ->
          match Runtime.compile source with
          | Ok p -> p | Error (f::_) -> fail f | Error [] -> failwith "compile") in
      let report = timed "ask" (fun () ->
          match Support.ask ?max_work ~rules program goal with
          | Ok r -> r | Error f -> fail f) in
      let proof = timed "check" (fun () ->
          checked (Evidence.check_detailed ?max_work request (Support_report report))) in
      let bytes = timed "export" (fun () -> checked (Evidence.export_detailed proof)) in
      report, Some bytes
    ) in
  let send fields = print_endline (J.to_string (`Assoc (("cpu_us", `Assoc !times) :: fields))) in
  try
    let report, output = solve () in
    let hits = List.filter_map (fun (s : Support.step) ->
        match s.reason with
        | Applied a ->
            let binding = List.map (fun (v,(n,singular)) ->
                `List [`String v; `String n; `Bool singular]) a.binding in
            let name = match s.conclusion.symbol with
              | Class p -> p | _ -> failwith "expected unary conclusion" in
            Some (`List [`Int a.rule_id; `Int a.assignment; `List binding;
                         `String name; `Bool s.conclusion.positive])
        | Written _ | Reflexive _ -> None) report.evidence.steps in
    send ["work", `Int report.work; "state", `String (Support.name report.result.state);
          "applications", `List hits];
    Option.iter print_endline output
  with Stop (kind,message) ->
    send ["failure", `String kind; "detail", `String message; "phase", `String !phase]

let () =
  try while true do handle (J.from_string (read_line ())) done
  with End_of_file -> ()
