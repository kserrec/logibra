open Harness
open Tfl.Answer_policy
open Tfl.Ground_terms
module G = Ground_reference

let budget = Tfl.Derive.create_work_budget
let parse s = classify (p s)
let run sources goal =
  let b = budget () in
  let k = compile b (List.map parse sources) and q = parse goal in
  let result = ask b k q in
  check (replay b k q result) "replay failed";
  k, q, result

let total = ref 0 and exercised = ref 0

(* Check every returned interpretation independently of the solver,
   including models where a missing tuple makes the question false. *)
let compare_case sources goal =
  let facts = List.map p sources and question = p goal in
  let census = G.enumerate ~cap:100_000 facts question |> Result.get_ok in
  total := !total + census.examined;
  incr exercised;
  let k, _, answer = run sources goal in
  let expected = match census.yes,census.no with
    | 0,0 -> Conflict | 0,_ -> No | _,0 -> Yes | _ -> Open
  in
  check (verdict answer = expected) (String.concat ", " sources ^ " |- " ^ goal);
  let inspect value (m:model) =
    let domain = Atomic_reference.model_of_rows (vocabulary k).atoms m.rows in
    let tables = Relations.elements (relations k) |> List.map (fun (name,arity) ->
        check (arity = 2) "wrong arity";
        name, List.fold_left (fun bits -> function
          | ((rel,2), [i;j]) when rel = name ->
              check (i>=0 && i<domain.size && j>=0 && j<domain.size) "nonexistent row";
              bits lor (1 lsl (i*domain.size+j))
          | _ -> bits) 0 m.tuples) in
    let model = {G.domain; tables} in
    List.iter (fun f -> check (G.holds model (G.claim f)) "model fails premise") facts;
    Option.iter (fun v -> check (G.holds model (G.claim question) = v) "wrong query value") value
  in
  let side v = function Model m -> inspect (Some v) m | Closed _ -> () in
  match answer with
  | Inconsistent _ -> ()
  | Compared {base;positive;negative} -> inspect None base; side false positive; side true negative

let a = "±a*+(R±b*)"
let opposite = "±b*−(R±a*)"
let equal = "±a*+b*"
let distinct = "±a*−b*"

let () =
  test "role order, polarity, names, conversion and independent unknowns" (fun () ->
      List.iter (fun facts ->
          List.iter (compare_case facts)
            [a; opposite; "±b*+(R₂₁±a*)"; "±b*+(R±a*)"; "±a*+(R±a*)";
             "±b*−(R₂₁±b*)"; equal; distinct; "+(R±b*)+a*"; "−(R±b*)−a*"])
        [[a];[a;equal];[a;distinct];[a;opposite];[a;opposite;equal];
         ["−(R₂₁±b*)−a*"];[a;"±b*−(R₂₁±a*)"]];
      compare_case [a; "±b*+(T±a*)"] "±a*+(T±b*)";
      compare_case [a] "−a*+(R₁₂−b*)";
      compare_case [a] "+a*+(R+b*)";
      compare_case [a; "±a*+(+A−B)"; "±b*+B"] distinct;
      compare_case [a; "+A−a*"] "±b*+A";
      compare_case [a; "±c*−(R±b*)"] "±a*−c*";
      compare_case ["±x'+(R±x')"] "±x'+(R₂₁±x')");
  test "all two-fact combinations over two names and one head" (fun () ->
      let names = ["a*";"b*"] in
      let edges = List.concat_map (fun x -> List.concat_map (fun y ->
          List.map (fun sign -> "±"^x^sign^"(R±"^y^")") ["+";"−"]) names) names in
      let cases = equal :: distinct :: edges in
      List.iter (fun x -> List.iter (fun y ->
          List.iter (fun q -> compare_case ["±a*+a*";"±b*+b*";a;x;y] q) cases)
          cases) cases);
  test "both coordinates are alternatives and each needs evidence" (fun () ->
      let k,q,answer = run [a;opposite;equal] distinct in
      let reject proof =
        check (not (replay (budget ()) k q (Inconsistent proof))) "accepted bogus closure"
      in
      match answer with
      | Inconsistent (Separate (i,j,([1,left; 2,right] as children))) ->
          check (i=1 && j=2) "wrong tuple sources";
          reject (Separate (i,j,[1,left]));
          reject (Separate (i,j,[1,left;1,right]));
          reject (Separate (i,j,List.rev children));
          reject (Separate (i,j,children @ [3,right]));
          reject (Separate (i,j,[1,left; 2,Separate (i,3,[])]));
          let open Tfl.Signed_terms in
          reject (Separate (i,j,[1,left; 2,Classes (Impossible (0,Fails 0))]));
          reject (Separate (i,i,children));
          reject (Separate (i,i,[]));
          reject (Separate (i,3,children));
          reject (Separate (i,0,children))
      | _ -> failwith "expected a tuple clash with two branches");
  test "only the same relation can clash, including with the assumed denial" (fun () ->
      let k,_,_ = run [a; "±a*−(T±b*)"] a in
      check (not (verify_consistency (budget ()) k (Closed (Separate (1,2,[])))))
        "opposite signs of different relations are compatible";
      let k,q,answer = run [a] a in
      let duplicate = {rows=[[1;1;2]];tuples=[(("R",2),[0;0])]} in
      check (not (verify_consistency (budget ()) k (Model duplicate)))
        "correct tuple membership cannot validate a malformed signed row";
      match answer with
      | Compared r ->
          check (not (replay (budget ()) k q (Compared {r with positive=Model r.base})))
            "a premise model containing the edge cannot satisfy its denial"
      | _ -> failwith "unexpected conflict");
  test "separation can succeed on either side and model edits fail" (fun () ->
      let check_case facts q =
        let k,query,answer = run facts q in
        check (verdict answer = Yes) q;
        match answer with
        | Compared r ->
            let reject tuples =
              check (not (replay (budget ()) k query
                (Compared {r with base={r.base with tuples}}))) "accepted changed table"
            in
            reject []; reject [(("R",2),[0;999])]; reject [(("R",3),[0;0;0])];
            reject (r.base.tuples @ r.base.tuples)
        | _ -> failwith "unexpected conflict"
      in
      check_case [a;"±c*−(R±d*)";"±a*+c*"] "±b*−d*";
      check_case [a;"±c*−(R±d*)";"±b*+d*"] "±a*−c*");
  test "admission, limits and fresh recovery" (fun () ->
      List.iter (fun s -> match parse s with
          | exception Tfl.Infer.Engine_error _ -> ()
          | _ -> failwith ("unexpected tuple admission "^s))
        ["±a*+(R₁₁±b*)"; "±a*+(R₃±b*)"; "±a*+(\"R₀₁\"±b*)";
         "±a*+(R'₂₁±b*)"; "±a*+(R*±b*)"; "+A+(R±a*)"; "−(R±a*)+b*";
         "±a*+(R+B)"; "+a*¹+(R±b*)"; "±a*+(R±b*±c*)"];
      let k,q,r = run [a;opposite;equal] a in
      check (not (known k (parse "±c*+(R±b*)")) && not (known k (parse "±a*+(X±b*)")))
        "unknown symbol";
      let limited f = match f (budget ~limit:25 ()) with
        | exception Tfl.Derive.Work_limit_exceeded 25 -> ()
        | _ -> failwith "expected work refusal"
      in
      limited (fun b -> ask b k q);
      limited (fun b -> replay b k q r);
      check (ask (budget ()) k q = r) "recovery changed the answer");
  Printf.printf "Compared %d questions across %d interpretations\n" !exercised !total;
  finish "ground decisions"
