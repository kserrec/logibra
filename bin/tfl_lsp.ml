(* Single-threaded LSP over stdio. URIs are opaque keys, never paths. *)
exception Bad_frame
exception Invalid_params

let header_char = function
  | 'A'..'Z' | 'a'..'z' | '0'..'9' -> true
  | c -> String.contains "!#$%&'*+-.^_`|~" c

let utf8_content_type value =
  (* Only semicolons outside quoted parameter values start a new field.
     A quoted pair protects the following character, including a quote. *)
  let value = String.lowercase_ascii value in
  let length = String.length value in
  let parameter start stop =
    let field = String.sub value start (stop-start) in
    if start = 0 then String.contains field '/'
    else match String.split_on_char '=' field |> List.map String.trim with
      | ["charset"; ("utf8" | "utf-8" | "\"utf8\"" | "\"utf-8\"")] -> true
      | "charset"::_ -> false
      | _ -> true in
  let rec scan start i quoted =
    if i >= length then not quoted && parameter start length
    else match value.[i] with
      | '\\' when quoted -> scan start (i+2) true
      | '"' -> scan start (i+1) (not quoted)
      | ';' when not quoted -> parameter start i && scan (i+1) (i+1) false
      | _ -> scan start (i+1) quoted in
  scan 0 0 false

let read_frame () =
  let budget = ref 8192 in
  let byte () =
    decr budget;
    if !budget < 0 then raise Bad_frame;
    input_char stdin in
  let line () =
    let b = Buffer.create 64 in
    let rec loop () =
      match byte () with
      | '\r' when byte () = '\n' -> Buffer.contents b
      | '\r' | '\n' -> raise Bad_frame
      | c -> Buffer.add_char b c; loop () in
    loop () in
  let rec headers size utf8 =
    match line (),size with
    | "",Some n ->
        (* Drain a known-length body even if the charset is unsupported. *)
        let body = really_input_string stdin n in
        if utf8 then Some body else None
    | "",None -> raise Bad_frame
    | field,_ ->
        let i = match String.index_opt field ':' with Some i -> i | None -> raise Bad_frame in
        let key = String.sub field 0 i in
        let raw = String.sub field (i+1) (String.length field-i-1) in
        if key = "" || not (String.for_all header_char key)
           || not (String.for_all (function '\t' | ' '..'~' -> true | _ -> false) raw)
        then raise Bad_frame;
        let key = String.lowercase_ascii key in
        if key = "content-type" then headers size (utf8 && utf8_content_type raw)
        else if key <> "content-length" then headers size utf8 else
        let value = String.trim raw in
        if size <> None || not (String.for_all (function '0'..'9' -> true | _ -> false) value)
        then raise Bad_frame;
        match int_of_string_opt value with
        | Some n when n >= 0 && n <= 8 * Tfl.Limits.program_bytes -> headers (Some n) utf8
        | _ -> raise Bad_frame in
  headers None true

let send fields =
  let text = Runtime_json.to_string (`Assoc (("jsonrpc",`String "2.0")::fields)) in
  Printf.printf "Content-Length: %d\r\n\r\n%s%!" (String.length text) text

