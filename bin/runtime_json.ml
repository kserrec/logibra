let hex = "0123456789ABCDEF"

let add_byte_escape buffer value =
  Buffer.add_string buffer "\\x";
  Buffer.add_char buffer hex.[value lsr 4];
  Buffer.add_char buffer hex.[value land 0x0F]

(* Yojson preserves string bytes without validating UTF-8. Normalize every
   string at the final machine boundary so a malformed source excerpt cannot
   make an otherwise valid response cease to be JSON. *)
let escape_invalid_utf8 text =
  let escaped = Buffer.create (String.length text) in
  let rec copy byte =
    if byte < String.length text then
      let decoded = String.get_utf_8_uchar text byte in
      if Uchar.utf_decode_is_valid decoded then (
        let width = Uchar.utf_decode_length decoded in
        Buffer.add_substring escaped text byte width;
        copy (byte + width))
      else (
        add_byte_escape escaped (Char.code text.[byte]);
        copy (byte + 1))
  in
  copy 0;
  Buffer.contents escaped

exception Too_deep
exception Output_limit

(* Enforce nesting before recursive JSON decoding. Strings may contain
   arbitrary delimiters. Do not let extended JSON comments mask brackets. *)
let parse ?(standard=false) text =
  let depth = ref 0 and quoted = ref false and escaped = ref false in
  let previous = ref ' ' in
  let invalid () = raise (Yojson.Json_error "Expected standard JSON") in
  String.iter (fun c ->
      if !quoted then (
        if standard && Char.code c < 32 then invalid ();
        if !escaped then (
          if standard && not (String.contains "\"\\/bfnrtu" c) then invalid ();
          escaped := false)
        else if c='\\' then escaped := true
        else if c='"' then (quoted := false; previous := '"'))
      else (
        (* Yojson also accepts unquoted keys and non-finite numbers.
           LSP uses JSON, including ordinary decimal/exponent numbers. *)
        if standard && not (String.contains " \n\r\t" c) then (
          if (c = ':' && !previous <> '"')
             || not (String.contains "\"{}[]:,0123456789truefalsn.+-E" c) then invalid ();
          previous := c);
        match c with
        | '"' -> quoted := true
        | '[' | '{' | '(' | '<' ->
            incr depth;
            if !depth > Tfl.Limits.request_depth then raise Too_deep
        | ']' | '}' | ')' | '>' ->
            decr depth;
            if !depth<0 then raise (Yojson.Json_error "Unexpected closing delimiter")
        | '/' -> raise (Yojson.Json_error "Expected JSON without comments")
        | _ -> ())) text;
  Yojson.Safe.from_string text

let depth_message = Printf.sprintf "JSON request exceeds %d levels of nesting" Tfl.Limits.request_depth
let output_message = Printf.sprintf "Reply exceeds the %d-byte output limit" Tfl.Limits.reply_bytes

(* Bound the accumulated wire representation before publication, including
   field names, separators and escapes. Yojson still encodes every scalar. *)
let to_string ?(max_bytes=Tfl.Limits.reply_bytes) json =
  let limit = min max_bytes Tfl.Limits.reply_bytes in
  let buffer = Buffer.create 256 in
  let reserve n = if n > limit - Buffer.length buffer then raise Output_limit in
  let put text = reserve (String.length text); Buffer.add_string buffer text in
  let string text =
    reserve (String.length text);
    put (Yojson.Safe.to_string (`String (escape_invalid_utf8 text))) in
  let items write xs =
    List.iteri (fun i v -> if i>0 then put ","; write v) xs in
  let rec emit (value:Yojson.Safe.t) = match value with
    | `String text -> string text
    | `Assoc fields ->
        put "{";
        items (fun (name,v) -> string name; put ":"; emit v) fields;
        put "}"
    | `List values -> put "["; items emit values; put "]"
    | (`Null | `Bool _ | `Int _ | `Intlit _ | `Float _) as scalar ->
        put (Yojson.Safe.to_string scalar)
  in
  emit json;
  Buffer.contents buffer
let option_json convert = function Some value -> convert value | None -> `Null

let source_position_json (position : Tfl.Source.position) =
  `Assoc
    [
      ("codepoint_offset", `Int position.codepoint_offset);
      ("line", `Int position.line);
      ("column", `Int position.column);
    ]

let source_span_json (span : Tfl.Source.span) =
  `Assoc
    [
      ("start", source_position_json span.start_pos);
      ("end", source_position_json span.end_pos);
    ]

let failure_fields (failure : Tfl.Safe.failure) =
  let pos, end_pos, span, source_line =
    match failure.kind with
    | Tfl.Safe.Internal -> (None, None, None, None)
    | _ -> (failure.pos, failure.end_pos, failure.span, failure.source_line)
  in
  [
    ("class", `String (Tfl.Safe.kind_name failure.kind));
    ("message", `String failure.message);
    ("position", option_json (fun position -> `Int position) pos);
    ("end_position", option_json (fun position -> `Int position) end_pos);
    ("where", option_json (fun where -> `String where) failure.where);
    ("span", option_json source_span_json span);
    ("source_line", option_json (fun line -> `String line) source_line);
  ]

let failure_json failure = `Assoc (("ok", `Bool false) :: failure_fields failure)
let runtime_schema = "logibra-runtime-0.1"

let runtime_failure_json failures =
  `Assoc
    [
      ("ok", `Bool false);
      ("schema", `String runtime_schema);
      ("errors", `List (List.map (fun f -> `Assoc (failure_fields f)) failures));
    ]

let proposition_json (proposition : Tfl.Runtime.proposition) =
  `Assoc
    [
      ("tfl", `String proposition.tfl);
      ("canonical", `String proposition.canonical);
      ("english", `String proposition.english);
    ]

