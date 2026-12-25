(* Human-facing command line introduced in Phase 3 and extended with the
   Phase 4 REPL and Phase 5 source diagnostics. The long-lived [logibra-engine]
   JSON-lines process remains a separate executable and protocol. *)

type diagnostic = {
  class_name : string;
  message : string;
  source : string;
  line : int option;
  column : int option;
  span : Tfl.Source.span option;
  source_line : string option;
}

let unlocated_diagnostic ~class_name ~message ~source =
  {
    class_name;
    message;
    source;
    line = None;
    column = None;
    span = None;
    source_line = None;
  }

let cli_schema = "tfl-cli-0.1"
let repl_schema = "tfl-repl-0.1"

open Terminal_field
module Session = Tfl.Session

let usage =
  {|Usage:
  tfl check [--json] FILE.tfl
  tfl format [--json] FILE.tfl
  tfl test [--json] [--snapshot SAVED.jsonl] FILE.tfl SUITE.jsonl
  tfl test --record FILE.tfl SUITE.jsonl
  tfl check [--json] [--max-work N] [--project] PATH/logibra.json
  tfl build [--json] [--max-work N] [--project] PATH/logibra.json
  tfl project-ask [--json] [--max-work N] [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
  tfl evidence [--max-bytes N] (ask|signed-ask) FILE.tfl PROPOSITION
  tfl evidence [--max-bytes N] project-ask [--max-work N] [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
  tfl replay [--json] [--max-work N] [(ask|signed-ask) FILE.tfl PROPOSITION]
  tfl replay [--json] [--max-work N] project-ask [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
  tfl query [--json] FILE.tfl PROPOSITION
  tfl ask [--json] FILE.tfl PROPOSITION
  tfl signed-ask [--json] FILE.tfl PROPOSITION
  tfl support [--json] FILE.tfl QUESTION-OR-JSON
  tfl why [--json] [--max-work N] FILE.tfl QUESTION-OR-JSON
  tfl why-not [--json] [--max-work N] FILE.tfl QUESTION-OR-JSON
  tfl signed-find [--json] [--max-work N] FILE.tfl QUERY
  tfl signed-consistency [--json] FILE.tfl
  tfl signed-equivalence [--json] LEFT RIGHT
  tfl describe [--json] FILE.tfl TERM
  tfl render [--json] PROPOSITION
  tfl repl [--json] FILE.tfl
  tfl [--json] --help

Prefix any command with --timeout-ms N to set a wall-time limit. In a
REPL the limit applies to loading and to each submitted command. Ctrl+C
during supervised work cancels it.

FILE.tfl must name a regular UTF-8 file. PROPOSITION, TERM and QUERY are
single command-line arguments; quote them in the shell when they contain spaces or
special characters.

Evidence writes the entire source and proof as JSON. Replay reads one
record on standard input. Success means the evidence checked.
Format writes the checked source to stdout and leaves the file alone.
Test --record writes the entire source, answers and proofs to stdout.

Projects require an explicit logibra.json path. Build --json emits the
linked program, including private declarations and rules, on stdout.
Use --expect-fingerprint with the fingerprint from check --json.
The ID includes declared data and the work limit. Keep it separately
from the proof. A match checks the current build only.

Exit statuses:
  0  success
  1  logical non-entailment or a failed test or snapshot comparison
  2  input, file, usage, or compile failure
  3  incomplete search, timeout or cancellation
  4  internal failure
  5  conflict in a checked answer or a completed scan with violations
|}

let repl_help =
  {|Interactive commands:
  query PROPOSITION
      Ask whether a ground proposition follows from the loaded program.
  ask PROPOSITION
      Check consistency and both sides using only unary atoms in the program.
  signed-ask PROPOSITION
      Check both sides under signed unary class semantics.
  support QUESTION-OR-JSON
      Inspect each sign or check denial constraints against named facts.
  why [--max-work N] QUESTION-OR-JSON
      Trace a question, for example why ±?who+Reader.
  why-not [--max-work N] QUESTION-OR-JSON
      Explain contrary evidence, conflicts, open answers and limits.
  signed-find [--max-work N] QUERY
      Check each named object, for example signed-find ±?who+Reader.
  signed-consistency
      Check the loaded program under signed unary class semantics.
  signed-equivalence LEFT <=> RIGHT
      Compare two unary class propositions independently of the file.
  describe TERM
      List the supported descriptions of a term.
  consistency
      Check the loaded program for a contradiction.
  equivalence LEFT <=> RIGHT
      Compare two propositions. The <=> delimiter is command syntax.
  lines
      Show the current source with physical line numbers.
  add TEXT
  replace LINE TEXT
  retract LINE
      Edit one line in memory. The file stays on disk as it was.
  reload
      Discard edits on success. A failed reload keeps the current program.
  help
      Show this command list.
  quit
      End the session.
|}

type destination = Standard | Diagnostic

let publish (destination,text) =
  let channel = match destination with Standard -> stdout | Diagnostic -> stderr in
  output_string channel text;
  flush channel

(* Only a forked worker changes this slot. A command has at most one reply,
   including raw evidence and snapshots with no extra line framing. *)
let staged = ref None
exception Finished of int

let send destination text =
  match !staged with
  | None -> publish (destination,text)
  | Some slot ->
      if Option.is_some !slot then failwith "multiple command replies";
      slot := Some (destination,text)

let finish code =
  if Option.is_some !staged then raise (Finished code) else exit code

let controlled timeout_ms compute =
  match timeout_ms with
  | None -> Ok (compute ())
  | Some timeout_ms ->
      match Process_control.run ~timeout_ms (fun () ->
          let reply = ref None in
          staged := Some reply;
          let value = try Ok (compute ()) with Finished code -> Error code in
          value, !reply) with
      | Error reason -> Error reason
      | Ok (value,reply) ->
          Option.iter publish reply;
          (match value with Ok result -> Ok result | Error code -> exit code)

let output_json json =
  send Standard (Runtime_json.to_string json ^ "\n")

let output_human text =
  if String.length text > Tfl.Limits.reply_bytes then raise Runtime_json.Output_limit;
  send Standard (if String.ends_with ~suffix:"\n" text then text else text ^ "\n")

let outcome_json ~ok ~schema ~status_field ~exit_status_field operation status
    fields =
  `Assoc
    ([
       ("ok", `Bool ok);
       ("schema", `String schema);
       ("operation", `String operation);
       (status_field, `String (Command_status.name status));
       (exit_status_field, `Int (Command_status.exit_code status));
     ]
    @ fields)

let success_json operation status fields =
  outcome_json ~ok:true ~schema:cli_schema ~status_field:"status"
    ~exit_status_field:"exit_status" operation status fields

let diagnostic_json diagnostic =
  `Assoc
    [
      ("class", `String diagnostic.class_name);
      ("message", `String diagnostic.message);
      ("source", `String diagnostic.source);
      ("line", match diagnostic.line with Some n -> `Int n | None -> `Null);
      ("column", match diagnostic.column with Some n -> `Int n | None -> `Null);
      ( "span",
        match diagnostic.span with
        | Some span -> Runtime_json.source_span_json span
        | None -> `Null );
      ( "source_line",
        match diagnostic.source_line with
        | Some source_line -> `String source_line
        | None -> `Null );
    ]

let failure_json operation status diagnostics =
  outcome_json ~ok:false ~schema:cli_schema ~status_field:"status"
    ~exit_status_field:"exit_status" operation status
    [ ("errors", `List (List.map diagnostic_json diagnostics)) ]

(* A REPL command has an outcome status but does not terminate the session, so
   its stream schema names the per-command fields explicitly instead of
   pretending they are the process exit status. *)
