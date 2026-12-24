(* The only filesystem boundary for modules. A graph contains exactly
   the reachable files, in stable dependency-first order. *)
module F = Source_file
module Names = Map.Make (String)
type site = {
  owner : string;
  path : string;
  span : Source.span;
  source_line : string;
  text : string;
}

(* The entry, profile and data reservations always come from the same
   checked manifest. A standalone load has none of those reservations. *)
type project_inputs = {
  entry : string;
  entry_site : site;
  mode : Rule_engine.mode;
  data : (string * site) Names.t;
}

type selection = Standalone of string | Project of project_inputs

type unit_ = {
  header : site;
  mode : Rule_engine.mode;
  imports : site Names.t;
  body : site list;
  contents : string;
}

exception Stop of F.diagnostic

let diagnostic ?at ?line kind path message =
  let span = Option.map (fun s -> s.span) at in
  let start f = Option.map (fun s -> f s.Source.start_pos) span in
  let line = match line with Some _ -> line | None -> start (fun p -> p.line) in
  { F.kind; path; message; span; line;
    column = start (fun p -> p.column);
    source_line = Option.map (fun s -> s.source_line) at }

let stop ?at ?line kind path message = raise (Stop (diagnostic ?at ?line kind path message))
let fail at kind message = stop ~at kind at.path message

(* The core appends a zero-based offset in its own input. This may
   be a stripped directive or a linked field. Report just the span. *)
let message_at_source pos message =
  match pos with
  | None -> message
  | Some i ->
      let suffix = Printf.sprintf " (at position %d)" i in
      if String.ends_with ~suffix message then
        String.sub message 0 (String.length message - String.length suffix)
      else message

let of_safe ?at path (e : Safe.failure) =
  diagnostic ?at (F.safe_kind e.kind) path (message_at_source e.pos e.message)

let reject_safe ?at path e = raise (Stop (of_safe ?at path e))

let run ?(max_work=Derive.default_max_work) path f =
  if max_work <= 0 then Error (diagnostic Resource_limit path "No module work available")
  else
    let execute () =
      let limit = min max_work Derive.default_max_work in
      let budget = Derive.create_work_budget ~limit () in
      try Ok (f budget) with Stop d -> Error d
    in
    match Safe.guard ~where:"modules" execute with
    | Ok answer -> answer
    | Error e -> Error (of_safe path e)

let slice cps first last = Program.cps_to_string (Array.sub cps first (last-first))
let part site cps first last =
  {site with text=slice cps first last;
             span=Source.within_line site.span ~start_offset:first ~end_offset:last}

let rec skip cps ~space i =
  if i < Array.length cps && Notation.is_whitespace cps.(i) = space then
    skip cps ~space (i+1)
  else i

let word cps start =
  let first = skip cps ~space:true start in
  let last = skip cps ~space:false first in
  slice cps first last, last

let identifier s =
  let valid i = let c = Char.code s.[i] in
    Notation.is_ascii_letter c || (i>0 && (Notation.is_ascii_digit c || c=95)) in
  let rec loop i = i=String.length s || (valid i && loop (i+1)) in
  s<>"" && loop 0

let identity at cps start =
  let name, last = word cps start in
  if not (identifier name) then fail at Syntactic "Expected a module identifier";
  name, last

let profile at name =
  let open Rule_engine in
  if name=profile Acyclic then Acyclic
  else if name=profile Recursive then Recursive
  else fail at Outside_fragment "Expected acyclic-rules-0.1 or positive-rules-0.1"

let dotenv s =
  let n = String.length s in
  let rec find i =
    i+4 <= n && ((String.sub s i 4 = ".env" && (i+4=n || s.[i+4]='.')) || find (i+1)) in
  find 0

