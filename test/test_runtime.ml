open Harness
open Tfl.Runtime

let compile_ok source =
  match compile source with
  | Ok program -> program
  | Error failures ->
      failwith
        (String.concat "; "
           (List.map
              (fun (failure : Tfl.Safe.failure) -> failure.message)
              failures))

let has_evidence predicate evidence = List.exists predicate evidence

let catalog_tests () =
  let open Tfl.Object_catalog in
  let keys k = List.map (fun entry -> entry.key) (named_objects k) in
  let objects text = keys (compile_ok text) in
  test "the catalog follows written order and preserves every token span"
    (fun () ->
      let source =
        "-- 漢😀\r\n  ±\"Zoë😀\"*+(+Reader−x′) -- a*\r\n±x'+(\"R\"*±\"Zoë😀\"*±Y*)"
      in
      let snapshot k =
        let location m =
          let a = m.span.start_pos and b = m.span.end_pos in
          check (a.line = b.line) "multi-line name";
          (m.statement_id, a.line, a.column, b.column, a.codepoint_offset, b.codepoint_offset)
        in
        List.map (fun e -> (e.key, location e.first, List.map location e.later))
          (named_objects k)
      in
      let expected =
        [ ("Zoë😀", true), (1,2,4,11,10,17), [ 2,3,11,18,48,55 ];
          ("x'", false), (1,2,21,23,27,29), [ 2,3,2,4,39,41 ];
          ("Y", true), (2,3,19,21,56,58), [] ]
      in
      check (snapshot (compile_ok source) = expected) "wrong token range or statement");
  test "name identity uses spelling after lexing and the independent star flag"
    (fun () ->
      let k =
        compile_ok
          "±Ada*+Reader\n±\"Ada\"*+Reader\n±ada*+A\n+\"Ada*\"+A\n±\"Ada*\"*+A\n\
           ±n′+P\n±n'+P\n±\"n'\"+P\n±n″+P\n±n\"+P\n±n''+P\n±n'*+P\n\
           +\"n′\"+P\n+n'X+P\n±\"two--words\"*+P -- other*"
      in
      let by_id m = m.statement_id in
      let mentions =
        List.map (fun e -> (e.key, List.map by_id (e.first :: e.later))) (named_objects k)
      in
      check (mentions =
             [ ("Ada", true), [1;2]; ("ada", true), [3]; ("Ada*", true), [5];
               ("n'", false), [6;7;8]; ("n''", false), [9;10;11];
               ("n'", true), [12]; ("two--words", true), [15] ])
        "misclassified quotes, primes, comments or case";
      check (objects "±Z*+A*\n±A*+Z*\n±Z*+Z*" = [ "Z", true; "A", true ])
        "aliases were sorted or collapsed";
      check (objects "+A+B\n+Reader+Staff\n−X+Y" = []) "invented a name");
  test "use object positions before normalization, skipping relation heads and statement symbols"
    (fun () ->
      check
        (objects
           "±a*+((R*±x*)±b*)\n+A+[±n'+B]\n+A+[p*]\n+X+(+A−a*)\n+A^1+b*\n\
            −(+X−X)+(−((c*)))\n±d*+(R'−(Q*±e*))\n±f*+((+g*−h*)±i*)"
         = [ "a", true; "b", true; "n'", false; "c", true; "d", true;
             "e", true; "f", true; "i", true ])
        "role or grouping error";
      let k = compile_ok "±Z*+(R*±R*±Z*)\n±Z*+R*" in
      match named_objects k with
      | [ z; r ] ->
          let columns e =
            List.map (fun m -> m.span.start_pos.column) (e.first :: e.later)
          in
          check (columns z = [ 2; 12; 2 ] && columns r = [ 9; 5 ])
            "a repeated token was matched by substring"
      | _ -> failwith "expected two entries");
  test "only program names survive compilation and later requests"
    (fun () ->
      let source = "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff" in
      let k = compile_ok source in
      let original = named_objects k in
      let expected = [ "Ada", true; "Ben", true; "Cal", true ] in
      check (keys k = expected) "wrong catalog before query";
      let verdict q =
        let answer = Signed.ask k q |> Result.get_ok in
        Tfl.Answer_policy.verdict answer.result.answer
      in
      check (verdict "±Ada*+Reader" = Yes && verdict "±Ben*+Reader" = No
             && verdict "±Cal*+Reader" = Open) "wrong reader classification";
      (match Signed.ask k "±New*+Reader" with
       | Error { kind = Tfl.Safe.Name_resolution; _ } -> ()
       | _ -> failwith "unknown individual was treated as a negative fact");
      ignore (query k "±New*+Reader");
      check (named_objects k = original && keys (compile_ok source) = expected)
        "request changed the candidates";
      check (objects "+Reader+Staff\n-- ±Ada*+Reader" = []) "retained names from an earlier compile");
  test "the program limit includes 1024 statements with distinct names" (fun () ->
      let source =
        List.init 1024 (fun n -> Printf.sprintf "±z%d*+X" n) |> String.concat "\n"
      in
      let k = compile_ok source in
      List.iteri (fun i e ->
          check (e.key = ("z" ^ string_of_int i, true) && e.first.statement_id = i+1
                 && e.later = []) "unstable index") (named_objects k);
      check (List.length (named_objects k) = 1024) "lost a named object";
      match compile (source ^ "\n±Another*+X") with
      | Error [ { kind = Tfl.Safe.Resource_limit; _ } ] -> ()
      | _ -> failwith "oversized program published a catalog")

