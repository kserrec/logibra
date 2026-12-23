open Harness
open Tfl
open Moss
open Answer_policy

let ok = function Ok x -> x | Error e -> failwith (Safe.kind_name e.Safe.kind^" "^e.message)
let refused kind = function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith (Safe.kind_name e.kind^" "^e.message)
  | Ok _ -> failwith "Expected refusal"
let run ?(domain=Allow_empty) ?(transitive=[]) fragment premises goal expected =
  let r=ok (ask ~transitive ~fragment ~domain ~premises ~goal ()) in
  check (verdict r.answer=expected) ("unexpected verdict for "^goal);
  check (ok (verify ~transitive ~fragment ~domain ~premises ~goal r)) ("replay "^goal);
  if domain=Allow_empty && transitive=[] then (
    let direct=ok (Binary.ask ~premises:(List.map (fun s -> s.tfl) r.argument.premises)
                       ~goal:r.argument.goal.tfl ()) in
    check (verdict direct.answer=expected) "direct binary verdict");
  r
let example fragment ps q expected=ignore (run fragment ps q expected)
let read fragment goal=compile ~fragment ~domain:Allow_empty ~premises:[] ~goal ()
let target fragment s t=check ((ok (read fragment s)).goal.tfl=t) ("translation of "^s)

