open Harness
open Tfl.Answer_policy
module R = Tfl.Runtime
module Ref = Atomic_reference

let compile source =
  match R.compile source with
  | Ok program -> program
  | Error failures -> failwith (List.hd failures).message

let accepted = function
  | Ok answer -> answer
  | Error (f : Tfl.Safe.failure) -> failwith f.message

let refused kind = function
  | Error (f : Tfl.Safe.failure) when kind = f.kind -> f
  | Error f -> failwith f.message
  | Ok _ -> failwith "expected refusal"

let ask program query = accepted (R.ask program query)

(* Interpret the public sparse rows as subsets in the independent evaluator. *)
let model_of_rows vocabulary rows : Ref.model =
  let assignments =
    List.mapi
      (fun i (name, singular) ->
        let key = Tfl.Ast.Atom { name; singular } in
        let points =
          List.mapi (fun j row -> if List.mem (i + 1) row then Some j else None) rows
          |> List.filter_map Fun.id
        in
        (key, points))
      vocabulary
  in
  let names, predicates = List.partition (fun (a, _) -> Ref.fixed a) assignments in
  let singleton = function
    | a, [ i ] -> (a, i)
    | _ -> failwith "name does not denote exactly once"
  and bits (a, ps) =
    (a, List.fold_left (fun mask i -> mask lor (1 lsl i)) 0 ps)
  in
  List.iter
    (fun row ->
      check (row = List.sort_uniq compare row &&
             List.for_all (fun i -> i > 0 && i <= List.length vocabulary) row)
        "malformed model row")
    rows;
  { size = List.length rows; names = List.map singleton names;
    predicates = List.map bits predicates }

let compare_models sources question =
  let program = compile (String.concat "\n" sources) in
  let premises = List.map p sources and query = p question in
  let r = ask program question in
  check (R.verify_answer program question r = Ok true) "evidence replay failed";
  let vocabulary = List.concat_map Ref.symbols premises |> List.sort_uniq compare in
  let atoms = List.map (fun (name, singular) -> Tfl.Ast.Atom { name; singular }) r.vocabulary in
  check (atoms = vocabulary) "wrong compiled vocabulary";
  let possible ?goal facts =
    match Ref.enumerate ~cap:100_000 ~vocabulary ?goal facts with
    | Error _ -> failwith "reference could not finish"
    | Ok report -> report.satisfying > 0
  in
  let model rows =
    let m = model_of_rows r.vocabulary rows in
    check (List.for_all (Ref.holds m) premises) "model falsifies a premise";
    let truth = Ref.holds m query in
    check (truth <> Ref.holds m (p r.denial.tfl)) "denial agrees with the question";
    truth
  in
  let side exists truth = function
    | Closed _ -> check (not exists) "closed a satisfiable branch"
    | Model rows -> check (exists && model rows = truth) "wrong countermodel"
  in
  (match r.answer with
   | Inconsistent _ -> check (not (possible premises)) "false premise conflict"
   | Compared { base; positive; negative } ->
       check (possible premises) "missed premise conflict";
       ignore (model base);
       side (possible ~goal:query premises) false positive;
       side (possible (query :: premises)) true negative);
  r

