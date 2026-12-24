type proposition = { tfl : string; canonical : string; english : string }
type term = { tfl : string; canonical : string; english : string }

type statement = {
  line : int;
  source : string;
  source_line : string;
  span : Source.span;
  proposition : proposition;
}

type occurrence = { id : int; text : string; span : Source.span }

type program = {
  compiled_props : Ast.prop list;
  compiled_statements : statement list;
  origins : occurrence list;
  named_objects : Object_catalog.entry list;
  symbols : Declarations.t;
  atomic : (Atomic.vocabulary, int) result;
}

type operation_method =
  | PZ
  | Derivation
  | Indirect
  | Numerical
  | Bounded_saturation
  | Refutation_search
  | DNF
  | Rewrite

type incompleteness =
  | Singleton_choices
  | Bounded_search
  | Numerical_rule_set
  | Bounded_term_saturation
  | Bounded_refutation
  | Numerical_consistency_unavailable
  | Bounded_rewrite

type completeness = { complete : bool; reason : incompleteness option }

type proof_line = {
  number : int;
  tfl : string;
  english : string;
  rule : string;
  parents : int list;
}

type proof = { lines : proof_line list; explanation : string option }

type cancellation = {
  particular : proposition;
  universals : (proposition * int) list;
}

type certificate = {
  point : string list;
  clash : (string * string) option;
  cancellation : cancellation option;
}

type numerical_decision = {
  valid : bool;
  sum : bool;
  particular : bool;
  level : bool;
  carried_level : int;
  conclusion_level : int;
  particular_premises : int;
  particular_conclusions : int;
}

type singleton_refutation = Decide.singleton_refutation =
  | Closed of int
  | Split of int * (int * singleton_refutation) list

type evidence =
  | Proof of proof
  | Closure_certificate of certificate
  | Singleton_refutation of singleton_refutation
  | Numerical_decision of numerical_decision
  | Rewrite_path of string list
  | Truth_table of { atoms : string list; rows : string list }

type query_verdict = Yes | No | Unknown
type query_support = { proposition : proposition; evidence : evidence list }

type query_result = {
  query : proposition;
  verdict : query_verdict;
  method_ : operation_method;
  completeness : completeness;
  support : query_support option;
}

type ask_result = {
  premises : occurrence list;
  goal : occurrence;
  vocabulary : Atomic.atom list;
  question : proposition;
  denial : proposition;
  answer : (Atomic.model, singleton_refutation) Answer_policy.answer;
  work : int;
}

let answer_schema = "logibra-answer-0.1"
let answer_profile = "atomic-0.1"

let answer_verdict_name = function
  | Answer_policy.Yes -> "yes"
  | Answer_policy.No -> "no"
  | Answer_policy.Open -> "open"
  | Answer_policy.Conflict -> "conflict"

type term_answer = { proposition : proposition; support : proof }

type term_result = {
  term : term;
  answers : term_answer list;
  method_ : operation_method;
  completeness : completeness;
}

type consistency_status = Consistent | Inconsistent | Undetermined

type consistency_result = {
  status : consistency_status;
  method_ : operation_method;
  completeness : completeness;
  evidence : evidence list;
}

type equivalence_result = {
  left : proposition;
  right : proposition;
  equivalent : bool;
  method_ : operation_method;
  completeness : completeness;
  evidence : evidence list;
}

let method_name = function
  | PZ -> "PZ"
  | Derivation -> "derivation"
  | Indirect -> "indirect"
  | Numerical -> "numerical"
  | Bounded_saturation -> "bounded-saturation"
  | Refutation_search -> "refutation-search"
  | DNF -> "dnf"
  | Rewrite -> "rewrite"

let incompleteness_name = function
  | Singleton_choices -> "singleton-choices"
  | Bounded_search -> "bounded-search"
  | Numerical_rule_set -> "numerical-rule-set"
  | Bounded_term_saturation -> "bounded-term-saturation"
  | Bounded_refutation -> "bounded-refutation"
  | Numerical_consistency_unavailable -> "numerical-consistency-unavailable"
  | Bounded_rewrite -> "bounded-rewrite"

let query_verdict_name = function
  | Yes -> "yes"
  | No -> "no"
  | Unknown -> "unknown"

let consistency_status_name = function
  | Consistent -> "consistent"
  | Inconsistent -> "inconsistent"
  | Undetermined -> "undetermined"

let complete = { complete = true; reason = None }
let incomplete reason = { complete = false; reason = Some reason }

let proposition_of_ast (p : Ast.prop) : proposition =
  {
    tfl = Notation.print_proposition p;
    canonical = Notation.print_proposition (Infer.canon_prop p);
    english = Render.read_prop p;
  }

let term_of_ast (t : Ast.term) : term =
  {
    tfl = Notation.print_term t;
    canonical = Notation.print_term (Infer.canon_term t);
    english = Render.read_term t;
  }

