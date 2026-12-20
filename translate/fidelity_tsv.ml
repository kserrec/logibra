(* A report doubles as input to the back-check. Keep ordinary UTF-8
   readable. Quote fields needing an escape using OCaml's reversible string
   syntax, including fields that already start with the quote marker.
   An old report has no such marker convention. *)
let legacy = "split\tid\tgrade\tnl\tgold\tgot"
let header = "split\tid\tgrade\tnl\tgold\tgot-v2"

let encode field =
  if String.starts_with ~prefix:"\"" field
     || Terminal_field.escape_terminal_field field <> field
  then Printf.sprintf "%S" field
  else field

let line ~split ~id ~grade ~nl ~gold ~got =
  String.concat "\t" (List.map encode [ split; id; grade; nl; gold; got ])

let reader first_line =
  let decode =
    if first_line = legacy then Fun.id
    else if first_line = header then
      fun field ->
        if String.starts_with ~prefix:"\"" field then
          Scanf.sscanf field "%S%!" Fun.id
        else field
    else failwith "unrecognized fidelity report header"
  in
  fun line ->
    match List.map decode (String.split_on_char '\t' line) with
    | [ split; id; grade; nl; _gold; got ] -> (split, id, grade, nl, got)
    | _ -> failwith "expected six fields in fidelity report"