let () =
  test "A inclusion paths and source binding" (fun () ->
      let premises=[" ∀(Hound,Dog) "; "all(Dog,Mammal)"] and goal="all(Hound,Mammal)" in
      let r=run A premises goal Yes in
      let a=r.argument in
      check (List.map (fun s -> s.written) a.premises=premises) "preserved sources";
      check (a.goal.tfl="−Hound+Mammal") "inclusion";
      example A premises "all(Mammal,Hound)" Open;
      example A [] "all(Dog,Dog)" Yes;
      let replay=verify ~fragment:A ~domain:Allow_empty ~premises ~goal in
      check (not (ok (replay {r with argument={a with goal={a.goal with tfl="−B+A"}}}))) "tamper";
      check (not (ok (verify ~fragment:A ~domain:Nonempty ~premises ~goal r))) "domain";
      refused Outside_fragment (read A "some(A,B)");
      refused Outside_fragment (read A "all(A*,B)");
      refused Outside_fragment (read A "all(A',B)");
      refused Syntactic (read A "all(A B)");
      refused Lexical (read A "∀(A,\255)");
      refused Syntactic (read A "all(A,B) extra");
      target A "all(\"all\",some)" "−all+some");
  test "S overlap travels along inclusions but never invents a witness" (fun () ->
      let ps=["all(Hound,Dog)";"∃(Hound,Pet)"] in
      example S ps "some(Pet,Dog)" Yes;
      example S ps "some(Dog,Dog)" Yes;
      example S ["all(Hound,Dog)"] "some(Hound,Dog)" Open;
      example S ["some(Dog,Pet)";"some(Pet,Cat)"] "some(Dog,Cat)" Open;
      target S "some(Dog,Pet)" "+Dog+Pet";
      refused Outside_fragment (read S "some(~Dog,Pet)"));
  test "S dagger complements range over the chosen universe" (fun () ->
      target S_dagger "some(~Dog,Pet)" "+(−Dog)+Pet";
      example S_dagger ["all(A,B)"] "all(¬B,~A)" Yes;
      example S_dagger ["all(A,~B)"] "some(A,B)" No;
      example S_dagger ["all(~P,P)"] "some(P,P)" Open;
      ignore (run ~domain:Nonempty S_dagger ["all(~P,P)"] "some(P,P)" Yes);
      example S_dagger ["all(P,~P)";"some(P,P)"] "all(A,A)" Conflict;
      example S_dagger [] "some(A,~A)" No;
      refused Outside_fragment (read A "all(A,~A)"));
  test "R Table 6 requires an inhabited object and preserves verb polarity" (fun () ->
      let ps=["all(Dog,all(Cat,see))";"all(Dog,some(Mouse,see))"] in
      let goal="all(Dog,some(Cat,see))" in
      ignore (run ~domain:Nonempty R (ps@["some(Mouse,some(Cat,see))"]) goal Yes);
      example R ps goal Open;
      target R goal "−Dog+(see+Cat)";
      target R "all(Dog,∃(Cat,~see))" "−Dog−(see−Cat)";
      target R "all(Dog,all(Cat,¬see))" "−Dog−(see+Cat)";
      example R ["some(Dog,some(Cat,~see))"] "all(Dog,all(Cat,see))" No;
      example R ["some(some(Cat,see),Dog)"] "some(Cat,some(Dog,see))" Open;
      example R ["all(some(Cat,see),~Dog)"] "all(Dog,all(Cat,~see))" Yes;
      List.iter (fun s -> refused Outside_fragment (read R s))
        ["all(~Dog,Cat)";"all(A,some(~B,r))";"all(some(A,r),B)";
         "some(A,all(some(B,s),r))";"all(A,some(B,r₂₁))"];
      refused Outside_fragment (read S_dagger goal));
  test "R dagger permits a negative object or subject, but needs a noun" (fun () ->
      let p="some(~Dog,some(~Cat,see))" in
      target R_dagger p "+(−Dog)+(see+(−Cat))";
      example R_dagger [p] "some(~Cat,~Cat)" Yes;
      example R_dagger [p] "some(Cat,Cat)" Open;
      example R_dagger [p] "all(some(~Cat,see),Dog)" No;
      example R_dagger ["all(~Dog,all(~Cat,~see))"] p No;
      refused Outside_fragment (read R p);
      refused Outside_fragment (read R_dagger "all(some(A,r),some(B,r))");
      refused Outside_fragment (read R_dagger "all(A,some(all(B,r),s))"));
  test "RC Table 10, nesting and reversals of inclusion in Tables 7 to 9" (fun () ->
      let ps=["all(Dog,Mammal)"] in
      example RC ps "all(all(Mammal,r),all(Dog,r))" Yes;
      example RC ps "all(some(Dog,r),some(Mammal,r))" Yes;
      example RC ["some(Dog,Mammal)"] "all(all(Dog,r),some(Mammal,r))" Yes;
      example RC ps "all(all(all(Dog,respect),fear),all(all(Mammal,respect),fear))" Yes;
      example RC ps "all(all(some(Dog,respect),fear),all(some(Mammal,respect),fear))" Open;
      example RC ["some(Dog,Mammal)"]
        "some(some(some(Dog,respect),fear),some(some(Mammal,respect),fear))" Open;
      refused Outside_fragment (read RC "some(~A,all(B,~r))");
      refused Outside_fragment (read RC "some(A,all(all(B,~r),s))"));
  test "RC dagger supports complemented restrictions recursively" (fun () ->
      let goal="all(some(~Dog,r),some(~Hound,r))" in
      example RC_dagger ["all(Hound,Dog)"] goal Yes;
      example RC_dagger ["all(Dog,Hound)"] goal Open;
      example RC_dagger ["all(Hound,Dog)"]
        "all(all(some(~Hound,r),s),all(some(~Dog,r),s))" Yes;
      example RC_dagger ["some(~A,all(B,~r))"] "all(~A,some(B,r))" No;
      refused Outside_fragment (read RC goal);
      refused Outside_fragment (read R_dagger goal));
  test "RC(tr) Tables 11 and 12 need the comparison assumption" (fun () ->
      List.iter (fun (p,q) ->
          ignore (run ~transitive:["r"] RC_tr [p] q Yes);
          example RC [p] q Open)
        ["all(P,some(Q,r))","all(some(P,r),some(Q,r))";
         "all(P,all(Q,r))","all(some(P,r),all(Q,r))";
         "some(P,all(Q,r))","all(all(P,r),all(Q,r))";
         "some(P,some(Q,r))","all(all(P,r),some(Q,r))"];
      let premises=["all(Giraffe,all(Gnu,taller))";"some(Gnu,all(Lion,taller))";
                    "some(Lion,some(Zebra,taller))"] in
      let goal="all(Giraffe,some(Zebra,taller))" in
      let r=run ~domain:Nonempty ~transitive:["taller"] RC_tr premises goal Yes in
      check (not (ok (verify ~fragment:RC_tr ~domain:Nonempty ~premises ~goal r))) "lost axiom";
      example RC premises goal Open;
      List.iter (fun (fragment,transitive) ->
          refused Outside_fragment (compile ~fragment ~transitive ~domain:Nonempty
                                       ~premises ~goal ()))
        [RC,["taller"];RC_tr,["tall"];RC_tr,["taller";"taller"]]);
  test "RC(tr) dagger propagates only marked positive edges" (fun () ->
      let ask_tr ps q v=ignore (run ~transitive:["r"] RC_tr_dagger ps q v) in
      let p="all(~P,some(~Q,r))" in
      let q="all(some(~P,r),some(~Q,r))" in
      ask_tr [p] q Yes;
      example RC_dagger [p] q Open;
      ask_tr ["all(~P,some(~Q,~r))"] "all(some(~P,~r),some(~Q,~r))" Open;
      ask_tr ["all(~P,some(~Q,s))";"all(A,some(A,r))"]
        "all(some(~P,s),some(~Q,s))" Open;
      refused Outside_fragment (read RC_tr p));
  test "RC(tr,opp) Table 13 swaps endpoints and Table 14 needs the opposition" (fun () ->
      let prove ps q=ignore (run ~transitive:["r"] RC_tr_opp ps q Yes) in
      List.iter (fun (p,q) -> prove [p] q)
        ["all(P,all(Q,r))","all(Q,all(P,r⁻¹))";
         "some(P,all(Q,r))","all(Q,some(P,inv(r)))";
         "all(P,some(Q,inv(r)))","all(all(Q,r),all(P,r))";
         "some(some(P,inv(r)),some(Q,r))","some(P,some(Q,r))";
         "some(all(P,r),all(Q,inv(r)))","all(P,all(Q,inv(r)))";
         "some(all(P,r),some(Q,inv(r)))","some(Q,all(P,r))"];
      (* Sixth conclusion as printed in Tables 13 and 23. The path
         starts at a Q and ends at each P, so its inverse can fail. *)
      ignore (run ~transitive:["r"] RC_tr_opp ["some(all(P,r),some(Q,inv(r)))"]
                "some(Q,all(P,inv(r)))" Open);
      List.iter (fun op ->
          prove ["all(P,some(Q,r))";"all(some(P,inv(r)),"^op^"(N,r))"]
            ("all(P,"^op^"(N,r))")) ["all";"some"];
      let p="all(Dog,some(Hedgehog,bigger))" in
      let q="all(Dog,some(Cat,bigger))" in
      let second s="all(some(Dog,"^s^"),some(Cat,bigger))" in
      let opposite s=run ~transitive:["bigger"] RC_tr_opp [p;second s] q in
      let r=opposite "inv(bigger)" Yes in
      check ((List.nth r.argument.premises 1).tfl="−(bigger₂₁+Dog)+(bigger+Cat)") "role reversal";
      ignore (opposite "smaller" Open);
      refused Outside_fragment (read RC_tr_opp (second "inv(bigger)"));
      refused Outside_fragment (compile ~transitive:["bigger"] ~fragment:RC_tr
          ~domain:Nonempty ~premises:[p] ~goal:(second "bigger⁻¹") ()));
  test "RC(tr,opp) dagger keeps the noun and verb signs across converse" (fun () ->
      let run_opp ps goal v=run ~transitive:["r"] RC_tr_opp_dagger ps goal v in
      let p="some(~Dog,some(Cat,r⁻¹))" in
      let r=run_opp [p] "some(Cat,some(~Dog,r))" Yes in
      check ((List.hd r.argument.premises).tfl="+(−Dog)+(r₂₁+Cat)") "negative subject";
      ignore (run_opp [p] "some(Cat,some(Dog,r))" Open);
      ignore (run_opp ["some(~A,some(~B,~inv(r)))"] "some(~B,some(~A,~r))" Yes);
      ignore (run_opp ["all(~P,some(Q,r))";"all(some(~P,r⁻¹),some(~N,r))"]
                "all(~P,some(~N,r))" Yes);
      (* A positive outer clause licenses the other side's negative
         noun in plain RC. A negative object requires the dagger. *)
      ignore (run ~transitive:["r"] RC_tr_opp [p] p Yes);
      refused Outside_fragment (compile ~transitive:["r"] ~fragment:RC_tr_opp
           ~domain:Nonempty ~premises:[] ~goal:"some(~Dog,some(~Cat,r⁻¹))" ()));
  finish "Moss"
