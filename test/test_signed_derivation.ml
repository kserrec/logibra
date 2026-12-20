open Harness
open Tfl.Signed_derivation
open Tfl.Infer
module S = Tfl.Runtime.Signed
module E = Atomic_reference

let first = Premise 1
let second = Premise 2
let pred = (On_predicate, [])
let subj = (On_subject, [])
let at path = (On_predicate, path)
let compile source = Result.get_ok (Tfl.Runtime.compile source)
let ok = function
  | Ok b -> b
  | Error (f : Tfl.Safe.failure) -> failwith f.message
let refused kind = function
  | Error (f : Tfl.Safe.failure) when f.kind = kind -> f
  | Error f -> failwith ("unexpected refusal: " ^ f.message)
  | Ok _ -> failwith "expected refusal"

let verified k goal =
  let r = ok (S.ask k goal) in
  check (Tfl.Answer_policy.verdict r.result.answer = Yes) ("expected yes for " ^ goal);
  fun steps -> ok (S.verify_derivation k goal r steps)

let valid facts goal steps =
  let k = compile (String.concat "\n" facts) in
  check (verified k goal steps) ("rejected derivation of " ^ goal)

(* Supply the conclusion as an extra premise. It is true, but the
   proposed proof must still justify it from the specified parents. *)
let bad facts goal steps =
  let k = compile (String.concat "\n" (facts @ [ goal ])) in
  check (not (verified k goal steps)) ("accepted invalid step to " ^ goal)

let one rule goal = [ (rule, goal) ]
let ada = "±Ada*+(+Reader−Staff)"
let reader = "±Ada*+Reader"
let outside = "±Ada*−Staff"
let first_drop = Simp (first, pred, 0)
let outside_steps = [ first_drop, "±Ada*+(−Staff)"; IN (Line 1), outside ]

(* For every proposed one-step result, decide implication independently
   over all bounded unary models. A valid implication alone need not be
   an instance of the stated rule. Test the side condition separately. *)
let grid () =
  let cases = ref 0 and accepted = ref 0 and counter = ref 0 and models = ref 0 in
  let exercise expected facts rule goal =
    incr cases;
    let result = verify (Tfl.Derive.create_work_budget ()) facts goal [ rule, goal ] in
    check (result = expected) ("unexpected applicability: " ^ Tfl.Notation.print_proposition goal);
    let census =
      E.enumerate ~fragment:Boolean ~cap:100_000 ~goal facts |> Result.get_ok
    in
    models := !models + census.examined;
    if result then incr accepted;
    if census.satisfying > 0 then (
      incr counter;
      check (not result) "accepted a step with a countermodel")
  in
  let signs = [ "+"; "−" ] in
  let ( let* ) values run = List.iter run values in
  (let* subject, fixed =
     [ "A", false; "(−A)", false; "(+A−B)", false; "s*", true; "s'", true ]
   in
   let* q = signs in
   let prefix = q ^ subject in
   (let* reuse = signs in
    let facts = List.map p [ prefix ^ "+B"; reuse ^ subject ^ "+(−A)" ] in
    exercise (fixed || reuse = "−") facts (Add (first, second))
      (p (prefix ^ "+(+B+(−A))")));
   let* quality = signs in
   let* left = signs in
   let* right = signs in
   let pair = "(" ^ left ^ "B" ^ right ^ "A)" in
   let source = p (prefix ^ quality ^ pair) in
   exercise true [ source ] (IN first) (obverse source);
   List.iteri (fun index (sign, atom) ->
       let remains = if sign = "+" then atom else "(−" ^ atom ^ ")" in
       exercise (quality = "+") [ source ] (Simp (first, pred, index))
         (p (prefix ^ quality ^ remains)))
     [ right, "A"; left, "B" ]);
  (let* left, right = [ "s*", "t*"; "s'", "t*"; "s*", "s'" ] in
   let* relation = signs in
   let equality = p ("±" ^ left ^ relation ^ right) in
   let* quantity = signs in
   let* quality = signs in
   let* member = signs in
   let host name = p (quantity ^ "A" ^ quality ^ "(+B" ^ member ^ name ^ ")") in
   let step = Identity (first, second, at [ Occ_at 1 ]) in
   exercise (relation = "+") [ equality; host left ] step (host right);
   exercise (relation = "+") [ equality; host right ] step (host left));
  check (!cases = 356 && !accepted > 0 && !counter > 0) "incomplete rule grid";
  Printf.printf "direct steps: %d proposed, %d accepted, %d counterexamples, %d models\n"
    !cases !accepted !counter !models

