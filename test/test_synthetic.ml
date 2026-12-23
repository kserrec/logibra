open Harness
open Tfl
open Synthetic

let ok = function Ok x->x | Error e->failwith e.Safe.message
let refused kind = function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith (Safe.kind_name e.kind^": "^e.message)
  | Ok _ -> failwith "expected refusal"

let run profile premises goal =
  let r=ok (derive ~profile ~premises ~goal ()) in
  check (ok (verify ~profile ~premises ~goal r)) "report replay";
  (match r.outcome with
   | Derived p -> check (ok (verify_proof ~profile ~premises ~goal r.argument p)) "proof replay"
   | Not_derived -> ());
  r

let proof r=match r.outcome with Derived p->p | _->failwith ("not derived: "^r.argument.goal.written)
let missing r=check (r.outcome=Not_derived) ("unexpected proof: "^r.argument.goal.written)
let reject r p =
  let a=r.argument in
  let premises=List.map (fun s->s.written) a.premises and goal=a.goal.written in
  check (not (ok (verify_proof ~profile:a.profile ~premises ~goal a p))) "accepted changed proof"

let vector p=List.map (fun c->c.value) p.vector
let profiles=[Alpha; Nu; Rho; Nu_rho]
let moods=["-M+P","-S+M","-S+P";"-M-P","-S+M","-S-P";
           "-M+P","+S+M","+S+P";"-M-P","+S+M","+S-P"]