let repl_success_json operation status fields =
  outcome_json ~ok:true ~schema:repl_schema ~status_field:"command_status"
    ~exit_status_field:"command_exit_status" operation status fields

let repl_failure_json operation status diagnostics =
  outcome_json ~ok:false ~schema:repl_schema ~status_field:"command_status"
    ~exit_status_field:"command_exit_status" operation status
    [ ("errors", `List (List.map diagnostic_json diagnostics)) ]

let rendered_excerpt source_line (span : Tfl.Source.span) =
  let start_column = span.start_pos.column in
  let end_column =
    if span.end_pos.line = span.start_pos.line then span.end_pos.column
    else Tfl.Source.codepoint_length source_line + 1
  in
  let rendered = Buffer.create (String.length source_line) in
  let display_width = ref 0 and source_column = ref 1 and byte = ref 0 in
  let marker_start = ref None and marker_end = ref None in
  let mark_boundaries () =
    if !source_column = start_column then marker_start := Some !display_width;
    if !source_column = end_column then marker_end := Some !display_width
  in
  while !byte < String.length source_line do
    mark_boundaries ();
    let decoded = String.get_utf_8_uchar source_line !byte in
    if Uchar.utf_decode_is_valid decoded then (
      let width = Uchar.utf_decode_length decoded in
      let code_point = Uchar.to_int (Uchar.utf_decode_uchar decoded) in
      if is_terminal_format_control code_point then (
        let before = Buffer.length rendered in
        add_code_point_escape rendered code_point;
        display_width := !display_width + Buffer.length rendered - before)
      else (
        Buffer.add_substring rendered source_line !byte width;
        incr display_width);
      byte := !byte + width)
    else (
      add_byte_escape rendered (Char.code source_line.[!byte]);
      display_width := !display_width + 4;
      incr byte);
    incr source_column
  done;
  mark_boundaries ();
  let marker_start = Option.value ~default:!display_width !marker_start in
  let marker_end = Option.value ~default:marker_start !marker_end in
  let marker_width = max 1 (marker_end - marker_start) in
  ( Buffer.contents rendered,
    String.make marker_start ' ' ^ String.make marker_width '^' )

let human_diagnostic ?operation diagnostic =
  let source = escape_terminal_field diagnostic.source
  and class_name = escape_terminal_field diagnostic.class_name
  and message = escape_terminal_field diagnostic.message in
  let location =
    match (diagnostic.line, diagnostic.column) with
    | Some line, Some column -> Printf.sprintf "%s:%d:%d" source line column
    | Some line, None -> Printf.sprintf "%s:%d" source line
    | None, _ -> source
  in
  let prefix=match operation,diagnostic.class_name with
    | Some "why-not",("outside_fragment" | "name_resolution") ->
        "Unsupported question or premises for this method. No conclusion.\n"
    | Some "why-not",("resource_limit" | "incomplete_search") ->
        "A limit stopped the check. No conclusion.\n"
    | _ -> "" in
  let heading = Printf.sprintf "%s%s: %s: %s" prefix location class_name message in
  match (diagnostic.source_line, diagnostic.span) with
  | Some source_line, Some span ->
      let source_line, carets = rendered_excerpt source_line span in
      Printf.sprintf "%s\n  | %s\n  | %s" heading source_line carets
  | _ -> heading

let emit_result ~json operation status human fields =
  if json then output_json (success_json operation status fields)
  else output_human human;
  finish (Command_status.exit_code status)

let emit_failure ~json operation status diagnostics =
  if json then output_json (failure_json operation status diagnostics)
  else (
    let lines=List.map (human_diagnostic ~operation) diagnostics in
    let bytes=List.fold_left (fun n s -> n+String.length s+1) 0 lines in
    if bytes>Tfl.Limits.reply_bytes then raise Runtime_json.Output_limit;
    send Diagnostic (String.concat "\n" lines ^ "\n"));
  finish (Command_status.exit_code status)

let emit_repl_result ~json operation status human fields =
  if json then output_json (repl_success_json operation status fields)
  else output_human human

let emit_repl_failure ~json operation status diagnostics =
  if json then output_json (repl_failure_json operation status diagnostics)
  else
    diagnostics |> List.map (human_diagnostic ~operation) |> String.concat "\n"
    |> output_human

let source_diagnostic (diagnostic : Tfl.Source_file.diagnostic) =
  let line, column, span, source_line =
    match diagnostic.kind with
    | Tfl.Source_file.Internal -> (None, None, None, None)
    | _ ->
        ( diagnostic.line,
          diagnostic.column,
          diagnostic.span,
          diagnostic.source_line )
  in
  {
    class_name = Tfl.Source_file.kind_name diagnostic.kind;
    message = diagnostic.message;
    source = diagnostic.path;
    line;
    column;
    span;
    source_line;
  }

let input_diagnostic label (failure : Tfl.Safe.failure) =
  let span, source_line =
    match failure.kind with
    | Tfl.Safe.Internal -> (None, None)
    | _ -> (failure.span, failure.source_line)
  in
  {
    class_name = Tfl.Safe.kind_name failure.kind;
    message = failure.message;
    source = Option.value ~default:label failure.where;
    line = Option.map (fun span -> span.Tfl.Source.start_pos.line) span;
    column = Option.map (fun span -> span.Tfl.Source.start_pos.column) span;
    span;
    source_line;
  }

let status_of_source_failures failures =
  let is_internal (failure : Tfl.Source_file.diagnostic) =
    failure.kind = Tfl.Source_file.Internal
  and is_incomplete (failure : Tfl.Source_file.diagnostic) =
    failure.kind = Tfl.Source_file.Incomplete_search
  in
  if List.exists is_internal failures then Command_status.Internal_failure
  else if List.exists is_incomplete failures then
    Command_status.Incomplete_search
  else Command_status.Input_failure

let status_of_safe_failure (failure : Tfl.Safe.failure) =
  match failure.kind with
  | Tfl.Safe.Internal -> Command_status.Internal_failure
  | Tfl.Safe.Incomplete_search -> Command_status.Incomplete_search
  | _ -> Command_status.Input_failure

let safe_or_fail ~json ~operation ~input_label = function
  | Ok result -> result
  | Error failure ->
      emit_failure ~json operation
        (status_of_safe_failure failure)
        [ input_diagnostic input_label failure ]

let located_statement_json (statement : Tfl.Source_file.statement) =
  `Assoc
    [
      ("line", `Int statement.line);
      ("column", `Int statement.column);
      ("source_path", `String statement.path);
      ("source", `String statement.source);
      ("source_line", `String statement.source_line);
      ("span", Runtime_json.source_span_json statement.span);
      ("proposition", Runtime_json.proposition_json statement.proposition);
    ]

let completeness_text (completeness : Tfl.Runtime.completeness) =
  if completeness.complete then "complete"
  else
    match completeness.reason with
    | Some reason -> "incomplete: " ^ Tfl.Runtime.incompleteness_name reason
    | None -> "incomplete"

let load_or_fail ~json operation path =
  match Tfl.Source_file.load path with
  | Ok loaded -> loaded
  | Error failures ->
      let diagnostics = List.map source_diagnostic failures in
      emit_failure ~json operation
        (status_of_source_failures failures)
        diagnostics

let file_field loaded = ("file", `String (Tfl.Source_file.path loaded))

let loaded_fields loaded =
  [
    file_field loaded;
    ( "statements",
      `List
        (List.map located_statement_json (Tfl.Source_file.statements loaded)) );
  ] @ Runtime_json.declaration_fields (Tfl.Source_file.runtime loaded)

let loaded_counts loaded =
  let count label items =
    let n = List.length items in
    Printf.sprintf "%d %s%s" n label (if n = 1 then "" else "s")
  in
  let statements = count "statement" (Tfl.Source_file.statements loaded) in
  match Tfl.Runtime.declarations (Tfl.Source_file.runtime loaded) with
  | [] -> statements
  | ds -> statements ^ ", " ^ count "declaration" ds

let run_check ~json path =
  let loaded = load_or_fail ~json "check" path in
  let human =
    Printf.sprintf "%s: OK (%s)" (escape_terminal_field path) (loaded_counts loaded)
  in
  emit_result ~json "check" Command_status.Success human (loaded_fields loaded)

let format_to_terminal = Unix.isatty Unix.stdout

let run_format ~json path =
  let loaded = load_or_fail ~json "format" path in
  let reject status class_name message =
    emit_failure ~json "format" status [unlocated_diagnostic ~class_name ~message ~source:path] in
  match Tfl_format.format loaded with
  | Error (kind,message) ->
      let status = if kind = Tfl.Source_file.Internal then Command_status.Internal_failure
        else Command_status.Input_failure in
      reject status (Tfl.Source_file.kind_name kind) message
  | Ok source when json ->
      output_json (success_json "format" Command_status.Success
        [file_field loaded; "source",`String source])
  | Ok source ->
      (* A source stream must keep the bytes in comments. Refuse unsafe
         terminal display instead of silently escaping the program. *)
      if format_to_terminal then (
        let visible = String.mapi (fun i -> function
            | '\n' | '\t' -> ' '
            | '\r' when i+1 < String.length source && source.[i+1]='\n' -> ' '
            | c -> c) source in
        if escape_terminal_field visible <> visible then
          reject Command_status.Input_failure "terminal" "Redirect formatted source to a file");
      send Standard source

let project_or_fail ~json operation = function
  | Ok value -> value
  | Error e -> emit_failure ~json operation (status_of_source_failures [e])
                 [source_diagnostic e]

let run_project ~json ~max_work operation path =
  let module M = Tfl.Modules in
  let p = project_or_fail ~json operation (M.build ~max_work path) in
  let strings xs = `List (List.map (fun x -> `String x) xs) in
  let files = M.files p.snapshot and profile = M.profile p.snapshot in
  let source,rules = M.program p.snapshot in
  let project = `Assoc [
      "schema",`String M.project_schema; "compiler",`String M.compiler;
      "language",`String M.language; "profile",`String profile; "entry",`String p.entry;
      "options",`Assoc ["max_work",`Int p.max_work];
      "modules",`List (List.map (fun (name,path) ->
          `Assoc ["name",`String name;"path",`String path]) files);
      "data",strings p.data] in
  let program =
    if json && operation="build" then
      let rule (r:Tfl.Rule_syntax.source) =
        `Assoc ["body",strings r.body;"head",`String r.head] in
      ["program",`Assoc ["source",`String source;"rules",`List (List.map rule rules)]]
    else [] in
  let human = Printf.sprintf "%s: OK (%s, %d modules, %d rules, %d data files)\n%s"
      (escape_terminal_field p.entry) profile (List.length files) (List.length rules)
      (List.length p.data) p.fingerprint in
  emit_result ~json operation Command_status.Success human
    (("project",project)::("fingerprint",`String p.fingerprint)::program)

