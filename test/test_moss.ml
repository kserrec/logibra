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
      let opposite ?domain s=run ?domain ~transitive:["bigger"] RC_tr_opp [p;second s] q in
      let r=opposite "inv(bigger)" Yes in
      ignore (opposite ~domain:Nonempty "inv(bigger)" Yes);
      ignore (opposite ~domain:Nonempty "smaller" Open);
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
  test "replay requires every child and the original formula and assumptions" (fun () ->
      let premises=["all(P,Q)";"all(Q,R)"] and goal="all(P,R)" in
      let r=run A premises goal Yes in
      let replay=verify ~fragment:A ~domain:Allow_empty ~premises ~goal in
      let reject answer=check (not (ok (replay {r with answer}))) "accepted broken proof" in
      (match r.answer with
       | Compared ({positive=Closed (Split (rule,_::_) as proof);_} as c) ->
           let rec truncate = function
             | Binary_tableau.Split (r,[only]) -> Binary_tableau.Split (r,[truncate only])
             | Split (r,first::_::_) -> Split (r,[first])
             | _ -> failwith "expected a split with at least two alternatives" in
           reject (Compared {c with positive=Closed (truncate proof)});
           reject (Compared {c with positive=Closed (Split (rule,[]))});
           reject (Compared {c with positive=Model c.base});
           reject (Inconsistent (Split (rule,[])))
       | _ -> failwith "expected a nontrivial proof");
      let original="all(Hound,Dog)" in
      let saved=run A [original] original Yes in
      check_sources (fun ~premises ~goal ->
          verify ~fragment:A ~domain:Allow_empty ~premises ~goal saved)
        ~original ~respelled:"∀(Hound,Dog)";
      refused Resource_limit (verify ~max_work:1 ~fragment:A ~domain:Allow_empty ~premises ~goal r);
      check (ok (replay r)) "replay failed after refusal");
  test "reject a nontransitive countermodel even when the formulas allow it" (fun () ->
      let goal="all(P,some(Q,r))" and premises=[] in
      let r=run ~transitive:["r"] RC_tr premises goal Open in
      let saved=match r.answer with
        | Compared c ->
            let bad=Binary_form.{size=3;owners=[];facts=[Edge ("r",0,1);Edge ("r",1,2)]} in
            {r with answer=Compared {c with base=bad}}
        | _ -> failwith "comparison expected" in
      check (not (ok (verify ~transitive:["r"] ~fragment:RC_tr ~domain:Allow_empty
                        ~premises ~goal saved))) "base missing a forced pair");
  test "witness order differs and ordinary binary models replay" (fun () ->
      let ps=["some(Dog,Pet)";"some(Pet,Cat)"] and goal="some(Dog,Cat)" in
      let r=run S ps goal Open in
      let premises=List.map (fun s -> s.tfl) r.argument.premises and goal=r.argument.goal.tfl in
      let original=ok (Binary.ask ~premises ~goal ()) in
      check (ok (Binary.verify ~premises ~goal original)) "ordinary replay";
      let dog = function
        | Compared {positive=Model m;_} ->
            List.find_map (function Binary_form.Class (("Dog",false),i) -> Some i
                                   | _ -> None) m.Binary_form.facts
        | _ -> None in
      check (dog original.answer=Some 1 && dog r.answer=Some 0) "changed witness order");
  test "bounded reader, refusal and recovery" (fun () ->
      let goal="all(A,B)" and premises=[] and domain=Allow_empty in
      let parse ~premises=compile ~fragment:A ~domain ~premises ~goal () in
      let ps=List.init 64 (fun _ -> goal) in
      ignore (ok (parse ~premises:ps));
      refused Resource_limit (parse ~premises:(goal::ps));
      let rec repeated=goal::repeated in
      refused Resource_limit (parse ~premises:repeated);
      let long n="all(A,"^String.make n 'x'^")" in
      ignore (ok (read A (long 128)));
      refused Resource_limit (read A (long 129));
      refused Resource_limit (read A (String.make (Safe.max_source_bytes+1) ' '));
      let rec nested n=if n=0 then "A" else "some("^nested (n-1)^",r)" in
      let read_depth n=read RC ("all(B,"^nested n^")") in
      ignore (ok (read_depth 24));
      refused Resource_limit (read_depth 25);
      let comparative transitive message =
        match compile ~transitive ~fragment:RC_tr ~domain ~premises ~goal () with
        | Error {kind=Resource_limit;message=actual;_} -> check_eq actual message
        | _ -> failwith "expected a comparative limit" in
      comparative (List.init 17 string_of_int) "Moss accepts at most 16 comparative names";
      comparative [String.make 129 'x'] "Moss comparative name exceeds 128 bytes";
      List.iter (fun max_work ->
          refused Resource_limit (ask ~max_work ~fragment:A ~domain ~premises ~goal ()))
        [min_int;0;1;256];
      example A [] goal Open);
  test "diagnostics and spans count code points in the original input" (fun () ->
      let s=(ok (read A "  ∀(\"猫\",Dog)  ")).goal in
      check (s.span.start_pos.column=3 && s.span.end_pos.column=13) "formula span";
      let bad="∀(\"猫\",\n  Dog*)" in
      match compile ~fragment:A ~domain:Nonempty ~premises:["all(X,X)";bad] ~goal:"all(Y,Y)" () with
      | Error {kind=Outside_fragment;where=Some "premise 2";span=Some span;_} ->
          check (span.start_pos.line=2 && span.start_pos.column=3 && span.end_pos.column=7)
            "name span"
      | _ -> failwith "premise location lost");
  test "TFL intersection is an extra question outside positive S" (fun () ->
      let a=ok (compile ~fragment:S ~domain:Allow_empty ~premises:["some(A,B)"]
                   ~goal:"some(B,A)" ()) in
      let r=ok (Binary.ask ~premises:(List.map (fun s -> s.tfl) a.premises)
                   ~goal:"+(+A+B)+A" ()) in
      check (verdict r.answer=Yes) "compound intersection";
      refused Syntactic (read S "+(+A+B)+A"));
  test "Moss punctuation remains legal even in a wrong position" (fun () ->
      let at kind goal offset =
        match read RC_tr_opp_dagger goal with
        | Error e when e.kind=kind && e.pos=Some offset && e.end_pos=Some (offset+1) -> ()
        | _ -> failwith ("wrong error or span for "^goal) in
      List.iter (fun (s,i) -> at Syntactic s i)
        ["all(,B)",4;"all(A,)",6;"all(A,¬¬X)",7;"all(A,B)∃",8;"some(A,all(Q,~∀))",14];
      List.iter (fun (s,i) -> at Lexical s i)
        ["all(@,B)",4;"all(A@,B)",5;"all(A,@B)",6;"all(A,B@)",7;"all(A,B)@",8]);
  test "all 128 one-clause forms on every zero, one and two point interpretation" (fun () ->
      (* Compare the printed TFL, including inverted roles and the
         dual of a complemented verb, to independent set operations.
         This checks the formula before imposing transitivity. *)
      let bit mask k=mask land (1 lsl k)<>0 in
      let cases=ref 0 in
      for code=0 to 127 do
        let flag=bit code in
        let signed i s=if flag i then "~"^s else s in
        let quant i=if flag i then "all" else "some" in
        let v=signed 4 (if flag 5 then "r⁻¹" else "r") in
        let s=signed 2 "P" and c=quant 1^"("^signed 3 "Q"^","^v^")" in
        let pair x y=if flag 6 then y,x else x,y in
        let l,r=pair s c in
        let goal=quant 0^"("^l^","^r^")" in
        let a=ok (compile ~fragment:RC_tr_opp_dagger ~domain:Allow_empty
                    ~transitive:["r"] ~premises:[] ~goal ()) in
        let claim=(ok (Binary.parse ~where:"query" a.goal.tfl)).claim in
        let b=Derive.create_work_budget () in
        let vocab=Binary_form.vocabulary b [claim] in
        for size=0 to 2 do
          let points=List.init size Fun.id in
          for mask=0 to (1 lsl (2*size+size*size))-1 do
            let p i=bit mask i and q i=bit mask (size+i) in
            let edge i j=bit mask (2*size+i*size+j) in
            let facts=ref [] in
            let put f= facts:=f:: !facts in
            List.iter (fun i ->
                if p i then put (Binary_form.Class (("P",false),i));
                if q i then put (Binary_form.Class (("Q",false),i));
                List.iter (fun j -> if edge i j then put (Binary_form.Edge ("r",i,j))) points)
              points;
            let quantify k restrict body =
              let over=List.filter restrict points in
              if flag k then List.for_all body over else List.exists body over in
            let clause i=quantify 1 (fun j -> q j<>flag 3) (fun j ->
                (if flag 5 then edge j i else edge i j)<>flag 4) in
            let left,right=pair (fun i -> p i<>flag 2) clause in
            let expected=quantify 0 left right in
            let m=Binary_form.{size;owners=[];facts= !facts} in
            if Binary_form.satisfies b vocab [claim] m<>expected then
              failwith (Printf.sprintf "%s on size %d mask %d" goal size mask);
            incr cases
          done
        done
      done;
      check (!cases=33920) "incomplete interpretation enumeration");
  test "every three-point relation closes in either insertion order" (fun () ->
      let open Binary_form in
      let open Binary_tableau in
      let policy={oldest_first=true;transitive=["r"]} in
      let b=Derive.create_work_budget () in
      let vocab=vocabulary b [] in
      for mask=0 to 511 do
        let raw i j=mask land (1 lsl (3*i+j))<>0 in
        let closure=Array.init 3 (fun i -> Array.init 3 (raw i)) in
        let jobs=ref [] in
        for i=0 to 2 do for j=0 to 2 do
          if raw i j then jobs:=Literal (Edge ("r",i,j),true):: !jobs
        done done;
        for k=0 to 2 do for i=0 to 2 do for j=0 to 2 do
          if closure.(i).(k) && closure.(k).(j) then closure.(i).(j)<-true
        done done done;
        List.iter (fun todo ->
            match step_with policy b vocab {(start []) with n=3;todo} with
            | Done m ->
                for i=0 to 2 do for j=0 to 2 do
                  check (List.mem (Edge ("r",i,j)) m.facts=closure.(i).(j))
                    (Printf.sprintf "closure of mask %d at %d,%d" mask i j)
                done done
            | _ -> failwith "positive edges did not close") [!jobs;List.rev !jobs]
      done);
  finish "Moss"
