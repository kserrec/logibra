(* One complete named selection, or replay against an external selection.
   Return the canonical wire separately from costs, including failed calls. *)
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
  let strings key obj = member key obj |> to_list |> List.map to_string in
  let source = member "source" j |> to_string in
  let rules = member "rules" j |> to_list |> List.map (fun r ->
      Rule_syntax.{body = strings "body" r; head = member "head" r |> to_string}) in
  let conditions = strings "conditions" j and columns = strings "columns" j in
  let expected = Evidence_data.Selection (source,rules,conditions,columns) in
  let max_work = member "limit" j |> to_int_option in
  let times = ref [] and work = ref [] and phase = ref "" in
  let timed name f =
    phase := name;
    let start = Sys.time () in
    Fun.protect f ~finally:(fun () ->
        let us = int_of_float ((Sys.time () -. start) *. 1e6 +. 0.5) in
        times := (name, `Int us) :: !times) in
  let remember (report : Support_query.selection) =
    work := (!phase, `Int report.work) :: !work in
  let send fields =
    print_endline (J.to_string (`Assoc (("cpu_us", `Assoc !times) ::
                                        ("work", `Assoc !work) :: fields))) in
  try
    if member "replay" j = `Bool true then (
      let wire = read_line () in
      let record = timed "replay" (fun () ->
          checked (Evidence.replay_detailed ?max_work ~expected wire)) in
      match Evidence.evidence record with
      | Groups r -> remember r; send []
      | _ -> raise (Stop ("invalid", "wrong operation"))
    ) else (
      let program = timed "compile" (fun () ->
          match Runtime.compile source with
          | Ok p -> p | Error (f::_) -> fail f | Error [] -> failwith "compile") in
      let report = timed "select" (fun () ->
          match Support_query.select ?max_work ~rules program conditions ~columns with
          | Ok r -> r | Error f -> fail f) in
      remember report;
      let proof = timed "check" (fun () ->
          checked (Evidence.check_detailed ?max_work expected (Groups report))) in
      (* The verifier reconstructs an identical selection, including its work. *)
      remember report;
      let wire = timed "export" (fun () -> checked (Evidence.export_detailed proof)) in
      send [];
      print_endline wire
    )
  with Stop (kind,message) ->
    send ["failure", `String kind; "detail", `String message; "phase", `String !phase]

let () =
  try while true do handle (J.from_string (read_line ())) done
  with End_of_file -> ()
