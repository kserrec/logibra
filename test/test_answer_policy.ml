open Harness
open Tfl.Answer_policy

let () =
  test "every completed pair retains both pieces of evidence in order" (fun () ->
      List.iter
        (fun (positive, negative, expected) ->
          let check = function
            | Base -> Ok (Model 0)
            | With_denial -> Ok positive
            | With_query -> Ok negative
          in
          let result = Result.get_ok (decide check) in
          Harness.check
            (result = Compared { base = 0; positive; negative }
             && verdict result = expected)
            "misclassified or lost evidence")
        [ (Closed 1, Model 2, Yes); (Model 1, Closed 2, No);
          (Model 1, Model 2, Open); (Closed 1, Closed 2, Conflict) ]);
  test "a premise conflict has no per-question supports" (fun () ->
      let result =
        decide (function
            | Base -> Ok (Closed 7)
            | _ -> failwith "asked a question of inconsistent premises")
      in
      check (result = Ok (Inconsistent 7)
             && verdict (Result.get_ok result) = Conflict) "lost premise conflict");
  test "stop at any unresolved check even after a proof" (fun () ->
      List.iter
        (fun reason ->
          List.iter
            (fun (first, stop, expected) ->
              let visited = ref [] in
              let probe step =
                visited := step :: !visited;
                if step = stop then Error reason
                else Ok (if step = Base then Model 0 else first)
              in
              check (decide probe = Error reason && List.rev !visited = expected)
                "lost refusal, attempted a later check or returned a partial result")
            [ (Model 1, Base, [ Base ]);
              (Model 1, With_denial, [ Base; With_denial ]);
              (Model 1, With_query, [ Base; With_denial; With_query ]);
              (Closed 1, With_query, [ Base; With_denial; With_query ]) ])
        [ "undetermined"; "outside_fragment"; "resource_limit"; "cancelled";
          "internal" ]);
  test "classify models of the original claim and its failure independently" (fun () ->
      let open Atomic_reference in
      let example (source, query, expected) =
        let premises = List.map p source and query = p query in
        let vocabulary = List.concat_map symbols premises in
        check (List.for_all (fun a -> List.mem a vocabulary) (symbols query))
          "example would add an atom";
        let evaluate ?goal facts =
          match enumerate ~vocabulary ?goal ~cap:40_000 facts with
          | Error _ -> failwith "reference refused"
          | Ok { first = Some model; _ } -> Ok (Model model)
          | Ok { first = None; _ } -> Ok (Closed ())
        in
        let result =
          decide (function
              | Base -> evaluate premises
              | With_denial -> evaluate ~goal:query premises
              | With_query -> evaluate (query :: premises))
          |> Result.get_ok
        in
        check (verdict result = expected) "unexpected database verdict";
        match result with
        | Inconsistent _ -> check (expected = Conflict) "unrelated conflict lost"
        | Compared { positive; negative; _ } ->
            let witness truth = function
              | Model m ->
                  check (List.for_all (holds m) premises && holds m query = truth)
                    "countermodel is for the other side"
              | Closed _ -> ()
            in
            witness false positive;
            witness true negative
      in
      List.iter example
        [ ([ "−A+B"; "±a*+A" ], "±a*+B", Yes);
          ([ "−A−B"; "±a*+A" ], "±a*+B", No);
          ([ "−A+B"; "±a*+B" ], "±a*+A", Open);
          ([ "−A+B" ], "+A+B", Open);
          ([ "−A−A"; "−(−A)+A" ], "+A+A", No);
          ([ "±a*+A"; "±a*−A" ], "±a*+A", Conflict);
          ([ "±a*+A"; "±a*−A"; "−Z+Z" ], "+Z+Z", Conflict);
          ([ "−(−a*)+b*"; "+X+Y"; "+X−Y" ], "−(−X)+X", Yes) ]);
  finish "checked answer policy"