let query_status (result : Tfl.Runtime.query_result) =
  match result.verdict with
  | Tfl.Runtime.Yes -> Command_status.Success
  | (Tfl.Runtime.No | Tfl.Runtime.Unknown) when result.completeness.complete ->
      Command_status.Non_entailment
  | Tfl.Runtime.No | Tfl.Runtime.Unknown -> Command_status.Incomplete_search

let query_human (result : Tfl.Runtime.query_result) =
  let outcome =
    match result.verdict with
    | Tfl.Runtime.Yes -> "yes — the query follows"
    | Tfl.Runtime.No when result.completeness.complete ->
        "no — the contradictory follows"
    | Tfl.Runtime.No ->
        "contradicted — the contradictory follows, but the procedure is not \
         exhaustive"
    | Tfl.Runtime.Unknown when result.completeness.complete ->
        "unknown — neither the query nor its contradictory follows"
    | Tfl.Runtime.Unknown ->
        "unknown — the current procedure did not decide the query"
  in
  let support =
    match result.support with
    | None -> ""
    | Some support ->
        Printf.sprintf "\nSupport: %s [%s]"
          (escape_terminal_field support.proposition.english)
          (escape_terminal_field support.proposition.tfl)
  in
  Printf.sprintf "%s\nQuery: %s [%s]\nMethod: %s (%s)%s" outcome
    (escape_terminal_field result.query.english)
    (escape_terminal_field result.query.tfl)
    (Tfl.Runtime.method_name result.method_)
    (completeness_text result.completeness)
    support

let query_presentation loaded result =
  ( query_status result,
    query_human result,
    file_field loaded :: Runtime_json.query_fields result )

let locate_program_failure loaded = function
  | Error ({ Tfl.Safe.where = Some label; _ } as failure)
    when String.starts_with ~prefix:"line " label ->
      Error { failure with where = Some (Tfl.Source_file.path loaded) }
  | result -> result

let model rows =
  Printf.sprintf "model with %d %s" (List.length rows)
    (match rows with [ _ ] -> "individual" | _ -> "individuals")

let refutation_at id =
  Printf.sprintf "refutation at point %d" id

let split_at id cases =
  Printf.sprintf "%s across %d cases" (refutation_at id) (List.length cases)

let atomic_refutation = function
  | Tfl.Runtime.Closed id -> refutation_at id
  | Tfl.Runtime.Split (id, cases) -> split_at id cases

let signed_refutation = function
  | Tfl.Signed_terms.Impossible (id, _) -> refutation_at id
  | Tfl.Signed_terms.Join (id, _, cases) -> split_at id cases

let present_question loaded ~refutation ~method_name ~work
    (question : Tfl.Runtime.proposition) (denial : Tfl.Runtime.proposition) answer fields =
  let open Tfl.Answer_policy in
  let side = function
    | Model rows -> "does not follow (" ^ model rows ^ ")"
    | Closed tree -> "established (" ^ refutation tree ^ ")"
  in
  let status, outcome =
    match verdict answer with
    | Yes -> (Command_status.Success, "yes — the query follows")
    | No -> (Command_status.Non_entailment, "no — the contradictory follows")
    | Open -> (Command_status.Non_entailment, "open — neither side follows")
    | Conflict -> (Command_status.Conflict, "conflict — ordinary answer withheld")
  in
  let question = escape_terminal_field question.tfl in
  let denial = escape_terminal_field denial.tfl in
  let checks =
    match answer with
    | Inconsistent proof ->
        Printf.sprintf "Inconsistent premises (%s). Both sides skipped.\nQuery %s"
          (refutation proof) question
    | Compared { base; positive; negative } ->
        Printf.sprintf "Consistent premises (%s)\nQuery %s — %s\nContradictory %s — %s"
          (model base) question (side positive) denial (side negative)
  in
  let human =
    Printf.sprintf "%s\n%s\n%s · %d work units" outcome checks method_name work
  in
  (status, human, file_field loaded :: fields)

let ask_presentation loaded (result : Tfl.Runtime.ask_result) =
  present_question loaded ~refutation:atomic_refutation
    ~method_name:("P/Z · " ^ Tfl.Runtime.answer_profile) ~work:result.work
    result.question result.denial result.answer (Runtime_json.ask_fields result)

module Signed = Tfl.Runtime.Signed

let signed_ask_presentation loaded (report : Signed.question Signed.report) =
  let q = report.result in
  present_question loaded ~refutation:signed_refutation
    ~method_name:report.profile ~work:report.work q.question q.denial q.answer
    (Runtime_json.signed_ask_fields report)

