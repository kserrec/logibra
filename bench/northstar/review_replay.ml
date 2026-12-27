(* Private bench adapter. Compare the two actual replay API modes on identical bytes. *)
open Tfl
module J = Yojson.Basic
open J.Util

let replay ?expected ~max_work bytes =
  let status k = `Assoc ["status", `String k] in
  match Evidence.replay_detailed ?expected ~max_work bytes with
  | Ok record -> (
      match Evidence.evidence record with
      | Support_report r -> `Assoc ["status", `String "accepted"; "work", `Int r.work]
      | _ -> status "wrong_operation")
  | Error Different_request -> status "different_request"
  | Error Invalid -> status "invalid"
  | Error Incompatible -> status "unsupported"
  | Error Limit -> status "resource_limit"
  | Error (Failure f) -> status (Safe.kind_name f.kind)

let check j bytes =
  let text key data = member key data |> to_string in
  let source = text "source" j and goal = text "goal" j in
  let rules = member "rules" j |> to_list |> List.map (fun row ->
      Rule_syntax.{body = member "body" row |> to_list |> List.map to_string;
                   head = text "head" row}) in
  let max_work = member "limit" j |> to_int in
  let expected = Evidence_data.Support {source; goal; rules} in
  let embedded =
    if member "embedded" j |> to_bool then ["embedded", replay ~max_work bytes]
    else [] in
  `Assoc (("expected", replay ~expected ~max_work bytes) :: embedded)

let () =
  try
    while true do
      let query = J.from_string (read_line ()) in
      let wire = read_line () in
      print_endline (J.to_string (check query wire))
    done
  with End_of_file -> ()
