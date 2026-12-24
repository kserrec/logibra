open Module_graph
module Hash = Digestif.SHA256

(* Every item, including counts, is a byte-length-prefixed string. Keep
   boundaries unambiguous even for empty inputs and arbitrary binary data. *)
let fingerprint budget fd (manifest:project_inputs) files =
  let ctx = ref (Hash.init ()) in
  let feed s =
    ctx := Hash.feed_string !ctx (string_of_int (String.length s) ^ ":");
    ctx := Hash.feed_string !ctx s in
  let item s = Derive.consume_work budget (16 + String.length s); feed s in
  let count n = item (string_of_int n) in
  List.iter item [Project_manifest.schema;Compiler_id.identity;Project_manifest.language;
                  Rule_engine.profile manifest.mode;manifest.entry;"max_work"];
  (* Retrying with exactly the measured work must cost the same even
     when the decimal representation of the new limit is shorter. *)
  Derive.consume_work budget (16 + String.length (string_of_int Derive.default_max_work));
  feed (string_of_int budget.limit);
  count (List.length files);
  List.iter (fun file ->
      item file.header.owner;
      item file.header.path;
      item file.contents) files;
  count (Names.cardinal manifest.data);
  let remaining = ref Safe.max_program_bytes in
  Names.iter (fun path (label,at) ->
      item path;
      let bytes = read budget fd ~remaining:!remaining (Data (label,at)) path in
      remaining := !remaining - String.length bytes;
      item bytes) manifest.data;
  "sha256:" ^ Hash.to_hex (Hash.get !ctx)

let read_manifest budget fd path =
  let source =
    try read budget fd ~remaining:Safe.max_source_bytes Manifest Project_manifest.filename
    with Stop d -> raise (Stop {d with path}) in
  Project_manifest.parse budget path source

(* Charge both presentations for the full program so a check and a
   build of the same inputs have the same minimum work allowance. *)
let reserve_output budget (linked:Module_link.t) data =
  let pay s = Derive.consume_work budget (32 + String.length s) in
  pay linked.source;
  List.iter (fun (rule:Rule_syntax.source) ->
      List.iter pay rule.body; pay rule.head) linked.sources;
  List.iter (fun file -> pay file.header.path; pay file.header.owner) linked.files;
  Names.iter (fun path _ -> pay path) data

let load_project budget path =
  if String.length path>Limits.path_bytes then stop Resource_limit path "Manifest path exceeds 4096 bytes";
  let filename = Project_manifest.filename in
  if path<>filename && not (String.ends_with ~suffix:("/" ^ filename) path)
  then stop File path "Expected an explicit path to logibra.json";
  let root = Filename.dirname path in
  (* Let the kernel resolve a relative root once, at open time. Even a
     short relative argument may have no usable absolute spelling. *)
  with_root ~origin:path root (fun fd ->
      let m = read_manifest budget fd path in
      let files = load_from budget (Project m) fd in
      let linked = Module_link.link budget files in
      let fingerprint = fingerprint budget fd m files in
      reserve_output budget linked m.data;
      linked, List.map fst (Names.bindings m.data), fingerprint)

(* Unicode 17.0 Cc, Cf, Zl, Zp and Default_Ignorable_Code_Point.
   Escape only the display message. Paths and excerpts must retain
   their original spelling for file lookup and source positions. *)
let invisible c =
  let between a b = a<=c && c<=b in
  match c with
  | 0xad | 0x34f | 0x61c | 0x6dd | 0x70f | 0x8e2 | 0x3164 | 0xfeff
  | 0xffa0 | 0x110bd | 0x110cd -> true
  | _ -> c<=0x1f || between 0x7f 0x9f || between 0x600 0x605
         || between 0x890 0x891 || between 0x115f 0x1160 || between 0x17b4 0x17b5
         || between 0x180b 0x180f || between 0x200b 0x200f || between 0x2028 0x202e
         || between 0x2060 0x206f || between 0xfe00 0xfe0f || between 0xfff0 0xfffb
         || between 0x13430 0x1343f || between 0x1bca0 0x1bca3
         || between 0x1d173 0x1d17a || between 0xe0000 0xe0fff

let visible_message text =
  let out = Buffer.create (String.length text) in
  let escape n = Printf.bprintf out "\\u%04X" n in
  let rec copy i =
    if i<String.length text then (
      let d = String.get_utf_8_uchar text i in
      let u = Uchar.utf_decode_uchar d in
      let c = Uchar.to_int u in
      if not (invisible c) then Buffer.add_utf_8_uchar out u
      else if c<=0xffff then escape c
      else (
        let n = c-0x10000 in
        escape (0xd800 + (n lsr 10));
        escape (0xdc00 + (n land 0x3ff)));
      copy (i + Uchar.utf_decode_length d)) in
  copy 0;
  Buffer.contents out

let build budget path =
  let exceeded limit = Printf.sprintf "Project build exceeded the %d-unit work limit" limit in
  try load_project budget path with
  | Derive.Work_limit_exceeded limit -> stop Resource_limit path (exceeded limit)
  (* Ground preparation uses Safe.guard, which turns the same exception
     into a located diagnostic. Translate only that canonical message,
     leaving independent file, field and size limits intact. *)
  | Stop ({kind=Resource_limit;message;_} as d)
    when message=Derive.work_limit_message budget.limit ->
      raise (Stop {d with message=exceeded budget.limit})
  | Stop ({kind=File;span=None;path=origin;_} as d)
    when origin=path && Filename.basename path=Project_manifest.filename ->
      stop File path ("Cannot read project manifest: " ^ d.message)
  | Stop d -> raise (Stop {d with message=visible_message d.message})