let signed_find_presentation loaded (result : Signed.bindings) =
  let open Tfl.Answer_policy in
  let candidate (entry : Tfl.Object_catalog.entry) =
    let name, singular = entry.key and p = entry.first.span.start_pos in
    let text = Tfl.Notation.print_term (Tfl.Ast.Atom { name; singular }) in
    Printf.sprintf "%s (%d:%d)" (escape_terminal_field text) p.line p.column
  in
  let verdict_of (row : Signed.binding) = verdict row.evidence.result.answer in
  let row_line row =
    Printf.sprintf "%s  %s  %s" (Tfl.Runtime.answer_verdict_name (verdict_of row))
      (candidate row.candidate) (escape_terminal_field row.evidence.result.goal.text)
  in
  let base, conflict = match result.base.result with
    | Model _ -> ("consistent", List.exists (fun row -> verdict_of row = Conflict) result.rows)
    | Closed _ -> ("inconsistent", true)
  in
  let coverage, rest = match result.coverage with
    | Complete -> ("complete coverage", [])
    | Partial {reason; unchecked} ->
        let reason = match reason with
          | Work_limit -> "work limit reached"
          | Ground_size -> "ground question exceeds the byte limit"
        in
        ("partial coverage (" ^ reason ^ ")", unchecked)
  in
  let status =
    if conflict then Command_status.Conflict
    else if rest <> [] then Command_status.Incomplete_search
    else Command_status.Success
  in
  let completed = List.length result.rows in
  let header =
    Printf.sprintf "%s  %s premises, %s, %d of %d names checked"
      (escape_terminal_field result.template.variable) base coverage completed
      (completed + List.length rest)
  in
  let footer = Printf.sprintf "%d of %d work units" result.spent result.limit in
  let remaining = List.map (fun item -> "unchecked  " ^ candidate item) rest in
  let human = String.concat "\n" (header :: List.map row_line result.rows @ remaining @ [footer]) in
  (status, human, file_field loaded :: Runtime_json.signed_find_fields result)

let signed_consistency_presentation loaded (report : Tfl.Signed_terms.check Signed.report) =
  let open Tfl.Answer_policy in
  let outcome, evidence =
    match report.result with
    | Model rows -> ("consistent", model rows)
    | Closed proof -> ("inconsistent", signed_refutation proof)
  in
  let human =
    Printf.sprintf "%s (%s)\n%s · %d work units" outcome evidence report.profile report.work
  in
  (Command_status.Success, human, file_field loaded :: Runtime_json.signed_consistency_fields report)

let signed_equivalence left right =
  Signed.equivalent ~left ~right ()
  |> Result.map (fun (report : Signed.comparison Signed.report) ->
         let open Tfl.Answer_policy in
         let direction = function
           | Model rows -> "disagree (" ^ model rows ^ ")"
           | Closed proof -> "established (" ^ signed_refutation proof ^ ")"
         in
         let status, outcome =
           if Signed.is_equivalent report.result then (Command_status.Success, "equivalent")
           else (Command_status.Non_entailment, "not equivalent")
         in
         let human =
           Printf.sprintf "%s\nLeft implies right — %s\nRight implies left — %s\n%s · %d work units"
             outcome (direction report.result.forward) (direction report.result.reverse)
             report.profile report.work
         in
         (status, human, Runtime_json.signed_equivalence_fields report))

let describe_human (result : Tfl.Runtime.term_result) =
  let answers =
    match result.answers with
    | [] -> "  No supported descriptions were found."
    | answers ->
        answers
        |> List.map (fun (answer : Tfl.Runtime.term_answer) ->
            Printf.sprintf "  %s [%s]"
              (escape_terminal_field answer.proposition.english)
              (escape_terminal_field answer.proposition.tfl))
        |> String.concat "\n"
  in
  Printf.sprintf "What follows about %s [%s]:\n%s\nMethod: %s (%s)"
    (escape_terminal_field result.term.english)
    (escape_terminal_field result.term.tfl)
    answers
    (Tfl.Runtime.method_name result.method_)
    (completeness_text result.completeness)

let describe_status (result : Tfl.Runtime.term_result) =
  if result.completeness.complete then Command_status.Success
  else Command_status.Incomplete_search

let describe_presentation loaded result =
  ( describe_status result,
    describe_human result,
    file_field loaded :: Runtime_json.describe_fields result )

type request =
  | Query of string
  | Ask of string
  | Signed_ask of string
  | Support of string
  | Explain of Explain_trace.mode * int option * string
  | Signed_find of int * string
  | Signed_consistency
  | Describe of string

let request_labels = function
  | Query _ -> ("query", "query")
  | Ask _ -> ("ask", "query")
  | Signed_ask _ -> ("signed-ask", "query")
  | Support _ -> ("support", "query")
  | Explain (mode,_,_) -> (Explain_trace.command mode, "query")
  | Signed_find _ -> ("signed-find", "query")
  | Signed_consistency -> ("signed-consistency", "program")
  | Describe _ -> ("describe", "term")

type target = File of Tfl.Source_file.loaded | Interactive of Session.t

let evaluate target request =
  let loaded,support = match target with
    | File file -> file, Support_view.Program (Tfl.Source_file.runtime file)
    | Interactive s -> Session.snapshot s, Support_view.Session s in
  let program = Tfl.Source_file.runtime loaded in
  let present result =
    result |> locate_program_failure loaded
    |> Result.map (fun (v:Support_view.view) ->
        v.status, String.concat "\n" (List.rev (List.rev_map escape_terminal_field v.lines)),
        file_field loaded :: v.fields) in
  match request with
  | Query source ->
      Tfl.Runtime.query program source
      |> Result.map (query_presentation loaded)
  | Ask source ->
      Tfl.Runtime.ask program source
      |> locate_program_failure loaded |> Result.map (ask_presentation loaded)
  | Support source -> present (Support_view.text support source)
  | Explain (mode,limit,source) ->
      let program_source=Tfl.Source_file.source loaded in
      present (Explain.from_text ?limit ~program_source mode program source)
  | Signed_ask source ->
      Signed.ask program source
      |> locate_program_failure loaded |> Result.map (signed_ask_presentation loaded)
  | Signed_find (max_work, source) ->
      Signed.find ~max_work program source
      |> locate_program_failure loaded |> Result.map (signed_find_presentation loaded)
  | Signed_consistency ->
      Signed.consistency program
      |> locate_program_failure loaded |> Result.map (signed_consistency_presentation loaded)
  | Describe source ->
      Tfl.Runtime.describe program source
      |> Result.map (describe_presentation loaded)

let run_request ~json path request =
  let operation, input_label = request_labels request in
  let loaded = load_or_fail ~json operation path in
  let status, human, fields =
    evaluate (File loaded) request |> safe_or_fail ~json ~operation ~input_label
  in
  emit_result ~json operation status human fields

let proposition_of_ast proposition : Tfl.Runtime.proposition =
  {
    tfl = Tfl.Notation.print_proposition proposition;
    canonical =
      Tfl.Notation.print_proposition (Tfl.Infer.canon_prop proposition);
    english = Tfl.Render.read_prop proposition;
  }

let run_render ~json source =
  let proposition =
    Tfl.Safe.parse ~where:"proposition" source
    |> safe_or_fail ~json ~operation:"render" ~input_label:"proposition"
    |> proposition_of_ast
  in
  let human =
    Printf.sprintf "%s\nTFL: %s"
      (escape_terminal_field proposition.english)
      (escape_terminal_field proposition.tfl)
  in
  emit_result ~json "render" Command_status.Success human
    [ ("proposition", Runtime_json.proposition_json proposition) ]

type repl_command =
  | Repl_request of request
  | Repl_consistency
  | Repl_equivalence of string * string
  | Repl_signed_equivalence of string * string
  | Repl_lines
  | Repl_edit of Session.edit
  | Repl_reload
  | Repl_help
  | Repl_quit