let term_json (term : Tfl.Runtime.term) =
  `Assoc
    [
      ("tfl", `String term.tfl);
      ("canonical", `String term.canonical);
      ("english", `String term.english);
    ]

let statement_json (statement : Tfl.Runtime.statement) =
  `Assoc
    [
      ("line", `Int statement.line);
      ("source", `String statement.source);
      ("source_line", `String statement.source_line);
      ("span", source_span_json statement.span);
      ("proposition", proposition_json statement.proposition);
    ]

let completeness_json (completeness : Tfl.Runtime.completeness) =
  `Assoc
    [
      ("complete", `Bool completeness.complete);
      ( "reason",
        option_json
          (fun reason -> `String (Tfl.Runtime.incompleteness_name reason))
          completeness.reason );
    ]

let proof_json (proof : Tfl.Runtime.proof) =
  `Assoc
    [
      ( "lines",
        `List
          (List.map
             (fun (line : Tfl.Runtime.proof_line) ->
               `Assoc
                 [
                   ("number", `Int line.number);
                   ("tfl", `String line.tfl);
                   ("english", `String line.english);
                   ("rule", `String line.rule);
                   ("parents", `List (List.map (fun n -> `Int n) line.parents));
                 ])
             proof.lines) );
      ( "explanation",
        option_json (fun explanation -> `String explanation) proof.explanation
      );
    ]

let cancellation_json (cancellation : Tfl.Runtime.cancellation) =
  `Assoc
    [
      ("particular", proposition_json cancellation.particular);
      ( "universals",
        `List
          (List.map
             (fun (proposition, times) ->
               `Assoc
                 [
                   ("proposition", proposition_json proposition);
                   ("times", `Int times);
                 ])
             cancellation.universals) );
    ]

let certificate_json (certificate : Tfl.Runtime.certificate) =
  `Assoc
    [
      ("point", `List (List.map (fun point -> `String point) certificate.point));
      ( "clash",
        option_json
          (fun (left, right) -> `List [ `String left; `String right ])
          certificate.clash );
      ("cancellation", option_json cancellation_json certificate.cancellation);
    ]

let numerical_json (decision : Tfl.Runtime.numerical_decision) =
  `Assoc
    [
      ("valid", `Bool decision.valid);
      ( "conditions",
        `Assoc
          [
            ("sum", `Bool decision.sum);
            ("particular", `Bool decision.particular);
            ("level", `Bool decision.level);
          ] );
      ("carried_level", `Int decision.carried_level);
      ("conclusion_level", `Int decision.conclusion_level);
      ("particular_premises", `Int decision.particular_premises);
      ("particular_conclusions", `Int decision.particular_conclusions);
    ]

let rec singleton_json = function
  | Tfl.Runtime.Closed point -> `Assoc [ ("closed", `Int point) ]
  | Tfl.Runtime.Split (point, cases) ->
      let branch (owner, reason) =
        `Assoc [ ("owner", `Int owner); ("reason", singleton_json reason) ]
      in
      `Assoc [ ("split", `Int point); ("cases", `List (List.map branch cases)) ]

let evidence_json = function
  | Tfl.Runtime.Singleton_refutation tree ->
      `Assoc
        [ ("kind", `String "singleton-refutation"); ("tree", singleton_json tree) ]
  | Tfl.Runtime.Proof proof ->
      `Assoc [ ("kind", `String "proof"); ("proof", proof_json proof) ]
  | Tfl.Runtime.Closure_certificate certificate ->
      `Assoc
        [
          ("kind", `String "closure-certificate");
          ("certificate", certificate_json certificate);
        ]
  | Tfl.Runtime.Numerical_decision decision ->
      `Assoc
        [
          ("kind", `String "numerical-decision");
          ("decision", numerical_json decision);
        ]
  | Tfl.Runtime.Rewrite_path path ->
      `Assoc
        [
          ("kind", `String "rewrite-path");
          ("path", `List (List.map (fun step -> `String step) path));
        ]
  | Tfl.Runtime.Truth_table { atoms; rows } ->
      `Assoc
        [
          ("kind", `String "truth-table");
          ("atoms", `List (List.map (fun atom -> `String atom) atoms));
          ("rows", `List (List.map (fun row -> `String row) rows));
        ]

