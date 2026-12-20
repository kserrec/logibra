open Harness
open Tfl.Answer_policy
module S = Tfl.Signed_terms
module E = Atomic_reference
let budget = Tfl.Derive.create_work_budget
let compile b facts = Result.get_ok (S.compile b facts)

let check_result atoms facts goal result =
  let vocabulary =
    List.map (fun (name, singular) -> Tfl.Ast.Atom { name; singular }) atoms
  in
  let census =
    E.enumerate ~fragment:Boolean ~cap:100_000 ~check_coverage:true
      ~vocabulary ?goal facts |> Result.get_ok
  in
  match result with
  | Closed _ -> check (census.satisfying = 0) "closed a satisfiable case"
  | Model rows ->
      check (census.satisfying > 0) "claimed an impossible model";
      let m = E.model_of_rows atoms rows in
      List.iter (fun a -> check (E.holds m a) (Tfl.Notation.print_proposition a)) facts;
      Option.iter (fun a -> check (not (E.holds m a)) "model satisfies goal") goal

let compare_answer facts query =
  let b = budget () in
  let program = compile b facts in
  let atoms = (S.vocabulary program).atoms in
  let symbols = List.concat_map (E.symbols_in Boolean) facts |> List.sort_uniq compare in
  check (List.map (fun (name, singular) -> Tfl.Ast.Atom { name; singular }) atoms = symbols)
    "wrong vocabulary";
  let answer = S.ask b program query in
  check (Tfl.Signed_replay.answer b (S.vocabulary program) facts query answer)
    "failed replay";
  (match answer with
   | Inconsistent proof -> check_result atoms facts None (Closed proof)
   | Compared { base; positive; negative } ->
       check_result atoms facts None (Model base);
       check_result atoms facts (Some query) positive;
       check_result atoms (query :: facts) None negative);
  answer

let example sources goal expected =
  let answer = compare_answer (List.map p sources) (p goal) in
  check (verdict answer = expected) (String.concat ", " sources ^ " |- " ^ goal)

