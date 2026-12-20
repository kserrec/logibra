open Harness
open Tfl.Answer_policy
open Tfl.Signed_terms
module R = Tfl.Runtime
module S = R.Signed

let ok = function
  | Ok x -> x
  | Error (f : Tfl.Safe.failure) -> failwith f.message

let refused kind = function
  | Error (f : Tfl.Safe.failure) when f.kind = kind -> f
  | Error f -> failwith ("wrong failure: " ^ f.message)
  | Ok _ -> failwith "expected a refusal"

let compile source = Result.get_ok (R.compile source)
let ask k q = ok (S.ask k q)
let valid k q report = ok (S.verify_answer k q report)
let reject k q report = check (not (valid k q report)) "accepted changed evidence"
let alter (r : S.question S.report) answer =
  { r with result = { r.result with answer } }

let with_proof (r : S.question S.report) proof =
  match r.result.answer with
  | Compared sides -> alter r (Compared { sides with positive = Closed proof })
  | _ -> failwith "expected a consistent program"

let source = "  ±Ada*+(+Reader−Staff) -- one\n±Ada*+(+Reader−Staff)"
let q = " ±Ada*+Reader "
let joint = "−(−s*−t*)+(+A−A)\n+A+B\n+A−B"
let all_a = "−(−A)+A"

