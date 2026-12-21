open Harness
open Tfl.Existence
open Tfl.Answer_policy
let inputs ps=List.map (fun s -> Plain s) ps
let ask_free ?max_work ps q=ask ?max_work ~policy:Free ~premises:(inputs ps) ~goal:(Plain q) ()
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let verifies ps q c=ok (verify ~policy:Free ~premises:(inputs ps) ~goal:(Plain q) c)
let run ps q =
  let r=ok (ask_free ps q) in
  check (verifies ps q r.certificate) "failed to verify";
  r
let expect ps q v =
  let r=run ps q in
  check (verdict r.certificate.answer=v) (String.concat ", " ps ^ " / " ^ q)

(* A single name a, universal restrictions and at most one needed
   unnamed witness. No generated trees or production model evaluator. *)
let reference mask q =
  let yes=ref false and no=ref false in
  let bit bits i=bits land (1 lsl i)<>0 in
  for n=1 to 2 do
    for marked=0 to (1 lsl n)-1 do
      for property=0 to (1 lsl n)-1 do
        let i=marked land property and o=marked land (lnot property) in
        let truths=[|bit marked 0;not (bit marked 0);bit property 0;not (bit property 0);
                      o=0;i=0;i<>0;o<>0;marked<>0;bit marked 0;not (bit marked 0)|] in
        if List.for_all (fun j -> not (bit mask j) || truths.(j)) [0;1;2;3;4;5] then
          (if truths.(q) then yes else no):=true
      done
    done
  done;
  match !yes,!no with true,true -> Open | true,false -> Yes | false,true -> No
  | false,false -> Conflict

let () =
  test "the two guarded rules and their unguarded counterexamples" (fun () ->
      expect ["−X+A"] "±a*+A" Open;
      expect ["−X+A";"±a*+X"] "±a*+A" Yes;
      expect ["±a*+A"] "+X+A" Open;
      expect ["±a*+A";"+X+a*"] "+X+A" Yes;
      expect ["−X+A"] "+X+A" Open;
      expect ["−X+A";"+X+B"] "+B+A" Yes;
      expect ["−X−X"] "+X+X" No;
      expect [] "+X+X" Open;
      expect ["±a*−X";"±a*+A"] "+A+A" Open;
      expect ["±a*−X";"−X−A"] "±a*−A" Open;
      expect ["−(−A)+P";"±a*−A";"±a*+X"] "±a*+P" Yes);
  test "all 704 one-name comparisons against independent two-point sets" (fun () ->
      let facts=["±a*+X";"±a*−X";"±a*+A";"±a*−A";"−X+A";"−X−A"] in
      for mask=0 to 63 do
        let ps=List.filteri (fun i _ -> mask land (1 lsl i)<>0) facts in
        List.iteri (fun i q -> expect ps q (reference mask i))
          (facts @ ["+X+A";"+X−A";"+X+X";"±a*+a*";"±a*−a*"])
      done);
  test "identity transfers facts only under its denotation conditions" (fun () ->
      expect [] "±a*+a*" Open;
      expect ["±a*−X"] "±a*+a*" No;
      expect ["±a*−X"] "±a*−b*" Yes;
      expect ["±a*−b*"] "±b*−X" Open;
      expect ["±a*+b*"] "±b*+X" Yes;
      expect ["±a*+b*";"±a*−X"] "±c*+P" Conflict;
      expect ["±a*+b*";"±b*+c*"] "±c*+a*" Yes;
      expect ["±a*+b*";"±a*−P"] "±b*−P" Yes;
      expect ["±a*+X";"±b*+X"] "±a*−b*" Open;
      expect ["±a*+X";"±a*+P";"±b*−P"] "±a*−b*" Yes);
  test "passives preserve signs and never certify existence" (fun () ->
      let edge="±a*+(R±b*)" in
      expect [edge] "±b*+(R₂₁±a*)" Yes;
      expect [edge] "±b*+(R±a*)" Open;
      expect [edge] "±a*+X" Open;
      expect [edge;"±a*−X"] "±b*+(R₂₁±a*)" Yes;
      expect [edge;"±a*+c*"] "±c*+(R±b*)" Yes;
      expect ["±a*−(R±b*)";"±b*+c*"] "±c*−(R₂₁±a*)" Yes;
      expect [edge;"±a*+c*";"±c*−(R±b*)"] "±b*+X" Conflict);
  test "replay binds the sources, profiles, models, proof lines and denial" (fun () ->
      let ps=["−X+A";"±a*+X"] and q="±a*+A" in
      let c=(run ps q).certificate in
      let reject c=check (not (verifies ps q c)) "tampered certificate" in
      check (not (verifies (List.rev ps) q c || verifies ps (q^" ") c)) "source mismatch";
      reject {c with argument={c.argument with profile="signed-terms-0.1"}};
      reject {c with atoms=List.rev c.atoms};
      match c.answer with
      | Compared ({base;positive=Closed [p];negative=Model w} as sides) ->
          let altered base=reject {c with answer=Compared {sides with base}} in
          altered {base with evidence={base.evidence with rows=[]}};
          altered {base with lines=List.rev base.lines};
          reject {c with answer=Compared {sides with positive=Closed []}};
          reject {c with answer=Compared {sides with positive=Closed [{p with lines=[]}]}};
          let invalid=Tfl.Ground_terms.Classes (Tfl.Signed_terms.Impossible (0,Fails 0)) in
          let damaged={p with evidence=invalid} in
          reject {c with answer=Compared {sides with positive=Closed [damaged]}};
          reject {c with answer=Compared {sides with positive=Model w}};
          reject {c with answer=Inconsistent [p]}
      | _ -> failwith "expected checked proof");
  test "a forged base refutation or tuple model never verifies" (fun () ->
      let ps=["±a*+(R±b*)";"±b*−(R₂₁±a*)"] and q="±a*+X" in
      let c=(run ps q).certificate in
      (match c.answer with
       | Inconsistent [({evidence=Tfl.Ground_terms.Separate (i,_,_);_} as p)] ->
           let bad={p with evidence=Tfl.Ground_terms.Separate (i,i,[])} in
           check (not (verifies ps q {c with answer=Inconsistent [bad]})) "same edge twice"
       | _ -> failwith "missing conflict");
      let ps=[List.hd ps] in
      let c=(run ps q).certificate in
      match c.answer with
      | Compared ({base;_} as sides) ->
          let base={base with evidence={base.evidence with tuples=[]}} in
          check (not (verifies ps q {c with answer=Compared {sides with base}}))
            "removed tuple"
      | _ -> failwith "unexpected conflict");
  test "one shared work limit covers compilation, proof and replay" (fun () ->
      let ps=["±a*+b*";"±b*+P"] and q="±a*+P" in
      let r=run ps q in
      List.iter (fun max_work -> match ask_free ~max_work ps q with
          | Error {kind=Resource_limit;_} -> () | _ -> failwith "premature verdict")
        [0;1;r.work-1];
      check (ok (ask_free ~max_work:r.work ps q)=r) "recovery");
  finish "free terms"
