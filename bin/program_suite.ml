(* Assertions are host data. Only the program file goes to Runtime.compile. *)
open Tfl
module Names = Map.Make(String)
module File = Source_file
type operation = Ask of string | Support of string | Consistency | Find of string
type rows = {
  consistency : string;
  coverage : string;
  answers : string Names.t;
  unchecked : string list;
}
type outcome = Answer of string | Refusal of string * string option | Rows of rows
type location = { path:string; span:Source.span }
type case = {
  at:location; name:string; operation:operation; max_work:int; expected:outcome
}

let schema = "logibra-tests-1"
let method_name = function
  | Ask _ -> "signed-ask" | Support _ -> "support"
  | Consistency -> "signed-consistency" | Find _ -> "signed-find"

exception Problem of File.diagnostic
let problem ?span path kind message =
  let start = Option.map (fun s -> s.Source.start_pos) span in
  raise (Problem {File.path;kind;message;span;source_line=None;
                  line=Option.map (fun p -> p.Source.line) start;
                  column=Option.map (fun p -> p.Source.column) start})
let fail at kind = problem ~span:at.span at.path kind
let bad at = fail at File.Syntactic
let limit at = fail at File.Resource_limit

let remaining_bytes at available size message =
  let remaining=available-size in
  if remaining<0 then limit at message;
  remaining

let read path =
  if not (Filename.check_suffix path ".jsonl") then
    problem path File.File "Expected a .jsonl file";
  match File.read_text path with
  | Ok s -> s
  | Error e -> raise (Problem {e with source_line=None})

(* Keep offsets in the whole file. Ignore empty lines and leading JSON
   whitespace while locating a record. Never echo a possibly private line. *)
let records path =
  let text = read path in
  let n = String.length text in
  let rec next line offset first acc =
    if first>=n then List.rev acc
    else if line>Safe.max_program_lines then
      problem path File.Resource_limit "Too many physical lines"
    else
      let last = Option.value ~default:n (String.index_from_opt text first '\n') in
      let raw = String.sub text first (last-first) in
      let width = Source.codepoint_length raw in
      let whitespace = function ' ' | '\t' | '\r' -> true | _ -> false in
      let rec start i = if i<last && whitespace text.[i] then start (i+1) else i in
      let left = start first in
      let rec stop i = if i>left && whitespace text.[i-1] then stop (i-1) else i in
      let acc =
        if left=last then acc
        else
          let line_text = String.sub text left (stop last-left) in
          let indent = left-first in
          let span = Source.span_on_line ~line ~line_offset:offset ~column_offset:indent
              (Source.range ~start_offset:0 ~end_offset:(Source.codepoint_length line_text)) in
          ({path;span},line_text)::acc in
      next (line+1) (offset+width+1) (last+1) acc in
  next 1 0 0 []

(* Yojson also reads comments and bare keys. Disallow those extensions
   and excessive nesting before handing it a line to decode. *)
let parse at text : Yojson.Safe.t =
  let quoted=ref false and escaped=ref false and depth=ref 0 and previous=ref ' ' in
  String.iter (fun ch ->
      if !quoted then (
        if Char.code ch<32 then bad at "Unescaped control character in JSON string";
        if !escaped then escaped:=false
        else if ch='\\' then escaped:=true
        else if ch='"' then (quoted:=false;previous:='"'))
      else if not (List.mem ch [' ';'\t';'\r']) then (
        (match ch with
         | '"' -> quoted:=true
         | c when Char.code c<32 -> bad at "Unexpected control character in JSON"
         | '/' -> bad at "Comments are not part of JSON"
         | ':' when !previous<>'"' -> bad at "Expected a quoted JSON key"
         | '{' | '[' -> incr depth; if !depth>Limits.test_json_depth then limit at "JSON input is too deep"
         | '}' | ']' -> decr depth
         | _ -> ());
        previous:=ch)) text;
  try Yojson.Safe.from_string text with
  | Yojson.Json_error _ -> bad at "Expected one JSON object on this line"
  | Stack_overflow -> limit at "JSON input is too deep"

let members at = function
  | `Assoc fields -> fields
  | _ -> bad at "Expected a JSON object"

let fields at allowed value =
  List.fold_left (fun seen (key,value) ->
      if not (List.mem key allowed) || List.mem_assoc key seen then
        bad at "Unexpected or duplicate field";
      (key,value)::seen) [] (members at value)

let require at key fields = match List.assoc_opt key fields with
  | Some v -> v | None -> bad at ("Missing field " ^ key)
let string at = function
  | `String s when String.is_valid_utf_8 s -> s
  | _ -> bad at "Expected a UTF-8 string"
let text at key fields = string at (require at key fields)
let one_of at choices value =
  let s = string at value in
  if List.mem s choices then s else bad at ("Expected " ^ String.concat " or " choices)

