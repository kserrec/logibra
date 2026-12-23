open Harness
open Tfl
open Modal_tableau
let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let refuse kind = function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "unexpectedly accepted input"
let run premises goal =
  let r=ok (derive ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r.certificate)) ("replay "^goal);
  (match r.certificate.outcome with
   | Derived _ -> ()
   | Countermodel model ->
       let e=ok (Modal_model.evaluate ~premises ~goal ~model ()) in
       check (List.for_all Fun.id e.premises_hold && not e.goal_holds) "countermodel");
  r
let proven c=match c.outcome with Derived _ -> true | Countermodel _ -> false

(* Class bits 0,1 are membership at world zero and 2,3 at world one.
   Statement operators combine two Boolean results. Predicate operators
   combine two sets before the categorical test at the actual world. *)
let modes="NRArp"
let spell mode every positive subject predicate =
  let s=(if every then "-" else "+")^subject in
  let plain=s^(if positive then "+" else "-")^predicate in
  let inside op=s^"+"^op^(if positive then "" else "-")^predicate in
  match mode with
  | 'N'->"[]("^plain^")" | 'p'->"<>("^plain^")" | 'A'->plain
  | 'R'->inside "[]" | 'r'->inside "<>" | _->assert false

let truth mode every positive x y =
  let s=x land 3 and t=x lsr 2 in
  let y=if positive then y else y lxor 15 in
  let p=y land 3 and q=y lsr 2 in
  let local a b=if every then a land b=a else a land b<>0 in
  match mode with
  | 'N'->local s p && local t q | 'p'->local s p || local t q
  | 'A'->local s p
  | 'R'->local s (p land q) | 'r'->local s (p lor q)
  | _->assert false

let members name mask =
  List.filter_map (fun i ->
      if mask land (1 lsl i)=0 then None else Some (name,i/2,i mod 2)) [0;1;2;3]
let kinds=[true,true;true,false;false,true;false,false]
let letters s=List.init (String.length s) (String.get s)
let text m (q,p)=spell m q p "S" "P"
let aa m=spell m true true
let barbara code=[aa code.[0] "M" "P";aa code.[1] "S" "M"],aa code.[2] "S" "P"
let counterexamples code =
  let holds m=truth m true true in
  let n=ref 0 in
  for s=0 to 15 do for m=0 to 15 do for p=0 to 15 do
    if holds code.[0] m p && holds code.[1] s m && not (holds code.[2] s p) then
      incr n
  done done done;
  !n
let triples modes f =
  String.iter (fun x->String.iter (fun y->String.iter (fun z->
      f (String.init 3 (function 0->x|1->y|_->z))) modes) modes) modes

