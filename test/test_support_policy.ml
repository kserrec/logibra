(* Boundary comparison. The named support operation must retain
   witnesses which classical consistency correctly refuses to promote. *)
open Harness
open Tfl.Answer_policy
module G = Tfl.Runtime.Ground
let ok = function Ok v -> v | Error e -> failwith e.Tfl.Safe.message
let reader="±a*+Reader" and denial="±a*−Reader" and book="±b*+Book"

let () =
  test "a classical conflict blocks even unrelated answers, with every source" (fun () ->
      List.iter (fun lines ->
          let k=Tfl.Runtime.compile (String.concat "\n" lines) |> Result.get_ok in
          List.iter (fun q ->
              let r=ok (G.ask k q) in
              check (List.map (fun (o:Tfl.Runtime.occurrence) -> o.text) r.inputs=lines &&
                     ok (G.verify_answer k q r)) "source loss";
              match r.result.answer with
              | Inconsistent _ -> ()
              | Compared _ -> failwith "classical explosion")
            [reader;denial;book;"±a*+Book"])
        [[reader;denial;reader;book];[book;reader;reader;denial]]);
  test "a derived conflict in classical mode is terminal" (fun () ->
      let open Tfl.Rule_engine in
      let source=String.concat "\n" [reader;book;"±a*−Flag"] in
      let rules=Tfl.Rule_syntax.[{body=["±?x+Reader"];head="±?x+Flag"}] in
      let r=ok (ask ~mode:Recursive ~source ~rules ~goal:book ()) in
      check (verdict r.evidence.answer=Conflict &&
             ok (verify ~mode:Recursive ~source ~rules ~goal:book r.evidence) &&
             List.map (fun s -> List.length s.additions) r.evidence.rounds=[1;0])
        "derived conflict");
  finish "support policy"
