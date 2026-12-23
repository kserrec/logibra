open Module_graph
module Manifest = Project_manifest
module Hash = Digestif.SHA256

(* Every item, including counts, is a byte-length-prefixed string. Keep
   boundaries unambiguous even for empty inputs and arbitrary binary data. *)
let fingerprint budget fd (manifest:Manifest.t) files =
  let ctx = ref (Hash.init ()) in
  let feed s =
    ctx := Hash.feed_string !ctx (string_of_int (String.length s) ^ ":");
    ctx := Hash.feed_string !ctx s in
  let item s = Derive.consume_work budget (16 + String.length s); feed s in
  let count n = item (string_of_int n) in
  List.iter item [Manifest.schema;Compiler_id.identity;Manifest.language;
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
  Names.iter (fun path at ->
      item path;
      let bytes = read ~input:Data budget fd ~remaining:!remaining ~request:(Some at) path in
      remaining := !remaining - String.length bytes;
      item bytes) manifest.data;
  "sha256:" ^ Hash.to_hex (Hash.get !ctx)

let build budget path =
  if String.length path>4096 then stop Resource_limit path "Manifest path exceeds 4096 bytes";
  if path<>Manifest.filename && not (String.ends_with ~suffix:("/" ^ Manifest.filename) path)
  then stop File path "Expected an explicit path to logibra.json";
  let root = Filename.dirname path in
  let root =
    if Filename.is_relative root then
      try Filename.concat (Sys.getcwd ()) root
      with Sys_error message -> stop File path message
    else root in
  with_root ~origin:path root (fun fd ->
      let source =
        try read ~input:Manifest budget fd ~remaining:Safe.max_source_bytes
              ~request:None Manifest.filename
        with Stop d -> raise (Stop {d with path}) in
      let m = Manifest.parse budget path source in
      let files = load_from ~project:(m.entry_site,m.mode) budget ~entry:m.entry fd in
      List.iter (fun file ->
          let path = file.header.path in
          match Names.find_opt path m.data with
          | None -> ()
          | Some at -> fail at Name_resolution ("Module also declared as data: " ^ path)) files;
      let linked = Module_link.link budget files in
      let fingerprint = fingerprint budget fd m files in
      (* Reserve the linked program and rule output for either presentation.
         No path or work counter from this invocation enters the artifact. *)
      let pay s = Derive.consume_work budget (32 + String.length s) in
      pay linked.source;
      List.iter (fun (rule:Rule_syntax.source) ->
          List.iter pay rule.body; pay rule.head) linked.sources;
      List.iter (fun file -> pay file.header.path; pay file.header.owner) files;
      Names.iter (fun path _ -> pay path) m.data;
      linked, List.map fst (Names.bindings m.data), fingerprint)