let proof_line_of_internal (line : Derive.line) : proof_line =
  {
    number = line.n;
    tfl = line.text;
    english =
      (match line.l_prop with
      | Some prop -> Render.read_prop prop
      | None -> "which is impossible");
    rule = line.rule;
    parents = line.parents;
  }

let proof_of_internal (proof : Derive.proof) : proof =
  {
    lines = List.map proof_line_of_internal proof.lines;
    explanation = Render.explain_proof proof;
  }

let cancellation_of_internal (c : Decide.cancellation) : cancellation =
  {
    particular = proposition_of_ast c.particular;
    universals =
      List.map
        (fun (prop, times) -> (proposition_of_ast prop, times))
        c.universals;
  }

let certificate_of_internal (c : Decide.certificate) : certificate =
  {
    point = c.point;
    clash = c.clash;
    cancellation = Option.map cancellation_of_internal c.cancellation;
  }

let numerical_of_internal (d : Decide.numerical_decision) : numerical_decision =
  {
    valid = d.n_valid;
    sum = d.sum;
    particular = d.n_particular;
    level = d.level_ok;
    carried_level = d.carried_level;
    conclusion_level = d.conclusion_level;
    particular_premises = d.particular_premises;
    particular_conclusions = d.particular_conclusions;
  }

let optional_evidence convert = function
  | None -> []
  | Some value -> [ convert value ]

let closure_evidence (c : Decide.certificate) =
  match c.branches with
  | Some tree -> Singleton_refutation tree
  | None -> Closure_certificate (certificate_of_internal c)

let evidence_of_decision (result : Decide.result) : evidence list =
  optional_evidence closure_evidence result.certificate
  @ optional_evidence
      (fun proof -> Proof (proof_of_internal proof))
      result.proof
  @ optional_evidence
      (fun decision -> Numerical_decision (numerical_of_internal decision))
      result.decision

let failure_for_program_error (error : Program.program_error) =
  let where = Printf.sprintf "line %d" error.err_line in
  {
    Safe.kind =
      (match error.err_kind with
      | Program.Program_lexical -> Safe.Lexical
      | Program.Program_syntactic -> Safe.Syntactic);
    message = error.err_message;
    pos = Some error.err_pos;
    end_pos = Some error.err_end_pos;
    where = Some where;
    span = Some error.err_span;
    source_line = Some error.err_source_line;
  }

let validation_failure (entry : Program.program_entry) =
  match
    Safe.guard ~where:(Printf.sprintf "line %d" entry.line) (fun () ->
        Infer.validate_prop entry.prop)
  with
  | Ok () -> None
  | Error ({ kind = Safe.Internal; _ } as failure) -> Some (entry.line, failure)
  | Error failure ->
      Some
        ( entry.line,
          {
            failure with
            span = Some entry.span;
            source_line = Some entry.source_line;
          } )

let merge_failures left right =
  let rec merge acc left right =
    match (left, right) with
    | [], remaining | remaining, [] -> List.rev_append acc remaining
    | ( ((left_line, _) as left_failure) :: left_rest,
        ((right_line, _) as right_failure) :: right_rest ) ->
        if left_line <= right_line then
          merge (left_failure :: acc) left_rest right
        else merge (right_failure :: acc) left right_rest
  in
  merge [] left right

let statement_of_entry (entry : Program.program_entry) : statement =
  {
    line = entry.line;
    source = entry.text;
    source_line = entry.source_line;
    span = entry.span;
    proposition = proposition_of_ast entry.prop;
  }

let program_of_entries entries catalog symbols =
  let compiled_statements = List.map statement_of_entry entries in
  let compiled_props =
    List.map (fun (entry : Program.program_entry) -> entry.prop) entries
  in
  let origins =
    List.mapi
      (fun i (s : statement) -> { id = i + 1; text = s.source; span = s.span })
      compiled_statements
  in
  { compiled_props; compiled_statements; origins; atomic = Atomic.vocabulary compiled_props;
    named_objects = Object_catalog.entries catalog; symbols }

let compile_inner source =
  match Declarations.parse_program source with
  | Error failure -> Error [ failure ]
  | Ok (parsed, catalog, symbols, declaration_failures) -> (
      let parse_failures =
        List.map
          (fun (error : Program.program_error) ->
            (error.err_line, failure_for_program_error error))
          parsed.errors
      in
      let validation_failures =
        List.filter_map validation_failure parsed.propositions
      in
      let failures =
        merge_failures (merge_failures parse_failures declaration_failures) validation_failures
      in
      if failures <> [] then Error (List.map snd failures)
      else
        match
          Safe.guard ~where:"program" (fun () ->
              program_of_entries parsed.propositions catalog symbols)
        with
        | Ok program -> Ok program
        | Error failure -> Error [ failure ])

let compile source =
  match compile_inner source with
  | result -> result
  | exception error -> Error [ Safe.unexpected ~where:"program" error ]

