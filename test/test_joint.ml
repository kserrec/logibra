(* Compare the actual assignments, as well as the verdicts, with the
   independent unary semantics. Only tiny vocabularies are used here. *)
open Harness
module D = Tfl.Decide
module R = Atomic_reference

let denotation rows atom =
  let contains row =
    List.exists
      (fun (l : D.lit) ->
        l.pol && Tfl.Ast.Atom { name = l.l_name; singular = l.l_singular } = atom)
      row
  in
  List.mapi (fun i row -> (i, contains row)) rows |> List.filter_map
    (fun (i, yes) -> if yes then Some i else None)

let check_model props rows =
  let names, predicates =
    List.concat_map R.symbols props |> List.sort_uniq compare |> List.partition R.fixed
  in
  let owner a =
    match denotation rows a with
    | [ i ] -> (a, i)
    | _ -> failwith ("not a singleton: " ^ Tfl.Notation.print_term a)
  and subset a =
    (a, List.fold_left (fun bits i -> bits lor (1 lsl i)) 0 (denotation rows a))
  in
  let m : R.model =
    { size = List.length rows; names = List.map owner names;
      predicates = List.map subset predicates }
  in
  List.iter
    (fun prop ->
      check (R.holds m prop) ("false in assignment: " ^ Tfl.Notation.print_proposition prop))
    props

let compare_set sources =
  let props = List.map p sources in
  let consistent =
    match R.enumerate ~cap:250_000 props with
    | Error _ -> failwith "comparison would not be exhaustive"
    | Ok r -> r.satisfying > 0
  in
  List.iter
    (fun ps ->
      match D.check_closure ps with
      | D.Model rows when consistent -> check_model ps rows
      | D.Clash _ when not consistent -> ()
      | _ -> failwith ("wrong decision: " ^ String.concat ", " sources))
    [ props; List.rev props ];
  consistent

let cover = "−(−a*)+b*"

let () =
  test "every triple of signed X/Y witnesses under two-name coverage"
    (fun () ->
      let points = [ "+X+Y"; "+X−Y"; "+(−X)+Y"; "+(−X)−Y" ] in
      let fitting = ref 0 and closed = ref 0 in
      List.iter (fun x ->
          List.iter (fun y ->
              List.iter (fun z ->
                  if compare_set [ cover; x; y; z ] then incr fitting
                  else incr closed)
                points)
            points)
        points;
      (* 4 choices, then 3 remaining, then 2 remaining for three distinct
         types. Exactly those 24 triples require a third individual. *)
      check (!closed = 24 && !fitting = 40) "signed witness table");
  test "aliases, forced identities, overlapping covers and ordinary assignments"
    (fun () ->
      let pair = [ "+P+P"; "+(−P)−P" ] in
      List.iter
        (fun ps -> check (compare_set ps) (String.concat " " ps))
        [
          []; [ "−P−P"; "−(−P)+P" ];
          [ cover; "±c'+P"; "±a*−P" ];
          [ cover; "±a*+b*"; "+P+P" ];
          [ cover; "−(−b*)+c*" ] @ pair;
          [ "−(−a*)+M"; "−M+b*"; "+P+P"; "+(−P)−P" ];
          [ "±a'−a'*"; "−(−a')+a'*" ];
          [ "+X+Y"; "+X−Y"; "+(−X)+(−X)" ];
        ];
      List.iter
        (fun ps -> check (not (compare_set ps)) (String.concat " " ps))
        [ [ cover; "−(−b*)+c*"; "−(−c*)+a*" ] @ pair;
          [ cover; "±a*+b*" ] @ pair;
          [ "−(−a')+b'"; "+P+Q"; "+P−Q"; "+(−P)+(−P)" ] ]);
  test "the proof of B closes every choice on a conflicting pair" (fun () ->
      let premises = List.map p [ cover; "+X+Y"; "+X−Y" ] in
      let result = D.check_argument premises (p "−(−X)+X") in
      (* Points 1,2,3 have pairwise incompatible requirements.
         Points 4,5 own the names. Check the full tree without the solver. *)
      let rec replay placed next = function
        | D.Closed owner ->
            check (List.length (List.filter (( = ) owner) placed) >= 2)
              "leaf has no conflict"
        | D.Split (witness, branches) ->
            check (witness = next && next <= 3) "wrong witness";
            check (List.map fst branches = [ 4; 5 ]) "missing an owner";
            List.iter (fun (owner, sub) -> replay (owner :: placed) (next + 1) sub)
              branches
      in
      match result.certificate with
      | Some { branches = Some tree; clash = None; point = []; _ } -> replay [] 1 tree
      | _ -> failwith "the joint proof is not a local clash");
  test "both support attempts draw on the same work budget" (fun () ->
      let premises = [ p cover ] and q = p "+P+P" in
      let cost goal =
        let work_budget = Tfl.Derive.create_work_budget () in
        let r = D.check_argument ~work_budget premises goal in
        check (r.verdict = Invalid) "expected a model";
        work_budget.limit - work_budget.remaining
      in
      let yes = cost q and no = cost (Tfl.Infer.contradictory q) in
      let ask max_work = Tfl.Program.query_prop ~max_work premises q in
      check (yes > 0 && no > 0) "both searches must charge work";
      (match ask (yes + no - 1) with
      | exception Tfl.Derive.Work_limit_exceeded _ -> ()
      | _ -> failwith "second attempt reset its budget");
      let answer = ask (yes + no) in
      check (answer.q_verdict = Q_unknown && answer.support = None)
        "exact budget should decide neither follows");
  test "a local consistency proof uses the remaining budget" (fun () ->
      let program = List.map p [ "+A+B"; "−A−B" ] in
      let work_budget = Tfl.Derive.create_work_budget () in
      ignore (D.check_closure ~work_budget program);
      let cost = work_budget.limit - work_budget.remaining in
      let check_program = Tfl.Program.check_program_consistency in
      (match check_program ~max_work:cost program with
      | exception Tfl.Derive.Work_limit_exceeded limit ->
          check (limit = cost) "lost the caller's budget"
      | _ -> failwith "second proof drew on a fresh budget");
      let result = check_program program in
      check (not result.consistent && Option.is_some result.c_proof)
        "ordinary clash must retain its proof");
  finish "joint assignment"