let normalize ?(data=false) budget ~at ~base target =
  let invalid () = fail at File (if data then "Expected a relative data file inside the project root"
      else "Expected a relative .tfl path inside the project root") in
  let too_long limit =
    let kind = if data then "Data" else "Module" in
    fail at Resource_limit (kind ^ " path exceeds " ^ limit) in
  if String.length target > Limits.path_bytes then too_long "4096 bytes";
  Derive.consume_work budget (64 + String.length base + String.length target);
  if String.contains target '\\' || (not data && not (Filename.check_suffix target ".tfl"))
  then invalid ();
  if data && List.mem (Filename.basename target) [".";".."] then invalid ();
  (match Notation.decode target with
   | cps -> if Array.exists Notation.is_unsafe_quoted_name_char cps then invalid ()
   | exception Notation.Parse_error _ -> invalid ());
  let add stack = function
    | "" -> invalid ()
    | "." -> stack
    | ".." -> (match stack with [] -> invalid () | _::rest -> rest)
    | s -> if dotenv s then invalid () else s::stack in
  let parent = if base="" then [] else List.tl (List.rev (String.split_on_char '/' base)) in
  let components = List.fold_left add parent (String.split_on_char '/' target) in
  let path = String.concat "/" (List.rev components) in
  if String.length path > Limits.path_bytes then too_long "4096 bytes";
  if List.length components > Limits.path_components then too_long "128 components";
  path

external open_root : string -> Unix.file_descr = "logibra_open_root"
external open_child : Unix.file_descr -> string -> bool -> Unix.file_descr
  = "logibra_open_child"

let with_fd fd f =
  Fun.protect ~finally:(fun () -> try Unix.close fd with Unix.Unix_error _ -> ())
    (fun () -> f fd)

type input = Manifest | Module of site option | Entry of site | Data of string * site

let read budget root ~remaining input path =
  (* Reserve the fixed cost before opening anything. Bound the read
     itself by both allowances so even malformed UTF-8 fits the budget. *)
  Derive.consume_work budget 512;
  let limit = min remaining (budget.remaining / 2) in
  let reader,request,label = match input with
    | Manifest -> F.read_utf8,None,""
    | Module at -> F.read_utf8,at,""
    | Entry at -> F.read_utf8,Some at,"entry: "
    | Data (label,at) -> F.read_bytes,Some at,label ^ ": " in
  let rec descend fd = function
    | [] -> assert false
    | [file] -> with_fd (open_child fd file false) (reader ~limit path)
    | dir::rest -> with_fd (open_child fd dir true) (fun child -> descend child rest) in
  let result =
    try descend root (String.split_on_char '/' path)
    with Unix.Unix_error (err,op,_) ->
      Error (diagnostic File path (op ^ " — " ^ Unix.error_message err)) in
  let refuse kind message = match request with
    | Some at -> fail at kind (label ^ message)
    | None -> stop kind path (label ^ message) in
  match result with
  | Ok contents ->
      if contents<>"" then Derive.consume_work budget (2 * String.length contents);
      contents
  | Error ({kind=Resource_limit;_} as d) ->
      (match input,limit < remaining with
       | Module _,true ->
           stop Resource_limit path
             (Printf.sprintf "Module loading exceeded the %d-unit work limit" budget.limit)
       | _,true -> refuse Resource_limit
           (Printf.sprintf "Reading %s exceeded the %d-unit work limit" path budget.limit)
       | Manifest,false -> stop Resource_limit path "Project manifest exceeds 65536 bytes"
       | Data _,false -> refuse Resource_limit ("Declared data exceeds 1048576 bytes at " ^ path)
       | (Module _ | Entry _),false -> raise (Stop d))
  | Error {kind=File;message;_} when Option.is_some request ->
      let message = if String.starts_with ~prefix:(path ^ ": ") message then message
        else path ^ " — " ^ message in
      refuse File message
  | Error d -> raise (Stop d)

