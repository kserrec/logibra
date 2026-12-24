(* The command-line surface (PLAN 11.4, pulled earlier per the 2026-08-02
   amendment: 4.6 and 6.1 both want it).

   JSON in, JSON out, one object per line on stdin and stdout. That shape is
   chosen so the pip-installable client at release is a thin wrapper around a
   long-lived process rather than a fresh exec per call — the engine has no
   startup state worth paying for repeatedly, and a line protocol is the one
   thing every language can speak without a binding.

   **This process never crashes and never exits non-zero on bad input.** Every
   failure comes back as a JSON object: protocol failures carry an "error"
   field, while runtime compile and operation failures carry the versioned
   schema and an "errors" array. That is the 1.14 total-API discipline
   (`Tfl.Safe` returns a result and never raises) carried out to the process
   boundary, and it matters because the caller is a script that has to
   distinguish "the engine says no" from "the engine fell over". A non-zero
   exit is reserved for the process being unable to run at all. *)

let render (j : Yojson.Safe.t) =
  try Runtime_json.to_string j with Runtime_json.Output_limit ->
    Runtime_json.to_string (`Assoc ["error",`String Runtime_json.output_message;
                                   "class",`String "resource_limit"])

let out reply =
  print_string reply;
  print_newline ();
  flush stdout

let error ?(fields = []) msg = `Assoc (("error", `String msg) :: fields)

(* Bound a request before either [Yojson] or the engine sees it. [input_line]
   allocates the complete line first, so checking [String.length] afterwards
   would leave the process vulnerable to exactly the oversized request this
   guard is meant to refuse. The reader retains at most [max_request_bytes]
   bytes and drains the remainder of an oversized line so the next request can
   still be processed. *)
let max_request_bytes = Tfl.Limits.request_bytes

type request_line = End_of_input | Request of string | Request_too_large

let read_request_line ic =
  let buffer = Buffer.create 256 in
  let oversized = ref false in
  let saw_input = ref false in
  let rec read () =
    match input_char ic with
    | '\n' ->
        if !oversized then Request_too_large
        else Request (Buffer.contents buffer)
    | char ->
        saw_input := true;
        if !oversized then ()
        else if Buffer.length buffer < max_request_bytes then
          Buffer.add_char buffer char
        else oversized := true;
        read ()
    | exception End_of_file ->
        if !oversized then Request_too_large
        else if !saw_input || Buffer.length buffer > 0 then
          Request (Buffer.contents buffer)
        else End_of_input
  in
  read ()

let request_too_large_json () =
  error
    (Printf.sprintf "request exceeds the %d-byte limit" max_request_bytes)
    ~fields:
      [
        ("class", `String "resource_limit");
        ("max_bytes", `Int max_request_bytes);
      ]

let member name json =
  match Yojson.Safe.Util.member name json with `Null -> None | v -> Some v

let string_field name json =
  match member name json with
  | Some (`String s) -> Ok s
  | Some _ -> Error (Printf.sprintf "field %S must be a string" name)
  | None -> Error (Printf.sprintf "missing field %S" name)

let string_list_field name json =
  match member name json with
  | Some (`List items) ->
      let rec go acc = function
        | [] -> Ok (List.rev acc)
        | `String s :: rest -> go (s :: acc) rest
        | _ -> Error (Printf.sprintf "field %S must be a list of strings" name)
      in
      go [] items
  | Some _ -> Error (Printf.sprintf "field %S must be a list of strings" name)
  (* An argument with no premises is legal input — the conclusion alone decides
     it — so an absent list reads as empty rather than as an error. *)
  | None -> Ok []

open Runtime_json

let compile_program source =
  match Tfl.Runtime.compile source with
  | Ok program -> Ok program
  | Error failures -> Error (runtime_failure_json failures)

let with_string_field name json continue =
  match string_field name json with
  | Error message -> error message
  | Ok value -> continue value

let with_string_fields first_name second_name json continue =
  match (string_field first_name json, string_field second_name json) with
  | Error message, _ | _, Error message -> error message
  | Ok first_value, Ok second_value -> continue first_value second_value

let with_compiled_program source continue =
  match compile_program source with
  | Error response -> response
  | Ok program -> continue program

let runtime_response operation fields_of_result = function
  | Error failure -> runtime_failure_json [ failure ]
  | Ok result -> runtime_success operation (fields_of_result result)

let cmd_compile json =
  with_string_field "program" json (fun source ->
      match compile_program source with
      | Error response -> response
      | Ok program -> runtime_success "compile" (compile_fields program))

let program_request operation input run fields json =
  with_string_fields "program" input json (fun source argument ->
      with_compiled_program source (fun program ->
          run program argument |> runtime_response operation fields))

let cmd_query =
  program_request "query" "query" (fun p q -> Tfl.Runtime.query p q) query_fields

let cmd_ask =
  program_request "ask" "query" (fun p q -> Tfl.Runtime.ask p q) ask_fields

let cmd_describe = program_request "describe" "term" Tfl.Runtime.describe describe_fields

let consistency_request operation run fields json =
  with_string_field "program" json (fun source ->
      with_compiled_program source (fun program ->
          run program |> runtime_response operation fields))

let equivalence_request operation run fields json =
  with_string_fields "left" "right" json (fun left right ->
      run ~left ~right |> runtime_response operation fields)

let cmd_consistency =
  consistency_request "consistency" Tfl.Runtime.check_consistency consistency_fields

let cmd_equivalence =
  equivalence_request "equivalence" Tfl.Runtime.equivalent equivalence_fields

let cmd_support json =
  let keys = Yojson.Safe.Util.keys json in
  if List.length keys<>3 || List.sort String.compare keys<>["cmd";"program";"query"] then
    error "support expects exactly cmd, program and query"
  else with_string_field "program" json (fun source ->
      with_compiled_program source (fun program ->
          match member "query" json with
          | None -> error "missing support query"
          | Some query ->
              Support_view.request (Program program) query
              |> runtime_response "support" (fun v -> v.Support_view.fields)))

let cmd_why mode json =
  let operation=Explain_trace.command mode in
  let keys=Yojson.Safe.Util.keys json |> List.sort String.compare in
  let limit=match List.assoc_opt "max_work" (Yojson.Safe.Util.to_assoc json) with
    | None -> Ok None
    | Some (`Int n) when n>0 && n<=Tfl.Derive.default_max_work -> Ok (Some n)
    | _ -> Error "max_work must be an integer between 1 and 8000000" in
  match keys,limit,member "query" json with
  | _,Error message,_ -> error message
  | (["cmd";"program";"query"] | ["cmd";"max_work";"program";"query"]),Ok limit,Some query ->
      with_string_field "program" json (fun source ->
          with_compiled_program source (fun program ->
              Explain.request ?limit ~program_source:source mode program query
              |> runtime_response operation (fun v -> v.Support_view.fields)))
  | _ -> error (operation ^ " expects cmd, program, query and optional max_work")

let cmd_signed_ask =
  program_request "signed-ask" "query"
    (fun p q -> Tfl.Runtime.Signed.ask p q) signed_ask_fields

let cmd_signed_find json =
  let run max_work =
    program_request "signed-find" "query"
      (fun p q -> Tfl.Runtime.Signed.find ~max_work p q) signed_find_fields json
  in
  let limits = Yojson.Safe.Util.to_assoc json
               |> List.filter_map (function "max_work", x -> Some x | _ -> None) in
  let ceiling = Tfl.Derive.default_max_work in
  match limits with
  | [] -> run ceiling
  | [ `Int n ] when n > 0 && n <= ceiling -> run n
  | _ -> error (Printf.sprintf "max_work must be one integer from 1 to %d" ceiling)

let cmd_signed_consistency =
  consistency_request "signed-consistency"
    (fun p -> Tfl.Runtime.Signed.consistency p) signed_consistency_fields

let cmd_signed_equivalence =
  equivalence_request "signed-equivalence"
    (fun ~left ~right -> Tfl.Runtime.Signed.equivalent ~left ~right ())
    signed_equivalence_fields

let cmd_check json =
  match (string_list_field "premises" json, string_field "conclusion" json) with
  | Error m, _ | _, Error m -> error m
  | Ok premises, Ok conclusion ->
      Tfl_verify.to_json (Tfl_verify.check ~premises ~conclusion)

let cmd_parse json =
  match string_field "tfl" json with
  | Error m -> error m
  | Ok src -> (
      match Tfl.Safe.parse src with
      | Error f -> failure_json f
      | Ok p ->
          `Assoc
            [
              ("ok", `Bool true);
              (* the canonical spelling, so a caller can normalize without
                 reimplementing the printer *)
              ("tfl", `String (Tfl.Notation.print_proposition p));
              ("english", `String (Tfl.Render.read_prop p));
            ])

let cmd_render json =
  match string_field "tfl" json with
  | Error m -> error m
  | Ok src -> (
      match Tfl.Safe.parse src with
      | Error f -> failure_json f
      | Ok p ->
          `Assoc
            [
              ("ok", `Bool true); ("english", `String (Tfl.Render.read_prop p));
            ])

let commands =
  [
    ("check", cmd_check);
    ("parse", cmd_parse);
    ("render", cmd_render);
    ("compile", cmd_compile);
    ("query", cmd_query);
    ("ask", cmd_ask);
    ("describe", cmd_describe);
    ("consistency", cmd_consistency);
    ("equivalence", cmd_equivalence);
    ("support", cmd_support);
    ("why", cmd_why Why);
    ("why-not", cmd_why Why_not);
    ("signed-ask", cmd_signed_ask);
    ("signed-find", cmd_signed_find);
    ("signed-consistency", cmd_signed_consistency);
    ("signed-equivalence", cmd_signed_equivalence);
  ]

let dispatch json =
  let available =
    [ "commands", `List (List.map (fun (name,_) -> `String name) commands @ [`String "embed"]) ] in
  match string_field "cmd" json with
  | Error message -> error message ~fields:available
  | Ok name ->
      match List.assoc_opt name commands with
      | None -> error (Printf.sprintf "unknown cmd %S" name) ~fields:available
      | Some f ->
          (* Keep later requests usable even if a command raises. *)
          try f json with e -> error ("internal: " ^ Printexc.to_string e)

let embedding = ref None

let handle line =
  let stopped reason =
    render (error ~fields:["class",`String (Tfl.Operation.class_name reason)]
              (Tfl.Operation.message reason)) in
  match Runtime_json.parse line with
  | exception Runtime_json.Too_deep ->
      render (error ~fields:["class",`String "resource_limit"] Runtime_json.depth_message)
  | exception _ -> render (error "line is not valid JSON")
  | `Assoc fields when List.exists (function "cmd",`String "embed" -> true | _ -> false) fields ->
      let reply,change=Embedding_json.handle !embedding line fields in
      (match change with Keep -> () | Replace state -> embedding:=state);
      reply
  | `Assoc fields as json ->
      let options, request = List.partition (fun (name,_) -> name = "timeout_ms") fields in
      (match options with
       | [] -> render (dispatch json)
       | [_,`Int timeout_ms] ->
           (match Process_control.run ~timeout_ms (fun () -> render (dispatch (`Assoc request))) with
            | Ok reply -> reply
            | Error reason -> stopped reason)
       | _ -> stopped Invalid_limit)
  | _ -> render (error "request must be a JSON object")

let usage program_name =
  program_name
  ^ {| — JSON over stdio, one request per line.

  {"cmd":"check","premises":["-M+P","-S+M"],"conclusion":"-S+P"}
  {"cmd":"parse","tfl":"-Man+Mortal"}
  {"cmd":"render","tfl":"+Officer^1+(Sign+Contract)"}
  {"cmd":"query","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}
  {"cmd":"ask","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}
  {"cmd":"describe","program":"+-Socrates*+Man\n-Man+Mortal","term":"Socrates*"}
  {"cmd":"consistency","program":"+-Socrates*+Man\n+-Socrates*-Man"}
  {"cmd":"equivalence","left":"-Dog+Mammal","right":"-(−Mammal)+(−Dog)"}
  {"cmd":"signed-ask","program":"−X+(+Y+Z)","query":"−X+Y"}
  {"cmd":"why","program":"±Ada*+(+Reader−Staff)","query":"±?who+Reader"}
  {"cmd":"why-not","program":"±Cal*+Staff\n@term Reader","query":"±Cal*+Reader"}
  {"cmd":"support","program":"±a*+Reader\n±a*−Reader","query":"±a*+Reader"}
  {"cmd":"signed-find","program":"±Ada*+Reader","query":"±?who+Reader","max_work":20000}
  {"cmd":"signed-consistency","program":"±Ada*+(+Reader−Staff)"}
  {"cmd":"signed-equivalence","left":"+a+a","right":"−(−a)+a"}

  {"cmd":"embed","op":"negotiate","versions":["logibra-embed-1"]}

Use embed for a versioned session with typed CSV or JSON imports.
Add "timeout_ms":5000 to any request to supervise execution and rendering.
Timeout and SIGINT return "error" with class "timeout" or "cancelled".
Every reply is one JSON object. Protocol failures carry an "error" field.
Runtime compile or operation failures carry "ok":false, schema
"|}
  ^ runtime_schema
  ^ {|", and an "errors" array; each error has a class (lexical |
syntactic | name_resolution | outside_fragment | resource_limit | internal), which is the
fragment-membership signal. The older check, parse, and render commands retain
their original response shapes.

Long-lived bidirectional callers must use request/reply lockstep: write one
nonblank request, flush it, and read its reply before sending the next. Blank
lines are ignored and receive no reply.
|}

let () =
  if Array.length Sys.argv > 1 then (
    (* No flags, deliberately: the protocol is the interface. Anything on the
       command line is a request for help. *)
    print_string (usage (Filename.basename Sys.argv.(0)));
    exit (if Sys.argv.(1) = "--help" || Sys.argv.(1) = "-h" then 0 else 2));
  let rec loop () =
    match read_request_line stdin with
    | End_of_input -> ()
    | Request_too_large ->
        out (render (request_too_large_json ()));
        loop ()
    | Request line ->
        if String.trim line <> "" then out (handle line);
        loop ()
  in
  loop ()