let () =
  catalog_tests ();
  test "compile accepts only a complete program and returns stable views"
    (fun () ->
      let program =
        compile_ok
          "−Man+Animal -- classification\n\n±Socrates*+Man\n−Man+Mortal"
      in
      match statements program with
      | [ first; second; third ] ->
          check (first.line = 1) "first source line";
          check_eq first.source "−Man+Animal";
          check_eq first.source_line "−Man+Animal -- classification";
          check
            (first.span.start_pos.codepoint_offset = 0
            && first.span.start_pos.line = 1
            && first.span.start_pos.column = 1
            && first.span.end_pos.codepoint_offset = 11
            && first.span.end_pos.line = 1
            && first.span.end_pos.column = 12)
            "the statement carries its half-open source span";
          check_eq first.proposition.tfl "−Man+Animal";
          check_eq first.proposition.canonical "−Man+Animal";
          check_eq first.proposition.english "every man is animal";
          check
            (second.line = 3
            && second.span.start_pos.codepoint_offset = 31
            && third.line = 4)
            "blank lines advance the absolute code-point offset"
      | _ -> failwith "expected three compiled statements");
  test "compile reports every malformed source line and produces no program"
    (fun () ->
      match compile "−Man+Animal\n+oops(\n+É+P\n−Dog+Animal" with
      | Ok _ -> failwith "a partial program must never compile"
      | Error [ first; second ] ->
          check (first.where = Some "line 2") "first malformed line";
          check (first.kind = Tfl.Safe.Syntactic) "line 2 is syntactic";
          check (second.where = Some "line 3") "second malformed line";
          check (second.kind = Tfl.Safe.Lexical) "line 3 is lexical";
          check
            (first.span <> None
            && Option.map
                 (fun span -> span.Tfl.Source.start_pos.column)
                 first.span
               = Some 6
            && first.source_line = Some "+oops(")
            "syntax errors retain the offending token and physical line";
          check
            (Option.map
               (fun span -> span.Tfl.Source.start_pos.column)
               second.span
             = Some 2
            && Option.map
                 (fun span -> span.Tfl.Source.end_pos.column)
                 second.span
               = Some 3
            && second.source_line = Some "+É+P")
            "lexical spans count Unicode code points rather than UTF-8 bytes"
      | Error failures ->
          failwith
            (Printf.sprintf "expected two diagnostics, got %d"
               (List.length failures)));
  test "compile attributes fragment validation to the source line" (fun () ->
      match compile "−Man+Animal\n±General+Thing" with
      | Error [ failure ] ->
          check (failure.kind = Tfl.Safe.Outside_fragment) "fragment class";
          check (failure.where = Some "line 2") "fragment line"
      | _ -> failwith "the invalid program should be refused");
  test "compile merges parse and validation failures in source order" (fun () ->
      match compile "−Man+Animal\n+oops(\n±General+Thing" with
      | Error [ first; second ] ->
          check (first.kind = Tfl.Safe.Syntactic) "line 2 is syntactic";
          check (first.where = Some "line 2") "parse failure comes first";
          check
            (second.kind = Tfl.Safe.Outside_fragment)
            "line 3 is outside the fragment";
          check (second.where = Some "line 3") "validation failure comes second"
      | Error failures ->
          failwith
            (Printf.sprintf "expected two diagnostics, got %d"
               (List.length failures))
      | Ok _ -> failwith "the mixed-invalid program should be refused");
  test "ground query exposes canonical text, completeness, and a certificate"
    (fun () ->
      let program = compile_ok "±Socrates*+Man\n−Man+Animal\n−Man+Mortal" in
      match query program "+-Socrates*+Mortal" with
      | Error failure -> failwith failure.message
      | Ok result -> (
          check (result.verdict = Yes) "supported query";
          check (result.method_ = PZ) "P/Z method";
          check result.completeness.complete "P/Z is complete";
          check_eq result.query.canonical "+Mortal+Socrates*";
          check_eq result.query.english "Socrates is a mortal";
          match result.support with
          | Some support ->
              check_eq support.proposition.english "Socrates is a mortal";
              check
                (has_evidence
                   (function Closure_certificate _ -> true | _ -> false)
                   support.evidence)
                "closure certificate"
          | None -> failwith "a yes answer needs support"));
  test "atomic open-world unknown is explicitly complete" (fun () ->
      let program = compile_ok "±Fido*+Dog\n−Dog+Animal\n−Man+Mortal" in
      match query program "±Fido*+Mortal" with
      | Ok result ->
          check (result.verdict = Unknown) "neither side follows";
          check (result.method_ = PZ) "complete atomic method";
          check result.completeness.complete "complete open-world result";
          check (result.support = None) "unknown has no fabricated support"
      | Error failure -> failwith failure.message);
  test "singleton coverage proves entailment in every order"
    (fun () ->
      let check_case premises goal denial =
        let source = String.concat "\n" premises in
        (match Tfl.Safe.check ~premises ~conclusion:goal with
        | Error e -> failwith e.message
        | Ok r ->
            check
              (r.meth = PZ && r.verdict = Valid && r.proof = None
              && r.decision = None
              && match r.certificate with
                 | Some { branches = Some (Split (_, [ _; _ ])); _ } -> true
                 | _ -> false)
              ("lost the branching certificate for " ^ source));
        let supported expected result =
          match result with
          | Error (e : Tfl.Safe.failure) -> failwith e.message
          | Ok (r : query_result) ->
              check
                (r.verdict = expected && r.method_ = PZ && r.completeness.complete
                && match r.support with
                   | Some { evidence = [ Singleton_refutation (Split (_, [ _; _ ])) ]; _ } -> true
                   | _ -> false)
                ("wrong query direction for " ^ source)
        in
        let program = compile_ok source in
        supported Yes (query program goal);
        supported No (query program denial);
        match check_consistency (compile_ok (source ^ "\n" ^ denial)) with
        | Error e -> failwith e.message
        | Ok r ->
            check
              (r.status = Inconsistent && r.method_ = PZ && r.completeness.complete
              && match r.evidence with
                 | [ Singleton_refutation (Split (_, [ _; _ ])) ] -> true
                 | _ -> false)
              ("missing inconsistency proof for " ^ source)
      in
      let x = "+X+Y" and y = "+X−Y" and cover = "−(−a*)+b*" in
      List.iter
        (fun ps -> check_case ps "−(−X)+X" "+(−X)+(−X)")
        [
          [ cover; x; y ]; [ cover; y; x ]; [ x; cover; y ];
          [ x; y; cover ]; [ y; cover; x ]; [ y; x; cover ];
          [ "−(−a')+b'"; x; y ];
          [ "−(−a*)+b'"; x; y ];
          [ "−(−a*)+M"; "−M+b*"; x; y ];
        ];
      check_case [ "+D−F"; "−(−u*)+v*"; "+D+F" ] "−(−D)+D" "+(−D)+(−D)");
  test "coupled model assignments decide both query directions" (fun () ->
      let ask source goal =
        match query (compile_ok source) goal with
        | Error e -> failwith e.message
        | Ok r ->
            check
              (r.method_ = PZ && r.completeness.complete
              && r.completeness.reason = None)
              goal;
            r
      in
      let cover = "−(−a*)+b*" in
      List.iter
        (fun goal ->
          let r = ask cover goal in
          check (r.verdict = Unknown && r.support = None) goal)
        [ "+P+P"; "−P−P" ];
      let r = ask (cover ^ "\n+P+P") "−P−P" in
      check (r.verdict = No) "keep actual contrary support";
      match r.support with
      | Some { proposition; evidence = [ Closure_certificate _ ] } ->
          check_eq proposition.canonical "+P+P"
      | _ -> failwith "lost the supported contradictory");
  test "singleton choices cannot replace a numerical search reason" (fun () ->
      let ask program goal =
        match query (compile_ok program) goal with
        | Error e -> failwith e.message
        | Ok r ->
            check (r.verdict = Unknown && r.support = None) "numerical abstention";
            check
              (r.method_ = Numerical && not r.completeness.complete
              && r.completeness.reason = Some Numerical_rule_set)
              "keep the reason for the reported method"
      in
      ask "−(−a*)+b*" "+P^2+P";
      ask "−(−a*)+b*\n+X+Y\n+X−Y" "+Z^2−X");
  test "aliases can force a clash, removing coverage permits a third person"
    (fun () ->
      let split = [ "±a*+b*"; "+X+Y"; "+X−Y" ] in
      let run ps verdict status =
        let source = String.concat "\n" ps in
        (match Tfl.Safe.check ~premises:ps ~conclusion:"−(−X)+X" with
        | Error e -> failwith e.message
        | Ok r ->
            check (r.verdict = verdict && r.meth = PZ) source;
            check (Option.is_some r.certificate = (status = Inconsistent)) source);
        match check_consistency (compile_ok (source ^ "\n+(−X)+(−X)")) with
        | Error e -> failwith e.message
        | Ok r ->
            check (r.status = status && r.method_ = PZ && r.completeness.complete)
              source
      in
      run ("−(−a*)+b*" :: split) Valid Inconsistent;
      run split Invalid Consistent;
      (* These two names must be distinct, but neither has to be X. *)
      run [ "±a*+P"; "±b*−P" ] Invalid Consistent);
  test "non-atomic unknown retains bounded-search incompleteness" (fun () ->
      let program = compile_ok "+Boy+(Lov+Girl)\n−Boy−(Lov+Coward)" in
      match query program "+Girl+Coward" with
      | Ok result ->
          check (result.verdict = Unknown) "unknown";
          check (not result.completeness.complete) "incomplete";
          check
            (result.completeness.reason = Some Bounded_search)
            "bounded-search reason"
      | Error failure -> failwith failure.message);
  test "query work exhaustion is attributed and does not poison the program"
    (fun () ->
      let pathological =
        "+(" ^ String.concat "" (List.init 32 (fun _ -> "+A")) ^ ")+P"
      in
      let program = compile_ok (pathological ^ "\n−M+P") in
      (match query program "−X+Y" with
      | Error failure ->
          check (failure.kind = Tfl.Safe.Resource_limit) "resource class";
          check (failure.where = Some "query") "query attribution";
          check
            (failure.message
            = Tfl.Derive.work_limit_message Tfl.Derive.default_max_work)
            "named inference budget"
      | Ok _ -> failwith "the pathological query should exhaust its work budget");
      match query program "−M+P" with
      | Ok result -> check (result.verdict = Yes) "following query succeeds"
      | Error failure -> failwith failure.message);
  test "numerical queries retain the quantity and the supported proposition"
    (fun () ->
      let ask program goal =
        match query (compile_ok program) goal with
        | Error failure -> failwith failure.message
        | Ok r ->
            check
              (r.method_ = Numerical && not r.completeness.complete
              && r.completeness.reason = Some Numerical_rule_set) goal;
            r
      in
      List.iter
        (fun (source, goal, printed) ->
          let r = ask source goal in
          check_eq r.query.tfl printed;
          check (r.verdict = Unknown && r.support = None) goal)
        [
          ("−S−P", "+S^2+P", "+S²+P");
          ("+S^1+P", "+S^2+P", "+S²+P");
          (* Erasure and conversion would make +A+V* (or +A+V')
             provable even under the same numerical method. *)
          ("+A^2+V*", "+V*^2−A", "+V*²−A");
          ("+A^2+V'", "+V'^3−A", "+V'³−A");
          (* Canonicalizing a generated denial would create a wild
             subject, which the numerical method cannot check. *)
          ("+V^2+A*", "+A*^2−V", "+A*²−V");
          ("+V^2+A*", "−V−A*", "−V−A*");
          ("+V^2+A*", "−A*+V", "−A*+V");
        ];
      let plain = ask "+A^2+V*" "+V*−A" in
      (match plain.verdict, plain.support with
      | No, Some support -> check_eq support.proposition.tfl "+A+V*"
      | _ -> failwith "lost a supported level-zero denial");
      let r = ask "+S^2+P" "+S^2+P" in
      check_eq r.query.tfl "+S²+P";
      match r.verdict, r.support with
      | Yes, Some { proposition; evidence = [ Numerical_decision d ] } ->
          check_eq proposition.tfl "+S²+P";
          check (d.valid && d.carried_level = 2 && d.conclusion_level = 2)
            "lost a level on positive support"
      | _ -> failwith "expected numerical support");
  test "unsupported numerical inputs fail on the original argument" (fun () ->
      List.iter
        (fun (source, goal) ->
          match query (compile_ok source) goal with
          | Error e -> check (e.kind = Tfl.Safe.Outside_fragment) goal
          | Ok _ -> failwith ("accepted " ^ source ^ " ? " ^ goal))
        [ ("−A+B", "+[+p^2+q]+r"); ("+[+p^2+q]+r", "+A+B");
          ("+V^2+A*", "±A*+V"); ("±A*+V", "+V^2+A*") ]);
  test "numerical support remains explicitly incomplete" (fun () ->
      let program = compile_ok "+C^3-H\n-C+E" in
      match query program "-E+H" with
      | Ok result -> (
          check_eq result.query.tfl "−E+H";
          check (result.verdict = No) "the contradictory is supported";
          check (result.method_ = Numerical) "numerical method";
          check
            (result.completeness.reason = Some Numerical_rule_set)
            "numerical incompleteness";
          match result.support with
          | Some support ->
              check_eq support.proposition.tfl "+E−H";
              check
                (has_evidence
                   (function
                     | Numerical_decision d ->
                         d.valid && d.conclusion_level = 0
                         && d.particular_conclusions = 1
                     | _ -> false)
                   support.evidence)
                "numerical decision record"
          | None -> failwith "a no answer needs contradictory support")
      | Error failure -> failwith failure.message);
  test "term descriptions carry a proof for every answer" (fun () ->
      let program = compile_ok "±Socrates*+Man\n−Man+Animal\n−Man+Mortal" in
      match describe program "Socrates*" with
      | Error failure -> failwith failure.message
      | Ok result ->
          check (result.method_ = Bounded_saturation) "term method";
          check
            (result.completeness.reason = Some Bounded_term_saturation)
            "term incompleteness";
          check
            (List.map (fun answer -> answer.proposition.tfl) result.answers
            = [ "±Socrates*+Animal"; "±Socrates*+Man"; "±Socrates*+Mortal" ])
            "deterministic answers";
          List.iter
            (fun answer ->
              check (answer.support.lines <> []) "answer proof is present";
              check
                (List.for_all (fun line -> line.tfl <> "") answer.support.lines)
                "proof lines carry canonical TFL")
            result.answers);
  test "description must not match a level-erased fact" (fun () ->
      let program = compile_ok "−[+C+P]+A" in
      let request = "  [+C²+P] " in
      (match describe program request with
      | Error e ->
          check
            (e.kind = Tfl.Safe.Outside_fragment && e.where = Some "term"
             && e.source_line = Some request)
            "quantified term diagnostic";
          (match e.span with
          | Some s ->
              check (s.start_pos.column = 3 && s.end_pos.column = 10)
                "underline the original term in Unicode columns"
          | None -> failwith "missing term span")
      | Ok _ -> failwith "matched a different term");
      match describe program "[+C+P]" with
      | Ok { answers = [ a ]; completeness = { complete = false;
               reason = Some Bounded_term_saturation }; _ } ->
          check_eq a.proposition.tfl "−[+C+P]+A";
          (match a.support.lines with
          | [ line ] ->
              check (line.rule = "fact" && line.tfl = a.proposition.tfl)
                "proof must support the requested term"
          | _ -> failwith "expected one fact")
      | _ -> failwith "level-zero description did not recover");
  test "a malformed term is a total, attributed failure" (fun () ->
      let program = compile_ok "−Man+Animal" in
      match describe program "Man(" with
      | Error failure ->
          check (failure.kind = Tfl.Safe.Syntactic) "term syntax";
          check (failure.where = Some "term") "term attribution";
          check
            (Option.map
               (fun span -> span.Tfl.Source.start_pos.column)
               failure.span
             = Some 4
            && Option.map
                 (fun span -> span.Tfl.Source.end_pos.column)
                 failure.span
               = Some 5
            && failure.source_line = Some "Man(")
            "query-input syntax carries its source excerpt and token range"
      | Ok _ -> failwith "the malformed term should fail");
  test "outside-fragment query failures retain the parsed proposition span"
    (fun () ->
      let program = compile_ok "−Man+Animal" in
      match query program "  ±General+Thing " with
      | Error failure ->
          check
            (failure.kind = Tfl.Safe.Outside_fragment)
            "the parsed proposition reaches fragment validation";
          check
            (Option.map
               (fun span -> span.Tfl.Source.start_pos.column)
               failure.span
             = Some 3
            && Option.map
                 (fun span -> span.Tfl.Source.end_pos.column)
                 failure.span
               = Some 17
            && failure.source_line = Some "  ±General+Thing ")
            "fragment validation points at the proposition, excluding \
             whitespace"
      | Ok _ -> failwith "the unsupported query should fail");
  test "future compiler and incomplete-operation classes stay distinct"
    (fun () ->
      check_eq (Tfl.Safe.kind_name Tfl.Safe.Name_resolution) "name_resolution";
      check_eq
        (Tfl.Safe.kind_name Tfl.Safe.Incomplete_search)
        "incomplete_search");
  test "an empty universal class cannot supply a later witness" (fun () ->
      List.iter
        (fun source ->
          let goal = "+B+B" in
          (* Exhausting the default search budget is also an abstention. *)
          (match Tfl.Safe.check ~premises:[ source ] ~conclusion:goal with
          | Error failure -> check (failure.kind = Tfl.Safe.Resource_limit) source
          | Ok r -> check (r.verdict = Unknown && r.proof = None) source);
          (match query (compile_ok source) goal with
          | Error failure -> check (failure.kind = Tfl.Safe.Resource_limit) source
          | Ok r ->
              check
                (r.verdict = Unknown && not r.completeness.complete
                && r.support = None)
                source);
          match check_consistency (compile_ok (source ^ "\n−B−B")) with
          | Error failure -> failwith failure.message
          | Ok r ->
              check
                (r.status = Undetermined && not r.completeness.complete
                && r.evidence = [])
                source)
        [ "±s*+(R−A+B)"; "±s*+(R−A+(Q+B))" ]);
  test "consistency distinguishes exact and undetermined results" (fun () ->
      let inconsistent =
        compile_ok "±Socrates*+Man\n−Man+Mortal\n±Socrates*−Mortal"
      in
      (match check_consistency inconsistent with
      | Ok result ->
          check (result.status = Inconsistent) "inconsistent";
          check result.completeness.complete "atomic result is exact";
          check
            (has_evidence
               (function Proof _ -> true | _ -> false)
               result.evidence)
            "refutation proof"
      | Error failure -> failwith failure.message);
      let non_atomic = compile_ok "+Boy+(Lov+Girl)" in
      match check_consistency non_atomic with
      | Ok result ->
          check (result.status = Undetermined) "no contradiction found";
          check
            (result.completeness.reason = Some Bounded_refutation)
            "bounded refutation reason"
      | Error failure -> failwith failure.message);
  test "equivalence exposes complete truth tables and sound rewrite paths"
    (fun () ->
      (match equivalent ~left:"-[p]+[q]" ~right:"-p+q" with
      | Ok result ->
          check result.equivalent "truth-table equivalence";
          check (result.method_ = DNF) "DNF method";
          check result.completeness.complete "truth table is complete";
          check
            (has_evidence
               (function Truth_table _ -> true | _ -> false)
               result.evidence)
            "truth-table record"
      | Error failure -> failwith failure.message);
      match equivalent ~left:"-Dog+Mammal" ~right:"-(−Mammal)+(−Dog)" with
      | Ok result ->
          check result.equivalent "rewrite equivalence";
          check (result.method_ = Rewrite) "rewrite method";
          check
            (result.completeness.reason = Some Bounded_rewrite)
            "rewrite remains incomplete";
          check
            (has_evidence
               (function
                 | Rewrite_path [ "contrapositive" ] -> true | _ -> false)
               result.evidence)
            "rewrite path"
      | Error failure -> failwith failure.message);
  test "equivalence failures identify the offending side" (fun () ->
      (match equivalent ~left:"−S+P" ~right:"not TFL" with
      | Error failure -> check (failure.where = Some "right") "right syntax"
      | Ok _ -> failwith "the malformed right side should fail");
      (match equivalent ~left:"−S+P" ~right:"±General+Thing" with
      | Error failure ->
          check
            (failure.kind = Tfl.Safe.Outside_fragment)
            "right fragment class";
          check (failure.where = Some "right") "right fragment attribution"
      | Ok _ -> failwith "the unsupported right side should fail");
      match equivalent ~left:"±General+Thing" ~right:"−S+P" with
      | Error failure ->
          check (failure.kind = Tfl.Safe.Outside_fragment) "left fragment class";
          check (failure.where = Some "left") "left fragment attribution"
      | Ok _ -> failwith "the unsupported left side should fail");
  finish "public runtime tests"
