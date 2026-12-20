open Harness
open Tfl.Answer_policy
module R = Tfl.Runtime

let compile s = Result.get_ok (R.compile s)
let ask k q = Result.get_ok (R.ask k q)
let valid k q r = Result.get_ok (R.verify_answer k q r)
let reject k q r = check (not (valid k q r)) "accepted altered evidence"

let replay_cost k q r =
  let rec minimum low high =
    if high - low <= 1 then high
    else
      let max_work = (low + high) / 2 in
      match R.verify_answer ~max_work k q r with
      | Ok true -> minimum low max_work
      | Error { kind = Resource_limit; _ } -> minimum max_work high
      | _ -> failwith "exhausted replay must be a refusal"
  in
  check (valid k q r) "replay needs a passing upper bound";
  minimum 0 Tfl.Derive.default_max_work

let base = "−A+B\n±a*+A"
let goal = "±a*+B"
let cover = "−(−a*)+b*\n+X+Y\n+X−Y"
let all_x = "−(−X)+X"

let with_proof (r : R.ask_result) f =
  match r.answer with
  | Compared ({ positive = Closed tree; _ } as checks) ->
      { r with answer = Compared { checks with positive = Closed (f tree) } }
  | _ -> failwith "expected positive support"

let () =
  test "occurrences survive compilation, duplicates and non-BMP comments" (fun () ->
      let src = "-- 𐐀\n  −A+B -- omit\n\n−A+B\n±a*+A" in
      let k = compile src and q = "  ±a*+B " in
      let r = ask k q in
      check (valid (compile src) q r) "recompilation changed evidence";
      check (r.goal.id = 0 && r.goal.text = q
             && r.goal.span.start_pos.column = 3 && r.goal.span.end_pos.column = 8)
        "goal span or ID";
      match r.premises with
      | [ a; b; c ] ->
          check (a.id = 1 && b.id = 2 && c.id = 3 && a.text = "−A+B" && a.text = b.text)
            "duplicate IDs or leaked comments";
          check (a.span.start_pos.line = 2 && a.span.start_pos.codepoint_offset = 7
                 && a.span.end_pos.codepoint_offset = 11 && b.span.start_pos.line = 4)
            "premise spans";
          reject k q { r with premises = [ b; a; c ] };
          reject k q { r with premises = [ a; { b with id = 1 }; c ] };
          reject k q { r with premises = [ { a with span = b.span }; b; c ] };
          reject k q { r with premises = [ a; c ] };
          reject k q { r with goal = { r.goal with span = a.span } }
      | _ -> failwith "lost a source occurrence");
  test "source, query, dictionary and exact denial are bound to the result" (fun () ->
      let k = compile base in
      let r = ask k goal in
      check (valid k goal r) "positive answer";
      reject (compile "−A−B\n±a*+A") goal r;
      reject (compile "−A+B\n±a*+B") goal r;
      reject (compile "-A+B\n±a*+A") goal r;
      reject k "±a*−B" r;
      reject k goal { r with goal = { r.goal with text = "±a*−B" } };
      reject k goal { r with question = r.denial };
      reject k goal { r with denial = r.question };
      reject k goal { r with vocabulary = List.rev r.vocabulary };
      List.iter (fun work -> reject k goal { r with work })
        [ 0; -1; Tfl.Derive.default_max_work + 1 ];
      check (valid k goal { r with work = Tfl.Derive.default_max_work })
        "the work field reports a bounded cost, not an execution trace";
      reject k goal (with_proof r (fun _ -> R.Closed 2));
      (* Copying the new source bindings over an old proof is insufficient. *)
      let weaker = compile "−B+A\n±a*+A" in
      let other = ask weaker goal in
      reject weaker goal { r with premises = other.premises });
  test "wrong name assignments, malformed IDs and wrong polarity fail replay" (fun () ->
      let k = compile "±a*+A\n±b*−A" and q = "±a*−b*" in
      let r = ask k q in
      check (valid k q r) "name assignment";
      (match r.answer with
       | Compared ({ negative = Model [ [ 1; 2 ]; [ 3 ] ]; _ } as sides) ->
           List.iter
             (fun rows ->
               reject k q { r with answer = Compared { sides with base = rows } };
               reject k q { r with answer = Compared { sides with negative = Model rows } })
             [ []; [ [ 1; 3 ]; [ 2 ] ]; [ [ 1; 2 ]; [ 2; 3 ] ]; [ [ 1; 2 ] ];
               (* Duplicate a* on two individuals both satisfying A, then
                  repeat just a general predicate ID on one individual. *)
               [ [ 1; 2 ]; [ 1; 2 ]; [ 3 ] ]; [ [ 1; 1; 2 ]; [ 3 ] ];
               [ [ 1; 2; 2 ]; [ 3 ] ]; [ [ 2; 1 ]; [ 3 ] ];
               [ [ 0; 1; 2 ]; [ 3 ] ]; [ [ 1; 2 ]; [ 3; max_int ] ] ]
       | _ -> failwith "unexpected model");
      let k = compile "−A+B\n±a*+B" and q = "±a*+A" in
      let r = ask k q in
      match r.answer with
      | Compared ({ positive = Model _; negative = Model _; _ } as sides) ->
          check (valid k q r) "open answer";
          reject k q { r with answer = Compared { sides with positive = sides.negative } };
          reject k q { r with answer = Compared { sides with negative = sides.positive } };
          reject k q { r with answer = Compared { sides with positive = Closed (R.Closed 1) } }
      | _ -> failwith "expected open answer");
  test "every split, owner and leaf is checked, including nested branches" (fun () ->
      let k = compile cover in
      let r = ask k all_x in
      check (valid k all_x r) "joint proof";
      let rec changes = function
        | R.Closed _ -> [ R.Closed 0 ]
        | R.Split (id, cases) ->
            let rec change_one prefix = function
              | [] -> []
              | (owner, reason) :: rest as all ->
                  let replace branch = R.Split (id, List.rev_append prefix branch) in
                  [ replace rest; replace (List.hd all :: all);
                    replace ((id, reason) :: rest) ]
                  @ List.map (fun child -> replace ((owner, child) :: rest)) (changes reason)
                  @ change_one ((owner, reason) :: prefix) rest
            in
            R.Closed id :: R.Split (0, cases) :: R.Split (id, List.rev cases)
            :: change_one [] cases
      in
      match r.answer with
      | Compared { positive = Closed tree; _ } ->
          let altered = changes tree in
          check (List.length altered = 51) "missing a branch mutation";
          List.iter (fun t -> reject k all_x (with_proof r (fun _ -> t))) altered
      | _ -> failwith "no proof");
  test "a split cannot disregard a separate unnamed point" (fun () ->
      let k = compile "−a*+a*\n−b*+b*\n±a*+X\n±b*+X" in
      let r = ask k all_x in
      check (valid k all_x r && verdict r.answer = Open) "an unnamed non-X is allowed";
      match r.answer with
      | Compared sides ->
          let fake =
            R.Split (3, [ (1, R.Closed 1); (2, R.Closed 2) ])
          in
          reject k all_x { r with answer = Compared { sides with positive = Closed fake } }
      | _ -> failwith "no model");
  test "a contradictory graph without individuals still permits the empty model" (fun () ->
      let k = compile "−A+B\n−(−A)+B\n−A−B\n−(−A)−B" and q = "+A+B" in
      let r = ask k q in
      check (valid k q r && verdict r.answer = No) "empty-domain answer";
      reject k q { r with answer = Inconsistent (R.Closed 1) });
  test "try a local refutation against every binary clause set on two atoms"
    (fun () ->
      (* Four unit clauses and the four possible nontrivial binary clauses.
         The only witness is either unconstrained on A and B, or specifies
         one of them. Compare an offered closure even on satisfiable inputs. *)
      let clauses =
        [ "−A−A"; "−(−A)+A"; "−B−B"; "−(−B)+B";
          "−A+B"; "−A−B"; "−(−A)+B"; "−(−A)−B" ]
      in
      for mask = 0 to 255 do
        let selected = List.filteri (fun i _ -> mask land (1 lsl i) <> 0) clauses in
        List.iter
          (fun witness ->
            let facts = witness :: selected in
            let k = compile (String.concat "\n" facts) and q = "+C+C" in
            let offered = { (ask k q) with answer = Inconsistent (R.Closed 1) } in
            let report = Result.get_ok (Atomic_reference.enumerate ~cap:9 (List.map p facts)) in
            check (valid k q offered = (report.satisfying = 0))
              (Printf.sprintf "wrong closure on mask %d and %s" mask witness))
          [ "+C+C"; "+C+A"; "+C−A"; "+C+B"; "+C−B" ]
      done);
  test "premise conflict has its own refutation and replay budget" (fun () ->
      let k = compile (cover ^ "\n+(−X)+(−X)") in
      let r = ask k all_x in
      check (valid k all_x r && verdict r.answer = Conflict) "premise conflict";
      reject k all_x { r with answer = Inconsistent (R.Closed 1) };
      let edge = replay_cost k all_x r in
      check (R.verify_answer ~max_work:edge k all_x r = Ok true) "exact budget";
      (match R.verify_answer ~max_work:(edge - 1) k all_x r with
       | Error { kind = Resource_limit; _ } -> ()
       | _ -> failwith "did not exhaust");
      check (valid k all_x r) "replay poisoned later evidence");
  test "following implications to close a leaf spends the caller's work"
    (fun () ->
      let k =
        "+A−A" :: "+B0−B16" ::
        List.init 16 (fun i -> Printf.sprintf "−B%d+B%d" i (i + 1))
        |> String.concat "\n" |> compile
      in
      let q = "−A+A" in
      let r = ask k q in
      let leaf id = { r with answer = Inconsistent (R.Closed id) } in
      let max_work = replay_cost k q (leaf 1) in
      check (valid k q (leaf 2)) "the second point also closes";
      match R.verify_answer ~max_work k q (leaf 2) with
      | Error { kind = Resource_limit; _ } -> ()
      | _ -> failwith "proof checks escaped the shared budget");
  test "source setup and model checking draw on the same replay allowance"
    (fun () ->
      let q = "−A+A" in
      let count = 100 in
      let k = compile (String.concat "\n" (List.init count (fun _ -> q))) in
      let r = ask k q in
      let with_rows n =
        match r.answer with
        | Compared sides ->
            (* Both base models satisfy every tautology. Only the cost of
               checking the extra individuals can distinguish the inputs. *)
            let base = List.init n (fun _ -> []) in
            { r with answer = Compared { sides with base } }
        | _ -> failwith "expected consistent premises"
      in
      let bound = List.length r.vocabulary + count + 1 in
      check (valid k q (with_rows bound)) "model at the row bound";
      reject k q (with_rows (bound + 1));
      (* Allow enough for scanning rows, but less than the reservation
         for checking every premise on every additional individual. *)
      let larger = with_rows count in
      let max_work = replay_cost k q r + (count * count) - 1 in
      check (valid k q larger) "the larger model is valid";
      match R.verify_answer ~max_work k q larger with
      | Error { kind = Resource_limit; _ } -> ()
      | _ -> failwith "model checks escaped the shared budget");
  test "replay succeeds below the work required to repeat inference" (fun () ->
      let k =
        "+X0+X0" :: List.init 40 (fun i -> Printf.sprintf "−X%d+X%d" i i)
        |> String.concat "\n" |> compile
      in
      let q = "−X0+X0" and max_work = 50_000 in
      let result = ask k q in
      (match R.ask ~max_work k q with
       | Error { kind = Resource_limit; _ } -> ()
       | _ -> failwith "the control should exceed the search budget");
      check (R.verify_answer ~max_work k q result = Ok true)
        "checking the supplied evidence should fit");
  finish "atomic evidence replay"