let verdicts = ["yes";"no";"open";"conflict"]
let consistency_states = ["consistent";"inconsistent"]
let name at s =
  (* Use the language's whitespace set without normalizing the spelling. *)
  let rec blank byte =
    if byte=String.length s then true
    else
      let ch=String.get_utf_8_uchar s byte in
      Notation.is_whitespace (Uchar.to_int (Uchar.utf_decode_uchar ch))
      && blank (byte + Uchar.utf_decode_length ch) in
  if not (String.is_valid_utf_8 s) || blank 0 then bad at "Expected a nonblank name";
  s

let read_rows ~saved at value =
  let f = fields at ["consistency";"coverage";"answers";"unchecked"] value in
  (* Suites allow defaults. The writer always emits a complete observation. *)
  if saved then List.iter (fun k -> ignore (require at k f)) ["consistency";"unchecked"];
  let consistency = match List.assoc_opt "consistency" f with
    | None -> "consistent" | Some v -> one_of at consistency_states v in
  let coverage = one_of at ["complete";"work_limit";"ground_size"] (require at "coverage" f) in
  let add names (key,v) =
    let key = name at key in
    if Names.mem key names then bad at "Duplicate answer name";
    Names.add key (one_of at verdicts v) names in
  let pairs=members at (require at "answers" f) in
  if List.length pairs>Limits.test_bindings then limit at "Too many expected bindings";
  let answers = List.fold_left add Names.empty pairs in
  let unchecked = match List.assoc_opt "unchecked" f with
    | None -> []
    | Some (`List items) ->
        if List.length items>Limits.test_bindings then limit at "Too many unchecked bindings";
        let _,rev = List.fold_left (fun (seen,rev) v ->
            let key = name at (string at v) in
            if Names.mem key seen then bad at "Repeated or already checked name";
            Names.add key "" seen,key::rev) (answers,[]) items in
        List.rev rev
    | _ -> bad at "Expected an array of unchecked names" in
  if not saved && (coverage="complete") <> (unchecked=[]) then
    bad at "Only partial scans require a nonempty unchecked suffix";
  Rows {consistency;coverage;answers;unchecked}

let optional_text at = function `Null -> None | v -> Some (string at v)

let refusal at value =
  let f=fields at ["refusal";"where"] value in
  let kind=one_of at ["lexical";"syntactic";"name_resolution";"outside_fragment";
                      "incomplete_search";"resource_limit"] (require at "refusal" f) in
  Refusal (kind,optional_text at (require at "where" f))

let expectation at operation = function
  | `Assoc pairs as value when List.mem_assoc "refusal" pairs -> refusal at value
  | v ->
      match operation with
      | Ask _ -> Answer (one_of at verdicts v)
      | Support _ -> Answer (one_of at ["supported-only";"opposed-only";"both";"neither"] v)
      | Consistency -> Answer (one_of at consistency_states v)
      | Find _ -> read_rows ~saved:false at v

let case_name at f =
  let name=name at (text at "name" f) in
  if String.length name>256 then limit at "Test name exceeds 256 bytes";
  name

let allowance at = function
  | `Int n when n>=1 && n<=Derive.default_max_work -> n
  | _ -> bad at "Expected max_work from 1 through 8000000"

let declaration (at,line) =
  let f=fields at ["name";"method";"query";"expect";"max_work"] (parse at line) in
  let name=case_name at f in
  let query ()=text at "query" f in
  let operation=match text at "method" f with
    | "signed-ask" -> Ask (query ())
    | "support" -> Support (query ())
    | "signed-find" -> Find (query ())
    | "signed-consistency" ->
        if List.mem_assoc "query" f then bad at "A consistency check takes no query";
        Consistency
    | _ -> bad at "Unknown test method" in
  let max_work=match List.assoc_opt "max_work" f with
    | None -> Derive.default_max_work
    | Some v -> allowance at v in
  let expected=expectation at operation (require at "expect" f) in
  {at;name;operation;max_work;expected}

let load path =
  match records path with
  | [] -> problem path File.Syntactic "Missing test suite header"
  | (at,line)::body ->
      let header=fields at ["schema"] (parse at line) in
      if text at "schema" header<>schema then bad at "Unsupported test suite schema";
      if body=[] then bad at "Expected at least one assertion";
      if List.length body>Limits.test_cases then limit at "A suite may have at most 128 cases";
      let remaining=ref Limits.test_work and names=ref Names.empty in
      List.map (fun record ->
          let c=declaration record in
          if Names.mem c.name !names then bad c.at "Duplicate test name";
          names:=Names.add c.name () !names;
          if c.max_work> !remaining then limit c.at "Suite exceeds 128000000 reserved work units";
          remaining:= !remaining-c.max_work;
          c) body
