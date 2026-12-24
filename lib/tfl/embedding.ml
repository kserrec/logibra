type version = V1
type error =
  | Incompatible
  | Stale_snapshot
  | Diagnostics of Source_file.diagnostic list
  | Import of Data_import.error
  | Query of Safe.failure
  | Proof of Evidence.error

let ( let* )=Result.bind
let query result=Result.map_error (fun f -> Query f) result
let proof result=Result.map_error (function
    | Evidence.Failure f -> Query f
    | e -> Proof e) result

module V1 = struct
  module D=Data_import
  type format = Csv | Json
  type dataset = {format:format;label:string;mapping:D.mapping;contents:string}
  type proof = {snapshot:string;record:string}
  type t = { base:Session.t; batch:(dataset * D.t) option; id:string }
  let version="logibra-embed-1"

  (* Include the raw batch even when it produced no premises. Two data
     files with identical logic can have different field locations. *)
  let identify base batch =
    let module H=Digestif.SHA256 in
    let ctx=ref (H.init ()) in
    let part text =
      ctx:=H.feed_string !ctx (string_of_int (String.length text)^":");
      ctx:=H.feed_string !ctx text in
    part version;
    part (Session.source base);
    Option.iter (fun (data,_) ->
        part (match data.format with Csv->"csv" | Json->"json");
        part data.label; part data.mapping.key;
        List.iter (fun (field,target) ->
            part field;
            match target with
            | D.Flag name -> part "flag"; part name
            | Link (name,sign) ->
                part (match sign with Positive->"positive" | Negative->"negative");
                part name) data.mapping.columns;
        part data.contents) batch;
    "sha256:"^H.to_hex (H.get !ctx)

  let make base batch = {base;batch;id=identify base batch}
  let snapshot t=t.id
  let session t=match t.batch with None->t.base | Some (_,data)->D.session data
  let records t=match t.batch with None->0 | Some (_,data)->D.records data
  let origins t=match t.batch with None->[] | Some (_,data)->D.origins data
  let compile text =
    let* base=Result.map_error (fun ds->Diagnostics ds) (Session.compile text) in
    Ok (make base None)
  let attach base input =
    let read=match input.format with Csv->D.csv | Json->D.json in
    let* data=Result.map_error (fun e->Import e)
        (read ~label:input.label input.mapping base input.contents) in
    Ok (make base (Some (input,data)))
  let load t input=attach t.base input
  let edit t change =
    let* base=Result.map_error (fun ds->Diagnostics ds) (Session.apply t.base change) in
    match t.batch with None->Ok (make base None) | Some (input,_) ->attach base input

  let validate max_work rules goal =
    if max_work<1 || max_work>Limits.work then
      Error (Query (Safe.resource_failure "Expected max_work between 1 and 8000000"))
    else match Safe.source_too_large ~where:"query" goal with
      | Some f->Error (Query f)
      | None->query (Safe.guard ~where:"rules" (fun () -> Rule_syntax.validate_sources rules))
  let ask ?(max_work=Limits.work) ?(rules=[]) t goal =
    let* ()=validate max_work rules goal in
    query (Support.ask ~max_work ~rules (Session.runtime (session t)) goal)
  let request t rules goal =
    Evidence_data.Support {source=Session.source (session t);rules;goal}
  let evidence ?(max_work=Limits.work) ?(rules=[]) t goal =
    let* r=ask ~max_work ~rules t goal in
    let* checked=proof (Evidence.check_detailed ~max_work:(max_work-r.work)
        (request t rules goal) (Support_report r)) in
    let* record=proof (Evidence.export_detailed checked) in
    Ok {snapshot=t.id;record}
  let replay ?(max_work=Limits.work) ?(rules=[]) t goal saved =
    if saved.snapshot<>t.id then Error Stale_snapshot else
    let* ()=validate max_work rules goal in
    let* checked=proof (Evidence.replay_detailed ~max_work
        ~expected:(request t rules goal) saved.record) in
    match Evidence.evidence checked with
    | Support_report r -> Ok r
    | _ -> Error (Proof Invalid)
end

let negotiate versions =
  let rec loop n found = function
    | [] -> if found then Ok V1 else Error Incompatible
    | _ when n=32 -> Error (Query (Safe.resource_failure "Too many offered versions"))
    | v::rest -> loop (n+1) (found || v=V1.version) rest in
  loop 0 false versions
