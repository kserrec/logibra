open Harness
open Atomic_reference

let prop = Tfl.Notation.parse_proposition
let term = Tfl.Notation.parse_term

let models ?policy ?vocabulary ?goal ?(cap = 40_000) premises =
  enumerate ?policy ?vocabulary ?goal:(Option.map prop goal) ~cap
    (List.map prop premises)

let exact = function
  | Ok report -> report
  | Error Unmodeled -> failwith "unexpected unmodeled formula"
  | Error Cap_exceeded -> failwith "unexpected cap refusal"
  | Error Overflow -> failwith "unexpected count overflow"

let first r = match r.first with Some m -> m | None -> failwith "no model"

let () =
  test "two universal constraints require the empty domain" (fun () ->
      let pair = [ "−A−A"; "−(−A)+A" ] in
      let r = exact (models pair) in
      check (r.policy = Allow_empty && r.bound = 0 && r.examined = 1
             && r.satisfying = 1 && (first r).size = 0) "lost the empty model";
      let r = exact (models ~policy:Nonempty pair) in
      check (r.policy = Nonempty && r.bound = 1 && r.examined = 2
             && r.satisfying = 0) "invented a nonempty model";
      let r = exact (models ~vocabulary:[ term "a*" ] pair) in
      check (r.bound = 1 && r.satisfying = 0) "explicit name must denote");
  test "declaration meanings match the explicit vocabulary in the reference"
    (fun () ->
      (* An object must denote. A general term may be empty. Compare
         direct vocabulary extension with the compiled self-statements.
         No production solver participates in either census. *)
      let empty_only = [ "−A−A"; "−(−A)+A" ] in
      let symbols =
        [ "A", "−A+A"; "B", "−B+B"; "a*", "±a*+a*"; "b'", "±b'+b'";
          "\"a*\"", "−\"a*\"+\"a*\"" ]
      in
      let rec subsets = function
        | [] -> [ [] ]
        | x :: xs ->
            let rest = subsets xs in
            rest @ List.map (fun chosen -> x :: chosen) rest
      in
      (* Two names, three predicates and two additional witnesses:
         sum n² × 2^(3n) through domain size four. *)
      let cap = 70_408 in
      let checked = ref 0 and examined = ref 0 in
      List.iter (fun chosen ->
          let vocabulary = List.map (fun (s, _) -> term s) chosen in
          let expanded = List.map snd chosen in
          List.iter (fun premises ->
              let directive (s, expected) =
                (if String.starts_with ~prefix:"±" expected then "@object " else "@term ") ^ s
              in
              let source = String.concat "\n" (List.map directive chosen @ premises) in
              let actual =
                Tfl.Runtime.compile source |> Result.get_ok |> Tfl.Runtime.statements
                |> List.map (fun (s : Tfl.Runtime.statement) -> s.proposition.tfl)
              in
              check (List.map prop actual = List.map prop (expanded @ premises))
                "declarations did not compile to the expected premises";
              List.iter (fun goal ->
                  let direct = exact (models ~cap ~vocabulary ?goal premises) in
                  let lowered = exact (models ~cap ?goal actual) in
                  check (direct = lowered) "self-statement changed the reference census";
                  incr checked;
                  examined := !examined + direct.examined)
                [ None; Some "−A+B"; Some "+A−B" ])
            [ []; empty_only; [ "−A+B" ]; [ "+A+B" ]; [ "±a*+b'" ]; [ "±a*−b'" ] ])
        (subsets symbols);
      check (!checked = 576) "declaration grid";
      check ((exact (models ("−B+B" :: empty_only))).satisfying = 1)
        "a general term forced a nonempty domain";
      check ((exact (models ("±a*+a*" :: empty_only))).satisfying = 0)
        "a fixed declaration failed to denote";
      Printf.printf "declaration reference: %d comparisons, %d interpretations per route\n"
        !checked !examined);
  test "only a denied universal needs an extra witness" (fun () ->
      let r = exact (models ~goal:"−P−P" []) in
      check (r.requirements = 1 && r.examined = 3 && r.satisfying = 1
             && (first r).size = 1) "missed the witness to a false universal";
      let r = exact (models ~goal:"+P+P" []) in
      check (r.requirements = 0 && (first r).size = 0) "particular has no import";
      let r = exact (models ~goal:"±s*+P" []) in
      check (r.name_count = 1 && r.requirements = 0 && r.satisfying = 1
             && (first r).size = 1) "ignored a goal-only name");
  test "all names denote even if mentioned only by universals" (fun () ->
      let r = exact (models [ "−(−a*)+b*" ]) in
      check (r.name_count = 2 && r.requirements = 0 && r.bound = 2
             && r.examined = 5 && r.satisfying = 3)
        "one coincidence and both two-person orders");
  test "the first two names may coincide while a third differs" (fun () ->
      let r = exact (models [ "±a'+b*"; "±a'−c*" ]) in
      let m = first r in
      let id name = List.assoc (term name) m.names in
      check (r.name_count = 3 && r.examined = 36 && r.satisfying = 8)
        "enumerate 1^3 + 2^3 + 3^3 assignments";
      check (m.size = 2 && id "a'" = id "b*" && id "b*" <> id "c*")
        "wrong denotations");
  test "quoted star and singular suffix have distinct identities" (fun () ->
      let r = exact (models [ "+\"A*\"−A*" ]) in
      check (r.name_count = 1 && (first r).size = 2)
        "the general term can have a member outside the singleton");
  test "a prime and a starred prime are distinct atom keys" (fun () ->
      let r = exact (models [ "±a'−a'*" ]) in
      check (r.name_count = 2 && (first r).size = 2) "collapsed the star");
  let split = [ "+X+Y"; "+X−Y" ] in
  let covered = "−(−a*)+b*" :: split in
  let goal = "−(−X)+X" in
  test "finding B has exactly four premise models and no countermodel" (fun () ->
      let r = exact (models covered) in
      check (r.examined = 4_740 && r.satisfying = 4 && (first r).size = 2)
        "two assignments of names times two assignments of Y";
      let r = exact (models ~goal ~cap:30_340 covered) in
      check (r.bound = 5 && r.requirements = 3 && r.examined = 30_340
             && r.satisfying = 0 && r.first = None) "B must follow";
      let denied = exact (models ("+(−X)+(−X)" :: covered)) in
      check (denied = r) "explicit denial and a false goal disagree");
  test "without coverage the denied goal needs a third person" (fun () ->
      let r = exact (models ~goal split) in
      check (r.bound = 3 && r.examined = 85 && r.satisfying = 12
             && (first r).size = 3) "three different witnesses";
      check (not (holds (first r) (prop goal))) "returned model satisfies the goal");
  test "seed 280067573 has no room for an anonymous witness" (fun () ->
      let premises = List.map prop [ "−(−x')+t*"; "+A+A"; "+(−D)−s*"; "+A+A" ] in
      let goal = prop "−(−s*)−D" in
      check (enumerate ~goal ~cap:1_000_000 premises = Error Cap_exceeded)
        "original census should refuse";
      let count cap = enumerate ~goal ~check_coverage:true ~cap premises in
      let r = exact (count 1_864) in
      check (r.types_checked = 4 && r.bound = 3 && r.examined = 1_860
             && r.satisfying = 0) "two different outsiders cannot fit";
      check (count 1_863 = Error Cap_exceeded) "type checks count against the cap");
  test "coverage can be indirect, supplied by denial, or absent" (fun () ->
      let compare ?goal sources covered =
        let premises = List.map prop sources and goal = Option.map prop goal in
        let run check_coverage =
          exact (enumerate ?goal ~cap:50_000 ~check_coverage premises)
        in
        let full = run false and reduced = run true in
        check (reduced.satisfying = full.satisfying) "different satisfying models";
        check ((reduced.bound < full.bound) = covered) "wrong coverage decision"
      in
      compare [ "−(−a*)+M"; "−M+b*"; "+P+P" ] true;
      compare ~goal:"+(−a*)−b*" [ "+P+P" ] true;
      compare [ "−(−a*)+M"; "−M−b*"; "+P+P" ] false;
      compare ~goal:"±b*+P" [ "−a*+P"; "+P+P" ] false);
  test "refuse before sampling, including when a witness exists early" (fun () ->
      check (models ~goal ~cap:30_339 covered = Error Cap_exceeded)
        "one model short of the full budget";
      check (models ~cap:2 [ "+P+P" ] = Error Cap_exceeded) "cap is cumulative";
      check (models ~cap:0 [] = Error Cap_exceeded) "empty model still costs one";
      check (models ~cap:1 [] |> exact |> fun r -> r.satisfying = 1)
        "refusal changed the next request");
  test "checked arithmetic refuses oversized model spaces" (fun () ->
      let atoms =
        List.init Sys.int_size (fun i -> term ("P" ^ string_of_int i))
      in
      check (models ~vocabulary:atoms ~policy:Nonempty ~cap:max_int []
             = Error Overflow) "predicate product overflow";
      let names =
        List.init Sys.int_size (fun i -> term ("a" ^ string_of_int i ^ "*"))
      in
      check (models ~vocabulary:names ~cap:max_int [] = Error Overflow)
        "name product overflow";
      let many = List.init Sys.int_size (fun _ -> "+P+P") in
      check (models ~cap:max_int many = Error Overflow) "mask shift overflow");
  test "finding A and non-unary or levelled syntax are unmodeled" (fun () ->
      List.iter
        (fun source ->
          check (models ~goal:"+B+B" [ source ] = Error Unmodeled) source;
          check (models ~goal:source [] = Error Unmodeled) source)
        [ "±s*+(R−A+B)"; "±s*+(R−A+(Q+B))"; "+(+M+N)+P"; "+[p]+Q";
          "+P^2+P"; "±A+B"; "+A±B" ]);
  test "signed literals agree with the general evaluator on every small model"
    (fun () ->
      let symbols = [ "A"; "B"; "s*"; "x'" ] in
      let terms = symbols @ List.map (fun t -> "(−" ^ t ^ ")") symbols in
      let signed sign terms = List.map (( ^ ) sign) terms in
      let sides = signed "+" terms @ signed "−" terms in
      let subjects = sides @ [ "±s*"; "±x'" ] in
      let forms =
        List.concat_map
          (fun s -> List.map (fun p -> prop (s ^ p)) sides)
          subjects
      in
      let v : Semantics.vocab =
        { singular = [ "s"; "x'" ]; unary = [ "A"; "B" ]; rels = [] }
      in
      let checks = ref 0 in
      let compare_model (old : Semantics.model) =
        let names = [ (term "s*", List.assoc "s" old.singular);
                      (term "x'", List.assoc "x'" old.singular) ] in
        let predicates = List.map (fun (p, mask) -> (term p, mask)) old.unary in
        let m = { size = old.n; names; predicates } in
        List.iter
          (fun p ->
            incr checks;
            if holds m p <> Semantics.eval_prop p old then
              failwith (Tfl.Notation.print_proposition p ^ " in " ^ Semantics.show_model old))
          forms;
        false
      in
      check (Semantics.exhaustive_upto v ~max_n:2 ~cap:64) "sampling forbidden";
      for n = 0 to 2 do
        ignore (Semantics.iter_models v n ~cap:64 compare_model)
      done;
      check (!checks = 288 * (4 + 64)) "missing a sign, formula or model");
  finish "atomic exhaustive reference"