let evidence_list_json evidence = `List (List.map evidence_json evidence)

let query_support_json =
  option_json (fun (support : Tfl.Runtime.query_support) ->
      `Assoc
        [
          ("proposition", proposition_json support.proposition);
          ("evidence", evidence_list_json support.evidence);
        ])

let term_answer_json (answer : Tfl.Runtime.term_answer) =
  `Assoc
    [
      ("proposition", proposition_json answer.proposition);
      ("support", proof_json answer.support);
    ]

let atom_json (name, singular) =
  `Assoc [ ("name", `String name); ("singular", `Bool singular) ]

let declaration_json (d : Tfl.Declarations.declaration) =
  let kind, arity = match d.kind with
    | Object -> ("object", `Null)
    | Term -> ("term", `Null)
    | Relation n -> ("relation", `Int n)
  in
  `Assoc
    [ ("kind", `String kind); ("key", atom_json d.key); ("arity", arity);
      ("text", `String d.text); ("span", source_span_json d.span);
      ("name_span", source_span_json d.name_span);
      ("arity_span", option_json source_span_json d.arity_span);
      ("statement_id", option_json (fun id -> `Int id) d.statement_id) ]

let declaration_fields program =
  match Tfl.Runtime.declarations program with
  | [] -> []
  | ds ->
      [ ("extension", `String Tfl.Declarations.extension);
        ("declarations", `List (List.map declaration_json ds)) ]

let compile_fields program =
  [
    ( "statements",
      `List (List.map statement_json (Tfl.Runtime.statements program)) );
  ] @ declaration_fields program

let query_fields (result : Tfl.Runtime.query_result) =
  [
    ("query", proposition_json result.query);
    ("verdict", `String (Tfl.Runtime.query_verdict_name result.verdict));
    ("method", `String (Tfl.Runtime.method_name result.method_));
    ("completeness", completeness_json result.completeness);
    ("support", query_support_json result.support);
  ]

let occurrence_json (origin : Tfl.Runtime.occurrence) =
  `Assoc [ ("id", `Int origin.id); ("text", `String origin.text);
           ("span", source_span_json origin.span) ]

let ids_json ids = `List (List.map (fun id -> `Int id) ids)

let check_json proof_json ~model ~closed evidence =
  let open Tfl.Answer_policy in
  let status, field =
    match evidence with
    | Model rows -> (model, ("model", `List (List.map ids_json rows)))
    | Closed tree -> (closed, ("refutation", proof_json tree))
  in
  `Assoc [ ("status", `String status); ("complete", `Bool true); field ]

let consistency_json proof_json =
  check_json proof_json ~model:"consistent" ~closed:"inconsistent"

let sides_json proof_json answer =
  let open Tfl.Answer_policy in
  let side = check_json proof_json ~model:"not-entailed" ~closed:"established" in
  let base = consistency_json proof_json in
  let consistency, positive, negative =
    match answer with
    | Inconsistent proof -> (base (Closed proof), `Null, `Null)
    | Compared { base = rows; positive; negative } ->
        (base (Model rows), side positive, side negative)
  in
  [ ("consistency", consistency); ("positive", positive); ("negative", negative) ]

let verdict_json answer =
  `String (Tfl.Runtime.answer_verdict_name (Tfl.Answer_policy.verdict answer))

let answer_fields fields = [ ("answer", `Assoc fields) ]

let ask_fields (result : Tfl.Runtime.ask_result) =
  answer_fields
    ([ ("schema", `String Tfl.Runtime.answer_schema);
       ("profile", `String Tfl.Runtime.answer_profile);
       ("method", `String (Tfl.Runtime.method_name PZ));
       ("work", `Int result.work);
       ("verdict", verdict_json result.answer);
       ("premises", `List (List.map occurrence_json result.premises));
       ("goal", occurrence_json result.goal);
       ("vocabulary", `List (List.map atom_json result.vocabulary));
       ("query", proposition_json result.question);
       ("denial", proposition_json result.denial) ]
     @ sides_json singleton_json result.answer)

(* Keep the JSON depth constant even for large case trees. Emit each
   decision before its children, with the false branch first. *)
let signed_proof_json root =
  let open Tfl.Signed_terms in
  let rec local acc = function
    | Fails id -> `Assoc [ ("fails", `Int id) ] :: acc
    | Cases (atom, no, yes) ->
        let test = `Assoc [ ("test", `Int atom) ] in
        local (local (test :: acc) no) yes
  in
  let rec proof acc = function
    | Impossible (point, reason) ->
        local (`Assoc [ ("impossible", `Int point) ] :: acc) reason
    | Join (point, reason, branches) ->
        let join =
          `Assoc [ ("join", `Int point); ("owners", ids_json (List.map fst branches)) ]
        in
        List.fold_left (fun acc (_, child) -> proof acc child)
          (local (join :: acc) reason) branches
  in
  `List (List.rev (proof [] root))

module Signed = Tfl.Runtime.Signed

let signed_content (report : _ Signed.report) fields =
  [ ("schema", `String "logibra-signed-0.1");
    ("profile", `String report.profile);
    ("work", `Int report.work);
    ("inputs", `List (List.map occurrence_json report.inputs));
    ("vocabulary", `List (List.map atom_json report.vocabulary)) ]
  @ fields

let signed_ask_content (report : Signed.question Signed.report) =
  let q = report.result in
  signed_content report
    ([ ("verdict", verdict_json q.answer);
       ("goal", occurrence_json q.goal);
       ("query", proposition_json q.question);
       ("denial", proposition_json q.denial) ]
     @ sides_json signed_proof_json q.answer)

let signed_ask_fields report = answer_fields (signed_ask_content report)

let signed_consistency_content (report : Tfl.Signed_terms.check Signed.report) =
  signed_content report [ ("consistency", consistency_json signed_proof_json report.result) ]

let signed_consistency_fields report = answer_fields (signed_consistency_content report)

let signed_find_fields (result : Signed.bindings) =
  let candidate (entry : Tfl.Object_catalog.entry) =
    `Assoc [ ("key", atom_json entry.key);
             ("statement_id", `Int entry.first.statement_id);
             ("span", source_span_json entry.first.span) ]
  in
  let row (item : Signed.binding) =
    `Assoc [ ("candidate", candidate item.candidate);
             ("evidence", `Assoc (signed_ask_content item.evidence)) ]
  in
  let status, reason, unchecked =
    match result.coverage with
    | Complete -> ("complete", `Null, [])
    | Partial { reason; unchecked } ->
        let reason = match reason with
          | Work_limit -> "work_limit" | Ground_size -> "ground_size"
        in
        ("partial", `String reason, unchecked)
  in
  let t = result.template in
  answer_fields
    [ ("schema", `String "logibra-bindings-0.1");
      ("profile", `String "named-unary-0.1");
      ("work", `Int result.spent); ("limit", `Int result.limit);
      ("template", `Assoc [ "source", `String t.source; "span", source_span_json t.span;
                           "variable", `String t.variable;
                           "variable_span", source_span_json t.variable_span ]);
      ("base", `Assoc (signed_consistency_content result.base));
      ("rows", `List (List.map row result.rows));
      ("coverage", `Assoc [ "status", `String status; "reason", reason;
                            "unchecked", `List (List.map candidate unchecked) ]) ]

let signed_equivalence_fields (report : Signed.comparison Signed.report) =
  let side = check_json signed_proof_json ~model:"countermodel" ~closed:"established" in
  signed_content report
    [ ("equivalent", `Bool (Signed.is_equivalent report.result));
      ("forward", side report.result.forward);
      ("reverse", side report.result.reverse) ]
  |> answer_fields

let describe_fields (result : Tfl.Runtime.term_result) =
  [
    ("term", term_json result.term);
    ("answers", `List (List.map term_answer_json result.answers));
    ("method", `String (Tfl.Runtime.method_name result.method_));
    ("completeness", completeness_json result.completeness);
  ]

let consistency_fields (result : Tfl.Runtime.consistency_result) =
  [
    ("status", `String (Tfl.Runtime.consistency_status_name result.status));
    ("method", `String (Tfl.Runtime.method_name result.method_));
    ("completeness", completeness_json result.completeness);
    ("evidence", evidence_list_json result.evidence);
  ]

let equivalence_fields (result : Tfl.Runtime.equivalence_result) =
  [
    ("left", proposition_json result.left);
    ("right", proposition_json result.right);
    ("equivalent", `Bool result.equivalent);
    ("method", `String (Tfl.Runtime.method_name result.method_));
    ("completeness", completeness_json result.completeness);
    ("evidence", evidence_list_json result.evidence);
  ]

let runtime_success operation fields =
  `Assoc
    (("ok", `Bool true)
    :: ("schema", `String runtime_schema)
    :: ("operation", `String operation)
    :: fields)
