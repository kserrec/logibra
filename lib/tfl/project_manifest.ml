(* Only an object of strings and one array of strings is admitted.
   Keep original token locations while Yojson decodes each JSON string.
   Never give a general recursive decoder an unbounded container. *)
open Module_graph

let filename = "logibra.json"
let schema = "logibra-project-0.1"
let language = "core-0.1"
let max_data_files = Limits.data_files

let quoted text = Yojson.Safe.to_string (`String text)

let parse budget path source : project_inputs =
  Derive.consume_work budget (64 + String.length source);
  let cps = Notation.decode source in
  let lines = Array.of_list (String.split_on_char '\n' source) in
  let length = Array.length cps in
  let i = ref 0 and line = ref 1 and base = ref 0 in
  let here first last text =
    let span = Source.span_on_line ~line:!line ~line_offset:!base ~column_offset:0
        (Source.range ~start_offset:(first - !base) ~end_offset:(last - !base)) in
    {owner="";path;span;source_line=lines.(!line-1);text} in
  let at () = here !i (min length (!i+1)) "" in
  let error message = fail (at ()) Syntactic message in
  let rec space () =
    if !i < length then
      match cps.(!i) with
      | 0x20 | 0x09 | 0x0d -> incr i; space ()
      | 0x0a -> incr i; incr line; base := !i; space ()
      | _ -> () in
  let take ch =
    space ();
    if !i < length && cps.(!i) = Char.code ch then (incr i; true)
    else false in
  let expect ch message = if not (take ch) then error message in
  let string label =
    space ();
    let first = !i in
    expect '"' ("Expected a JSON string for " ^ label);
    let rec scan () =
      if !i=length then fail (here first !i "") Syntactic ("Unclosed string for " ^ label);
      let ch = cps.(!i) in
      if ch < 0x20 then error ("Unescaped control in " ^ label);
      incr i;
      if ch=0x5c then (
        if !i=length || not (List.mem cps.(!i) [34;47;92;98;102;110;114;116;117])
        then error ("Invalid escape in " ^ label);
        incr i;
        scan ())
      else if ch<>0x22 then scan () in
    scan ();
    match Yojson.Safe.from_string (slice cps first !i) with
    | `String text when String.is_valid_utf_8 text -> here first !i text
    | _ | exception Yojson.Json_error _ ->
        fail (here first !i "") Syntactic ("Invalid JSON string for " ^ label) in
  let check_path ~data label site =
    try normalize ~data budget ~at:site ~base:"" site.text with
    | Stop d -> raise (Stop {d with message=label ^ ": " ^ d.message}) in
  let data_files () =
    expect '[' "Expected an array of paths for data";
    let rec item index paths =
      space ();
      let label = Printf.sprintf "data[%d]" index in
      (* A closing bracket after a comma is a missing item, including
         at the file limit. Only a string can begin another path. *)
      if index >= max_data_files && !i < length && cps.(!i)=0x22 then
        fail (at ()) Resource_limit ("More than 128 data files at " ^ label);
      if !i < length && (cps.(!i)=0x5b || cps.(!i)=0x7b) then
        fail (at ()) Resource_limit ("Manifest nesting exceeds two levels at " ^ label);
      let site = string label in
      let path = check_path ~data:true label site in
      if path=filename || Names.mem path paths then
        fail site Name_resolution (label ^ " repeats an input path: " ^ path);
      let paths = Names.add path (label,site) paths in
      if take ']' then paths
      else (expect ',' ("Expected a comma or ] after " ^ label); item (index+1) paths) in
    if take ']' then Names.empty else item 0 Names.empty in
  space ();
  let start = at () in
  expect '{' "Expected a project manifest object";
  let values = ref Names.empty and data = ref Names.empty in
  let rec member () =
    let key = string "member name" in
    let name = key.text in
    if not (List.mem name ["schema";"language";"profile";"entry";"data"]) then
      fail key Syntactic ("Unknown project member " ^ (if identifier name then name else quoted name));
    if Names.mem name !values then fail key Syntactic ("Duplicate project member " ^ name);
    expect ':' ("Expected a colon after " ^ name);
    let value = if name="data" then (data := data_files (); key) else string name in
    values := Names.add name value !values;
    if not (take '}') then (
      expect ',' ("Expected a comma or } after " ^ name);
      member ()) in
  if not (take '}') then member ();
  space ();
  if !i<>length then error "Unexpected text after project manifest";
  let required name = match Names.find_opt name !values with
    | Some site -> site
    | None -> fail start Syntactic ("Missing project member " ^ name) in
  let version name expected =
    let value = required name in
    if value.text<>expected then fail value Outside_fragment
        (Printf.sprintf "Unsupported %s %s, expected %s" name (quoted value.text) expected) in
  version "schema" schema;
  version "language" language;
  let p = required "profile" in
  let mode =
    if p.text=Rule_engine.profile Acyclic then Rule_engine.Acyclic
    else if p.text=Rule_engine.profile Recursive then Recursive
    else fail p Outside_fragment ("Unsupported project profile " ^ quoted p.text) in
  let entry_site = required "entry" in
  let entry = check_path ~data:false "entry" entry_site in
  ignore (required "data");
  (match Names.find_opt entry !data with
   | Some (label,site) -> fail site Name_resolution (label ^ " repeats the entry: " ^ entry)
   | None -> ());
  {entry;entry_site;mode;data= !data}
