open Harness
open Atomic_reference
open Tfl.Notation

let exact ?(cap = 40_000) ?goal ?(coverage = false) facts =
  match enumerate ~fragment:Boolean ~cap ?goal ~check_coverage:coverage facts with
  | Ok r -> r
  | Error Unmodeled -> failwith "unmodeled Boolean input"
  | Error Cap_exceeded -> failwith "model cap exceeded"
  | Error Overflow -> failwith "model count overflow"

let check_countermodel facts goal model =
  List.iter (fun fact -> check (holds model fact) (print_proposition fact)) facts;
  check (not (holds model goal)) ("expected false " ^ print_proposition goal)

let examples () =
  test "a negative group permits membership in one of its parts" (fun () ->
      let yes = exact ~goal:(p "−X+Y") [ p "−X+(+Y+Z)" ] in
      check (yes.bound = 1 && yes.examined = 9 && yes.satisfying = 0)
        "failed positive simplification";
      let facts = [ p "−X−(+Y+Z)" ] and goal = p "−X−Y" in
      let r = exact ~goal facts in
      check (r.examined = 9 && r.satisfying = 1) "one-point counterexample";
      check_countermodel facts goal (Option.get r.first);
      (* The roadmap example also makes Z nonempty. *)
      check_countermodel facts goal
        { size = 2; names = [];
          predicates = [ (parse_term "X", 1); (parse_term "Y", 1); (parse_term "Z", 2) ] });
  test "two witnesses may differ unless the second property is reusable"
    (fun () ->
      let facts = [ p "+A+B"; p "+A+C" ] and goal = p "+A+(+B+C)" in
      let r = exact ~goal facts in
      check (r.requirements = 2 && r.bound = 2 && r.examined = 73 && r.satisfying = 2)
        "only the two orders of distinct witnesses refute the goal";
      check_countermodel facts goal (Option.get r.first);
      check_countermodel facts goal
        { size = 2; names = [];
          predicates = [ (parse_term "A", 3); (parse_term "B", 1); (parse_term "C", 2) ] };
      let shared = exact ~goal [ p "+A+B"; p "−A+C" ] in
      check (shared.satisfying = 0 && shared.bound = 1) "lost the shared A";
      check ((exact ~goal:(p "±s*+(+B+C)") [ p "±s*+B"; p "±s*+C" ]).satisfying = 0)
        "a fixed name picks the same witness");
  test "a complemented singleton still denotes and can require an outsider"
    (fun () ->
      let r = exact [ p "+A+(−B−s*)" ] in
      let m = Option.get r.first in
      check (r.name_count = 1 && r.bound = 2 && m.size = 2 && r.satisfying = 8)
        "include both the named individual and the witness";
      check (holds m (p "+A+(−s*)")) "witness must lie outside the singleton";
      let hidden = p "−(+A−A)+(−(−s*−t'))" in
      let r = exact [ hidden; p "±s*+t'" ] in
      check (r.name_count = 2 && (Option.get r.first).size = 1) "names may coincide";
      let r = exact [ hidden; p "±s*−t'" ] in
      check ((Option.get r.first).size = 2) "explicit difference";
      let r = exact [ hidden; p "−A−A"; p "−(−A)+A" ] in
      check (r.name_count = 2 && r.satisfying = 0)
        "an empty subject cannot hide a name from the vocabulary");
  test "coverage tests see compound universals and use the same census cap"
    (fun () ->
      let facts = [ p "−(−s*−t*)+(+A−A)"; p "+A+A" ] in
      let full = exact facts and small = exact ~coverage:true ~cap:20 facts in
      check (full.bound = 3 && full.examined = 90 && full.satisfying = 7)
        "full census";
      check (small.bound = 2 && small.examined = 18 && small.types_checked = 2
             && full.satisfying = small.satisfying) "lost a covered model";
      check (enumerate ~fragment:Boolean ~check_coverage:true ~cap:19 facts
             = Error Cap_exceeded) "unpaid coverage check";
      let open_case = exact ~coverage:true [ p "−(−s*+A)+s*"; p "+A+A" ] in
      check (open_case.bound = 2) "an unnamed non-A is still possible");
  test "reject inadmissible nested syntax before inspecting any model"
    (fun () ->
      List.iter
        (fun source ->
          let invalid = p source in
          check (enumerate ~fragment:Boolean ~cap:0 [ invalid ] = Error Unmodeled)
            ("premise " ^ source);
          check (enumerate ~fragment:Boolean ~goal:invalid ~cap:0 [] = Error Unmodeled)
            ("goal " ^ source))
        [ "+A+(+B+(R+C))"; "−(−(+A+[p]))+B"; "+A+(+B+(+C²+D))";
          "+A+(+B±s*)"; "+A¹+(+B−C)"; "±(+s*+A)+B"; "+A±(+B+C)" ])

