module J = Evidence_json
module C = Evidence_codec
type error = Invalid | Limit | Incompatible | Different_request | Failure of Safe.failure
type t = { request:Evidence_data.request; evidence:Evidence_data.evidence; source_id:string }

let schema = "logibra-evidence-1"
let max_bytes = J.maximum
let request t = t.request
let evidence t = t.evidence
let source_id t = t.source_id

let guard f =
  try f () with
  | J.Limit | Stack_overflow -> Error Limit
  | J.Invalid -> Error Invalid
  | e -> Error (Failure (Safe.unexpected ~where:"evidence" e))

let prefix = "{\"schema\":\"" ^ schema ^ "\",\"source_id\":"
let source_field = ",\"request\":"
let evidence_field = ",\"evidence\":"
let envelope_size = String.length prefix + 73 + String.length source_field +
                    String.length evidence_field + 1

(* Size and traverse the entire value before handing it to any verifier.
   Only the request contributes to the identity. Evidence is checked by
   its calculus, never by trusting a digest. *)
let inspect request evidence =
  let module H = Digestif.SHA256 in
  let ctx=ref (H.feed_string (H.init ()) (schema ^ "\000")) in
  let s=J.output (max_bytes-envelope_size) (fun part -> ctx:=H.feed_string !ctx part) in
  C.write_Evidence_data_request s request;
  let id="sha256:" ^ H.to_hex (H.get !ctx) in
  C.write_Evidence_data_evidence {s with sink=ignore} evidence;
  id

let check ?(max_work=Derive.default_max_work) request evidence =
  guard (fun () ->
      if max_work < 1 then Error Limit else
      let source_id=inspect request evidence in
      let max_work=min max_work Derive.default_max_work in
      match Evidence_check.check ~max_work request evidence with
      | Ok true -> Ok {request;evidence;source_id}
      | Ok false -> Error Invalid
      | Error {kind=Resource_limit;_} -> Error Limit
      | Error f -> Error (Failure f))

let export t =
  guard (fun () ->
      let b=Buffer.create 1024 in
      let s=J.output max_bytes (Buffer.add_string b) in
      J.put s prefix;
      J.write_string s t.source_id;
      J.put s source_field;
      C.write_Evidence_data_request s t.request;
      J.put s evidence_field;
      C.write_Evidence_data_evidence s t.evidence;
      J.put s "}";
      Ok (Buffer.contents b))

let replay ?(max_work=Derive.default_max_work) ?expected text =
  guard (fun () ->
      if max_work<1 then raise J.Limit;
      let s=J.input text in
      J.expect s "{\"schema\":";
      if J.read_string s <> schema then Error Incompatible else (
        J.expect s ",\"source_id\":";
        let id=J.read_string s in
        J.expect s source_field;
        let request=C.read_Evidence_data_request s in
        let differs=match expected with
          | None -> false
          | Some q ->
              C.write_Evidence_data_request (J.output max_bytes ignore) q;
              q<>request in
        if differs then Error Different_request else (
          J.expect s evidence_field;
          let evidence=C.read_Evidence_data_evidence s in
          J.expect s "}";
          if s.pos<>String.length text then raise J.Invalid;
          match check ~max_work request evidence with
          | Ok t when t.source_id<>id -> Error Invalid
          | result -> result)))
