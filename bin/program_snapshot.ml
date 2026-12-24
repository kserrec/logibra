(* A saved answer is a separate assertion. Its proof must also replay
   against a request constructed from the live program and test case. *)
open Tfl
open Program_suite

let schema = "logibra-test-snapshots-1"
type mode = Plain | Record | Compare of string
type entry =
  | Skip
  | Append of Buffer.t
  | Verify of { at:location; same_source:bool; fields:(string * Yojson.Safe.t) list }

let append at buffer value =
  let line=Yojson.Safe.to_string value in
  ignore (remaining_bytes at (Safe.max_program_bytes - Buffer.length buffer)
            (String.length line + 1) "The complete test snapshot exceeds one MiB");
  Buffer.add_string buffer line;
  Buffer.add_char buffer '\n'

(* Check every row's structure before running the first case. Keep changed
   inputs and conclusions separate from unreadable fields and bad proofs. *)
let read_entry same_source (at,line) =
  let keys=["name";"method";"query";"max_work";"answer";"evidence"] in
  let f=fields at keys (parse at line) in
  let field k=require at k f in
  ignore (case_name at f);
  ignore (text at "method" f);
  ignore (optional_text at (field "query"));
  ignore (allowance at (field "max_work"));
  ignore (optional_text at (field "evidence"));
  (match field "answer" with
   | `Assoc pairs as v when List.mem_assoc "refusal" pairs -> ignore (refusal at v)
   | `Assoc _ as v -> ignore (read_rows ~saved:true at v)
   | v -> ignore (string at v));
  Verify {at;same_source;fields=f}

let prepare mode loaded cases =
  let source=File.source loaded in
  match mode with
  | Plain -> List.map (fun _ -> Skip) cases,None
  | Record ->
      let buffer=Buffer.create 4096 in
      append (List.hd cases).at buffer (`Assoc ["schema",`String schema;"source",`String source]);
      List.map (fun _ -> Append buffer) cases,Some buffer
  | Compare path ->
      match records path with
      | [] -> problem path File.Syntactic "Missing snapshot header"
      | (at,line)::body ->
          let header=fields at ["schema";"source"] (parse at line) in
          if text at "schema" header<>schema then bad at "Unsupported test snapshot schema";
          if List.length body<>List.length cases then bad at "Snapshot case count differs from suite";
          let same_source=text at "source" header=source in
          List.map (read_entry same_source) body,None

let inputs c =
  let query=match c.operation with
    | Consistency -> `Null
    | Ask q | Find q | Support q -> `String q in
  ["name",`String c.name;"method",`String (method_name c.operation);
   "query",query;"max_work",`Int c.max_work]

let export c checked =
  match Evidence.export ~max_bytes:Safe.max_program_bytes checked with
  | Ok wire -> wire
  | Error Limit -> limit c.at "Test evidence exceeds the snapshot limit"
  | Error _ -> fail c.at File.Internal "Cannot export checked test evidence"

let verify c checked wire =
  match Evidence.replay_detailed ~max_work:c.max_work ~expected:(Evidence.request checked) wire with
  | Ok _ -> if wire=export c checked then None else Some "evidence_changed"
  | Error Different_request -> Some "evidence_request_changed"
  | Error Incompatible -> Some "incompatible_evidence"
  | Error (Failure {kind=Resource_limit;message;_}) -> limit c.at message
  | Error Limit -> limit c.at "Snapshot evidence exceeds the byte limit"
  | Error (Failure {kind=Internal;_}) -> fail c.at File.Internal "Internal evidence replay failure"
  | Error (Invalid | Failure _) -> Some "invalid_evidence"

let compare entry c answer checked =
  match entry with
  | Skip -> None
  | Append buffer ->
      let evidence=match checked with
        | None -> `Null
        | Some proof -> `String (export c proof) in
      append c.at buffer (`Assoc (inputs c @ ["answer",answer;"evidence",evidence]));
      None
  | Verify {at;same_source;fields} ->
      let field k=require at k fields in
      if not same_source then Some "snapshot_source_changed"
      else if not (List.for_all (fun (k,v) -> field k=v) (inputs c)) then Some "snapshot_case_changed"
      else if not (Yojson.Safe.equal (field "answer") answer) then Some "snapshot_answer_changed"
      else match checked,field "evidence" with
        | None,`Null -> None
        | Some proof,`String wire -> verify c proof wire
        | _ -> Some "invalid_evidence"