let formulas =
  let terms =
    [ "A"; "B"; "s*"; "(+A−B)"; "(−(−A−B))"; "(+B−(+A−s*))";
      "(−A−s*)"; "(−(−A))" ]
  in
  let sides = List.concat_map (fun t -> [ "+" ^ t; "−" ^ t ]) terms in
  List.concat_map (fun s -> List.map (fun t -> p (s ^ t)) sides)
    ("±s*" :: sides)

(* Semantics computes whole sets by bit operations. The new reference
   tests membership one individual at a time. Compare both with explicit
   assignments, independently of the small-model bound. *)
let agreement () =
  let v : Semantics.vocab = { unary = [ "A"; "B" ]; singular = [ "s" ]; rels = [] } in
  let checked = ref 0 in
  let visit (old : Semantics.model) =
    let m =
      { size = old.n; names = [ (parse_term "s*", List.assoc "s" old.singular) ];
        predicates = List.map (fun (a, mask) -> (parse_term a, mask)) old.unary }
    in
    List.iter
      (fun a ->
        incr checked;
        let truth = holds m a in
        if truth <> Semantics.eval_prop a old then
          failwith (print_proposition a ^ " in " ^ Semantics.show_model old);
        if truth = holds m (Tfl.Infer.contradictory a) then
          failwith ("bad denial of " ^ print_proposition a))
      formulas;
    false
  in
  check (Semantics.exhaustive_upto v ~max_n:3 ~cap:192) "sampling forbidden";
  for n = 0 to 3 do ignore (Semantics.iter_models v n ~cap:192 visit) done;
  check (!checked = 272 * (4 + 32 + 192)) "incomplete interpretation grid"

(* Compare the engine's actual rule outputs with a census evaluating
   the original premises and falsity of each conclusion. Check both
   directions of proposed equivalences. A cap refusal fails the test. *)
let rewrites () =
  let module I = Tfl.Infer in
  let module R = Tfl.Rules in
  let partners =
    List.map p [ "−A+B"; "−A−B"; "−B+(+A−s*)"; "−(+A−B)+s*";
                 "±s*+A"; "±s*+(+A−B)"; "+A+B"; "+A+(−(−A−B))" ]
  in
  let examined = ref 0 in
  let implication rule facts goal =
    let r = exact ~goal facts in
    examined := !examined + r.examined;
    if r.satisfying <> 0 then
      failwith
        (Printf.sprintf "%s: %s does not imply %s" rule
           (String.concat ", " (List.map print_proposition facts))
           (print_proposition goal))
  in
  let equivalent rule a b =
    implication rule [ a ] b;
    implication rule [ b ] a
  in
  let rule name apply =
    let steps = ref 0 in
    let check_step facts results =
      List.iter (fun result -> incr steps; implication name facts result) results
    in
    List.iter (apply check_step) formulas;
    check (!steps > 0) ("no " ^ name ^ " results");
    Printf.printf "%s %d " name !steps
  in
  List.iter
    (fun a ->
      I.validate_prop a;
      equivalent "canonical" a (I.canon_prop a);
      equivalent "obversion" a (I.obverse a);
      Option.iter (equivalent "contraposition" a) (I.contrapositive a))
    formulas;
  rule "Simp" (fun step a -> step [ a ] (R.apply_simp a));
  List.iter
    (fun (name, apply) ->
      rule name (fun step a ->
          List.iter (fun b -> step [ a; b ] (apply a b @ apply b a)) partners))
    [ ("Add", R.apply_add); ("DON", R.apply_don) ];
  Printf.printf "(%d formulas, %d interpretations including equivalences)\n"
    (List.length formulas) !examined

let () =
  examples ();
  test "membership agrees with sets and denial flips truth" agreement;
  test "Boolean rewrites preserve truth in all models through the bound" rewrites;
  finish "Boolean exhaustive reference"