let statements program = program.compiled_statements
let premises program = List.combine program.origins program.compiled_props
let named_objects program = program.named_objects
let declarations program = Declarations.entries program.symbols

let guard_input ~where ~source ~range run =
  match Safe.guard ~where run with
  | Error ({ kind = Safe.Internal; _ } as failure) -> Error failure
  | Error failure -> Error (Safe.locate source range failure)
  | Ok result -> Ok result

let with_located_input ~where ~source parser check run =
  match parser ?where:(Some where) source with
  | Error failure -> Error failure
  | Ok located ->
      let range = located.Source.range in
      guard_input ~where ~source ~range (fun () ->
          match check located.value with
          | None -> Ok (run located.value)
          | Some message ->
              Error (Safe.locate source range
                       { Safe.kind = Name_resolution; message; where = Some where;
                         pos = None; end_pos = None; span = None; source_line = None }))
      |> Result.join

let method_of_decision = function
  | Decide.PZ -> PZ
  | Decide.Derivation -> Derivation
  | Decide.Indirect -> Indirect
  | Decide.Numerical -> Numerical

let query_method compiled_props proposition (result : Program.prop_query) =
  match result.support with
  | Some support -> method_of_decision support.meth
  | None ->
      if List.exists Decide.has_level (proposition :: compiled_props) then
        Numerical
      else if
        Decide.is_atomic_categorical
          (Infer.contradictory proposition :: compiled_props)
      then PZ
      else Derivation

let query_completeness = function
  | PZ -> complete
  | Numerical -> incomplete Numerical_rule_set
  | Derivation | Indirect -> incomplete Bounded_search
  | Bounded_saturation | Refutation_search | DNF | Rewrite -> assert false

let query_verdict_of_internal = function
  | Program.Q_yes -> Yes
  | Program.Q_no -> No
  | Program.Q_unknown -> Unknown

let query_support_of_decision proposition verdict decision : query_support =
  let supported =
    match verdict with
    | Yes -> proposition
    | No -> Infer.contradictory proposition
    | Unknown -> assert false
  in
  {
    proposition = proposition_of_ast supported;
    evidence = evidence_of_decision decision;
  }

let query program source =
  with_located_input ~where:"query" ~source Safe.parse_located
    (Declarations.check_prop program.symbols) (fun proposition ->
      let result = Program.query_prop program.compiled_props proposition in
      let method_ = query_method program.compiled_props proposition result in
      let verdict = query_verdict_of_internal result.q_verdict in
      let support =
        Option.map
          (query_support_of_decision proposition verdict)
          result.support
      in
      {
        query = proposition_of_ast proposition;
        verdict;
        method_;
        completeness = query_completeness method_;
        support;
      })

let outside_premise program index message =
  let s = List.nth program.compiled_statements index in
  Error
    { Safe.kind = Outside_fragment; message; pos = None; end_pos = None;
      where = Some (Printf.sprintf "line %d" s.line);
      span = Some s.span; source_line = Some s.source_line }

let missing_atom ~where ~source range (name, singular) =
  let atom = Notation.print_term (Ast.Atom { name; singular }) in
  let message = "Atom " ^ atom ^ " is absent from the compiled program" in
  Error (Safe.locate source range
           { Safe.kind = Name_resolution; message; where = Some where;
             pos = None; end_pos = None; span = None; source_line = None })

let reserve_sources budget origins (vocabulary : Atomic.vocabulary) =
  List.iter
    (fun (name, _) ->
      Derive.consume_work budget (64 + (6 * String.length name)))
    vocabulary.atoms;
  List.iter
    (fun origin ->
      Derive.consume_work budget (256 + (6 * String.length origin.text)))
    origins

let prepare_ask ~max_work program source =
  let ( let* ) = Result.bind in
  let where = "query" in
  let* located = Safe.parse_located ~where source in
  let query = located.value in
  let protect run = guard_input ~where ~source ~range:located.range run in
  let* vocabulary =
    match program.atomic with
    | Ok vocabulary -> Ok vocabulary
    | Error index -> outside_premise program index Atomic.unsupported
  in
  let* missing = protect (fun () -> Atomic.unknown vocabulary query) in
  match missing with
  | Some key -> missing_atom ~where ~source located.range key
  | None when max_work < 1 ->
      Error (Safe.resource_failure ~where "No work available for the checked query")
  | None ->
      let limit = min max_work Derive.default_max_work in
      let budget = Derive.create_work_budget ~limit () in
      protect (fun () ->
          (* Reserve the views, dictionary and each source occurrence once.
             A proof branch only needs its point numbers. *)
          Derive.consume_work budget (2048 + (64 * String.length source));
          reserve_sources budget program.origins vocabulary;
          let goal = { id = 0; text = source; span = Source.span_of_range source located.range } in
          (budget, vocabulary, located, goal))

