type polarity = Positive | Negative
type target = Flag of string | Link of string * polarity
type mapping = { key:string; columns:(string * target) list }
type cell = { field:string; line:int option; column:int option }
type origin = {
  premise:int; label:string; record:int; key:string; subject:cell; value:cell
}
type error = {
  kind:Safe.failure_kind; message:string; record:int option;
  field:string option; line:int option; column:int option
}
type t = { loaded:Session.t; origins:origin list; records:int }
let session t = t.loaded
let origins t = t.origins
let records t = t.records

exception Invalid of error
let fail ?record ?field ?line ?column kind message =
  raise (Invalid {kind;message;record;field;line;column})
let at record (c:cell) =
  fail ~record ~field:c.field ?line:c.line ?column:c.column
let valid_name limit s =
  if String.length s > limit then fail Resource_limit "Import name exceeds its byte limit";
  if s="" || String.contains s '\000' || not (String.is_valid_utf_8 s) then
    fail Syntactic "Expected a nonempty UTF-8 import name without NUL"

module Names = Map.Make(String)
let resolve base (mapping:mapping) =
  let objects=ref Names.empty and terms=ref Names.empty and relations=ref Names.empty in
  let add table (name,singular as key) =
    let spelling=Notation.print_term (Atom {name;singular}) in
    table:=Names.add spelling key !table in
  let declarations=Runtime.declarations (Session.runtime base) in
  List.iter (fun (d:Declarations.declaration) ->
      match d.kind with
      | Object -> add objects d.key
      | Term -> add terms d.key
      | Relation 2 when Ground_terms.plain_base (fst d.key) -> add relations d.key
      | Relation _ -> ()) declarations;
  valid_name Limits.import_name_bytes mapping.key;
  if mapping.columns=[] then fail Syntactic "Expected a mapped field";
  let fields=ref (Names.singleton mapping.key ()) in
  let target (field,target) =
    if Names.cardinal !fields >= Limits.import_fields then
      fail Resource_limit "Too many import fields";
    valid_name Limits.import_name_bytes field;
    if Names.mem field !fields then fail ~field Syntactic "Duplicate mapped field";
    fields:=Names.add field () !fields;
    let lookup table spelling =
      valid_name Limits.source_bytes spelling;
      match Names.find_opt spelling !table with
      | Some (name,_) -> name
      | None -> fail ~field Name_resolution "Expected the declared term or binary relation" in
    field, match target with
    | Flag name -> Flag (lookup terms name)
    | Link (name,sign) -> Link (lookup relations name,sign) in
  let columns=List.map target mapping.columns in
  !objects,!fields,columns

(* Consume CSV one cell at a time. A quote can start only at a field
   boundary. Every LF advances the physical line, including inside quotes. *)
let csv_rows fields text emit =
  let i=ref 0 and line=ref 1 and size=String.length text in
  let peek c = !i<size && text.[!i]=c in
  let row header number =
    let record=if number=0 then None else Some number in
    let rec loop column acc =
      let start= !line in
      let bad kind=fail ?record ?field:(List.nth_opt header (column-1))
          ~line:start ~column kind in
      if column>Limits.import_fields then bad Resource_limit "Too many CSV fields";
      let b=Buffer.create 32 in
      let copy () =
        if peek '\n' then incr line;
        Buffer.add_char b text.[!i]; incr i in
      let rec quoted () =
        if !i=size then bad Syntactic "Unclosed CSV quote";
        if peek '"' then (
          incr i;
          if peek '"' then (copy (); quoted ()))
        else (copy (); quoted ()) in
      if peek '"' then (incr i; quoted ())
      else while !i<size && not (peek ',' || peek '\n' || peek '\r') do
          if peek '"' then bad Syntactic "Unexpected CSV quote";
          copy ()
        done;
      let acc=(Buffer.contents b,start,column)::acc in
      if peek ',' then (incr i; loop (column+1) acc)
      else (
        let last_line= !line in
        if peek '\r' then (
          incr i;
          if not (peek '\n') then bad Syntactic "Expected LF after CR");
        if peek '\n' then (incr i; incr line)
        else if !i<>size then bad Syntactic "Expected CSV separator";
        List.rev acc,last_line) in
    loop 1 [] in
  let seen=ref Names.empty in
  let header=List.map (fun (name,line,column) ->
      if not (Names.mem name fields) || Names.mem name !seen then
        fail ~line ~column Syntactic "Unexpected or duplicate CSV header";
      seen:=Names.add name () !seen; name) (fst (row [] 0)) in
  let width=List.length header in
  if width<>Names.cardinal fields then fail ~line:1 Syntactic "Missing CSV header field";
  let number=ref 0 in
  while !i<size do
    incr number;
    if !number>Limits.import_records then fail ~record:!number Resource_limit "Too many records";
    let values,last_line=row header !number in
    let actual=List.length values in
    if actual<>width then (
      (* A quoted field may span several physical lines. Point at the
         first extra cell, or where the shorter record ended. *)
      let line,column,field=match List.nth_opt values width with
        | Some (_,line,column) -> line,column,None
        | None -> last_line,actual+1,List.nth_opt header actual in
      fail ~record:!number ~line ~column ?field Syntactic "CSV row has the wrong field count");
    emit !number (List.fold_left2 (fun cells field (value,line,column) ->
        let loc={field;line=Some line;column=Some column} in
        Names.add field (loc,if value="" then `Missing else `Csv value) cells)
        Names.empty header values)
  done

