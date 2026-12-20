open Harness
open Tfl.Poly_ground
open Tfl.Answer_policy
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let decide premises goal expected =
  let r=get (ask ~premises ~goal ()) in
  check (verdict r.answer=expected && get (verify ~premises ~goal r)) goal
let gift="±Ada*+(Gives±Bea*±Book*)"
let question="±?giver+(Gives±?recipient±?thing)"

let () =
  test "replay binds both tuple sources" (fun () ->
      let r=get (ask ~premises:[gift] ~goal:gift ()) in
      check_sources (fun ~premises ~goal -> verify ~premises ~goal r)
        ~original:gift ~respelled:(gift^" "));
  test "ordered tuples, signed queries and aliases for each arity" (fun () ->
      for n=2 to 9 do
        let repeated count=String.concat "" (List.init count (fun _ -> "±b*")) in
        let head=Tfl.Infer.make_head_name "R" (List.init n (fun i -> n-i)) in
        let original="±a*+(R"^repeated (n-1)^")" in
        let swapped="±b*+("^head^repeated (n-2)^"±a*)" in
        let negative="±b*-(R"^repeated (n-2)^"±a*)" in
        decide [original] swapped Yes;
        decide [original] negative Open;
        decide [original;negative] "±a*-b*" Yes;
        decide [original;negative;"±a*+b*"] swapped Conflict;
        let pattern="±?x+("^head^repeated (n-2)^"±a*)" in
        let r=get (find ~premises:[original] ~query:pattern ()) in
        check (List.map (fun row -> verdict row.report.answer) r.rows=[Open;Yes])
          "wrong assignment"
      done);
  test "who gave what to whom, including a permuted view and exact row proofs" (fun () ->
      let premises=[gift] in
      List.iter (fun query ->
          let r=get (find ~premises ~query ()) in
          check (List.length r.rows=27) "coverage";
          let supported=List.filter (fun row -> verdict row.report.answer=Yes) r.rows in
          List.iter (fun row ->
              check (get (verify ~premises ~goal:row.report.goal.text row.report)) "replay") r.rows;
          match supported with
          | [{bindings;_}] ->
              check (List.assoc "?giver" bindings=("Ada",true) &&
                     List.assoc "?recipient" bindings=("Bea",true) &&
                     List.assoc "?thing" bindings=("Book",true)) "wrong coordinates"
          | _ -> failwith "support")
        [question;"±?thing+(Gives₃₁₂±?giver±?recipient)"]);
  test "same variable repeats the participant and arity is part of every key" (fun () ->
      let premises=[gift;"±Ada*+Bea*"] in
      let r=get (find ~premises ~query:"±?who+(Gives±?who±Book*)" ()) in
      check (List.map (fun row -> verdict row.report.answer) r.rows=[Yes;Yes;Open]) "repeat";
      List.iter (function Error {Tfl.Safe.kind=Name_resolution;span=Some _;_} -> ()
                        | _ -> failwith "wrong arity admitted")
        [find ~premises ~query:"±?who+(Gives±Book*)" ();
         find ~premises:("±Ada*+(Gives±Book*)"::premises) ~query:question ()];
      let goal=gift in
      let report=get (ask ~premises ~goal ()) in
      match report.answer with
      | Compared c ->
          let corrupt tuples=
            let answer=Compared {c with base={c.base with tuples}} in
            check (not (get (verify ~premises ~goal {report with answer}))) "corrupt tuple" in
          corrupt [(("Gives",2),[0;1])];corrupt [(("Gives",3),[0;1])]
      | _ -> failwith "no model");
  test "legacy binary restriction, empty and conflicting searches, work recovery" (fun () ->
      check (match Tfl.Safe.guard (fun () -> Tfl.Ground_terms.classify (p gift)) with
        | Error {kind=Outside_fragment;_} -> true | _ -> false) "broadened old profile";
      let ps=[gift;"±Ada*-(Gives±Bea*±Book*)"] in
      (match get (find ~premises:ps ~query:question ()) with
       | {base=Closed _;rows=[];_} -> () | _ -> failwith "conflict");
      (match find ~limit:400 ~premises:[gift] ~query:question () with
       | Error {kind=Resource_limit;_} -> () | _ -> failwith "budget");
      decide [gift] gift Yes);
  test "all two-name ternary assignments under the named-model bound" (fun () ->
      let cases=List.map (fun s -> s,p s)
        ["±a*+(G±a*±b*)";"±a*-(G±b*±a*)";"±b*+(G₃₁₂±a*±a*)";
         "±b*-(G±a*±a*)";"±a*+(G±b*±b*)";"±b*-(G₂₃₁±a*±b*)"] in
      let models=ref [] in
      for n=1 to 2 do
        let ts=Semantics.all_tuples n 3 in
        for a=0 to n-1 do for b=0 to n-1 do
          for bits=0 to (1 lsl List.length ts)-1 do
            let m:Semantics.model={n;full=(1 lsl n)-1;singular=["a",a;"b",b];unary=[];
                                   rels=["G/3",Semantics.subset ts bits]} in
            models:=m:: !models
          done
        done done
      done;
      List.iter (fun (s,left) -> List.iter (fun (t,right) ->
          let signs=List.filter_map (fun m ->
              if Semantics.eval_prop left m then Some (Semantics.eval_prop right m) else None)
              !models in
          decide [s] t (match List.sort_uniq compare signs with
              | [] -> Conflict | [true] -> Yes | [false] -> No | _ -> Open)) cases) cases);
  finish "poly_ground"