let command_and_argument line =
  let line = String.trim line in
  let rec boundary index =
    if index >= String.length line then None
    else
      match line.[index] with
      | ' ' | '\t' -> Some index
      | _ -> boundary (index + 1)
  in
  match boundary 0 with
  | None -> (line, "")
  | Some index ->
      ( String.sub line 0 index,
        String.sub line (index + 1) (String.length line - index - 1)
        |> String.trim )

type delimiter_scan_state =
  | Outside_name
  | Inside_bare_name
  | Inside_quoted_name

type delimiter_scan =
  | Missing_delimiter
  | Unique_delimiter of int
  | Many_delimiters

(* The delimiter belongs to the REPL grammar, so find it without repeatedly
   parsing proposition-sized substrings. These bare-name characters mirror the
   tokenizer, including its compatibility rule that a quote inside a bare name
   is a double prime rather than the start of a quoted name. *)
let code_point_at text byte =
  let decoded = String.get_utf_8_uchar text byte in
  if Uchar.utf_decode_is_valid decoded then
    ( Uchar.to_int (Uchar.utf_decode_uchar decoded),
      Uchar.utf_decode_length decoded )
  else (Char.code text.[byte], 1)

let is_ascii_letter code_point =
  (code_point >= 0x41 && code_point <= 0x5A)
  || (code_point >= 0x61 && code_point <= 0x7A)

let is_bare_name_continuation code_point =
  is_ascii_letter code_point
  || (code_point >= 0x30 && code_point <= 0x39)
  || code_point = 0x5F || code_point = 0x27 || code_point = 0x22
  || code_point = 0x2032 || code_point = 0x2033
  || (code_point >= 0x2080 && code_point <= 0x2089)

let find_equivalence_delimiter text =
  let length = String.length text in
  let delimiter_at byte =
    byte + 3 <= length
    && text.[byte] = '<'
    && text.[byte + 1] = '='
    && text.[byte + 2] = '>'
  in
  let rec scan state found byte =
    if byte >= length then
      match found with
      | None -> Missing_delimiter
      | Some position -> Unique_delimiter position
    else
      match state with
      | Inside_quoted_name ->
          if text.[byte] = '"' then scan Outside_name found (byte + 1)
          else
            let _, width = code_point_at text byte in
            scan Inside_quoted_name found (byte + width)
      | Inside_bare_name ->
          let code_point, width = code_point_at text byte in
          if is_bare_name_continuation code_point then
            scan Inside_bare_name found (byte + width)
          else scan Outside_name found byte
      | Outside_name ->
          if delimiter_at byte then
            match found with
            | None -> scan Outside_name (Some byte) (byte + 3)
            | Some _ -> Many_delimiters
          else
            let code_point, width = code_point_at text byte in
            if code_point = 0x22 then
              scan Inside_quoted_name found (byte + width)
            else if is_ascii_letter code_point then
              scan Inside_bare_name found (byte + width)
            else scan Outside_name found (byte + width)
  in
  scan Outside_name None 0

let split_equivalence_pair command source =
  let delimiter = "<=>" in
  let split position =
    let left = String.sub source 0 position |> String.trim in
    let right_start = position + String.length delimiter in
    let right =
      String.sub source right_start (String.length source - right_start)
      |> String.trim
    in
    (left, right)
  in
  match find_equivalence_delimiter source with
  | Missing_delimiter -> Error (command ^ " requires LEFT <=> RIGHT")
  | Unique_delimiter position ->
      let left, right = split position in
      if left = "" || right = "" then
        Error (command ^ " requires a proposition on both sides of <=>")
      else Ok (left, right)
  | Many_delimiters ->
      Error (command ^ " contains more than one possible <=> delimiter")

let positive_limit flag ceiling limit =
  let work =
    match limit with
    | None -> Some ceiling
    | Some digits when String.for_all (function '0' .. '9' -> true | _ -> false) digits ->
        int_of_string_opt digits
    | Some _ -> None
  in
  match work with
  | Some n when n > 0 && n <= ceiling -> Ok n
  | _ -> Error (Printf.sprintf "%s requires an integer from 1 to %d" flag ceiling)

let work_limit = positive_limit "--max-work" Tfl.Derive.default_max_work

let why_request command limit source =
  let mode=if command="why" then Explain_trace.Why else Why_not in
  if source="" then Error (command ^ " requires a question")
  else match limit with
    | None -> Ok (Explain (mode,None,source))
    | Some _ -> Result.map (fun n -> Explain (mode,Some n,source)) (work_limit limit)

let signed_find_request limit source =
  Result.bind (work_limit limit) (fun n ->
      if source = "" then Error "signed-find requires a query"
      else Ok (Signed_find (n, source)))

let parse_repl_command line =
  let command, argument = command_and_argument line in
  let request constructor =
    if argument = "" then Error (command ^ " requires an argument")
    else Ok (Repl_request (constructor argument))
  and takes_no_argument value =
    if argument = "" then Ok value
    else Error (command ^ " does not accept an argument")
  in
  match command with
  | "query" -> request (fun source -> Query source)
  | "ask" -> request (fun source -> Ask source)
  | "describe" -> request (fun source -> Describe source)
  | "consistency" -> takes_no_argument Repl_consistency
  | "support" -> request (fun source -> Support source)
  | "why" | "why-not" ->
      let limit,source=match command_and_argument argument with
        | "--max-work",rest ->
            let n,source=command_and_argument rest in Some n,source
        | _ -> None,argument in
      Result.map (fun req -> Repl_request req) (why_request command limit source)
  | "signed-ask" -> request (fun source -> Signed_ask source)
  | "signed-find" ->
      let limit, source = match command_and_argument argument with
        | "--max-work", rest ->
            let n, source = command_and_argument rest in (Some n, source)
        | _ -> (None, argument)
      in
      Result.map (fun req -> Repl_request req) (signed_find_request limit source)
  | "signed-consistency" -> takes_no_argument (Repl_request Signed_consistency)
  | "equivalence" | "signed-equivalence" ->
      Result.map
        (fun (left, right) ->
          if command = "equivalence" then Repl_equivalence (left, right)
          else Repl_signed_equivalence (left, right))
        (split_equivalence_pair command argument)
  | "reload" -> takes_no_argument Repl_reload
  | "lines" -> takes_no_argument Repl_lines
  | "add" ->
      if argument = "" then Error "add requires source text"
      else Ok (Repl_edit (Add argument))
  | "replace" | "retract" ->
      let digits, text = command_and_argument argument in
      let number =
        if String.for_all (function '0' .. '9' -> true | _ -> false) digits then
          int_of_string_opt digits
        else None
      in
      (match number with
       | Some n when n > 0 ->
           if command = "replace" then
             if text = "" then Error "replace requires source text"
             else Ok (Repl_edit (Replace (n,text)))
           else if text = "" then Ok (Repl_edit (Retract n))
           else Error "retract takes only a line number"
       | _ -> Error (command ^ " requires a positive decimal line number"))
  | "help" -> takes_no_argument Repl_help
  | "quit" -> takes_no_argument Repl_quit
  | unknown -> Error (Printf.sprintf "unknown interactive command %S" unknown)

let consistency_status (result : Tfl.Runtime.consistency_result) =
  match result.status with
  | Tfl.Runtime.Undetermined -> Command_status.Incomplete_search
  | Tfl.Runtime.Consistent | Tfl.Runtime.Inconsistent -> Command_status.Success