let ask ?(max_work = Derive.default_max_work) program source =
  let ( let* ) = Result.bind in
  let* budget, vocabulary, located, goal = prepare_ask ~max_work program source in
  let query = located.value in
  let protect run = guard_input ~where:"query" ~source ~range:located.range run in
  let* denial =
    protect (fun () ->
        let denial = Infer.contradictory query in
        if Atomic.unknown vocabulary denial <> None then
          failwith "Atomic denial introduced an atom";
        denial)
  in
  let* answer =
    Answer_policy.decide (fun obligation ->
        protect (fun () ->
            Atomic.check budget vocabulary program.compiled_props query denial obligation))
  in
  protect (fun () ->
      { premises = program.origins; goal; vocabulary = vocabulary.atoms;
        question = proposition_of_ast query; denial = proposition_of_ast denial;
        answer; work = budget.limit - budget.remaining })

let verify_answer ?(max_work = Derive.default_max_work) program source result =
  let ( let* ) = Result.bind in
  let* budget, vocabulary, located, goal = prepare_ask ~max_work program source in
  guard_input ~where:"query" ~source ~range:located.range (fun () ->
      let query = located.value in
      let flip (s : Ast.signed_term) = { s with sign = Infer.flip_sign s.sign } in
      let denial =
        Infer.canon_prop
          { subject = flip query.subject; predicate = flip query.predicate }
      in
      result.premises = program.origins && result.goal = goal
      && result.vocabulary = vocabulary.atoms
      && result.question = proposition_of_ast query
      && result.denial = proposition_of_ast denial
      && result.work > 0 && result.work <= Derive.default_max_work
      && Atomic_replay.verify budget vocabulary program.compiled_props query denial result.answer)

let term_answer_of_internal (answer : Program.term_answer) : term_answer =
  {
    proposition = proposition_of_ast answer.answer_prop;
    support = proof_of_internal answer.answer_proof;
  }

let describe program source =
  with_located_input ~where:"term" ~source Safe.parse_term_located
    (Declarations.check_term program.symbols) (fun term ->
      let answers =
        Program.query_term_detailed program.compiled_props term
        |> List.map term_answer_of_internal
      in
      {
        term = term_of_ast term;
        answers;
        method_ = Bounded_saturation;
        completeness = incomplete Bounded_term_saturation;
      })

let consistency_status_of_internal (result : Program.consistency) =
  if not result.consistent then Inconsistent
  else if result.complete then Consistent
  else Undetermined

let consistency_profile (result : Program.consistency) =
  if result.numerical then
    (Numerical, incomplete Numerical_consistency_unavailable)
  else if result.complete then (PZ, complete)
  else (Refutation_search, incomplete Bounded_refutation)

let consistency_evidence (result : Program.consistency) =
  optional_evidence closure_evidence result.certificate
  @ optional_evidence
      (fun proof -> Proof (proof_of_internal proof))
      result.c_proof

let check_consistency program =
  Safe.guard ~where:"program" (fun () ->
      let result = Program.check_program_consistency program.compiled_props in
      let method_, completeness = consistency_profile result in
      {
        status = consistency_status_of_internal result;
        method_;
        completeness;
        evidence = consistency_evidence result;
      })

let equivalence_profile (result : Program.equivalence_decision) =
  if result.e_method = "dnf" then
    ( DNF,
      complete,
      [
        Truth_table
          {
            atoms = Option.value ~default:[] result.atoms;
            rows = Option.value ~default:[] result.dnf;
          };
      ] )
  else
    ( Rewrite,
      incomplete Bounded_rewrite,
      optional_evidence (fun path -> Rewrite_path path) result.e_path )

let equivalent ~left ~right =
  match Safe.parse_located ~where:"left" left with
  | Error failure -> Error failure
  | Ok left_located -> (
      let left_prop = left_located.value in
      match Safe.parse_located ~where:"right" right with
      | Error failure -> Error failure
      | Ok right_located -> (
          let right_prop = right_located.value in
          match
            guard_input ~where:"left" ~source:left ~range:left_located.range
              (fun () -> Infer.validate_prop left_prop)
          with
          | Error failure -> Error failure
          | Ok () -> (
              match
                guard_input ~where:"right" ~source:right
                  ~range:right_located.range (fun () ->
                    Infer.validate_prop right_prop)
              with
              | Error failure -> Error failure
              | Ok () ->
                  Safe.guard ~where:"equivalence" (fun () ->
                      let result =
                        Program.decide_equivalence left_prop right_prop
                      in
                      let method_, completeness, evidence =
                        equivalence_profile result
                      in
                      {
                        left = proposition_of_ast left_prop;
                        right = proposition_of_ast right_prop;
                        equivalent = result.equivalent;
                        method_;
                        completeness;
                        evidence;
                      }))))