let () =
  test "all 20 claims compared with set operations in every two-by-two structure" (fun () ->
      let forms=List.concat_map (fun k->List.map (fun m->m,k) (letters modes)) kinds in
      let premises=List.map (fun (m,k)->text m k) forms in
      for x=0 to 15 do for y=0 to 15 do
        let model=Modal_model.{worlds=2;size=2;members=members "S" x @ members "P" y} in
        let e=ok (Modal_model.evaluate ~model ~premises ~goal:"-S-[]P" ()) in
        let expected=List.map (fun (m,(q,p))->truth m q p x y) forms in
        check (e.premises_hold=expected && e.goal_holds=truth 'r' true false x y)
          (Printf.sprintf "memberships %d %d" x y)
      done done);
  test "each strength comparison and each axiom, including empty classes" (fun () ->
      let count=ref 0 in
      List.iter (fun ((q,p) as k)->
          String.iter (fun x -> String.iter (fun y ->
              let premise=text x k and goal=text y k in
              let valid=ref true in
              for s=0 to 15 do for t=0 to 15 do
                if truth x q p s t && not (truth y q p s t) then valid:=false
              done done;
              let c=(run [premise] goal).certificate in
              if proven c then incr count;
              check (proven c= !valid) (premise^" => "^goal);
              let ax=match x,y with
                | 'N','A'->Ax1 | 'A','p'->Ax2 | 'R','A'->Ax3 | 'A','r'->Ax4
                | _ -> Strength_comparison in
              check (c.family=Strength ax) "axiom citation") modes) modes) kinds;
      check (!count=52) "strength census";
      let order=List.map (fun m->strength (ok (Modal.parse (text m (true,true)))).claim.scope)
          (letters modes) in
      check (order=[1;2;3;4;5]) "published ranking";
      check (not (proven (run ["[](+S+P)"] "+S+[]P").certificate)) "witness changed";
      check (not (proven (run ["-S+<>P"] "<>(-S+P)").certificate)) "world changed");
  test "wholly modal Barbaras and both versions of condition five" (fun () ->
      let check_code code =
        let premises,goal=barbara code in
        let c=(run premises goal).certificate in
        check (proven c=(counterexamples code=0)) code;
        let tag=match code with
          | "RRR"->Table5 1 | "RRr"->Table5 3 | "rRr"->Table5 7
          | "NNN"->Table6 1 | "NNp"->Table6 3 | "Npp" | "pNp" ->Footnote7
          | _ -> Barbara_comparison in
        match c.family with
        | Barbara {reference;fifth;major=1;minor=2} ->
            check (reference=tag) code;
            if tag=Footnote7 then
              check (not fifth.englebretsen_1988 && fifth.castro_manzano_2020 && proven c)
                "footnote 7";
            if code="ppp" then
              check (not fifth.castro_manzano_2020 && not (proven c)) "two worlds"
        | _->failwith "missing source" in
      triples "Rr" check_code;triples "Np" check_code);
  test "model vocabulary, index ranges, duplicates, exhaustion and recovery" (fun () ->
      let model=Modal_model.{worlds=2;size=1;members=["S",0,0;"P",0,0]} in
      let eval ?max_work model=Modal_model.evaluate ?max_work ~model
          ~premises:["[](-S+P)"] ~goal:"-S+[]P" () in
      let e=ok (eval model) in
      check (e.premises_hold=[true] && not e.goal_holds) "world-specific subject";
      List.iter (fun m->refuse Outside_fragment (eval m))
        [{model with worlds=0};{model with size=0};{model with members=["S",2,0]};
         {model with members=["S",0,1]};{model with members=["P",0,-1]};
         {model with members=["Other",0,0]};{model with members=model.members@model.members}];
      let rec endless=("S",0,0)::endless in
      refuse Outside_fragment (eval {model with members=endless});
      refuse Resource_limit (eval ~max_work:3000 {model with worlds=max_int});
      refuse Resource_limit (eval ~max_work:3000 {model with size=max_int});
      check (e=ok (eval model)) "model recovery");
  test "proof replay checks branches, worlds, people, parents and cited occurrences" (fun () ->
      let premises,goal=barbara "Npp" in
      let r=run premises goal in
      let c=r.certificate in
      let valid c=ok (verify ~premises ~goal c) in
      check (not (valid {c with calculus="1988"})) "different calculus";
      check (not (valid {c with roots=List.rev c.roots})) "roots";
      check (not (valid {c with family=Strength Ax1})) "source case";
      check (not (ok (verify ~premises:(List.rev premises) ~goal c))) "order";
      check (not (ok (verify ~premises ~goal:"◇(−S+P)" c))) "spelling";
      let reject proof=check (not (valid {c with outcome=Derived proof})) "accepted change" in
      let change l=match l.entry with
        | Property p -> {l with entry=Property {p with individual=p.individual+1}}
        | Dyad d -> {l with entry=Dyad (Modal.deny d)} in
      let wrong_step put step =
        let l=List.hd step.conclusions and rest=List.tl step.conclusions in
        reject (put {step with parent=0});
        reject (put {step with conclusions=rest});
        reject (put {step with conclusions={l with world=l.world+1}::rest});
        reject (put {step with conclusions=change l::rest});
        match step.rule with
        | Diamond _ -> reject (put {step with rule=Diamond 0})
        | Box _ -> reject (put {step with rule=Box 99})
        | Particular _ -> reject (put {step with rule=Particular 99})
        | Universal _ -> reject (put {step with rule=Universal 99}) in
      let siblings=ref 0 and worlds=ref 0 and people=ref 0 in
      let rec visit path put = function
        | Close (x,_) ->
            reject (put (Close (x,x)));
            (* Opposite signs alone cannot close a path. Change exactly
               one index, using real lines from this same path. *)
            List.iter (fun l->List.iter (fun r->match l.entry,r.entry with
                | Property a,Property b when a.power=None && b.power=None &&
                    a.name=b.name && a.positive && not b.positive ->
                    let world=l.world<>r.world and person=a.individual<>b.individual in
                    if world<>person then (
                      incr (if world then worlds else people);
                      reject (put (Close (l.number,r.number))))
                | _ -> ()) path) path
        | Extend (s,p) ->
            wrong_step (fun t->put (Extend (t,p))) s;
            visit (s.conclusions@path) (fun t->put (Extend (s,t))) p
        | Split (s,l,r) ->
            let first=List.hd s.conclusions and second=List.nth s.conclusions 1 in
            reject (put (Extend (s,l)));
            (* A proof independent of the split can work on either side.
               Copy one that specifically requires the left conclusion. *)
            (match l with
             | Close (x,y) when x=first.number || y=first.number ->
                 incr siblings; reject (put (Split (s,l,l)))
             | _ -> ());
            wrong_step (fun t->put (Split (t,l,r))) s;
            visit (first::path) (fun t->put (Split (s,t,r))) l;
            visit (second::path) (fun t->put (Split (s,l,t))) r in
      (match c.outcome with Derived p->visit c.roots Fun.id p | _->failwith "missing proof");
      check (!siblings>0 && !worlds>0 && !people>0) "branch and index coverage";
      refuse Resource_limit (derive ~max_work:(r.work-1) ~premises ~goal ());
      refuse Resource_limit (verify ~max_work:500 ~premises ~goal c);
      check (r=ok (derive ~max_work:r.work ~premises ~goal ())) "retry";
      Printf.printf "footnote 7: %d work, %d bytes\n" r.work (Bytes.length (Marshal.to_bytes c [])));
  test "countermodels are checked on every premise and the actual conclusion" (fun () ->
      let premises,goal=barbara "ppp" in
      let c=(run premises goal).certificate in
      let accepts m=ok (verify ~premises ~goal {c with outcome=Countermodel m}) in
      let model=Modal_model.{worlds=2;size=1;members=["S",0,0;"S",1,0;"M",1,0]} in
      check (accepts model) "separate witnesses for diamonds";
      check (not (accepts {model with worlds=1})) "invalid coordinate";
      check (not (accepts {model with members=["S",0,0;"S",1,0]})) "minor false";
      check (not (accepts {model with members=("P",0,0)::model.members})) "goal true";
      check (not (accepts {model with members=("M",0,0)::model.members})) "major false");
  test "unlicensed argument families fail before any proof" (fun () ->
      List.iter (fun (premises,goal)->refuse Outside_fragment (derive ~premises ~goal ()))
        [[], "+S+P"; ["+S+P";"−S−P";"□(+S+P)"],"+S+P";
         ["-S+P"],"+S+P";["-S+P"],"-S+Q";barbara "NRR";barbara "rNp"]);
  test "every entry in Tables 5 and 6, in both premise orders" (fun () ->
      let table mk rows =
        List.iteri (fun i code->
            let ps,goal=barbara code in
            let reference=if code="AAA" then Both_tables (10,8) else mk (i+1) in
            List.iter (fun (premises,major,minor)->
                let c=(run premises goal).certificate in
                check (proven c) code;
                match c.family with
                | Barbara b ->
                    check (b.reference=reference && b.major=major && b.minor=minor) code;
                    let fifth={b.fifth with possible_premises=1+b.fifth.possible_premises} in
                    check (not (ok (verify ~premises ~goal
                                      {c with family=Barbara {b with fifth}}))) "stale count"
                | _ -> failwith code)
              [ps,1,2;List.rev ps,2,1]) rows in
      table (fun i->Table5 i)
        ["RRR";"RRA";"RRr";"RAR";"RAA";"RAr";"rRr";"ARA";"ARr";"AAA";"AAr";"rAr"];
      table (fun i->Table6 i)
        ["NNN";"NNA";"NNp";"NAA";"NAp";"ANA";"ANp";"AAA";"AAp"]);
  test "all 125 Barbara placements, including unsupported mixtures" (fun () ->
      let counts=Array.make 3 0 and unrefuted=ref 0 in
      let uniform alphabet code=String.for_all (String.contains alphabet) code in
      triples modes (fun code ->
          let ps,goal=barbara code in
          let n=counterexamples code in
          if n=0 then incr unrefuted;
          let admitted=uniform "Rr" code || uniform "Np" code ||
            List.mem code ["RRA";"RAR";"RAA";"RAr";"ARA";"ARr";"AAA";"AAr";"rAr";
                           "NNA";"NAA";"NAp";"ANA";"ANp";"AAp";"NAr";
                           "NAN";"ANN";"ARR";"App";"pAp"] in
          let index=if not admitted then 2 else if n=0 then 0 else 1 in
          counts.(index)<-counts.(index)+1;
          List.iter (fun premises->
              if admitted then
                check (proven (run premises goal).certificate=(n=0)) code
              else refuse Outside_fragment (derive ~premises ~goal ())) [ps;List.rev ps]);
      check (counts=[|23;14;88|] && !unrefuted=39) "placement census");
  test "Diagrams 13 to 16, reversed necessity and unsupported diamond reasoning" (fun () ->
      List.iter (fun (code,tag,n)->
          let premises,goal=barbara code in
          let c=(run premises goal).certificate in
          check (counterexamples code=n && proven c=(n=0)) code;
          match c.family with
          | Barbara {reference;fifth;_} ->
              check (reference=tag && fifth.castro_manzano_2020) code
          | _ -> failwith code)
        ["NAr",Diagram 13,0; "NAN",Diagram 14,176;
         "RAR",Table5 4,0; "ARR",Diagram 16,108; "ANN",Barbara_comparison,176;
         "App",Barbara_comparison,121; "pAp",Barbara_comparison,121];
      let premises,goal=barbara "RAR" in
      let c=(run premises goal).certificate in
      (* The denial takes one particular and then one fresh world.
         It must preserve the predicate's position, sign and individual. *)
      let reject p=check (not (ok (verify ~premises ~goal {c with outcome=Derived p})))
                         "changed modal predicate" in
      match c.outcome with
      | Derived (Extend (({rule=Particular _;conclusions=[subject;predicate];_} as s),
                         Extend (({rule=Diamond _;conclusions=[body];_} as d),tail))) ->
          let inside=match predicate.entry with
            | Property p -> {predicate with entry=Property {p with power=None}}
            | _ -> failwith "expected modal predicate" in
          reject (Extend ({s with conclusions=[subject;inside]},Extend (d,tail)));
          let change entry=reject (Extend (s,Extend ({d with conclusions=[{body with entry}]},tail))) in
          (match body.entry with
           | Property p ->
               change (Property {p with individual=p.individual+1});
               change (Property {p with positive=not p.positive})
           | _ -> failwith "expected indexed property")
      | _ -> failwith "missing predicate expansion");
  test "ordinary controls and unsupported first-figure arguments" (fun () ->
      let form k=match k with
        | 'A'->spell 'A' true true | 'E'->spell 'A' true false
        | 'I'->spell 'A' false true | _->spell 'A' false false in
      triples "AEIO" (fun code ->
          let ps=[form code.[0] "M" "P";form code.[1] "S" "M"] in
          let goal=form code.[2] "S" "P" in
          List.iter (fun (premises,major,minor)->
              match List.assoc_opt code ["AAA",5;"EAE",6;"AII",7;"EIO",8] with
              | None -> refuse Outside_fragment (derive ~premises ~goal ())
              | Some diagram ->
                  let c=(run premises goal).certificate in
                  check (proven c) code;
                  if diagram<>5 then check (c.family=Assertoric {major;minor;diagram}) code)
            [ps,1,2;List.rev ps,2,1]);
      List.iter (fun (premises,goal)->refuse Outside_fragment (derive ~premises ~goal ()))
        [["[](-M-P)";"-S+M"],"-S-P"; ["-M+P";"+S+M"],"+S+<>P";
         ["-M-P";"+S+[]M"],"+S-P"; ["-P+M";"-S+M"],"-S+P"];
      (* Equal names can make both premise orders fit the term pattern.
         Only the second orientation below has the scope of Diagram 13. *)
      let c=(run ["-X+X";"[](-X+X)"] "-X+<>X").certificate in
      match c.family with
      | Barbara {major=2;minor=1;reference=Diagram 13;_}->check (proven c) "shared names"
      | _->failwith "wrong order");
  finish "modal tableau"