let consistency_human (result : Tfl.Runtime.consistency_result) =
  let outcome =
    match result.status with
    | Tfl.Runtime.Consistent ->
        "consistent — no contradiction follows under the complete procedure"
    | Tfl.Runtime.Inconsistent -> "inconsistent — a contradiction follows"
    | Tfl.Runtime.Undetermined ->
        "undetermined — the current procedure did not decide consistency"
  in
  Printf.sprintf "%s\nMethod: %s (%s)" outcome
    (Tfl.Runtime.method_name result.method_)
    (completeness_text result.completeness)

let consistency_presentation loaded result =
  ( consistency_status result,
    consistency_human result,
    file_field loaded :: Runtime_json.consistency_fields result )

let equivalence_status (result : Tfl.Runtime.equivalence_result) =
  if result.equivalent then Command_status.Success
  else if result.completeness.complete then Command_status.Non_entailment
  else Command_status.Incomplete_search

let equivalence_human (result : Tfl.Runtime.equivalence_result) =
  let outcome =
    if result.equivalent then "equivalent — the propositions are equivalent"
    else if result.completeness.complete then
      "not equivalent — the complete procedure distinguishes the propositions"
    else "not established — the bounded procedure found no equivalence witness"
  in
  Printf.sprintf "%s\nLeft: %s [%s]\nRight: %s [%s]\nMethod: %s (%s)" outcome
    (escape_terminal_field result.left.english)
    (escape_terminal_field result.left.tfl)
    (escape_terminal_field result.right.english)
    (escape_terminal_field result.right.tfl)
    (Tfl.Runtime.method_name result.method_)
    (completeness_text result.completeness)

let equivalence_presentation loaded result =
  ( equivalence_status result,
    equivalence_human result,
    file_field loaded :: Runtime_json.equivalence_fields result )

let emit_snapshot ~json operation loaded =
  if json then output_json (repl_success_json operation Command_status.Success (loaded_fields loaded))
  else
    let action, hint = match operation with
      | "ready" -> "Loaded", "\nType \"help\" for commands."
      | "reload" -> "Reloaded", ""
      | _ -> "Updated in memory", "" in
    output_human (Printf.sprintf "%s %s (%s).%s" action
      (escape_terminal_field (Tfl.Source_file.path loaded)) (loaded_counts loaded) hint)

let repl_usage_diagnostic message =
  unlocated_diagnostic ~class_name:"usage" ~message
    ~source:"interactive command"

let emit_repl_safe_failure ~json operation input_label failure =
  emit_repl_failure ~json operation
    (status_of_safe_failure failure)
    [ input_diagnostic input_label failure ]

let emit_repl_operation ~json ~operation ~input_label = function
  | Error failure -> emit_repl_safe_failure ~json operation input_label failure
  | Ok (status, human, fields) ->
      emit_repl_result ~json operation status human fields

let run_repl_consistency ~json session =
  Session.check_consistency session
  |> Result.map (consistency_presentation (Session.snapshot session))
  |> emit_repl_operation ~json ~operation:"consistency"
       ~input_label:"consistency"

let run_repl_equivalence ~json loaded left right =
  Tfl.Runtime.equivalent ~left ~right
  |> Result.map (equivalence_presentation loaded)
  |> emit_repl_operation ~json ~operation:"equivalence"
       ~input_label:"equivalence"

let show_lines ~json session =
  let text = Session.source session in
  let lines =
    if text = "" then []
    else
      let last = String.length text - 1 in
      let body = if text.[last] = '\n' then String.sub text 0 last else text in
      String.split_on_char '\n' body
  in
  if json then
    output_json (repl_success_json "lines" Command_status.Success
      [file_field (Session.snapshot session); "lines", `List (List.map (fun s -> `String s) lines)])
  else match lines with
    | [] -> output_human "Empty source."
    | _ -> List.mapi (fun i line ->
        Printf.sprintf "%d  %s" (i+1) (escape_terminal_field line)) lines
        |> String.concat "\n" |> output_human

let update_repl ~json session operation result =
  match result with
  | Ok next ->
      emit_snapshot ~json operation (Session.snapshot next);
      next
  | Error failures ->
      emit_repl_failure ~json operation
        (status_of_source_failures failures)
        (List.map source_diagnostic failures);
      session

let repl_step ~json path session line =
  let loaded = Session.snapshot session in
  match parse_repl_command line with
  | Error message ->
      emit_repl_failure ~json "command" Command_status.Input_failure
        [ repl_usage_diagnostic message ];
      Some session
  | Ok Repl_quit ->
      emit_repl_result ~json "quit" Command_status.Success "Goodbye."
        [ ("reason", `String "command") ]; None
  | Ok Repl_help ->
      emit_repl_result ~json "help" Command_status.Success repl_help
        [ ("usage", `String repl_help) ];
      Some session
  | Ok Repl_lines ->
      show_lines ~json session;
      Some session
  | Ok (Repl_edit edit) ->
      let operation = match edit with
        | Add _ -> "add" | Replace _ -> "replace" | Retract _ -> "retract" in
      Some (update_repl ~json session operation (Session.apply session edit))
  | Ok Repl_reload ->
      let result = Result.map Session.of_loaded (Tfl.Source_file.load path) in
      Some (update_repl ~json session "reload" result)
  | Ok (Repl_request request) ->
      let operation, input_label = request_labels request in
      evaluate (Interactive session) request |> emit_repl_operation ~json ~operation ~input_label;
      Some session
  | Ok Repl_consistency ->
      run_repl_consistency ~json session;
      Some session
  | Ok (Repl_signed_equivalence (left, right)) ->
      signed_equivalence left right
      |> emit_repl_operation ~json ~operation:"signed-equivalence" ~input_label:"equivalence";
      Some session
  | Ok (Repl_equivalence (left, right)) ->
      run_repl_equivalence ~json loaded left right;
      Some session

let stopped reason =
  unlocated_diagnostic ~class_name:(Tfl.Operation.class_name reason)
    ~message:(Tfl.Operation.message reason) ~source:"operation"

let require_completion ~json operation = function
  | Ok value -> value
  | Error reason ->
      emit_failure ~json operation (Process_control.status reason) [stopped reason]

let output_failure () =
  unlocated_diagnostic ~class_name:"resource_limit" ~source:"output"
    ~message:Runtime_json.output_message