let () =
  test "check direct rule steps against the independent census" grid;
  test "a common subject requires a reusable second premise" (fun () ->
      let add = one (Add (first, second)) in
      List.iter (fun (a, b, goal) -> valid [ a; b ] goal (add goal))
        [ "−A+B", "−A+C", "−A+(+C+B)";
          "+A+B", "−A+C", "+A+(+B+C)";
          "±s*+B", "±s*+C", "±s*+(+B+C)";
          "+s*+B", "+s*+C", "±s*+(+B+C)";
          "±n'+B", "±n'+C", "±n'+(+B+C)" ];
      let target = "+A+(+B+C)" in
      List.iter (fun facts -> bad facts target (add target))
        [ [ "+A+B"; "+A+C" ]; [ "+A+B"; "−D+C" ];
          [ "−A+B"; "+A+C" ]; [ "+A−B"; "−A+C" ];
          [ "−A+B"; "−A+C" ] ];
      bad [ "−A+B"; "−A−C" ] "−A+(+B+C)" (add "−A+(+B+C)");
      (* Both implications hold, but Add requires affirmative predicates.
         A negative predicate needs an explicit obversion first. *)
      bad [ "−A−B"; "−A+C" ] "−A+(−B+C)" (add "−A+(−B+C)");
      bad [ "−A+B"; "−A−C" ] "−A+(+B−C)" (add "−A+(+B−C)");
      valid [ "−A−B"; "−A+C" ] "−A+(+(−B)+C)"
        [ IN first, "−A+(−B)"; Add (Line 1, second), "−A+(+(−B)+C)" ];
      bad [ "±s*+B"; "±t*+C" ] "±s*+(+B+C)" (add "±s*+(+B+C)"));
  test "simplification follows the exact positive occurrence" (fun () ->
      valid [ ada ] reader (one (Simp (first, pred, 1)) reader);
      valid [ ada ] outside outside_steps;
      valid [ "−X+(+Y+Z)" ] "−X+Y" (one (Simp (first, pred, 1)) "−X+Y");
      valid [ "+(+A+B)+C" ] "+A+C" (one (Simp (first, subj, 1)) "+A+C");
      valid [ "−D−(−B−(+A+C))" ] "−D−(−B−A)"
        (one (Simp (first, at [ Occ_at 1 ], 1)) "−D−(−B−A)");
      valid [ "−D−(−(+A+B))" ] "−D−(−A)"
        (one (Simp (first, at [ Occ_neg ], 1)) "−D−(−A)");
      List.iter (fun (source, path, goal) ->
          bad [ source ] goal (one (Simp (first, path, 1)) goal))
        [ "−X−(+Y+Z)", pred, "−X−Y";
          "−(+X+Y)+Z", subj, "−X+Z";
          "−D+(−B−(+A+C))", at [ Occ_at 1 ], "−D+(−B−A)";
          "−D+(−(+A+B))", at [ Occ_neg ], "−D+(−A)" ];
      List.iter (fun (path, drop) ->
          bad [ ada ] reader (one (Simp (first, path, drop)) reader))
        [ pred, -1; pred, 0; pred, 2; pred, max_int; subj, 1;
          at [ Occ_at 0 ], 1; at [ Occ_neg ], 1; at [ Occ_at (-1) ], 1;
          at [ Occ_at 2 ], 1; at [ Occ_at max_int ], 1 ];
      (* An invalid index must never turn a failed edit into a proof
         of the unchanged input. Test both traversal and deletion. *)
      let replay = verified (compile ada) ada in
      List.iter (fun index ->
          check (not (replay (one (Simp (first, pred, index)) ada))) "absent deletion";
          check (not (replay (one (Simp (first, at [ Occ_at index ], 0)) ada)))
            "absent path")
        [ min_int; -1; 2; max_int ]);
  test "obversion complements the whole predicate and preserves quantity" (fun () ->
      let source = "−A−(+B+C)" and goal = "−A+(−(+B+C))" in
      valid [ source ] goal (one (IN first) goal);
      valid [ goal ] source (one (IN first) source);
      List.iter (fun wrong -> bad [ source ] wrong (one (IN first) wrong))
        [ "−A+(−B−C)"; "−A+(+B+C)"; "−A−(−(+B+C))"; "+A+(−(+B+C))" ]);
  test "identity licenses one specified replacement in either direction"
    (fun () ->
      let step pos goal = one (Identity (first, second, pos)) goal in
      List.iter (fun (eq, host, path, goal) ->
          valid [ eq; host ] goal (step path goal))
        [ "±s*+t*", "±s*+(+A−B)", subj, "±t*+(+A−B)";
          "±s*+t*", "±t*−B", subj, "±s*−B";
          "±n'+s*", "−D+(−s*)", at [ Occ_neg ], "−D+(−n')";
          "+s*+t*", "−D+(+A−s*)", at [ Occ_at 1 ], "−D+(+A−t*)";
          "−s*+t*", "+A+s*", pred, "+A+t*" ];
      let goal = "±t*+A" in
      List.iter (fun equality -> bad [ equality; "±s*+A" ] goal (step subj goal))
        [ "±s*−t*"; "±s*+A"; "+s+t*"; "±s*+t"; "±s*+s*" ];
      bad [ "±s*+t*"; "±s*+A" ] goal (step pred goal);
      (* The addressed replacement would match the claim exactly, but
         a general term or a reflexive premise cannot supply two names. *)
      List.iter (fun (eq, host, goal) ->
          bad [ eq; host ] goal (step subj goal))
        [ "−s+t*", "−s+A", "−t*+A";
          "±s*+t", "−s*+A", "−t+A";
          "±s*+s*", "±s*+A", "±s*+A" ];
      bad [ "±s*+t*"; "−D+(+s*+s*)" ] "−D+(+t*+t*)"
        (step (at [ Occ_at 1 ]) "−D+(+t*+t*)"));
  test "all cited lines must precede their use and lead to this question"
    (fun () ->
      let k = compile (ada ^ "\n" ^ reader) in
      let replay = verified k outside in
      check (replay outside_steps) "control";
      let first_line = List.hd outside_steps in
      List.iter (fun steps -> check (not (replay steps)) "accepted a broken chain")
        [ []; [ first_line ]; (IN second, "±Ada*−(−Reader)") :: outside_steps;
          [ first_line; IN second, outside ]; [ first_line; IN (Line 2), outside ];
          [ first_line; IN (Line 0), outside ]; [ first_line; IN (Line 3), outside ];
          [ first_line; IN (Line min_int), outside ];
          [ first_line; IN (Premise 3), outside ]; [ first_line; IN (Premise 0), outside ];
          [ first_line; IN (Premise max_int), outside ] ];
      let detached = [ first_line; IN (Line 1), outside; first_line; IN (Line 3), outside ] in
      check (not (replay detached)) "accepted disconnected valid steps";
      (* Substituting the claimed identity into reflexivity would give
         the right text, but that identity must already be justified. *)
      let identity = "±s*+t*" in
      let circular n = Identity (Line n, first, subj), identity in
      bad [ "±t*+t*" ] identity [ circular 1 ];
      bad [ "±t*+t*" ] identity [ circular 2; circular 1 ]);
  test "a derivation cannot bypass consistency, name checking or report replay"
    (fun () ->
      let k = compile ada in
      let r = ok (S.ask k outside) in
      let replay proof = ok (S.verify_derivation k outside proof outside_steps) in
      check (replay r) "control";
      check (not (replay { r with profile = "atomic-0.1" })) "wrong profile";
      check (not (replay { r with inputs = [] })) "missing premises";
      check (not (replay (ok (S.ask k reader)))) "different question";
      let conflict = compile (ada ^ "\n±Ada*+Staff") in
      check (not (ok (S.verify_derivation conflict outside (ok (S.ask conflict outside))
                       outside_steps))) "derived through conflict";
      let malformed = one (IN first) "−A+" in
      ignore (refused Syntactic (S.verify_derivation k outside r malformed));
      List.iter (fun (base, question, report) ->
          check (S.verify_derivation base question report malformed = Ok false)
            "parsed a claim after rejecting the answer")
        [ k, outside, { r with inputs = [] };
          conflict, outside, ok (S.ask conflict outside);
          k, "±Ada*+Staff", ok (S.ask k "±Ada*+Staff") ];
      ignore (refused Name_resolution (S.verify_derivation k "±Ada*+New" r outside_steps));
      ignore (refused Outside_fragment
                (S.verify_derivation (compile (ada ^ "\n+A¹+B")) outside r outside_steps)));
  test "parse claims defensively and share one work allowance with answer replay"
    (fun () ->
      let k = compile ada in
      let r = ok (S.ask k outside) in
      let replay = S.verify_derivation k outside r in
      List.iter (fun (text, kind) ->
          let failure = refused kind (replay [ List.hd outside_steps; IN (Line 1), text ]) in
          check (failure.where = Some "derivation line 2") "missing step location")
        [ "−A+", Tfl.Safe.Syntactic; "+A+\xff", Lexical; "+A¹+B", Outside_fragment;
          "+A+(+B+(R+C))", Outside_fragment; String.make 65537 'a', Resource_limit ];
      ignore (refused Resource_limit (replay (List.init 1025 (fun _ -> IN first, reader))));
      let padded = reader ^ String.make 62000 ' ' in
      ignore (refused Resource_limit (replay (List.init 17 (fun _ -> IN first, padded))));
      let many = List.init 100 (fun i ->
          let parent = if i = 0 then first else Line i in
          (IN parent, if i mod 2 = 0 then "±Ada*−(−(+Reader−Staff))" else ada))
      in
      let steps = many @ [ Simp (Line 100, pred, 0), "±Ada*+(−Staff)"; IN (Line 101), outside ] in
      check (ok (replay steps)) "valid long chain";
      check (ok (S.verify_derivation ~max_work:8000 k outside r outside_steps)) "short proof";
      ignore (refused Resource_limit (S.verify_derivation ~max_work:8000 k outside r steps));
      (* The answer and parsed steps fit in 13,457 units. The rules,
         including parent reads, fit in 16,761. The combined check
         requires 30,218. A new allowance or free parents would pass. *)
      ignore (refused Resource_limit (S.verify_derivation ~max_work:27000 k outside r steps));
      check (ok (S.verify_derivation ~max_work:34000 k outside r steps)) "ample budget";
      check (ok (replay steps)) "allowance leaked into next check");
  finish "direct signed derivations"