let import at cps start =
  let name, last = identity at cps start in
  let first = skip cps ~space:true last in
  let bad () = fail at Syntactic "Expected a double-quoted import path" in
  if first=Array.length cps || cps.(first)<>0x22 then bad ();
  match Notation.first_token ~start:first cps with
  | {kind=Tok_name {text;singular=false};end_pos;_} when end_pos=Array.length cps ->
      name, text
  | _ -> bad ()
  | exception Notation.Parse_error {message;pos;end_pos} ->
      fail (part at cps pos end_pos) Lexical (message_at_source (Some pos) message)

let parse budget ~lines ~edges path contents =
  let header = ref None and imports = ref Names.empty and requests = ref [] in
  let body = ref [] and offset = ref 0 in
  let source_lines = String.fold_left (fun n c -> if c='\n' then n+1 else n) 1 contents in
  lines := !lines - source_lines;
  if !lines < 0 then stop Resource_limit path "Too many physical lines in module graph";
  String.split_on_char '\n' contents |> List.iteri (fun i raw ->
      if String.length raw > Safe.max_source_bytes then
        stop ~line:(i+1) Resource_limit path "Module line exceeds 65536 bytes";
      let code, column_offset = Program.line_code_with_start raw in
      let cps = Notation.decode code in
      let span = Source.span_on_line ~line:(i+1) ~line_offset:!offset ~column_offset
          (Source.range ~start_offset:0 ~end_offset:(Array.length cps)) in
      offset := !offset + Source.codepoint_length raw + 1;
      let site owner = {owner;path;span;source_line=raw;text=code} in
      if code<>"" then (
        let directive, last = word cps 0 in
        match !header with
        | None ->
            let at = site "" in
            if directive<>"@module" then fail at Syntactic "Expected @module Name profile first";
            let owner, last = identity at cps last in
            let name, last = word cps last in
            if name="" || last<>Array.length cps then fail at Syntactic "Expected one module profile";
            header := Some (site owner, profile at name)
        | Some (h,_) ->
            let at = site h.owner in
            match directive with
            | "@module" -> fail at Syntactic "Duplicate module header"
            | "@import" ->
                if !body<>[] then fail at Syntactic "Imports must precede the module body";
                incr edges;
                if !edges>Limits.imports then fail at Resource_limit "More than 1024 imports";
                let name, target = import at cps last in
                let target = normalize budget ~at ~base:path target in
                (match Names.find_opt name !imports with
                 | Some (first,previous) ->
                     let reason = if previous=target then "Duplicate" else "Ambiguous" in
                     fail at Name_resolution (Printf.sprintf "%s import %s, first at line %d"
                         reason name first.span.start_pos.line)
                 | None -> imports := Names.add name (at,target) !imports);
                requests := (at,name,target) :: !requests
            | _ -> body := at :: !body));
  match !header with
  | None -> stop Syntactic path "Missing @module header"
  | Some (header,mode) ->
      {header;mode;imports=Names.map fst !imports;body=List.rev !body;contents},
      List.rev !requests

let with_root ?origin root f =
  let location = Option.value origin ~default:root in
  match open_root root with
  | fd -> with_fd fd f
  | exception Unix.Unix_error (ENOTDIR,_,_) -> stop File location "Expected a directory"
  | exception Unix.Unix_error (e,_,_) -> stop File location (Unix.error_message e)

type visit_state = Visiting | Loaded

(* The entry has already been normalized. A project keeps this same
   descriptor open for its manifest, module graph and declared data. *)