let run_repl ~timeout_ms ~json path =
  let initial = controlled timeout_ms (fun () ->
      let loaded = load_or_fail ~json "repl" path in
      emit_snapshot ~json "ready" loaded;
      Session.of_loaded loaded)
    |> require_completion ~json "repl" in
  let history = Repl_input.create_history () in
  let input_mode = Repl_input.input_mode ~json in
  let rec loop session =
    match
      Repl_input.read_line history ~mode:input_mode ~prompt:"tfl> "
        ~display:escape_terminal_field
    with
    | Repl_input.End_of_input ->
        emit_repl_result ~json "quit" Command_status.Success "Goodbye."
          [ ("reason", `String "end-of-input") ]
    | Repl_input.Interrupted ->
        output_human "Interrupted. The loaded program is unchanged.";
        loop session
    | Repl_input.Line_too_long ->
        let diagnostic =
          unlocated_diagnostic ~class_name:"resource_limit"
            ~message:
              (Printf.sprintf "interactive command exceeds the %d-byte limit"
                 Repl_input.max_line_bytes)
            ~source:"interactive command"
        in
        emit_repl_failure ~json "command" Command_status.Input_failure
          [ diagnostic ];
        loop session
    | Repl_input.Display_limit ->
        let diagnostic =
          unlocated_diagnostic ~class_name:"resource_limit"
            ~message:
              (Printf.sprintf
                 "interactive display exceeded the %d-byte per-line output \
                  limit; the input line was discarded"
                 Repl_input.max_editor_output_bytes)
            ~source:"interactive command"
        in
        emit_repl_failure ~json "command" Command_status.Input_failure
          [ diagnostic ];
        loop session
    | Repl_input.Line line ->
        match controlled timeout_ms (fun () ->
            try repl_step ~json path session line with Runtime_json.Output_limit ->
              emit_repl_failure ~json "command" Command_status.Input_failure [output_failure ()];
              Some session) with
        | Ok None -> ()
        | Ok (Some next) -> loop next
        | Error reason ->
            emit_repl_failure ~json "command" (Process_control.status reason) [stopped reason];
            loop session
  in
  match loop initial with
  | () -> ()
  | exception error ->
      let unexpected = Command_status.unexpected_failure error in
      let diagnostic =
        unlocated_diagnostic ~class_name:"internal" ~message:unexpected.message
          ~source:"tfl repl"
      in
      emit_repl_failure ~json "session" unexpected.status [ diagnostic ];
      exit (Command_status.exit_code unexpected.status)

let usage_failure ~json message =
  let diagnostic =
    unlocated_diagnostic ~class_name:"usage" ~message ~source:"command line"
  in
  if json then
    emit_failure ~json "command" Command_status.Input_failure [ diagnostic ]
  else (
    send Diagnostic (human_diagnostic diagnostic ^ "\n\n" ^ usage);
    finish (Command_status.exit_code Command_status.Input_failure))

let extract_json arguments =
  let rec collect json kept = function
    | [] -> Ok (json, List.rev kept)
    | "--json" :: rest when not json -> collect true kept rest
    | "--json" :: _ -> Error "--json may be supplied only once"
    | argument :: rest -> collect json (argument :: kept) rest
  in
  collect false [] arguments

module Evidence = Tfl.Evidence
module Data = Tfl.Evidence_data

(* Saved records can contain private or terminal-unsafe input. Report
   only fixed diagnostics, even when a native checker returns a span. *)
let evidence_or_fail ~json operation = function
  | Ok v -> v
  | Error e ->
      let status,class_name,message = match e with
        | Evidence.Invalid -> Command_status.Input_failure,"invalid","Evidence did not verify"
        | Incompatible -> Input_failure,"incompatible","Unsupported evidence schema"
        | Different_request -> Input_failure,"different_request","The source or question differs"
        | Limit -> Input_failure,"resource_limit","Evidence byte limit exceeded"
        | Failure {kind=Resource_limit;message;_} -> Input_failure,"resource_limit",message
        | Failure f -> status_of_safe_failure f,Tfl.Safe.kind_name f.kind,"Evidence check failed" in
      emit_failure ~json operation status [unlocated_diagnostic ~class_name ~message ~source:operation]

let evidence_request ~json operation method_name path query =
  let loaded=load_or_fail ~json operation path in
  let q:Data.question={source=Tfl.Source_file.source loaded;query} in
  let request=if method_name="ask" then Data.Ask q else Data.Signed_ask q in
  request,Tfl.Source_file.runtime loaded

let run_evidence max_bytes method_name path query =
  let operation="evidence" and json=false in
  let request,p=evidence_request ~json operation method_name path query in
  let result=if method_name="ask" then
      Result.map (fun r -> Data.Atomic_answer r) (Tfl.Runtime.ask p query)
    else Result.map (fun r -> Data.Signed_answer r) (Signed.ask p query) in
  let proof=safe_or_fail ~json ~operation ~input_label:"query" result in
  let checked=evidence_or_fail ~json operation (Evidence.check_detailed request proof) in
  let text=evidence_or_fail ~json operation (Evidence.export_detailed ~max_bytes checked) in
  send Standard text

type project_question = {
  manifest : string;
  goal : string;
  expected_fingerprint : string option;
}

let project_question ~json = function
  | [manifest;goal] when manifest <> "--expect-fingerprint" ->
      {manifest;goal;expected_fingerprint=None}
  | ["--expect-fingerprint";id;manifest;goal] ->
      let prefix = "sha256:" in
      let start = String.length prefix in
      let hex = function '0'..'9' | 'a'..'f' -> true | _ -> false in
      if String.length id <> start + 64 || not (String.starts_with ~prefix id)
         || not (String.for_all hex (String.sub id start 64)) then
        usage_failure ~json "--expect-fingerprint requires sha256: and 64 lowercase hex digits";
      {manifest;goal;expected_fingerprint=Some id}
  | _ -> usage_failure ~json "expected [--expect-fingerprint ID] PATH/logibra.json PROPOSITION"

(* Check the actual snapshot used below. The proof itself binds only the
   logical request and cannot identify the build that originally made it. *)
let project_request ~json ~max_work operation question =
  let project = project_or_fail ~json operation (Tfl.Modules.build ~max_work question.manifest) in
  (match question.expected_fingerprint with
   | Some id when id <> project.fingerprint ->
       emit_failure ~json operation Command_status.Input_failure
         [unlocated_diagnostic ~class_name:"different_build" ~source:operation
            ~message:"The current project does not match the expected build fingerprint"]
   | _ -> ());
  let entry,files = Tfl.Modules.sources project.snapshot in
  project,Data.Modules {entry;files;goal=question.goal}

let run_project_ask ~json ~max_work ~export question =
  let operation = if Option.is_some export then "evidence" else "project-ask" in
  let project,request = project_request ~json ~max_work operation question in
  let report = project_or_fail ~json operation
      (Tfl.Modules.ask ~max_work project.snapshot question.goal) in
  let proof = Data.Linked_rounds report.evidence in
  let checked = match Evidence.check_detailed ~max_work request proof with
    | Error Evidence.Invalid ->
        emit_failure ~json operation Command_status.Internal_failure
          [unlocated_diagnostic ~class_name:"internal" ~source:operation
             ~message:"The linked answer failed its proof check"]
    | result -> evidence_or_fail ~json operation result in
  match export with
  | Some max_bytes ->
      send Standard (evidence_or_fail ~json operation (Evidence.export_detailed ~max_bytes checked))
  | None ->
      let verdict = Tfl.Answer_policy.verdict report.evidence.proof.answer in
      let status = match verdict with
        | Yes -> Command_status.Success
        | No | Open -> Non_entailment
        | Conflict -> Conflict in
      let name = Tfl.Runtime.answer_verdict_name verdict in
      emit_result ~json operation status name
        ["file",`String question.manifest; "fingerprint",`String project.fingerprint;
         "profile",`String (Tfl.Modules.profile project.snapshot);
         "source_id",`String (Evidence.source_id checked); "verdict",`String name]

let read_record () =
  let b=Buffer.create 4096 and chunk=Bytes.create 8192 in
  let rec read remaining =
    match input stdin chunk 0 (min (Bytes.length chunk) (remaining+1)) with
    | 0 -> Ok (Buffer.contents b)
    | n when n>remaining -> Error Evidence.Limit
    | n -> Buffer.add_subbytes b chunk 0 n; read (remaining-n) in
  read Evidence.max_bytes

let run_replay ~json ?fingerprint max_work expected =
  let operation="replay" in
  let text=match read_record () with
    | result -> evidence_or_fail ~json operation result
    | exception (Sys_error _ | Sys_blocked_io) ->
        emit_failure ~json operation Command_status.Input_failure
          [unlocated_diagnostic ~class_name:"file" ~source:operation
             ~message:"Cannot read evidence from standard input"] in
  let checked=evidence_or_fail ~json operation (Evidence.replay_detailed ~max_work ?expected text) in
  let s=Evidence.summary checked in
  let scope=if Option.is_some expected then "supplied" else "embedded" in
  let human=Printf.sprintf "Verified %s against %s inputs. Result %s. Record size %d bytes."
      s.operation scope s.outcome s.bytes in
  let human,fields = match fingerprint with
    | None -> human,[]
    | Some id -> human ^ " Current build matched " ^ id ^ ".",["fingerprint",`String id] in
  emit_result ~json operation Command_status.Success human
    (fields @ ["evidence_schema",`String Evidence.schema;"source_id",`String s.source_id;
     "inputs",`String scope;"method",`String s.operation;"outcome",`String s.outcome;
     "bytes",`Int s.bytes])

let run_tests ~json mode path suite =
  let operation="test" in
  let loaded=load_or_fail ~json operation path in
  match Program_test.run mode loaded suite with
  | Some buffer,Command_status.Success,_,_ ->
      send Standard (Buffer.contents buffer)
  | Some _,status,human,_ ->
      send Diagnostic (human ^ "\n");
      finish (Command_status.exit_code status)
  | None,status,human,fields ->
      emit_result ~json operation status human (file_field loaded :: fields)
  | exception Program_suite.Problem e ->
      emit_failure ~json operation (status_of_source_failures [e]) [source_diagnostic e]

let limit_option flag = function
  | name::n::rest when name=flag -> Some n,rest
  | rest -> None,rest

let project_ask_args ~json ~export args =
  let limit,args = limit_option "--max-work" args in
  match work_limit limit with
  | Error message -> usage_failure ~json message
  | Ok max_work -> run_project_ask ~json ~max_work ~export (project_question ~json args)

let dispatch ~initial_json = function
  | Error message -> usage_failure ~json:initial_json message
  | Ok (json, ([ "--help" ] | [ "-h" ])) ->
      emit_result ~json "help" Command_status.Success usage
        [ ("usage", `String usage) ]
  | Ok (false, ["test";"--record";path;suite]) ->
      run_tests ~json:false Program_snapshot.Record path suite
  | Ok (json, ["test";"--snapshot";saved;path;suite]) ->
      run_tests ~json (Program_snapshot.Compare saved) path suite
  | Ok (json, ["test";path;suite]) when path<>"--record" && path<>"--snapshot" ->
      run_tests ~json Program_snapshot.Plain path suite
  | Ok (json, "test"::_) ->
      usage_failure ~json "expected test [--json] [--snapshot SAVED.jsonl] FILE.tfl SUITE.jsonl or test --record FILE.tfl SUITE.jsonl"
  | Ok (json, [ "format"; path ]) -> run_format ~json path
  | Ok (json, [ "check"; path ])
    when Filename.basename path <> "logibra.json" && path <> "--project" && path <> "--max-work" ->
      run_check ~json path
  | Ok (json, (("check" | "build") as operation)::args) ->
      let limit,args = match args with
        | "--max-work"::n::rest -> Some n,rest
        | _ -> None,args in
      (match work_limit limit,args with
       | Error message,_ -> usage_failure ~json message
       | Ok _,[] when operation="check" && limit=None ->
           usage_failure ~json "check requires a .tfl file or a path to logibra.json"
       | Ok _,([] | ["--project"] | ["--max-work"]) ->
           usage_failure ~json (operation ^ " requires a path to logibra.json")
       | Ok max_work,(["--project";path] | [path]) ->
           run_project ~json ~max_work operation path
       | _ -> usage_failure ~json ("invalid arguments for " ^ operation))
  | Ok (json, "project-ask"::args) ->
      project_ask_args ~json ~export:None args
  | Ok (false, "evidence"::args) ->
      let limit,args=limit_option "--max-bytes" args in
      (match positive_limit "--max-bytes" Evidence.max_bytes limit,args with
       | Error message,_ -> usage_failure ~json:false message
       | Ok n,[(("ask"|"signed-ask") as method_name);path;query] ->
           run_evidence n method_name path query
       | Ok n,"project-ask"::rest -> project_ask_args ~json:false ~export:(Some n) rest
       | _ -> usage_failure ~json:false "expected evidence [--max-bytes N] (ask|signed-ask|project-ask) PATH PROPOSITION")
  | Ok (json, "replay"::args) ->
      let limit,args=limit_option "--max-work" args in
      (match work_limit limit,args with
       | Error message,_ -> usage_failure ~json message
       | Ok n,[] -> run_replay ~json n None
       | Ok n,[(("ask"|"signed-ask") as method_name);path;query] ->
           let request,_=evidence_request ~json "replay" method_name path query in
           run_replay ~json n (Some request)
       | Ok max_work,"project-ask"::rest ->
           let question = project_question ~json rest in
           let _,request = project_request ~json ~max_work "replay" question in
           run_replay ~json ?fingerprint:question.expected_fingerprint max_work (Some request)
       | _ -> usage_failure ~json "expected replay [--max-work N] [(ask|signed-ask|project-ask) PATH PROPOSITION]")
  | Ok (json, [ "query"; path; source ]) -> run_request ~json path (Query source)
  | Ok (json, [ "ask"; path; source ]) -> run_request ~json path (Ask source)
  | Ok (json, [ "support"; path; source ]) -> run_request ~json path (Support source)
  | Ok (json,(("why" | "why-not") as command)::args) ->
      (match limit_option "--max-work" args with
       | limit,[path;source] ->
           (match why_request command limit source with
            | Ok request -> run_request ~json path request
            | Error message -> usage_failure ~json message)
       | _ -> usage_failure ~json ("expected "^command^" [--max-work N] FILE.tfl QUESTION-OR-JSON"))
  | Ok (json, [ "signed-ask"; path; source ]) ->
      run_request ~json path (Signed_ask source)
  | Ok (json, ("signed-find" :: args)) ->
      let run limit path source = match signed_find_request limit source with
        | Error message -> usage_failure ~json message
        | Ok request -> run_request ~json path request
      in
      (match args with
       | [ "--max-work"; limit; path; source ] -> run (Some limit) path source
       | [ path; source ] -> run None path source
       | _ -> usage_failure ~json "expected signed-find [--max-work N] FILE.tfl QUERY")
  | Ok (json, [ "signed-consistency"; path ]) ->
      run_request ~json path Signed_consistency
  | Ok (json, [ "signed-equivalence"; left; right ]) ->
      let operation = "signed-equivalence" in
      let status, human, fields =
        signed_equivalence left right |> safe_or_fail ~json ~operation ~input_label:"equivalence"
      in
      emit_result ~json operation status human fields
  | Ok (json, [ "describe"; path; source ]) -> run_request ~json path (Describe source)
  | Ok (json, [ "render"; proposition ]) -> run_render ~json proposition
  | Ok (json, []) -> usage_failure ~json "a command is required"
  | Ok (json, command :: _) ->
      usage_failure ~json (Printf.sprintf "invalid arguments for %S" command)

