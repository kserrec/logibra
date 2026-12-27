(* 1.4 acceptance: unit tests for inference core A, ported from the D2
   sections of engine/tfl.test.js that this layer covers — canonical equality
   (Com / Assoc / DN / wild quantity, incl. pairing-subscript noise), the
   immediate inferences (EN / IN / Contrap), and the validateProp engine
   guards. P/Z, rules, and derivation tests arrive with 1.5. *)

open Tfl.Notation
open Tfl.Infer
open Harness

let eq_up_to a b = prop_eq_up_to (p a) (p b)

let () =
  (* Canonical equality (Com / Assoc / DN / wild quantity) *)
  test "A-form does not convert" (fun () ->
      check (not (eq_up_to "−S+P" "−P+S")) "A converted");
  test "I-form converts" (fun () -> check (eq_up_to "+S+P" "+P+S") "I");
  test "E-form converts" (fun () -> check (eq_up_to "−S−P" "−P−S") "E");
  test "O-form does not convert" (fun () ->
      check (not (eq_up_to "+S−P" "+P−S")) "O converted");
  test "double negation strips" (fun () ->
      check (eq_up_to "−(−(−S))+P" "−(−(−(−(−S))))+P") "DN");
  test "compounds commute and associate" (fun () ->
      check (eq_up_to "−(+A+(+B+C))+D" "−(+C+(+B+A))+D") "Com/Assoc");
  test "association respects the scope of each sign" (fun () ->
      let canonical src =
        let parsed = p src in
        validate_prop parsed;
        print_proposition (canon_prop parsed)
      in
      check_eq (canonical "−D+(+A+(+B−C))") "−D+(+A+B−C)";
      check_eq (canonical "−D+(+A−(+B+C))") "−D+(+A−(+B+C))";
      check (not (eq_up_to "−D+(+A−(+B+C))" "−D+(+A−B−C)"))
        "negating a group is different from negating each member");
  test "term operations agree with sets on domains through size two" (fun () ->
      let nested = parse_term "(+A+(+B−C))" in
      let flat = parse_term "(+A+B−C)" in
      let grouped = parse_term "(+A−(+B+C))" in
      let distributed = parse_term "(+A−B−C)" in
      let union = parse_term "(−(−A−B))" and twice = parse_term "(−(−A))" in
      let differences = ref 0 in
      for n = 0 to 2 do
        let full = (1 lsl n) - 1 in
        for a = 0 to full do
          for b = 0 to full do
            for c = 0 to full do
              let m : Semantics.model =
                { n; full; unary = [ ("A", a); ("B", b); ("C", c) ];
                  singular = []; rels = [] }
              in
              let eval t = Semantics.eval_term t m in
              check (eval union = a lor b) "inclusive union";
              check (eval twice = a) "double complement";
              check (eval nested = a land b land lnot c && eval flat = eval nested)
                "positive flattening changed membership";
              check (eval grouped = a land lnot (b land c)) "negative group";
              check (eval distributed = a land lnot (b lor c)) "two exclusions";
              if eval grouped <> eval distributed then incr differences
            done
          done
        done
      done;
      (* At a point the two terms differ for exactly two of the eight
         assignments. At size two, 6 × 6 assignments agree everywhere. *)
      check (!differences = 2 + (64 - (6 * 6)))
        "wrong counterexamples to negative flattening");
  test "singleton predicates can express identity or constrain a class"
    (fun () ->
      let member = p "±Ada*+A" and identity = p "±Ada*+Bea*" in
      let some = p "+A+Ada*" and every = p "−A+Ada*" in
      for ada = 0 to 1 do
        for bea = 0 to 1 do
          for a = 0 to 3 do
            let m : Semantics.model =
              { n = 2; full = 3; unary = [ ("A", a) ];
                singular = [ ("Ada", ada); ("Bea", bea) ]; rels = [] }
            in
            let holds formula = Semantics.eval_prop formula m in
            check (holds identity = (ada = bea)) "identity";
            check (holds (contradictory identity) = (ada <> bea)) "difference";
            check (holds member = (a land (1 lsl ada) <> 0)) "membership";
            check (holds some = holds member) "particular with singleton predicate";
            check (holds every = (a = 0 || a = 1 lsl ada)) "singleton upper bound"
          done
        done
      done);
  test "singular quantity is wild in equality" (fun () ->
      check (eq_up_to "+Socrates*+Wise" "−Socrates*+Wise") "+ vs −";
      check (eq_up_to "±Socrates*+Wise" "+Socrates*+Wise") "± vs +");
  test "identity statements convert through the wild reading" (fun () ->
      check (eq_up_to "±Twain*+Clemens*" "±Clemens*+Twain*") "identity Com");
  test "the four forms stay distinct" (fun () ->
      let forms = [ "−S+P"; "−S−P"; "+S+P"; "+S−P" ] in
      List.iter
        (fun a ->
          List.iter
            (fun b ->
              check (eq_up_to a b = (a = b)) (Printf.sprintf "%s vs %s" a b))
            forms)
        forms);
  test "identity pairing subscripts are canonical noise" (fun () ->
      check (eq_up_to "−Dog+(Sees₁₂−Cat)" "−Dog+(Sees−Cat)") "identity roles";
      check
        (not (eq_up_to "−Dog+(Sees₂₁−Cat)" "−Dog+(Sees−Cat)"))
        "swapped roles");
  test "compound keys preserve signs, quoted heads, multiplicity and role order" (fun () ->
      let canonical text = print_term (canon_term (parse_term text)) in
      check_eq (canonical {|(+Z+("two words"−A))|}) {|(+("two words"−A)+Z)|};
      check_eq (canonical {|(+Z−B+(R₂₁−C)+("two words"−A)+Z+(R₁₂−C))|})
        {|(+("two words"−A)+(R₂₁−C)+(R−C)+Z+Z−B)|});
  test "an ASCII suffix cannot hide a malformed relation head" (fun () ->
      let open Tfl.Ast in
      let head=Atom {name="é\xffR";singular=false} in
      let objects=[st Plus (parse_term "A")] in
      match canon_term (Rel {head;objects}) with
      | exception Parse_error {pos=1;end_pos=1;_} -> ()
      | _ -> failwith "wrong relation head diagnostic");
  test "canonical relation heads agree with full role decoding" (fun () ->
      let open Tfl.Ast in
      let digit i = Tfl.Notation.cp_to_string (0x2080+i) in
      for arity=2 to 10 do
        let objects=List.init (arity-1) (fun _ -> st Plus (parse_term "A")) in
        let digits=List.init arity (fun i -> digit ((i+1) mod 10)) in
        let suffix=String.concat "" digits in
        List.iter (fun name ->
            let head=Atom {name;singular=false} in
            let base,roles=head_roles name arity in
            let expected=make_head_name base roles in
            match canon_term (Rel {head;objects}) with
            | Rel {head=Atom a;_} -> check_eq a.name expected
            | _ -> failwith "relation shape changed")
          ["R";"☀";"R"^suffix;"☀"^suffix;suffix;"₁"^suffix;
           "R₃"^suffix;"R"^String.concat "" (List.rev digits)]
      done);
  test "subscripted heads round-trip through the printer" (fun () ->
      let src = "+Student+(Teaches₂₁−Philosopher)" in
      check (print_proposition (p src) = src) "round-trip");

  (* EN / IN / Contrap *)
  test "contradictory flips both signs (EN)" (fun () ->
      check (prop_eq_up_to (contradictory (p "−S+P")) (p "+S−P")) "A → O";
      check (prop_eq_up_to (contradictory (p "+S+P")) (p "−S−P")) "I → E";
      check
        (prop_eq_up_to
           (contradictory (p "±Socrates*+Wise"))
           (p "±Socrates*−Wise"))
        "singular EN");
  test "obversion (IN) is an equivalence" (fun () ->
      check (prop_eq_up_to (obverse (p "−S+P")) (p "−S−(−P)")) "A obverse";
      check (prop_eq_up_to (obverse (p "−S−P")) (p "−S+(−P)")) "E obverse";
      (* Self-inverse up to canonical Com: obverting an A twice passes through
         an E-form, whose canonical order may hand back the contrapositive. *)
      let twice = obverse (obverse (p "−S+P")) in
      let contrap =
        match contrapositive (p "−S+P") with
        | Some q -> q
        | None -> failwith "contrapositive of A missing"
      in
      check
        (prop_eq_up_to twice (p "−S+P") || prop_eq_up_to twice contrap)
        "A twice";
      check (prop_eq_up_to (obverse (obverse (p "−S−P"))) (p "−S−P")) "E twice");
  test "contraposition of A and O; none for I and E" (fun () ->
      (match contrapositive (p "−S+P") with
      | Some q -> check (prop_eq_up_to q (p "−(−P)+(−S)")) "A contrap"
      | None -> failwith "A contrap missing");
      (match contrapositive (p "+S−P") with
      | Some q -> check (prop_eq_up_to q (p "+(−P)−(−S)")) "O contrap"
      | None -> failwith "O contrap missing");
      check (contrapositive (p "+S+P") = None) "I contrap";
      check (contrapositive (p "−S−P") = None) "E contrap");
  test "tautology is the safe A-form −T+T" (fun () ->
      check (prop_eq_up_to (tautology (parse_term "Dog")) (p "−Dog+Dog")) "It");

  test "reuse preserves every occurrence and both orders of compound introduction" (fun () ->
      let module R = Tfl.Rules in
      let props = List.map (fun text ->
          let prop = canon_prop (p text) in
          prop, R.prepare ~cache_targets:true prop)
          ["−A+B"; "−A−C"; "+A+D"; "−A+E"; "±a*+A"; "−a*+B";
           "+D+(+A+(R+A))"; "−(−(R±a*))+A"; "−B+[+A+B]"; "−A+A"] in
      List.iter (fun (a, left) ->
          List.iter (fun (b, right) ->
              check (R.donate left right = R.apply_don a b) "wrong target or order";
              check (R.add left right = R.apply_add a b) "wrong Add order")
            (props @ List.rev props)) props);

  test "both Add orientations spend work even when the second line is a duplicate" (fun () ->
      let module D = Tfl.Derive in
      let a = p "−A+B" and b = p "−A+E" and c = p "−A+(+B+E)" in
      check (Tfl.Rules.apply_add a b = [c; c]) "expected both orientations";
      let run limit =
        let work_budget = D.create_work_budget ~limit () in
        let lines, _ =
          D.saturate ~max_lines:3 ~size_cap:4 ~rules:["Add"] ~work_budget
            (fun push -> List.iter (fun prop -> ignore (push prop "premise" [])) [a;b])
            (fun _ _ _ -> None)
        in
        check (Array.length lines = 3 && lines.(2).s_prop = c
               && lines.(2).parents = [1;0] && work_budget.remaining = 0)
          "duplicate changed parents or cost"
      in
      (* Inputs 2+2, one pair 4 and two candidates of weight 8. *)
      run 24;
      match run 23 with
      | exception D.Work_limit_exceeded 23 -> ()
      | () -> failwith "duplicate candidate went uncharged");

  test "saturation keys survive slot collisions, overflow and competing printer errors" (fun () ->
      let open Tfl.Ast in
      let module D = Tfl.Derive in
      let atom name = Atom {name;singular=false} in
      let a = atom "A" and b = atom "B" in
      let setup push =
        let insert prop = push prop "premise" [] in
        for i = 1 to 16 do
          ignore (insert (p (Printf.sprintf "−Pad%d+Dummy" i)))
        done;
        let pair x y = {subject=st Minus x; predicate=st Plus y} in
        let first = insert (pair a a) in
        check (first = Some 16 && insert (pair b a) = Some 17) "merged distinct atoms";
        List.iter (fun n ->
            let t = atom (String.make n 'y') in
            ignore (insert (pair a (Rel {head=b; objects=[st Minus t]}))))
          [244;245;246;257;4096];
        let bad = pair (atom "x\xff") (atom "zzz\xff") in
        let failure f =
          match f () with
          | exception Parse_error {message;pos;end_pos} -> message,pos,end_pos
          | _ -> failwith "malformed atom accepted" in
        check (failure (fun () -> insert bad) =
               failure (fun () -> print_proposition bad)) "wrong first printer error";
        check (insert (pair a a) = first) "lost original key" in
      let lines, _ = D.saturate ~max_lines:1 ~size_cap:16 setup (fun _ _ _ -> None) in
      check (Array.length lines = 23) "missing or extra lines";
      Array.iter (fun (l:D.sat_line) ->
          check_eq l.key (print_proposition l.s_prop)) lines);
  test "binary rules keep signed compound order on a populated board" (fun () ->
      let module D = Tfl.Derive in
      let run rule left right expected =
        let setup push =
          for i = 1 to 16 do
            ignore (push (p (Printf.sprintf "−Pad%d+Other%d" i i)) "premise" [])
          done;
          List.iter (fun text -> ignore (push (canon_prop (p text)) "premise" [])) [left;right] in
        let lines,_ = D.saturate ~rules:[rule] ~max_lines:19 ~size_cap:32 setup
            (fun _ _ _ -> None) in
        check (Array.length lines = 19 && lines.(18).parents = [17;16]) "binary parents";
        check_eq lines.(18).key expected in
      run "Add" "−S+(+Z−B)" "−S+(+A+A)" "−S+(+A+A+Z−B)";
      run "DON" "−S+(+M−B)" "−M+(+Z+A)" "−S+(+A+Z−B)");

  (* Engine guards *)
  test "wild quantity requires a singular term" (fun () ->
      match validate_prop (p "±Dog+Pet") with
      | () -> failwith "should have raised Engine_error"
      | exception Engine_error _ -> ());
  test "wild predicates are rejected" (fun () ->
      match validate_prop (p "+Dog±Pet*") with
      | () -> failwith "should have raised Engine_error"
      | exception Engine_error _ -> ());

  finish "infer unit tests"