let json_rows fields text emit =
  let invalid ()=fail Syntactic "Expected a JSON array of records" in
  (match Json_input.check ~depth:2 text with
   | Error Resource_limit -> fail Resource_limit "JSON import exceeds two levels"
   | Error _ -> invalid ()
   | Ok () -> ());
  let records=match Yojson.Safe.from_string text with
    | `List xs -> xs
    | _ | exception Yojson.Json_error _ -> invalid () in
  List.iteri (fun i row ->
      let record=i+1 in
      if record>Limits.import_records then fail ~record Resource_limit "Too many records";
      let member cells (field,value) =
        if not (Names.mem field fields) then fail ~record Syntactic "Unexpected JSON field";
        if Names.mem field cells then fail ~record ~field Syntactic "Duplicate JSON field";
        let loc={field;line=None;column=None} in
        let v=match value with
          | `Null -> `Missing
          | `String s when String.is_valid_utf_8 s -> `Text s
          | `Bool b -> `Bool b
          | _ -> at record loc Syntactic "Expected a string, boolean or null" in
        Names.add field (loc,v) cells in
      match row with
      | `Assoc members -> emit record (List.fold_left member Names.empty members)
      | _ -> fail ~record Syntactic "Expected a record object") records

let load rows ~label (mapping:mapping) base text =
  try
    if String.length text > Limits.program_bytes then
      fail Resource_limit "Import exceeds 1048576 bytes";
    if not (String.is_valid_utf_8 text) then fail Lexical "Expected UTF-8 import data";
    valid_name Limits.path_bytes label;
    let objects,fields,columns=resolve base mapping in
    let source=Buffer.create 256 in
    let original=Session.source base in
    Buffer.add_string source original;
    (* The program counts a final empty segment. The first generated
       fact can occupy it without introducing another separator. *)
    let lines=ref (String.fold_left (fun n c -> if c='\n' then n+1 else n) 1 original) in
    let program=Session.runtime base in
    let count=ref (List.length (Runtime.premises program)) in
    (* Relations count as entries, but have no logical premise ID. *)
    let relations=List.fold_left (fun n (d:Declarations.declaration) ->
        if d.statement_id=None then n+1 else n) 0 (Runtime.declarations program) in
    let generated=ref [] and records=ref 0 and seen=ref Names.empty in
    let emit record cells =
      records:=record;
      let object_key loc name =
        match Names.find_opt name objects with
        | Some key -> key
        | None -> at record loc Name_resolution "Expected an explicitly declared object" in
      let subject,key=match Names.find_opt mapping.key cells with
        | Some (loc,(`Csv name | `Text name)) -> loc,name
        | Some (loc,_) -> at record loc Syntactic "Expected an object key"
        | None -> fail ~record ~field:mapping.key Syntactic "Expected an object key" in
      let left=object_key subject key in
      if Names.mem key !seen then at record subject Syntactic "Duplicate record key";
      seen:=Names.add key () !seen;
      let append value fact =
        let line=Rule_syntax.print_key fact in
        let n=Buffer.length source in
        let sep=n>0 && Buffer.nth source (n-1)<>'\n' in
        if String.length line>Limits.source_bytes then
          at record value Resource_limit "Generated fact exceeds the source line limit";
        if !count+relations>=Limits.program_entries then
          at record value Resource_limit "Imported facts exceed the 1024-entry limit";
        if String.length line > Limits.program_bytes-n-Bool.to_int sep then
          at record value Resource_limit "Imported facts exceed the 1048576-byte program limit";
        if sep then (
          if !lines>=Limits.program_lines then
            at record value Resource_limit "Imported facts exceed the 10000-line limit";
          incr lines;
          Buffer.add_char source '\n');
        Buffer.add_string source line;
        incr count;
        generated:=({premise= !count;label;record;key;subject;value},fact)::!generated in
      List.iter (fun (field,target) ->
          match Names.find_opt field cells with
          | None | Some (_,`Missing) -> ()
          | Some (value,x) ->
              match target,x with
              | Flag name,`Csv ("true"|"false" as flag) ->
                  append value {symbol=Class name;positive=flag="true";names=[left]}
              | Flag name,`Bool positive -> append value {symbol=Class name;positive;names=[left]}
              | Link (name,sign),(`Csv right | `Text right) ->
                  append value {symbol=Edge name;positive=sign=Positive;
                                names=[left;object_key value right]}
              | _ -> at record value Syntactic "Expected a boolean flag or object link")
        columns in
    rows fields text emit;
    let loaded=match !generated with
      | [] -> base
      | _ ->
          match Session.compile ~path:(Source_file.path (Session.snapshot base))
                  (Buffer.contents source) with
          | Ok s -> s
          | Error (d::_) when d.kind=Resource_limit ->
              fail Resource_limit "Imported facts exceed the program limits"
          | Error _ -> fail Internal "Generated facts failed compilation" in
    (* Check the actual compiled occurrences, including sign and roles.
       Never publish a provenance map for a different parsed expansion. *)
    let program=Session.runtime loaded in
    let checked=Array.of_list (Runtime.premises program) in
    if Array.length checked<> !count then fail Internal "Unexpected imported premise count";
    let origins=List.rev_map (fun ((origin:origin),fact) ->
        let o,p=checked.(origin.premise-1) in
        if o.id<>origin.premise || Support.literal program o p<>fact then
          fail Internal "Generated fact did not round-trip";
        origin) !generated in
    Ok {loaded;origins;records= !records}
  with
  | Invalid e -> Error e
  | _ -> Error {kind=Internal;message="Import failed";record=None;field=None;line=None;column=None}

let csv ~label mapping base text = load csv_rows ~label mapping base text
let json ~label mapping base text = load json_rows ~label mapping base text