let main ~json arguments =
  let timeout_ms, arguments = match arguments with
    | "--timeout-ms" :: n :: rest when String.for_all (function '0'..'9' -> true | _ -> false) n ->
        Some (Option.value (int_of_string_opt n) ~default:0),rest
    | "--timeout-ms" :: _ -> Some 0,[]
    | _ -> None,arguments in
  match extract_json arguments with
  | Ok (json, ["repl";path]) -> run_repl ~timeout_ms ~json path
  | request ->
      controlled timeout_ms (fun () ->
          try dispatch ~initial_json:json request with Runtime_json.Output_limit ->
            emit_failure ~json "command" Command_status.Input_failure [output_failure ()])
      |> require_completion ~json "command"

let () =
  let arguments = Array.to_list Sys.argv |> List.tl in
  let json = List.mem "--json" arguments in
  let run () = try main ~json arguments with Runtime_json.Output_limit ->
    emit_failure ~json "command" Command_status.Input_failure [output_failure ()] in
  match Command_status.protect run with
  | Ok () -> ()
  | Error unexpected ->
      let diagnostic =
        unlocated_diagnostic ~class_name:"internal" ~message:unexpected.message
          ~source:"tfl"
      in
      emit_failure ~json "command" unexpected.status [ diagnostic ]
