open Tfl
open Evidence_data
open Tour_check

let modal () =
  let decide premises goal expected =
    replay (String.concat ", " premises ^ "  ⊢  " ^ goal) (Modal {premises;goal})
      (Modal_tableau (ok (Modal_tableau.derive ~premises ~goal ())).certificate) expected in
  say "Compare necessity on a whole statement with necessity on a predicate.";
  decide ["[](-M+P)"; "<>(-S+M)"] "<>(-S+P)" "derived";
  let goal = "-S+[]P" in
  decide ["-M+[]P"; "-S+M"] goal "derived";
  let premises = ["-M+P"; "-S+[]M"] in
  decide premises goal "countermodel";
  let model = Modal_model.{worlds=2;size=1;
      members=["S",0,0; "S",1,0; "M",0,0; "M",1,0; "P",0,0]} in
  replay "One person lacks P in the second world" (Modal_evaluate (model,{premises;goal}))
    (Modal_values (ok (Modal_model.evaluate ~model ~premises ~goal ()))) "countermodel"

let relevance () =
  let premises = ["-M+P"; "-S+M"; "-M+P"] and goal = "-S+P" in
  say "All S are M. All M are P, stated twice. Does one proof use both copies?";
  List.iter (fun (max_proofs,expected) ->
      let report = ok (Relevance.analyze ~max_proofs ~premises ~goal ()) in
      let label = if max_proofs = 1 then "Stop after one proof" else "Allow up to 256 proofs" in
      replay label (Relevance (max_proofs,{premises;goal})) (Relevance_report report) expected;
      let proofs = match report.validity with
        | Valid first -> first :: report.alternatives
        | Countermodel _ -> failwith "Lost ordinary validity" in
      let uses n (proof:Relevance.proof) = List.mem (Relevance.Premise n) proof.flags in
      require (List.for_all (fun p -> uses 1 p <> uses 3 p) proofs) "Expected one copy per proof";
      if report.coverage = Complete then
        require (List.exists (uses 1) proofs && List.exists (uses 3) proofs)
          "Expected separate proofs using each copy")
    [1,"unresolved, partial"; 256,"irrelevant, complete"];
  say "  The conclusion follows. Each proof uses just one copy."

let synthetic () =
  let open Synthetic in
  say "Transfer from A to D and from B to E, using only the operators of each profile.";
  let prove profiles premises goal =
    List.iter (fun profile ->
        let report = ok (derive ~profile ~premises ~goal ()) in
        replay (name profile ^ "  " ^ goal) (Synthetic (profile,{premises;goal}))
          (Synthetic_report report) "derived";
        match report.outcome with
        | Derived proof ->
            let tracks = meet profile Rho = Rho in
            require (List.length proof.tips = 6 &&
                     proof.participation = (if tracks then Relevant else Untracked))
              "Unexpected synthetic proof"
        | Not_derived -> failwith "Expected a proof") profiles in
  prove [Alpha;Rho] ["-A+(G+B+C)"; "+D+A"; "-B+E"] "+D+(G+E+C)";
  prove [Nu;Nu_rho] ["-2A+(G+4B+C)"; "+5D+A"; "-0B+E"] "+3D+(G+4E+C)";
  prove [Mu;Mu_rho] ["□(-A+(G+B+C))"; "+D+□A"; "-B+E"] "◇(+D+(G+E+◇C))";
  prove [Nu_mu;Nu_mu_rho] ["□(-2A+(G+4B+C))"; "+5D+□A"; "-0B+E"] "◇(+3D+(G+4E+◇C))";
  say "  Five qualifying individuals and at most two exceptions leave at least three."

let moss () =
  let open Moss in
  let ask_in ?(transitive=[]) fragment label premises goal expected =
    let domain = Nonempty in
    let report = ok (ask ~fragment ~domain ~transitive ~premises ~goal ()) in
    replay (label ^ "  " ^ goal ^ "  →  " ^ report.argument.goal.tfl)
      (Moss (fragment,domain,transitive,{premises;goal})) (Translation report) expected in
  say "Each source translation here uses a nonempty universe.";
  ask_in A "A" ["all(Hound,Dog)"; "all(Dog,Mammal)"] "all(Hound,Mammal)" "yes";
  ask_in S "S" ["all(Hound,Dog)"] "some(Hound,Dog)" "open";
  ask_in S_dagger "S†" ["all(Dog,~Cat)"] "some(Dog,Cat)" "no";
  ask_in R "R" ["some(Dog,some(Cat,see))"] "all(Dog,all(Cat,~see))" "no";
  ask_in R_dagger "R†" ["some(~Dog,some(~Cat,see))"] "some(~Cat,~Cat)" "yes";
  ask_in RC_dagger "RC†" ["all(Hound,Dog)"] "all(some(~Dog,r),some(~Hound,r))" "yes";
  let premises = ["all(Giraffe,all(Gnu,taller))"; "some(Gnu,all(Lion,taller))";
                  "some(Lion,some(Zebra,taller))"] in
  let goal = "all(Giraffe,some(Zebra,taller))" in
  ask_in RC "RC" premises goal "open";
  ask_in ~transitive:["taller"] RC_tr "RC with transitive taller" premises goal "yes";
  let transitive = ["r"] in
  ask_in ~transitive RC_tr_dagger "RC(tr)†" ["all(~P,some(~Q,r))"] "all(some(~P,r),some(~Q,r))" "yes";
  ask_in ~transitive RC_tr_opp "RC(tr,opp)" ["all(P,all(Q,r))"] "all(Q,all(P,inv(r)))" "yes";
  ask_in ~transitive RC_tr_opp_dagger "RC(tr,opp)†" ["some(~Dog,some(Cat,inv(r)))"]
    "some(Cat,some(~Dog,r))" "yes"