let () =
  test "malformed names never match a compiled atom or survive a comment"
    (fun () ->
      let q = "+A+\"�\"" in
      let program = compile q in
      let bad = "+A+\"\xff\"" in
      ignore (refused Lexical (R.ask program bad));
      ignore (refused Lexical (R.query program bad));
      check (verdict (ask program q).answer = Yes) "valid U+FFFD was lost";
      match R.compile ("−A+B\n  +\"𐐀\xff\"+P\n-- \xfe\n+B") with
      | Error [ first; second; third ] ->
          let span = Option.get first.span in
          check (first.kind = Lexical && first.where = Some "line 2"
                 && span.start_pos = span.end_pos && span.start_pos.column = 6
                 && span.start_pos.codepoint_offset = 10)
            "bad location after a non-BMP character";
          check (second.kind = Lexical && second.where = Some "line 3"
                 && third.kind = Syntactic && third.where = Some "line 4")
            "lost errors on later lines"
      | _ -> failwith "compiled malformed source or lost a diagnostic");
  test "versioned workload, models and proof branches" (fun () ->
      check_eq R.answer_schema "logibra-answer-0.1";
      check_eq R.answer_profile "atomic-0.1";
      List.iter
        (fun (k, q, expected) ->
          let r = compare_models k q in
          check (verdict r.answer = expected) q;
          check_eq r.question.tfl q)
        [ ([ "−A+B"; "±a*+A" ], "±a*+B", Yes);
          ([ "−A−B"; "±a*+A" ], "±a*+B", No);
          ([ "−A+B"; "±a*+B" ], "±a*+A", Open);
          ([ "−A+B" ], "+A+B", Open);
          ([ "−A−A"; "−(−A)+A" ], "+A+A", No);
          ([ "±a*+A"; "±a*−A" ], "±a*+A", Conflict);
          ([ "±a*+A"; "±a*−A"; "−Z+Z" ], "+Z+Z", Conflict) ];
      let r = compare_models [ "−(−a*)+b*"; "+X+Y"; "+X−Y" ] "−(−X)+X" in
      match r.answer with
      | Compared { positive = Closed (R.Split (_, [ _; _ ])); negative = Model _; _ } -> ()
      | _ -> failwith "lost the joint assignment proof");
  test "every signed pair across membership, identity and empty classes" (fun () ->
      let signs = [ "−"; "+" ] in
      let forms terms =
        List.concat_map (fun s ->
            List.concat_map (fun a ->
                List.concat_map (fun q -> List.map (fun b -> s ^ a ^ q ^ b) terms)
                  signs) terms) signs
      in
      let count = ref 0 in
      List.iter
        (fun (cover, terms) ->
          let cases = forms terms in
          List.iter
            (fun premise ->
              List.iter
                (fun goal ->
                  ignore (compare_models [ cover; premise ] goal);
                  incr count)
                cases)
            cases)
        [ ("−A+B", [ "A"; "(−A)"; "B" ]);
          ("−(−a*)+b'", [ "a*"; "(−a*)"; "b'" ]);
          ("−a*+A", [ "a*"; "(−a*)"; "A" ]) ];
      check (!count = 3888) "expected three full 36 by 36 grids");
  test "an empty row is an individual, distinct from the empty domain" (fun () ->
      let r = compare_models [ "−A+A" ] "+(−A)−A" in
      match r.answer with
      | Compared { positive = Model []; negative = Model [ [] ]; _ } -> ()
      | _ -> failwith "lost unnamed point");
  test "fresh atoms never enlarge a compiled vocabulary" (fun () ->
      let refuse source q =
        let result = R.ask (compile source) q in
        let f = refused Name_resolution result in
        check (f.where = Some "query" && f.source_line = Some q && f.span <> None)
          "missing query location"
      in
      List.iter (refuse "−A−A\n−(−A)+A")
        [ "±n*+A"; "−A+(−n*)"; "−A+N'"; "−(−(−x'))−A"; "+A+Z" ];
      refuse "" "−A+A";
      refuse "−A+B" "+A+Z";
      refuse "−\"A*\"+A" "±A*+A";
      refuse "−a'+A" "±a'*+A";
      ignore (compare_models [ "−\"A*\"+A"; "±A*−A" ] "±A*−\"A*\"");
      ignore (compare_models [ "±a'−a'*" ] "±a'*−a'"));
  test "ineligible statements and queries are located before normalization" (fun () ->
      let program = compile "−A+B" in
      List.iter
        (fun source ->
          let mixed = compile ("−A+B\n\n  " ^ source ^ " -- keep me") in
          let f = refused Outside_fragment (R.ask mixed "−A+B") in
          check (f.where = Some "line 3" &&
                 f.source_line = Some ("  " ^ source ^ " -- keep me") &&
                 (Option.get f.span).start_pos.column = 3)
            "premise refusal must blame the original statement";
          let f = refused Outside_fragment (R.ask program source) in
          check (f.where = Some "query" && f.source_line = Some source)
            "query refusal must blame the original input")
        [ "+C¹+D"; "−A+(+B+A)"; "+[A]+[B]"; "+A+(R+B)" ];
      ignore (refused Outside_fragment (R.ask program "±A+B"));
      ignore (refused Syntactic (R.ask program "+A"));
      check (verdict (ask program "−A+B").answer = Yes) "program poisoned");
  test "all checks share one work limit and failures do not alter the program" (fun () ->
      let program = compile "−A+B\n±a*+A" and q = "±a*+B" in
      let r = ask program q in
      List.iter
        (fun max_work -> ignore (refused Resource_limit (R.ask ~max_work program q)))
        [ min_int; 0; 1; r.work - 1 ];
      check (accepted (R.ask ~max_work:r.work program q) = r) "budget edge";
      check (accepted (R.ask ~max_work:max_int program q) = r) "unstable result";
      check (ask program q = r) "budget survived a request";
      let big =
        List.init 320 (fun i -> Printf.sprintf "±a%d*+A" i)
        |> String.concat "\n" |> compile
      in
      ignore (refused Resource_limit (R.ask ~max_work:max_int big "±a0*+A")));
  test "reserve work for the original premise and question text"
    (fun () ->
      let q = "−A+B" and max_work = 50_000 in
      let padded = "−A" ^ String.make 60_000 ' ' ^ "+B" in
      let k = compile q in
      let compact = accepted (R.ask ~max_work k q) in
      check (accepted (R.verify_answer ~max_work k q compact)) "compact replay";
      List.iter
        (fun (program, question) ->
          ignore (refused Resource_limit (R.ask ~max_work program question));
          let full = ask program question in
          check (full.answer = compact.answer && full.work > max_work)
            "source length should affect cost only";
          ignore (refused Resource_limit (R.verify_answer ~max_work program question full));
          check (accepted (R.verify_answer program question full)) "padded replay")
        [ (compile padded, q); (k, padded) ]);
  test "legacy query still permits fresh names and classical explosion" (fun () ->
      List.iter
        (fun (src, q) ->
          let program = compile src in
          let legacy = accepted (R.query program q) in
          check (legacy.verdict = R.Yes) "changed legacy answer";
          ignore (R.ask program q);
          check (accepted (R.query program q) = legacy) "ask changed legacy evidence")
        [ ("−A−A\n−(−A)+A", "±n*+A");
          ("±a*+A\n±a*−A\n−Z+Z", "+Z+Z") ]);
  finish "checked atomic runtime"