let () =
  test "positive association moves a conjunct across the main pair only with its witness"
    (fun () ->
      example ["+A+(+B+C)"] "+(+A+B)+C" Yes;
      example ["+(+A+B)+C"] "+A+(+B+C)" Yes;
      example ["−A+(+B+C)"] "−(+A+B)+C" Yes;
      example ["−(+A+B)+C"] "−A+(+B+C)" Open;
      example ["+A+(+B+(+C+D))"] "+A+(+B+C+D)" Yes;
      example ["+A+(+B+C+D)"] "+A+(+B+(+C+D))" Yes);
  test "a definite name imports an individual even in a universal"
    (fun () ->
      example ["−a*+P"] "+a*+P" Yes;
      example ["+a*+P"] "−a*+P" Yes;
      example ["+a*+b*"] "±b*+a*" Yes;
      example ["−A+P"] "+A+P" Open);
  test "signed projection and separate witness cases finish at ordinary limits"
    (fun () ->
      example [ "−X+(+Y+Z)" ] "−X+Y" Yes;
      example [ "−X−(+Y+Z)" ] "−X−Y" Open;
      example [ "+A+B"; "+A+C" ] "+A+(+B+C)" Open;
      example [ "+A+B"; "−A+C" ] "+A+(+B+C)" Yes;
      example [ "±Ada*+(+Reader−Staff)" ] "±Ada*+Reader" Yes;
      example [ "±Ada*+(+Reader−Staff)" ] "±Ada*+Staff" No;
      example [ "±Ada*+(+Reader−Staff)"; "±Bea*+(+Reader−Staff)" ] "±Ada*+Bea*" Open;
      example [ "±Ada*+(+Reader−Staff)"; "±Ada*+Staff" ] "±Ada*+Reader" Conflict);
  test "hidden names, empty models and complements" (fun () ->
      example [ "−A−A"; "−(−A)+A"; "−A+(−A−A)" ] "+A+A" No;
      example [ "−A−A"; "−(−A)+A"; "−A+(−A−s*)" ] "+A+A" Conflict;
      example [ "+A+(−A*−B)" ] "+A−A*" Yes;
      example [ "±A*+(+\"A*\"−A)" ] "±A*+A" No;
      example [ "±a'+(+A−a'*)" ] "±a'−a'*" Yes;
      example [ "±s*+(−(−A−B))"; "±s*−A" ] "±s*+B" Yes);
  test "three witnesses forced onto two names, allowing coincidence"
    (fun () ->
      let cover = p "−(−s*−t*)+(+A−A)" in
      let choices = List.map p [ "+A+B"; "+A−B"; "+(−A)+B"; "+(−A)−B" ] in
      let conflicts = ref 0 in
      List.iter (fun a -> List.iter (fun b -> List.iter (fun c ->
          let answer = compare_answer [ cover; a; b; c ] (p "±s*+t*") in
          let distinct = List.length (List.sort_uniq compare [ a; b; c ]) in
          check (verdict answer = (match distinct with 1 -> Open | 2 -> No | _ -> Conflict))
            "wrong witness capacity";
          match answer with
          | Inconsistent (S.Join _) -> incr conflicts
          | Inconsistent _ -> failwith "the obstruction is joint"
          | Compared _ -> ()) choices) choices) choices;
      check (!conflicts = 24) "three incompatible witnesses require a joint refutation");
  test "signed questions agree with the census for each sign and nested position"
    (fun () ->
      let terms = [ "A"; "B"; "s*"; "(−s*)"; "(+A−B)"; "(−(−A−B))";
                    "(+A−(+B+s*))"; "(−(−A))" ] in
      let sides = List.concat_map (fun t -> [ "+" ^ t; "−" ^ t ]) terms in
      let base = List.map p [ "−A+A"; "−B+B"; "−s*+s*" ] in
      List.iter
        (fun source ->
          let facts = p source :: base in
          List.iter
            (fun l -> List.iter (fun r ->
                 let q = l ^ r in
                 try ignore (compare_answer facts (p q)) with
                 | Failure message -> failwith (source ^ " |- " ^ q ^ " " ^ message))
                sides)
            ("±s*" :: sides))
        [ "−A+(+A−B)"; "−(+A−B)+s*"; "+(−s*)+(−(−A−B))";
          "±s*+(+A−B)"; "+A+(+B+s*)"; "−(−A−B)−s*" ]);
  test "class equivalence requires both disagreement directions" (fun () ->
      let compare a b expected =
        let left = p a and right = p b in
        let v, forward, backward = S.disagreement (budget ()) left right in
        let replay = Tfl.Signed_replay.check (budget ()) v in
        check (replay [ left ] (Some (right, false)) forward
               && replay [ right ] (Some (left, false)) backward) "disagreement replay";
        check_result v.atoms [ left ] (Some right) forward;
        check_result v.atoms [ right ] (Some left) backward;
        let impossible = function Closed _ -> true | Model _ -> false in
        check ((impossible forward, impossible backward) = expected) (a ^ " / " ^ b)
      in
      compare "−X+(+Y+Z)" "−X+Y" (true, false);
      compare "−X−Y" "−X−(+Y+Z)" (true, false);
      compare "−D+(+A+(+B−C))" "−D+(+A+B−C)" (true, true);
      compare "−A+(−(−B−C))" "−A−(−B−C)" (true, true);
      compare "+a+a" "−(−a)+a" (false, false);
      compare "±s*−s*" "+A−A" (true, true));
  test "unrelated choices cannot bury a forced contradiction" (fun () ->
      let extras = List.init 64 (fun i -> p (Printf.sprintf "−X%d+X%d" i i)) in
      List.iter
        (fun clash ->
          let facts = List.map p clash @ extras in
          List.iter
            (fun ps ->
              let b = budget ~limit:50_000 () in
              match S.consistency b (compile b ps) with
              | Closed _ -> ()
              | Model _ -> failwith "inconsistent requirements")
            [ facts; List.rev facts ])
        [ [ "+A−A" ]; [ "+(+A+B)−A" ]; [ "+A+(+B−A)" ];
          (* A particular always comes before universals at its witness.
             Two universal constraints on a fixed name can also follow
             every unrelated choice in the same list. *)
          [ "±s*+A"; "±s*−A" ]; [ "±s*+(+A−B)"; "±s*+B" ] ]);
  test "projection needs no expansion into all combinations of alternatives"
    (fun () ->
      let parts =
        List.init 40 (fun i -> Printf.sprintf "+(−(−X%d−Y%d))" i i)
      in
      let src = "±a*+(" ^ String.concat "" parts ^ ")" in
      let b = budget () in
      let k = compile b [ p src ] in
      List.iter
        (fun part ->
          let q = p ("±a*" ^ part) in
          check (verdict (S.ask (budget ()) k q) = Yes) "missing conjunct")
        [ List.hd parts; List.nth parts 17; List.nth parts 39 ]);
  test "unsupported mixtures and absent names are distinct from limits" (fun () ->
      let facts = [ p "−A+(+B−C)" ] in
      let program = compile (budget ()) facts in
      List.iter (fun source ->
          let mixed = p source in
          check (S.compile (budget ()) (facts @ [ mixed ]) = Error 1) "wrong premise";
          match Tfl.Safe.guard (fun () -> S.ask (budget ()) program mixed) with
          | Error { kind = Outside_fragment; _ } -> ()
          | _ -> failwith source)
        [ "+A¹+B"; "+A+(+B+[C])"; "+A+(+B+(R+C))"; "±(+B−C)+A"; "+A+(+B±C*)" ];
      check (S.unknown program (p "−A+(−(−B−C*))") = Some ("C", true))
        "missing fixed reference";
      let query = p "−A+B" in
      let b = budget () in
      let expected = S.ask b program query in
      let cost = b.limit - b.remaining in
      (match Tfl.Safe.guard (fun () -> S.ask (budget ~limit:(cost - 1) ()) program query) with
       | Error { kind = Resource_limit; _ } -> ()
       | _ -> failwith "the last check must share the request budget");
      check (S.ask (budget ~limit:cost ()) program query = expected) "failed recovery");
  finish "signed unary decisions"
