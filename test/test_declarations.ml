open Harness
open Tfl
open Runtime

let compiled source =
  match compile source with
  | Ok k -> k
  | Error errors ->
      failwith (String.concat ", " (List.map (fun e -> e.Safe.message) errors))

let reject kind source =
  match compile source with
  | Error [ f ] when f.kind = kind -> f
  | Error (f :: _) -> failwith (source ^ " gave " ^ f.message)
  | _ -> failwith ("expected a refusal for " ^ source)

let coordinates (span : Source.span) =
  let a = span.start_pos and b = span.end_pos in
  check (a.line = b.line) "unexpected multiline span";
  (a.line, a.column, b.column, a.codepoint_offset, b.codepoint_offset)

let () =
  test "declarations and ordinary uses share keys, source order and proof IDs" (fun () ->
      let k = compiled
          "-- 🦉\n  @object \"A--😀\"* -- ok\n@relation \"Reads as\" 2\n@term Reader\n\
           ±x′+Reader\n@object x'\n±\"A--😀\"*+Reader" in
      (match declarations k with
      | [ a; r; t; x ] ->
          check (a.kind = Object && a.key = ("A--😀", true)
                 && a.text = "@object \"A--😀\"*" && a.arity_span = None
                 && coordinates a.span = (2,3,18,7,22)
                 && coordinates a.name_span = (2,11,18,15,22)) "object spelling";
          check (r.kind = Relation 2 && r.key = ("Reads as", false)
                 && coordinates r.name_span = (3,11,21,39,49)
                 && Option.map coordinates r.arity_span = Some (3,22,23,50,51))
            "relation coordinates";
          check (t.kind = Term && x.key = ("x'", false)
                 && List.map (fun d -> d.Declarations.statement_id) [a;r;t;x]
                    = [Some 1; None; Some 2; Some 4]) "logical IDs"
      | _ -> failwith "declaration order");
      let open Object_catalog in
      let snapshot e =
        (e.key, List.map (fun m -> m.statement_id) (e.first :: e.later))
      in
      check (List.map snapshot (named_objects k) =
             [ ("A--😀", true), [1;5]; ("x'", false), [3;4] ]) "lost or invented mentions";
      check (coordinates (List.hd (named_objects k)).first.span = (2,11,18,15,22))
        "object mention did not point to the written token";
      let nested = compiled "+A+[±n′+q*]\n@object q*" in
      check (List.map snapshot (named_objects nested) =
             [ ("n'", false), [1]; ("q", true), [1;2] ])
        "a declared name in a bracketed predicate lost its first mention";
      let s = List.hd (statements k) in
      check (s.source_line = "  @object \"A--😀\"* -- ok" && s.line = 2
             && s.proposition.tfl = "±\"A--😀\"*+\"A--😀\"*") "lost source or compiled premise");
  test "both checked profiles honor declaration semantics and replay the original input" (fun () ->
      let query = "±Ada*+Reader" in
      let check_answer expected extra =
        let k = compiled ("@object Ada*\n@relation Reads 2\n@term Reader" ^ extra) in
        let a = ask k query |> Result.get_ok and b = Signed.ask k query |> Result.get_ok in
        check (Answer_policy.verdict a.answer = expected
               && Answer_policy.verdict b.result.answer = expected) "wrong verdict";
        check (a.premises = b.inputs && (List.hd b.inputs).text = "@object Ada*"
               && (List.nth b.inputs 1).id = 2 && (List.nth b.inputs 1).span.start_pos.line = 3)
          "premise identity lost";
        check (verify_answer k query a = Ok true && Signed.verify_answer k query b = Ok true)
          "declaration evidence did not replay";
        let other = compiled ("±Ada*+Ada*\n−Reader+Reader" ^ extra) in
        check (verify_answer other query a = Ok false
               && Signed.verify_answer other query b = Ok false) "accepted changed source"
      in
      let open Answer_policy in
      List.iter (fun (v, s) -> check_answer v s)
        [ Open, ""; Yes, "\n±Ada*+Reader"; No, "\n±Ada*−Reader";
          Conflict, "\n±Ada*+Reader\n±Ada*−Reader"; Open, "\n@object Alias*\n±Ada*+Alias*" ];
      let k = compiled "@object Ada*\n@term Reader" in
      (match ask k "±Ben*+Reader", Signed.ask k "±Ada*+Staff" with
       | Error {kind = Name_resolution; _}, Error {kind = Name_resolution; _} -> ()
       | _ -> failwith "undeclared names became negative facts"));
  test "only an object forces a nonempty domain" (fun () ->
      List.iter (fun (line, satisfiable) ->
          let k = compiled ("−A−A\n−(−A)+A\n" ^ line) in
          let r = Signed.consistency k |> Result.get_ok in
          check (Signed.verify_consistency k r = Ok true) "consistency did not replay";
          check (match r.result with Model [] -> satisfiable | Closed _ -> not satisfiable
                    | Model _ -> false) line)
        [ "@relation A 2", true; "@term B", true; "@object b*", false; "@object n′", false ];
      let k = compiled "@relation R 32768" in
      check (statements k = [] && named_objects k = [] && List.length (declarations k) = 1)
        "metadata invented a premise");
  test "scoped to whole source lines and shares lexical safety with ordinary names" (fun () ->
      let k = compiled "\t@term　\"@object a* -- mention\" -- @term B\r\n+X+Y" in
      check (List.length (declarations k) = 1 && named_objects k = []) "comment or quotes";
      check (Result.is_error (Safe.parse "@term A")
             && Result.is_error (Safe.parse_term "@object a*")
             && (Program.parse_program "@object a*").propositions = []
             && Result.is_error (query k "@term A") && Result.is_error (describe k "@term A"))
        "a directive escaped into the core grammar";
      List.iter (fun line -> ignore (reject Safe.Lexical line))
        [ "@term \"x"; "@object \"\"*";
          "@term \"\255\""; "@object 12*"; "+A+@term"; "@relation \"a b 2" ];
      List.iter (fun (line, pos, col) ->
          let f = reject Safe.Lexical line in
          check (f.pos = Some pos && f.end_pos = Some (pos + 1)
                 && (Option.get f.span).start_pos.column = col)
            "unsafe character misreported as a broken quote")
        [ "  @term \"字\u{202e}B\"", 8, 11; "@object \"a\027\"*", 10, 11;
          "@relation \"a\u{9b}\" 2", 12, 13 ];
      List.iter (fun line -> ignore (reject Safe.Syntactic line))
        [ "@"; "@Term G"; "@object"; "@term +A"; "@term A B"; "@term A+B"; "@object a* 2";
          "@relation"; "@relation R"; "@relation \"R\"2"; "@relation R 2 3";
          "@relation R 02"; "@relation R 00023"; "@relation R +2"; "@relation R -2"; "@relation R 1";
          "@relation R 32769"; "@relation R ０２"; "@relation R " ^ String.make 60000 '9' ]);
  test "key collisions cite the first token and the later spelling" (fun () ->
      ignore (compiled "@object Ada*\n@term Ada\n@term \"Ada*\"\n@object ada*\n@relation Ada 2\n\
                        ±Ada*+Ada\n±Ada*+Ada\n@object n'\n@object n'*");
      List.iter (fun line -> ignore (reject Safe.Name_resolution line))
        [ "@object Ada"; "@term Ada*"; "@term n′"; "@relation n' 2"; "@relation R* 2";
          "@relation R₁₂ 2"; "@relation R₃₁₂ 3"; "@object a′\n@object a'";
          "@term A\n@term \"A\""; "@relation R 2\n@relation R 2" ];
      let f = reject Safe.Name_resolution "  @object Ada*\n\t@object \"Ada\"* -- duplicate" in
      check_eq f.message "Duplicate declaration, first declared at line 1, column 11";
      check (coordinates (Option.get f.span) = (2,10,16,24,30) && f.pos = Some 8 && f.end_pos = Some 14)
        "later name location";
      let f = reject Safe.Name_resolution "@relation R 2\n@relation R 3" in
      check_eq f.message "Conflicting arity 3, originally declared with arity 2 at line 1, column 11");
  test "all atomic heads use the declared arity, in either order and inside complex terms" (fun () ->
      ignore (compiled "@relation R 2\n@term R\n+A+(R₂₁+B)\n+A+(Q+B+C)\n+A+(Q+B)\n\
                        +A+(R₁₁+B+C)\n+A+(R*+B+C)\n+A+((+R−X)+B+C)");
      List.iter (fun line ->
          List.iter (fun source -> ignore (reject Safe.Name_resolution source))
            [ "@relation R 2\n" ^ line; line ^ "\n@relation R 2" ])
        [ "+A+(R+B+C)"; "+A+((R+B+C)+D)"; "+A+(Q+(R+B+C))"; "+A+[+B+(R+C+D)]";
          "+A+(−(R+B+C))"; "+A+(+X−(R+B+C))"; "+(R+B+C)+X"; "+A+(R₃₁₂+B+C)" ];
      let k = compiled "@relation R 2" in
      (match query k "+A+(R₁₃₂+B+C)", describe k "(Q+(R+B+C))" with
      | Error q, Error t ->
          check (q.kind = Name_resolution && t.kind = Name_resolution && q.where = Some "query"
                 && t.where = Some "term" && q.span <> None && t.span <> None) "lookup diagnostics";
          check_eq q.message "Relation has arity 3 but requires arity 2 as declared at line 1, column 11"
      | _ -> failwith "file-backed operations bypassed relation arity");
      check (Result.is_ok (query k "+A+(R+B)") && Result.is_ok (describe k "(R+B)"))
        "refused matching relation in a query");
  test "diagnostics interleave with core errors and bound repeated excerpts per line" (fun () ->
      let source = "  +A+(R₃₁₂+B+C)\n@term A*\n+bad(\n@relation R 2\n±A+X\n\
                    +X+(+(R+A+B)−(R+C+D))" in
      match compile source with
      | Error [use; bad; syntax; outside; repeated] ->
          check (coordinates (Option.get use.span) = (1,7,11,6,10)) "wrong offending head";
          check (List.map (fun f -> f.Safe.kind) [use;bad;syntax;outside;repeated] =
                 [Name_resolution;Name_resolution;Syntactic;Outside_fragment;Name_resolution])
            "wrong kind or order";
          check (repeated.where = Some "line 6" && repeated.pos = Some 6) "first bad use"
      | _ -> failwith "diagnostics lost or amplified");
  test "every kind of directive counts against the entry and byte limits" (fun () ->
      let lines = List.init 1022 (fun i -> Printf.sprintf "@relation R%d 32768" i) in
      let source = String.concat "\n" ("@term A" :: "+A+B" :: lines) in
      let k = compiled source in
      check (List.length (statements k) = 2 && List.length (declarations k) = 1023)
        "wrong exact boundary";
      List.iter (fun extra -> ignore (reject Safe.Resource_limit (source ^ "\n" ^ extra)))
        [ "@relation More 2"; "@object a*"; "+C+D"; "@term n'"; "@term A" ];
      List.iter (fun (extra, kind) ->
          ignore (reject kind (source ^ "\n" ^ extra)))
        [ "@unknown X", Safe.Syntactic; "@object \"unclosed", Lexical;
          "@relation R", Syntactic; "+A(", Syntactic ];
      ignore (reject Safe.Resource_limit ("@term " ^ String.make 65531 'a')));
  finish "declarations"