let () =
  test "a signed answer is tied to the profile and its source inputs" (fun () ->
      let k = compile source in
      let r = ask k q in
      check (r.profile = "signed-terms-0.1" && verdict r.result.answer = Yes)
        "wrong profile or verdict";
      check (valid (compile source) q r) "cannot replay after recompiling";
      check (r.result.goal.id = 0 && r.result.goal.text = q
             && r.result.goal.span.start_pos.column = 2) "question location";
      (match r.inputs with
       | [ a; b ] ->
           check (a.id = 1 && b.id = 2 && a.text = b.text && a.span <> b.span)
             "lost duplicate";
           reject k q { r with inputs = [ a; { b with span = a.span } ] }
       | _ -> failwith "premise count");
      reject k q { r with profile = R.answer_profile };
      reject k q { r with inputs = List.rev r.inputs };
      reject k q { r with vocabulary = List.rev r.vocabulary };
      List.iter (fun work -> reject k q { r with work })
        [ 0; Tfl.Derive.default_max_work + 1 ];
      reject k (String.trim q) r;
      reject k q { r with result = { r.result with question = r.result.denial } };
      reject k q { r with result = { r.result with denial = r.result.question } };
      let changed = compile "±Ada*+(+Staff−Reader)" in
      reject changed q r;
      reject changed q { r with inputs = (ask changed q).inputs });
  test "replay checks applicability and both truth values at a local split"
    (fun () ->
      let k = compile "±Ada*+(+Reader−Staff)" in
      let r = ask k q in
      (* ID 1 is Ada, ID 2 Reader. Reader false violates the premise.
         Reader true violates the additional denial. *)
      let proof reason = with_proof r (Impossible (1, reason)) in
      check (valid k q (proof (Cases (2, Fails 1, Fails 0)))) "direct proof";
      List.iter (fun reason -> reject k q (proof reason))
        [ Fails 1; Fails 0; Cases (2, Fails 0, Fails 1);
          Cases (2, Fails 1, Fails 1); Cases (2, Fails 0, Fails 0);
          Cases (2, Fails 1, Fails max_int); Cases (3, Fails 1, Fails 0);
          Cases (0, Fails 1, Fails 0); Cases (1, Fails 1, Fails 0);
          Cases (2, Fails 1, Cases (2, Fails 1, Fails 0));
          (* Both leaves cite a genuine violation on the true branch.
             The second split itself reassigns an already fixed value. *)
          Cases (2, Fails 1, Cases (2, Fails 0, Fails 0)) ];
      let k = compile "+A−A\n+B+B" in
      let r = ok (S.consistency k) in
      let at id = { r with result = Closed (Impossible (id, Cases (1, Fails 1, Fails 1))) } in
      check (ok (S.verify_consistency k (at 4))) "first witness closes";
      check (not (ok (S.verify_consistency k (at 5)))) "used another witness's premise");
  test "every name identification is replayed in its own branch" (fun () ->
      let k = compile joint in
      let r = ask k all_a in
      let rec corrupt = function
        | Impossible (id, _) -> [ Impossible (id, Fails (-1)) ]
        | Join (id, local, cases) ->
            let rec alternatives before = function
              | [] -> []
              | (target, child) :: rest as all ->
                  let replace next = Join (id, local, List.rev_append before next) in
                  [ replace rest; replace ((id, child) :: rest);
                    replace ((target, child) :: all) ]
                  @ List.map (fun c -> replace ((target, c) :: rest)) (corrupt child)
                  @ alternatives ((target, child) :: before) rest
            in
            Impossible (id, local) :: Join (id, Fails (-1), cases)
            :: Join (id, local, List.rev cases) :: alternatives [] cases
      in
      match r.result.answer with
      | Compared { positive = Closed (Join _ as t); _ } ->
          check (valid k all_a r) "joint refutation";
          let changes = corrupt t in
          check (List.length changes > 20) "nested branches absent";
          List.iter (fun t -> reject k all_a (with_proof r t)) changes
      | _ -> failwith "joint decision expected");
  test "validate assignments on the original terms, including all singletons"
    (fun () ->
      let k = compile "±s*+(+A−B)\n±t*+(+A−B)" and q = "±s*+t*" in
      let r = ask k q in
      match r.result.answer with
      | Compared ({ positive = Model _; negative = Model _; _ } as sides) ->
          let base rows = alter r (Compared { sides with base = rows }) in
          check (valid k q (base [ [ 1; 3; 4 ] ])) "alternative co-denotation";
          List.iter (fun rows -> reject k q (base rows))
            [ []; [ [ 1; 3 ] ]; [ [ 1; 3 ]; [ 1; 3; 4 ] ];
              [ [ 3; 4 ] ]; [ [ 1; 2; 3; 4 ] ]; [ [ 1; 1; 3; 4 ] ];
              [ [ 3; 1; 4 ] ]; [ [ 0; 1; 3; 4 ] ]; [ [ 1; 3; 4; max_int ] ] ];
          let rows n = [ 1; 3; 4 ] :: List.init (n - 1) (fun _ -> []) in
          check (valid k q (base (rows 7))) "valid row bound";
          reject k q (base (rows 8));
          reject k q (alter r (Compared { sides with negative = sides.positive }));
          reject k q (alter r (Compared { sides with positive = sides.negative }))
      | _ -> failwith "sharing a property should leave identity open");
  test "inconsistency has a premise proof and no support" (fun () ->
      let k = compile (source ^ "\n±Ada*+Staff") in
      let base = ok (S.consistency k) in
      let r = ask k q in
      check (ok (S.verify_consistency k base) && valid k q r) "conflict evidence";
      reject k q (alter r (Inconsistent (Impossible (0, Fails 0))));
      let consistent = compile source in
      reject consistent q (alter (ask consistent q) r.result.answer);
      (match base.result, r.result.answer with
       | Closed a, Inconsistent b -> check (a = b) "different premise checks"
       | _ -> failwith "conflict answered a question");
      check (not (ok (S.verify_consistency k { base with result = Model [] })))
        "accepted empty model with names";
      let empty = compile "" in
      let answer = ok (S.consistency empty) in
      check (answer.result = Model [] && ok (S.verify_consistency empty answer))
        "empty domain");
  test "equivalence checks both class disagreements under the union vocabulary"
    (fun () ->
      let left = "−X+(+Y+Z)" and right = "−X+Y" in
      let r = ok (S.equivalent ~left ~right ()) in
      let valid r = ok (S.verify_equivalence ~left ~right r) in
      check (not (S.is_equivalent r.result) && valid r) "proper inclusion";
      check (not (valid { r with result = { r.result with reverse = r.result.forward } }))
        "reverse direction not checked";
      check (not (valid { r with result = { r.result with forward = r.result.reverse } }))
        "forward direction not checked";
      check (not (ok (S.verify_equivalence ~left:right ~right:left r))) "changed inputs";
      let comparison left right =
        let result = ok (S.equivalent ~left ~right ()) in
        check (ok (S.verify_equivalence ~left ~right result)) "bad comparison";
        S.is_equivalent result.result
      in
      check (comparison "−D+(+A+(+B−C))" "−D+(+A+B−C)") "association";
      check (not (comparison "+a+a" "−(−a)+a")) "used one-world semantics";
      check (comparison "±s*+s*" "+(−(+A−A))+(−(+A−A))") "missing denotation");
  test "reject mixtures and unknown keys before consulting the base" (fun () ->
      let k = compile "−A+(+A−B)\n\n+A¹+B" in
      let f = refused Outside_fragment (S.ask k "−A+A") in
      check (f.where = Some "line 3" && (Option.get f.span).start_pos.line = 3)
        "wrong program span";
      ignore (refused Outside_fragment (S.consistency k));
      let k = compile "+A−A" in
      ignore (refused Name_resolution (S.ask k "+A+(+A−s*)"));
      ignore (refused Outside_fragment (S.ask k "+A+(+A+[A])"));
      let f = refused Outside_fragment (S.equivalent ~left:"+A+A" ~right:"+A+(R+B)" ()) in
      check (f.where = Some "right" && Option.is_some f.span) "bad side";
      ignore (refused Outside_fragment (R.ask (compile source) q)));
  test "generation, replay and model validation are bounded and recover"
    (fun () ->
      let k = compile joint in
      let r = ask k all_a in
      ignore (refused Resource_limit (S.ask ~max_work:(r.work - 1) k all_a));
      check (ok (S.ask ~max_work:r.work k all_a) = r) "inexact request charge";
      ignore (refused Resource_limit (S.verify_answer ~max_work:1 k all_a r));
      check (ok (S.verify_answer ~max_work:(r.work - 1) k all_a r))
        "replay repeated the search";
      let q = "−A+A" and large = "−A" ^ String.make 60_000 ' ' ^ "+A" in
      List.iter
        (fun (k, q) ->
          ignore (refused Resource_limit (S.ask ~max_work:50_000 k q));
          check (valid k q (ask k q)) "failed recovery")
        [ (compile large, q); (compile q, large) ]);
  test "issuing an answer pays for replay and the caller can bound replay separately"
    (fun () ->
      let sources = List.init 40 (fun i -> Printf.sprintf "±s%d*+(+A−B)" i) in
      let k = compile (String.concat "\n" sources) and q = "±s0*+A" in
      let r = ask k q in
      (* Forty independent name assignments make checking models cost
         more than setup. Measure both operations without fixing weights. *)
      let b = Tfl.Derive.create_work_budget () in
      let facts = List.map p sources and query = p q in
      let indexed = Result.get_ok (Tfl.Signed_terms.compile b facts) in
      let before = b.remaining in
      let answer = Tfl.Signed_terms.ask b indexed query in
      let search = before - b.remaining in
      let before = b.remaining in
      check (Tfl.Signed_replay.answer b (vocabulary indexed) facts query answer)
        "the original report should verify";
      let validation = before - b.remaining in
      check (validation > 0 && r.work >= search + validation)
        "the report omitted the evidence check";
      ignore (refused Resource_limit (S.verify_answer ~max_work:validation k q r));
      check (valid k q r) "fresh replay after refusal");
  finish "signed typed evidence"