let traverse budget selection read_source =
  let entry,entry_site,data = match selection with
    | Standalone path -> path,None,Names.empty
    | Project p -> p.entry,Some p.entry_site,p.data in
  let files = Hashtbl.create 16 and owners = Hashtbl.create 16 and order = ref [] in
  let remaining = ref Safe.max_program_bytes and lines = ref Safe.max_program_lines in
  let edges = ref 0 in
  let rec visit request path =
    let at = match request with
      | Some (site,_,_) -> Some site
      | None -> entry_site in
    let reject kind message = match at with
      | Some site -> fail site kind message
      | None -> stop kind path message in
    let check file = match request with
      | None -> ()
      | Some (site,name,mode) ->
          if name<>file.header.owner then
            fail site Name_resolution (path ^ " declares " ^ file.header.owner ^ ", expected " ^ name);
          if mode<>file.mode then fail site Outside_fragment ("Incompatible profile in " ^ path) in
    match Hashtbl.find_opt files path with
    | Some (file,state) ->
        check file;
        if state=Visiting then reject Name_resolution ("Import cycle through " ^ path)
    | None ->
        if Hashtbl.length files >= Limits.modules then reject Resource_limit "More than 128 modules";
        (* Reject the normalized path before opening it. A source error
           would otherwise quote bytes from a declared data file. *)
        (match Names.find_opt path data with
         | None -> ()
         | Some (label,at) -> fail at Name_resolution
             (label ^ " repeats a module path: " ^ path));
        let input = match request,entry_site with
          | None,Some site -> Entry site
          | _ -> Module at in
        let contents = read_source ~remaining:!remaining input path in
        remaining := !remaining - String.length contents;
        let file, dependencies = parse budget ~lines ~edges path contents in
        (match selection with
         | Project p when file.mode<>p.mode ->
             fail file.header Outside_fragment
               (Printf.sprintf "Project expects %s, module %s declares %s"
                  (Rule_engine.profile p.mode) file.header.owner (Rule_engine.profile file.mode))
         | _ -> ());
        check file;
        let name = file.header.owner in
        (match Hashtbl.find_opt owners name with
         | Some other -> fail file.header Name_resolution
             ("Duplicate module " ^ name ^ ", already declared in " ^ other)
         | None -> Hashtbl.add owners name path);
        Hashtbl.add files path (file,Visiting);
        List.iter (fun (site,n,p) -> visit (Some (site,n,file.mode)) p) dependencies;
        Hashtbl.replace files path (file,Loaded);
        order := file :: !order in
  visit None entry;
  List.rev !order

let load_from budget selection fd = traverse budget selection (read budget fd)

let normalize_entry budget entry =
  let entry_site = {owner="";path=entry;text=entry;source_line=entry;
    span=Source.span_on_line ~line:1 ~line_offset:0 ~column_offset:0
        (Source.range ~start_offset:0 ~end_offset:0)} in
  normalize budget ~at:entry_site ~base:"" entry

let load budget ~root ~entry =
  if Filename.is_relative root then stop File root "Expected an absolute project root";
  let entry = normalize_entry budget entry in
  with_root root (load_from budget (Standalone entry))

(* Replay uses the same path checks and graph traversal, with no fallback
   to a filesystem reader. Also reject duplicate, unreachable or reordered
   files. Their locations are part of the source identity. *)
let restore budget ~entry sources =
  if List.compare_length_with sources Limits.modules > 0 then
    stop Resource_limit entry "More than 128 modules";
  if normalize_entry budget entry <> entry then stop File entry "Noncanonical entry";
  let files = List.fold_left (fun files (path,text) ->
      Derive.consume_work budget (512 + String.length path + 2 * String.length text);
      if String.length path > Limits.path_bytes then stop Resource_limit entry "Saved module path exceeds 4096 bytes";
      if not (String.is_valid_utf_8 text) then
        stop Lexical entry "Invalid saved module";
      Names.add path text files) Names.empty sources in
  let get ~remaining _ path =
    match Names.find_opt path files with
    | None -> stop File path "Missing saved module"
    | Some text when String.length text > remaining ->
        stop Resource_limit path "Saved sources exceed module size limit"
    | Some text -> text in
  let loaded = traverse budget (Standalone entry) get in
  if List.map (fun file -> file.header.path) loaded <> List.map fst sources then
    stop File entry "Expected exactly the dependencies in source order";
  loaded