(* Three individuals give eight possible extensions for each class.
   Count intersections directly, without the proof's arithmetic. *)
let sizes=Array.init 8 (fun mask ->
    let bit i=mask lsr i land 1 in bit 0+bit 1+bit 2)
let check_counts () =
  let cases=ref 0 in
  for m=0 to 3 do
    for n=0 to 3 do
      List.iter (fun every -> List.iter (fun positive ->
          if every || n>0 then (
            let sign=if positive then "+" else "-" in
            let subject v=(if every then "-" else "+")^string_of_int v^"S" in
            let a="-"^string_of_int m^"M"^sign^"P" and b=subject n^"+M" in
            for g=(if every then 0 else 1) to 6 do
              let goal=subject g^sign^"P" in
              let expected=if every then g=m+n else g=n-m in
              List.iter (fun premises ->
                  let r=run Nu_rho premises goal in
                  if expected then (
                    let p=proof r in
                    check (p.participation=Relevant && List.fold_left (+) 0 (vector p)=0)
                      "balance or flags";
                    let minor row middle bound =
                      if every then sizes.(row land (7 lxor middle))<=bound
                      else sizes.(row land middle)>=bound in
                    for s=0 to 7 do for mid=0 to 7 do for pred=0 to 7 do
                      let pred=if positive then pred else 7 lxor pred in
                      if minor s mid n && sizes.(mid land (7 lxor pred))<=m then
                        check (minor s pred g) "false counted conclusion"
                    done done done)
                  else missing r;
                  incr cases) [[a;b];[b;a]]
            done))
          [true;false]) [true;false]
    done
  done;
  Printf.printf "%d counted forms and orders\n" !cases

(* Direct finite semantics. A class has one bit per person per world. Count
   witnesses after taking the predicate's intersection or union for
   de re, and combine whole truth values for de dicto. *)
let scopes=["[]";"box";"";"diamond";"<>"]
let spell mode left positive right =
  let plain=left^(if positive then "+" else "-")^right in
  match mode with
  | "" -> plain
  | "box" | "diamond" ->
      left^(if mode="box" then "+[]" else "+<>")^(if positive then "" else "-")^right
  | op -> op^"("^plain^")"

let truth ?(people=2) mode every n positive x y =
  let mask=(1 lsl people)-1 in
  let local s p=if every then sizes.(s land (mask lxor p))<=n else sizes.(s land p)>=n in
  let a=x land mask and b=x lsr people in
  let y=if positive then y else ((1 lsl (2*people))-1) lxor y in
  let c=y land mask and d=y lsr people in
  match mode with
  | "[]" -> local a c && local b d
  | "<>" -> local a c || local b d
  | "box" -> local a (c land d)
  | "diamond" -> local a (c lor d)
  | _ -> local a c

let modal_cases profile m n every positive =
  let proved=ref 0 and counterexamples=ref 0 in
  let text value=if profile=Mu_rho then "" else string_of_int value in
  let subject v=(if every then "-" else "+")^text v^"S" in
  let g=if every then m+n else n-m in
  (* With an allowance of one, two individuals can hide the
     distinction between individual and common world choices. *)
  let people=if profile=Mu_rho then 2 else 3 in
  let width=1 lsl (2*people) in
  let matrix mode universal bound quality =
    Array.init width (fun x -> Array.init width (truth ~people mode universal bound quality x)) in
  List.iter (fun major -> List.iter (fun minor -> List.iter (fun goal ->
      let a=spell major ("-"^text m^"M") positive "P" in
      let b=spell minor (subject n) true "M" and q=spell goal (subject g) positive "P" in
      let result=run profile [a;b] q and reversed=run profile [b;a] q in
      let matched=result.outcome<>Not_derived in
      check (matched=(reversed.outcome<>Not_derived)) "order changed modal answer";
      let refuted=ref false in
      let left=matrix major true m positive and right=matrix minor every n true
      and conclusion=matrix goal every g positive in
      for s=0 to width-1 do for mid=0 to width-1 do for p=0 to width-1 do
        if left.(mid).(p) && right.(s).(mid) && not conclusion.(s).(p) then refuted:=true
      done done done;
      if !refuted then incr counterexamples;
      let rank mode=List.assoc mode (List.mapi (fun i x->x,i) scopes) in
      let exception_3=every && positive && m=0 && n=0 &&
                      (major,minor,goal)=("box","","box") in
      let possible mode=Bool.to_int (mode="<>") in
      let permitted=(rank goal>=max (rank major) (rank minor) || exception_3) &&
                    possible major+possible minor<=possible goal in
      check (matched=(permitted && not !refuted)) (a^", "^b^" => "^q);
      if matched then (
        incr proved;
        check (not !refuted) (a^", "^b^" => "^q);
        let p=proof result in
        check (p.major=1 && (proof reversed).major=2) "role swap";
        check (p.indices<>None && List.length p.tips=3) "missing indices";
        if profile=Mu_rho then check (p.participation=Relevant) "modal flags"))
      scopes) scopes) scopes;
  Printf.printf "%s m=%d n=%d every=%b positive=%b: %d proofs, %d refuted of 125\n"
    (name profile) m n every positive !proved !counterexamples;
  check (!proved>0 && !counterexamples>0) "empty modal family"
let () =
  test "Tables 2 and 6, semantic denial and per-occurrence replay" (fun () ->
      let premises=["-11P+I";"+30F+P"] and goal="+19F+I" in
      let r=run Nu_rho premises goal in
      let p=proof r in
      check (name r.argument.profile="tfl-alpha-nu-rho" && vector p=[30;-11;-19] &&
             r.argument.denial.count=18 && r.argument.denial.every &&
             not r.argument.denial.positive) "particular denial";
      let u=run Nu_rho ["-11P-I";"-30F+P"] "-41F-I" in
      check (vector (proof u)=[-30;-11;41] && u.argument.denial.count=42 &&
             not u.argument.denial.every && u.argument.denial.positive) "universal denial";
      reject r {p with major=p.minor};
      reject r {p with minor=max_int};
      reject r {p with vector=List.rev p.vector};
      reject r {p with tips=List.tl p.tips};
      reject r {p with flags=[]};
      reject r {p with participation=Untracked};
      check (not (ok (verify ~profile:Nu ~premises ~goal r))) "changed profile";
      check (not (ok (verify ~profile:Nu_rho ~premises ~goal:"+019F+I" r))) "changed source";
      check (not (ok (verify ~profile:Nu_rho ~premises ~goal {r with outcome=Not_derived})))
        "suppressed proof");
  test "exact arithmetic on the two forms and a three-person model check" check_counts;
  test "unrelated arithmetic, repeated goals and duplicate premises" (fun () ->
      missing (run Nu_rho ["-6C+L";"-20S+C";"+1X+Y"] "-25S+L");
      missing (run Nu_rho ["-2M+P";"+2S+M"] "+1S+P");
      let premises=["-2M+P";"+5S+M";"-2M+P";"+3S+P"] in
      let r=run Nu_rho premises "+3S+P" in
      let p=proof r in
      check (p.participation=Irrelevant {unused=[3;4];repeated=[4]} &&
             vector p=[5;-2;-3]) "borrowed flags";
      reject r {p with participation=Relevant};
      reject r {p with major=3};
      check ((proof (run Nu premises "+3S+P")).participation=Untracked) "unrequested flags");
  test "reductions to assertion, count and relevance" (fun () ->
      List.iter (fun (m,s,q) ->
          let ps=[m;s] in
          let plain=proof (run Alpha ps q) in
          let ref_r=ok (Relevance.analyze ~premises:ps ~goal:q ()) in
          check (ref_r.relevance=Relevance.Relevant 1) "ordinary reference";
          List.iter (fun profile ->
              let p=proof (run profile ps q) in
              check (p.tips=plain.tips && p.flags=plain.flags &&
                     p.participation=(if profile=Rho || profile=Nu_rho then Relevant else Untracked))
                (name profile)) profiles) moods);
  test "profile boundary, spans and exact request budget" (fun () ->
      let premises=["  -002\"α\"+P  ";"+5S+\"α\""] and goal="+3S+P" in
      let r=run Nu_rho premises goal in
      let first=List.hd r.argument.premises in
      check (first.canonical="−2\"α\"+P" && first.span.start_pos.codepoint_offset=2 &&
             first.span.end_pos.codepoint_offset=11) "spelling";
      List.iter (fun profile ->
          refused Safe.Outside_fragment (compile ~profile ~premises ~goal ())) [Alpha;Rho];
      let compile t=compile ~profile:Nu_rho ~premises:[] ~goal:t () in
      List.iter (fun t->refused Safe.Outside_fragment (compile t))
        ["+0S+P";"±S+P";"+1S*+P";"-S+P′";"-S+P²";"+[A]"];
      refused Safe.Resource_limit (compile ("-"^String.make 1000 '9'^"S+P"));
      refused Safe.Resource_limit (compile ("-S+"^String.make 65536 'A'));
      refused Safe.Lexical (compile "-S+\xff");
      let maximum=ok (compile "-1000000000000S+P") in
      check (maximum.denial.count=1000000000001) "denial overflow";
      let ask max_work=derive ~max_work ~profile:Nu_rho ~premises ~goal () in
      refused Safe.Resource_limit (ask (r.work-1));
      refused Safe.Resource_limit (verify ~max_work:(r.work-1) ~profile:Nu_rho ~premises ~goal r);
      check (ok (ask r.work)=r) "exact budget";
      let rec cycle="-S+P"::cycle in
      refused Safe.Resource_limit (derive ~profile:Alpha ~premises:cycle ~goal ());
      refused Safe.Resource_limit (ask 0));
  test "modal truth on two worlds and two individuals" (fun () ->
      List.iter (fun every -> List.iter (fun positive ->
          modal_cases Mu_rho 0 (if every then 0 else 1) every positive)
          [true;false]) [true;false]);
  test "Table 3, whole-statement diamonds and independent world choices" (fun () ->
      let p=proof (run Mu_rho ["-P+□I";"-F+P"] "-F+□I") in
      let i=Option.get p.indices in
      check (i.strength=Table_3 && i.subject_world=Actual && i.middle_world=Actual &&
             i.predicate_world=For_member Relevance.Conclusion) "Table 3";
      missing (run Mu_rho ["-M+P";"-S+□M"] "-S+□P");
      missing (run Mu_rho ["□(-M+P)";"-S+M"] "□(-S+P)");
      missing (run Mu_rho ["◇(-M+P)";"◇(-S+M)"] "◇(-S+P)");
      missing (run Mu_rho ["-M+P";"◇(-S+M)"] "◇(-S+P)");
      let ps=["[](-M+P)";"<>(-S+M)"] and goal="◊(-S+P)" in
      let r=run Mu_rho ps goal in
      let p=proof r in
      let i=Option.get p.indices in
      check (List.for_all (fun t -> t.world=Common (Relevance.Premise 2)) p.tips &&
             i.possible_premises=1 && i.possible_conclusion=1) "shared possible world";
      reject r {p with indices=Some {i with middle_world=Actual}};
      reject r {p with tips=List.map (fun t->{t with world=Actual}) p.tips};
      let q=proof (run Mu ps goal) in
      check (q.indices=p.indices && q.tips=p.tips && q.participation=Untracked) "drop flags";
      let extra=proof (run Mu_rho ("-X+Y"::ps) goal) in
      check (extra.participation=Irrelevant {unused=[1];repeated=[]}) "modal distraction");
  test "modal syntax and projection" (fun () ->
      List.iter (fun text ->
          let reference=ok (Modal.parse text) in
          let r=ok (compile ~profile:Mu ~premises:[] ~goal:text ()) in
          check (r.goal.canonical=reference.canonical && r.goal.span=reference.span &&
                 r.goal.operators=Option.to_list reference.operator &&
                 r.denial.scope=(Modal.deny reference.claim).scope) text)
        [" -S-[]P ";"□(-S-P)";"+S+◇-P";"-S+□\"α\"";"-S+\"□\"";"◊(+A+B)"];
      List.iter (fun (m,s,q) ->
          let one=proof (run Mu_rho [m;s] q) and plain=proof (run Rho [m;s] q) in
          check (one.tips=plain.tips && one.participation=plain.participation) q) moods;
      List.iter (fun (profile,goal) ->
          refused Safe.Outside_fragment (compile ~profile ~premises:[] ~goal ()))
        [Nu_rho,"□(-1M+P)";Rho,"-M+<>P";Mu_rho,"-1M+P";Mu,"[](-M+<>P)";
         Mu,"-M+[](G+B+C)";Alpha,"-S+□P"]);
  test "numerical modal forms with moving exceptions" (fun () ->
      List.iter (fun (m,n,every) -> List.iter (fun positive ->
          modal_cases Nu_mu m n every positive) [true;false])
        [1,0,true;1,2,false;0,1,true;0,2,false];
      (* Two people, each an M in a different world. Neither is
         P anywhere. Each world's single exception is respected. *)
      let a="□(-1M+P)" and b="+2S+◇M" and q="+1S+◇P" in
      missing (run Nu_mu [a;b] q);
      check (truth "[]" true 1 true 9 0 && truth "diamond" false 2 true 3 9 &&
             not (truth "diamond" false 1 true 3 0)) "moving exceptions counterexample";
      let good=proof (run Nu_mu ["□(-0M+P)";b] "+2S+◇P") in
      check ((Option.get good.indices).middle_world=For_member (Relevance.Premise 2))
        "exception-free pointwise application";
      (* Both people are M at both worlds. A different one fails P
         in each, so neither satisfies a necessary predicate. *)
      missing (run Nu_mu [a;"+2S+□M"] "+1S+□P");
      check (truth "[]" true 1 true 15 9 && truth "box" false 2 true 3 15 &&
             not (truth "box" false 1 true 3 9)) "necessary group counterexample");
  test "numerical modal arithmetic and both reductions" (fun () ->
      let premises=["□(-2M-P)";"◇(+5S+M)"] and goal="◇(+3S-P)" in
      let r=run Nu_mu premises goal in
      let p=proof r in
      check (p.participation=Untracked && vector p=[5;-2;-3] &&
             r.argument.denial.scope=Modal.De_dicto Necessary &&
             r.argument.denial.count=2 && r.argument.denial.positive)
        "numerical denial under a diamond";
      missing (run Nu_mu premises "◇(+4S-P)");
      missing (run Nu_mu premises "◇(+2S-P)");
      missing (run Nu_mu ["-2M-P";"◇(+5S+M)"] goal);
      let x=proof (run Nu_mu ["-2M-P";"+5S+M"] "+3S-P") in
      let y=proof (run Nu ["-2M-P";"+5S+M"] "+3S-P") in
      check ({x with indices=None}=y) "erase modal rule";
      let ps=["□(-M+P)";"◇(-S+M)"] and g="◇(-S+P)" in
      let x=proof (run Nu_mu ps g) and y=proof (run Mu ps g) in
      check ({x with vector=[]}=y) "erase count rule";
      let first=List.hd p.vector in
      reject r {p with vector={first with value=6}::List.tl p.vector});
  finish "synthetic TFL"