let reply id result = send ["id",id; "result",result]
let error id code message =
  send ["id",id; "error",`Assoc ["code",`Int code; "message",`String message]]

let field name = function
  | `Assoc fields ->
      List.fold_left (fun found (key,v) ->
          if key <> name then found else
          match found with None -> Some v | Some _ -> raise Invalid_params) None fields
  | _ -> raise Invalid_params

let get name obj = match field name obj with
  | Some v -> v | None -> raise Invalid_params
let string name obj = match get name obj with
  | `String s when String.is_valid_utf_8 s -> s | _ -> raise Invalid_params
let int name obj = match get name obj with
  | `Int i when i >= -2147483648 && i <= 2147483647 -> i | _ -> raise Invalid_params

let document params =
  let doc = get "textDocument" params in
  let uri = string "uri" doc in
  if uri = "" || String.length uri > Tfl.Limits.path_bytes then raise Invalid_params;
  uri,doc

let publish uri version diagnostics =
  let params = ["uri",`String uri; "diagnostics",`List diagnostics] in
  let params = match version with None -> params | Some v -> ("version",`Int v)::params in
  send ["method",`String "textDocument/publishDiagnostics"; "params",`Assoc params]

(* Keep one successful compilation for repeated reads, only for sources
   up to 64 KiB. Other buffers retain bounded source text. A URI and a
   version alone cannot identify a document after close and reopen. *)
let last_checked = ref None

let retire uri =
  match !last_checked with
  | Some loaded when Tfl.Source_file.path loaded = uri -> last_checked := None
  | _ -> ()

let compile uri text =
  match !last_checked with
  | Some loaded when Tfl.Source_file.path loaded = uri
                     && Tfl.Source_file.source loaded = text -> Ok loaded
  | _ ->
      let result = Tfl.Source_file.compile ~path:uri text in
      if String.length text <= Tfl.Limits.source_bytes then
        last_checked := Result.to_option result;
      result

(* A refused change must also retire the previous version's answers. *)
type buffer = { version : int; text : string option }
let buffers : (string,buffer) Hashtbl.t = Hashtbl.create 16
let limit message = [Editor.diagnostic Editor.origin "resource_limit" message]

let update uri version text =
  retire uri;
  let length = String.length text in
  let total = Hashtbl.fold (fun key buffer n ->
      match buffer.text with Some s when key <> uri -> n + String.length s | _ -> n)
      buffers length in
  if not (Hashtbl.mem buffers uri) && Hashtbl.length buffers >= 64 then
    publish uri (Some version) (limit "At most 64 documents can be open")
  else (
    let fits = length <= Tfl.Limits.program_bytes && total <= Tfl.Limits.editor_bytes in
    Hashtbl.replace buffers uri {version; text = if fits then Some text else None};
    let diagnostics =
      if fits || length > Tfl.Limits.program_bytes then Editor.diagnostics text (compile uri text)
      else limit "Open documents exceed the editor byte limit" in
    publish uri (Some version) diagnostics)

let notify method_ params =
  match method_ with
  | "textDocument/didOpen" ->
      let uri,doc = document params in
      if not (Hashtbl.mem buffers uri) then update uri (int "version" doc) (string "text" doc)
  | "textDocument/didChange" ->
      let uri,doc = document params in
      let version = int "version" doc in
      (match Hashtbl.find_opt buffers uri with
       | Some prior when version > prior.version ->
           let replacement () =
             let full change =
               if field "range" change <> None || field "rangeLength" change <> None then
                 raise Invalid_params;
               string "text" change in
             match get "contentChanges" params with
             | `List (first::rest) ->
                 List.fold_left (fun _ change -> full change) (full first) rest
             | _ -> raise Invalid_params in
           (match replacement () with
            | text -> update uri version text
            | exception Invalid_params ->
                retire uri;
                Hashtbl.replace buffers uri {version;text=None};
                publish uri (Some version)
                  [Editor.diagnostic Editor.origin "sync" "Expected a full document change"])
       | _ -> ())
  | "textDocument/didClose" ->
      let uri,_ = document params in
      retire uri;
      Hashtbl.remove buffers uri;
      publish uri None []
  | _ -> ()

let capabilities =
  `Assoc ["capabilities",`Assoc [
      "positionEncoding",`String "utf-16";
      "textDocumentSync",`Assoc ["openClose",`Bool true; "change",`Int 1];
      "completionProvider",`Assoc ["triggerCharacters",`List (List.map (fun c -> `String c)
          ["@";"+";"-";"−";"±";"("])];
      "hoverProvider",`Bool true;
      "definitionProvider",`Bool true;
      "documentFormattingProvider",`Bool true]]

type state = Starting | Ready | Shutdown
let state = ref Starting

let request id method_ params =
  match !state,method_ with
  | Starting,"initialize" -> state := Ready; reply id capabilities
  | Starting,_ -> error id (-32002) "Server not initialized"
  | Shutdown,_ | Ready,"initialize" -> error id (-32600) "Invalid request"
  | Ready,"shutdown" -> state := Shutdown; reply id `Null
  | Ready,("textDocument/formatting" | "textDocument/hover" | "textDocument/definition"
          | "textDocument/completion") ->
      let uri,_ = document params in
      (match Hashtbl.find_opt buffers uri with
       | Some {text=Some text;_} ->
           if method_ = "textDocument/formatting" then
             (match Editor.formatting (compile uri text) with
              | Ok result -> reply id result
              | Error reason -> error id (-32803) reason)
           else
             let pos = get "position" params in
             let line = int "line" pos and character = int "character" pos in
             let result = match method_ with
               | "textDocument/completion" -> Editor.completion ~uri ~line ~character text
               | "textDocument/hover" -> Editor.inspect ~line ~character ~action:`Hover (compile uri text)
               | _ -> Editor.inspect ~line ~character ~action:`Definition (compile uri text) in
             reply id result
       | _ -> reply id `Null)
  | Ready,_ -> error id (-32601) "Method not found"

let dispatch message =
  let invalid () = error `Null (-32600) "Invalid request" in
  try
    if string "jsonrpc" message <> "2.0" then raise Invalid_params;
    let method_ = string "method" message in
    let params () = Option.value (field "params" message) ~default:`Null in
    match field "id" message with
    | None when method_ = "exit" -> exit (if !state = Shutdown then 0 else 1)
    | None ->
        if !state = Ready then
          (try notify method_ (params ()) with Invalid_params -> ())
    | Some (`String s) when String.length s > Tfl.Limits.path_bytes
                            || not (String.is_valid_utf_8 s) -> invalid ()
    | Some (`Int n) when n < -2147483648 || n > 2147483647 -> invalid ()
    | Some ((`Int _ | `String _) as id) ->
        (try request id method_ (params ()) with
         | Invalid_params -> error id (-32602) "Invalid parameters"
         | Runtime_json.Output_limit -> error id (-32803) "Reply exceeds the byte limit")
    | _ -> invalid ()
  with Invalid_params -> invalid ()

let () =
  set_binary_mode_in stdin true;
  set_binary_mode_out stdout true;
  try
    while true do
      let parse_error () = error `Null (-32700) "Parse error" in
      match read_frame () with
      | Some text when String.is_valid_utf_8 text ->
          (match Runtime_json.parse ~standard:true text with
           | message -> dispatch message
           | exception (Runtime_json.Too_deep | Yojson.Json_error _) -> parse_error ())
      | _ -> parse_error ()
    done
  with End_of_file | Bad_frame | Sys_error _ -> exit 1