module Signed = struct
  type 'a report = {
    profile : string;
    inputs : occurrence list;
    vocabulary : Atomic.atom list;
    result : 'a;
    work : int;
  }

  type question = {
    goal : occurrence;
    question : proposition;
    denial : proposition;
    answer : Signed_terms.answer;
  }

  type comparison = { forward : Signed_terms.check; reverse : Signed_terms.check }

  let ( let* ) = Result.bind
  let ceiling = Derive.default_max_work

  let budget where max_work =
    if max_work < 1 then Error (Safe.resource_failure ~where "No work available")
    else Ok (Derive.create_work_budget ~limit:(min max_work ceiling) ())

  (* The producer and verifier share source preparation. Only the producer
     invokes the search closure. Both check evidence on the source trees. *)
  let issue (b : Derive.work_budget) inputs vocabulary search verify =
    let result = search () in
    if not (verify result) then failwith "Invalid signed-term evidence";
    { profile = Signed_terms.profile; inputs; vocabulary = vocabulary.Atomic.atoms;
      result; work = b.limit - b.remaining }

  let replay report _ inputs vocabulary _search verify =
    report.profile = Signed_terms.profile && report.inputs = inputs
    && report.vocabulary = vocabulary.Atomic.atoms
    && report.work > 0 && report.work <= ceiling && verify report.result

  let prepare b program =
    let* compiled =
      Safe.guard ~where:"program" (fun () ->
          Signed_terms.compile b program.compiled_props)
    in
    match compiled with
    | Error index -> outside_premise program index Signed_terms.unsupported
    | Ok k ->
        let v = Signed_terms.vocabulary k in
        Safe.guard ~where:"program" (fun () ->
            reserve_sources b program.origins v;
            (k, v))

  let prepare_find b program source =
    let* parsed = Named_query.parse source in
    let* k, vocabulary = prepare b program in
    let* template = Named_query.resolve vocabulary parsed in
    Ok (template, k, vocabulary)

  let parse_find program source =
    let* template, _, _ = prepare_find (Derive.create_work_budget ()) program source in
    Ok template

  let parse where id source =
    let* located = Safe.parse_located ~where source in
    guard_input ~where ~source ~range:located.range (fun () ->
        Infer.validate_prop located.value;
        Signed_terms.validate located.value;
        let span = Source.span_of_range source located.range in
        (located, { id; text = source; span }))

  let question max_work program source finish =
    let where = "query" in
    let* located, goal = parse where 0 source in
    let query = located.value in
    let* b = budget where max_work in
    let* k, v = prepare b program in
    let protect run = guard_input ~where ~source ~range:located.range run in
    let* unknown = protect (fun () -> Signed_terms.unknown k query) in
    match unknown with
    | Some key -> missing_atom ~where ~source located.range key
    | None ->
        protect (fun () ->
            Derive.consume_work b (2048 + (64 * String.length source) + Derive.prop_work query);
            let question = proposition_of_ast query in
            let denial = proposition_of_ast (Infer.contradictory query) in
            let search () = { goal; question; denial; answer = Signed_terms.ask b k query } in
            let verify r =
              r.goal = goal && r.question = question && r.denial = denial
              && Signed_replay.answer b v program.compiled_props query r.answer
            in
            finish query b program.origins v search verify)

  let check_prepared b program k v finish =
    Safe.guard ~where:"consistency" (fun () ->
        Derive.consume_work b 2048;
        finish b program.origins v
          (fun () -> Signed_terms.consistency b k)
          (Signed_replay.check b v program.compiled_props None))

  let check_program max_work program finish =
    let* b = budget "consistency" max_work in
    let* k, v = prepare b program in
    check_prepared b program k v finish

  let compare_inputs max_work left right finish =
    let where = "equivalence" in
    let* lhs, a = parse "left" 1 left in
    let* rhs, b = parse "right" 2 right in
    let* work = budget where max_work in
    Safe.guard ~where (fun () ->
        Derive.consume_work work 2048;
        let l = lhs.value and r = rhs.value in
        let v, directions = Signed_terms.prepare_disagreement work l r in
        let inputs = [ a; b ] in
        reserve_sources work inputs v;
        let search () =
          let forward, reverse = directions () in
          { forward; reverse }
        in
        let verify result =
          Signed_replay.check work v [ l ] (Some (r, false)) result.forward
          && Signed_replay.check work v [ r ] (Some (l, false)) result.reverse
        in
        finish work inputs v search verify)

  let is_equivalent = function
    | { forward = Closed _; reverse = Closed _ } -> true
    | _ -> false

  let ask ?(max_work = ceiling) program source =
    question max_work program source (fun _ -> issue)
  let verify_answer ?(max_work = ceiling) program source report =
    question max_work program source (fun _ -> replay report)

  type binding = { candidate : Object_catalog.entry; evidence : question report }
  type stop = Work_limit | Ground_size
  type coverage =
    | Complete
    | Partial of { reason : stop; unchecked : Object_catalog.entry list }
  type bindings = {
    template : Named_query.t;
    base : Signed_terms.check report;
    rows : binding list;
    coverage : coverage;
    limit : int;
    spent : int;
  }

  (* Reserve the variable, source and one key and source reference per
     candidate, including the unchecked suffix. The output never copies
     a candidate's entire mention list. *)
  let reserve_find b (t : Named_query.t) catalog =
    Safe.guard ~where:"query" (fun () ->
        Derive.consume_work b
          (1024 + (16 * String.length t.source) + Derive.term_work t.predicate.term);
        List.iter (fun (entry : Object_catalog.entry) ->
            Derive.consume_work b (512 + (6 * String.length (fst entry.key)))) catalog;
        Notation.print_signed_term t.predicate)

  let ground_claim b predicate (name, singular) =
    Safe.guard ~where:"query" (fun () ->
        Derive.consume_work b (128 + String.length name + String.length predicate);
        let subject = Notation.print_term (Ast.Atom { name; singular }) in
        if String.length "±" + String.length subject + String.length predicate >
           Safe.max_source_bytes then None
        else Some ("±" ^ subject ^ predicate))

  (* Give the ordinary ground operation exactly the balance. Its work
     includes source evidence and replay. Only a finished check earns a row. *)
  let check_candidate b program predicate (candidate : Object_catalog.entry) =
    let* claim = ground_claim b predicate candidate.key in
    match claim with
    | None -> Ok None
    | Some text ->
        let* evidence = ask ~max_work:b.remaining program text in
        Derive.consume_work b evidence.work;
        Ok (Some { candidate; evidence })

  let find ?(max_work = ceiling) program source =
    let* b = budget "query" max_work in
    let* template, k, v = prepare_find b program source in
    let before = b.remaining in
    let* predicate = reserve_find b template program.named_objects in
    let reservation = before - b.remaining in
    let* base = check_prepared b program k v issue in
    (* The base report quotes just the cost of the ordinary consistency
       operation. The enclosing request also pays for the reservation. *)
    let base = { base with work = base.work - reservation } in
    let finish rev_rows coverage =
      Ok { template; base; rows = List.rev rev_rows; coverage;
           limit = b.limit; spent = b.limit - b.remaining }
    in
    let rec visit rev_rows = function
      | [] -> finish rev_rows Complete
      | candidate :: rest as unchecked ->
          let stop reason = finish rev_rows (Partial { reason; unchecked }) in
          match check_candidate b program predicate candidate with
          | Error { kind = Resource_limit; _ } ->
              b.remaining <- 0;
              stop Work_limit
          | Error _ as failure -> failure
          | Ok None -> stop Ground_size
          | Ok (Some row) -> visit (row :: rev_rows) rest
    in
    visit [] program.named_objects

  let parse_derivation b steps =
    let rec loop n remaining acc = function
      | [] -> Ok (List.rev acc)
      | (rule, text) :: rest ->
          let where = Printf.sprintf "derivation line %d" n in
          if n > Safe.max_program_propositions then
            Error (Safe.resource_failure ~where "Derivation exceeds the program entry limit")
          else if String.length text > remaining then
            Error (Safe.resource_failure ~where "Derivation exceeds the program byte limit")
          else
            let* () =
              Safe.guard ~where (fun () -> Derive.consume_work b (64 + String.length text))
            in
            let* located, _ = parse where n text in
            loop (n + 1) (remaining - String.length text)
              ((rule, located.value) :: acc) rest
    in
    loop 1 Safe.max_program_bytes [] steps

  let verify_derivation ?(max_work = ceiling) program source report steps =
    let* ready =
      question max_work program source (fun query b inputs v search verify ->
          if Answer_policy.verdict report.result.answer = Yes &&
             replay report b inputs v search verify
          then Some (b, query)
          else None)
    in
    match ready with
    | None -> Ok false
    | Some (b, query) ->
        let* lines = parse_derivation b steps in
        Safe.guard ~where:"derivation" (fun () ->
            Signed_derivation.verify b program.compiled_props query lines)

  let consistency ?(max_work = ceiling) program = check_program max_work program issue
  let verify_consistency ?(max_work = ceiling) program report =
    check_program max_work program (replay report)
  let equivalent ?(max_work = ceiling) ~left ~right () =
    compare_inputs max_work left right issue
  let verify_equivalence ?(max_work = ceiling) ~left ~right report =
    compare_inputs max_work left right (replay report)
end

module Ground = struct
  module G = Ground_terms
  let ( let* ) = Result.bind
  type 'a report = {
    profile : string;
    inputs : occurrence list;
    declarations : Declarations.declaration list;
    vocabulary : Atomic.atom list;
    relations : Ground_terms.relation list;
    occurrences : Ground_source.t list;
    result : 'a;
    work : int;
  }

  type question = {
    goal : occurrence;
    question : string;
    denial : string;
    answer : Ground_terms.answer;
  }

  let locate b (source:occurrence) = function
    | G.Unary _ -> None
    | G.Tuple t ->
        Some (Ground_source.locate b ~id:source.id ~text:source.text ~span:source.span t)

  let declarations_for b program =
    let rec collect set = function
      | [] -> Ok set
      | (d:Declarations.declaration)::rest ->
          let* () = Safe.guard ~where:"program" (fun () ->
              Derive.consume_work b (512 + 12 * String.length d.text)) in
          match d.kind with
          | Relation arity ->
              let name = fst d.key in
              if G.plain_base name then collect (G.Relations.add (name,arity) set) rest
              else Error { Safe.kind = Outside_fragment;
                           message = "Expected an unindexed relation base";
                           where = Some (Printf.sprintf "line %d" d.name_span.start_pos.line);
                           pos=None; end_pos=None; span=Some d.name_span; source_line=Some d.text }
          | Object | Term -> collect set rest
    in collect G.Relations.empty (declarations program)

  let prepare b program =
    let* declared = declarations_for b program in
    let* claims =
      Safe.guard ~where:"program" (fun () ->
          let rec read i rev = function
            | [] -> Ok (List.rev rev)
            | p::rest ->
                Derive.consume_work b (64 + Derive.prop_work p);
                match G.classify p with
                | claim -> read (i+1) (claim::rev) rest
                | exception Infer.Engine_error _ -> outside_premise program i G.unsupported
          in read 0 [] program.compiled_props)
      |> Result.join in
    Safe.guard ~where:"program" (fun () ->
        let k = G.compile ~declared b claims in
        reserve_sources b program.origins (G.vocabulary k);
        let occurrences = List.map2 (locate b) program.origins claims |> List.filter_map Fun.id in
        k, occurrences)

  let issue (b:Derive.work_budget) program k occurrences search verify =
    let result = search () in
    if not (verify result) then failwith "Invalid ground evidence";
    {profile=G.profile; inputs=program.origins; declarations=declarations program;
     vocabulary=(G.vocabulary k).atoms; relations=G.Relations.elements (G.relations k);
     occurrences; result; work=b.limit-b.remaining}

  let verify report _ program k occurrences _search check =
    report.profile = G.profile && report.work > 0 && report.work <= Signed.ceiling
    && report.inputs = program.origins && report.declarations = declarations program
    && report.vocabulary = (G.vocabulary k).atoms
    && report.relations = G.Relations.elements (G.relations k)
    && report.occurrences = occurrences && check report.result

  let consistency_with max_work program finish =
    let* b = Signed.budget "program" max_work in
    let* k, occurrences = prepare b program in
    Safe.guard ~where:"program" (fun () ->
        finish b program k occurrences
          (fun () -> G.consistency b k) (G.verify_consistency b k))

  let consistency ?(max_work=Signed.ceiling) program =
    consistency_with max_work program issue
  let verify_consistency ?(max_work=Signed.ceiling) program report =
    consistency_with max_work program (verify report)

  let unresolved source range message = Error (Safe.locate source range
      { Safe.kind = Name_resolution; message; where=Some "query";
        pos=None; end_pos=None; span=None; source_line=None })

  let read_question b program source =
    let where = "query" in
    let* located = Safe.parse_located ~where source in
    let range = located.range and p = located.value in
    let* () = match Declarations.check_prop program.symbols p with
      | None -> Ok () | Some message -> unresolved source range message in
    guard_input ~where ~source ~range (fun () ->
        Derive.consume_work b (1024 + 32 * String.length source + Derive.prop_work p);
        Infer.validate_prop p; range,p,G.classify p)

  let resolve source range k q =
    if G.known k q then Ok q
    else unresolved source range "Unknown name or relation in ground question"

  let checked_claim b program k source =
    let* range,_,q = read_question b program source in
    resolve source range k q

  let question_with max_work program source finish =
    let where = "query" in
    let* b = Signed.budget where max_work in
    let* range,p,q = read_question b program source in
    let* k, occurrences = prepare b program in
    let* q = resolve source range k q in
    guard_input ~where ~source ~range (fun () ->
        let goal = {id=0;text=source;span=Source.span_of_range source range} in
        let occurrences = occurrences @ Option.to_list (locate b goal q) in
        let question = Notation.print_proposition p in
        let flip (s:Ast.signed_term) = {s with sign=Infer.flip_sign s.sign} in
        let denial = Notation.print_proposition
            {subject=flip p.subject;predicate=flip p.predicate} in
        let search () = {goal;question;denial;answer=G.ask b k q} in
        let check r =
          r.goal = goal && r.question = question && r.denial = denial && G.replay b k q r.answer
        in finish b program k occurrences search check)

  let ask ?(max_work=Signed.ceiling) program source =
    question_with max_work program source issue
  let verify_answer ?(max_work=Signed.ceiling) program source report =
    question_with max_work program source (verify report)

  type assignment = (string * Object_catalog.entry) list
  type row = { binding : assignment; evidence : question report }
  type coverage = Complete | Partial of { next : int; reason : Signed.stop }
  type bindings = {
    template : Relation_query.t;
    catalog : Object_catalog.entry list;
    base : Ground_terms.check report;
    rows : row list;
    total : int;
    coverage : coverage;
    limit : int;
    spent : int;
  }

  let check_ground (b:Derive.work_budget) program render =
    let* text = Safe.guard ~where:"query" render in
    if String.length text > Safe.max_source_bytes then Ok None
    else
      let* evidence = ask ~max_work:b.remaining program text in
      Derive.consume_work b evidence.work;
      Ok (Some evidence)

  let scan (b:Derive.work_budget) program k occurrences ~preparation variables inspect =
    let catalog = program.named_objects in
    let* total, assignment = Binding_space.product ~where:"query" catalog variables in
    let* base = Safe.guard ~where:"program" (fun () ->
        issue b program k occurrences (fun () -> G.consistency b k) (G.verify_consistency b k)) in
    let base = {base with work=base.work-preparation} in
    let* () = Safe.guard ~where:"query" (fun () ->
        List.iter (fun (e:Object_catalog.entry) ->
            Derive.consume_work b (512 + 6 * String.length (fst e.key)
                                  + 128 * List.length e.later)) catalog) in
    let finish rows coverage = Ok (base,total,List.rev rows,coverage) in
    let rec enumerate index rows =
      if index = total then finish rows Complete
      else match inspect (assignment index) with
        | Error {Safe.kind=Resource_limit;_} ->
            b.remaining <- 0;
            finish rows (Partial {next=index;reason=Signed.Work_limit})
        | Error failure -> Error failure
        | Ok None -> finish rows (Partial {next=index;reason=Signed.Ground_size})
        | Ok (Some row) -> enumerate (index+1) (row::rows)
    in enumerate 0 []

  let find ?(max_work=Signed.ceiling) program source =
    let* b = Signed.budget "query" max_work in
    let* k, occurrences = prepare b program in
    let* template = Relation_query.parse k source in
    let preparation = 1024 + 16 * String.length source in
    let* () = Safe.guard ~where:"query" (fun () -> Derive.consume_work b preparation) in
    let inspect binding =
      let* result = check_ground b program (fun () -> Relation_query.ground b template binding) in
      Ok (Option.map (fun evidence -> {binding;evidence}) result)
    in
    let* base,total,rows,coverage =
      scan b program k occurrences ~preparation template.variables inspect in
    Ok {template;catalog=program.named_objects;base;rows;total;coverage;
        limit=b.limit;spent=b.limit-b.remaining}

  type condition = Query_plan.condition =
    | Class of string
    | Relation of string
    | Equal of string * string
    | Different of string * string
  type combined = {
    assignment : assignment;
    verdict : Answer_policy.verdict;
    checks : question report list;
  }
  type joined = {
    conditions : condition list;
    variables : string list;
    catalog : Object_catalog.entry list;
    base : Ground_terms.check report;
    rows : combined list;
    total : int;
    coverage : coverage;
    limit : int;
    spent : int;
  }

  let check_conditions b program tests assignment =
    let rec visit verdict acc = function
      | [] -> Ok (Some {assignment;verdict;checks=List.rev acc})
      | test::rest ->
          let* result = check_ground b program (fun () -> Query_plan.ground b assignment test) in
          match result with
          | None -> Ok None
          | Some report ->
              let next = Answer_policy.verdict report.result.answer in
              visit (Query_plan.combine verdict next) (report::acc) rest
    in visit Answer_policy.Yes [] tests

  type selection = {
    columns : string list;
    checked : joined;
    groups : Projection.group list;
    conflicts : int list;
    inconsistent : bool;
  }

  let join_with max_work program conditions projection =
    let* b = Signed.budget "query" max_work in
    let* k, occurrences = prepare b program in
    let before = b.remaining in
    let* variables, tests = Query_plan.compile b k conditions in
    let* positions = match projection with
      | None -> Ok []
      | Some columns -> Projection.columns b variables columns in
    let preparation = before - b.remaining in
    let inspect assignment =
      let* () = match projection with
        | None -> Ok ()
        | Some _ -> Safe.guard ~where:"projection" (fun () ->
              Projection.reserve b positions assignment) in
      check_conditions b program tests assignment
    in
    let* base,total,rows,coverage =
      scan b program k occurrences ~preparation variables inspect in
    Ok ({conditions;variables;catalog=program.named_objects;base;rows;total;coverage;
         limit=b.limit;spent=b.limit-b.remaining},positions)

  let join ?(max_work=Signed.ceiling) program conditions =
    Result.map fst (join_with max_work program conditions None)

  let select ?(max_work=Signed.ceiling) program conditions ~columns =
    let* checked, positions = join_with max_work program conditions (Some columns) in
    Safe.guard ~where:"projection" (fun () ->
        let groups,conflicts = Projection.collect positions
            (List.map (fun row -> row.assignment,row.verdict) checked.rows) in
        let inconsistent = match checked.base.result with
          | Answer_policy.Model _ -> false | Closed _ -> true in
        {columns;checked;groups;conflicts;inconsistent})
end
