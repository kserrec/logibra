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
let table5=["□(-2A+(G+4B+C))";"+5D+□A";"-0B+E"]
let table5_goal="◇(+3D+(G+4E+◇C))"

let project profile =
  let has feature=meet profile feature=feature in
  let qualify c=if has Mu then c else "" in
  let n i=if has Nu then string_of_int i else "" in
  let wrap op c=if has Mu then op^"("^c^")" else c in
  let a=wrap "□" ("-"^n 2^"A+(G+"^n 4^"B+C)") in
  let b="+"^n 5^"D+"^qualify "□"^"A" in
  let c="-"^n 0^"B+E" in
  [a;b;c],wrap "◇" ("+"^n 3^"D+(G+"^n 4^"E+"^qualify "◇"^"C)")

let permutations = function
  | [x;y;z] -> [[x;y;z];[y;x;z];[z;x;y];[x;z;y];[y;z;x];[z;y;x]]
  | _ -> assert false

let lattice () =
  let open Synthetic in
  let names=[Alpha,"alpha";Nu,"alpha-nu";Mu,"alpha-mu";Rho,"alpha-rho";
             Nu_mu,"alpha-nu-mu";Nu_rho,"alpha-nu-rho";Mu_rho,"alpha-mu-rho";
             Nu_mu_rho,"alpha-nu-mu-rho"] in
  check (List.sort compare profiles=List.sort compare (List.map fst names)) "eight profiles";
  List.iter (fun (p,s)->check (name p="tfl-"^s) s) names;
  let features=[Nu;Mu;Rho] in
  let edges=ref 0 in
  List.iter (fun a ->
      List.iter (fun b ->
          check (meet a (join a b)=a && join b (meet a b)=b &&
                 meet a b=meet b a && join a b=join b a) "absorption or symmetry";
          List.iter (fun c ->
              check (join a (meet b c)=meet (join a b) (join a c) &&
                     meet a (join b c)=join (meet a b) (meet a c)) "distribution") profiles)
        profiles;
      let ps,q=project a in
      let lower=proof (run a ps q) in
      List.iter (fun f ->
          let b=join a f in
          if a<>b then (
            incr edges;
            let upper=proof (run b ps q) in
            let reduced=match f with
              | Nu -> {upper with vector=[]}
              | Mu -> {upper with indices=None}
              | Rho -> {upper with participation=Untracked}
              | _ -> assert false in
            check (reduced=lower) (name b^" to "^name a))) features)
    profiles;
  check (!edges=12) "profile edges"

(* Evaluate a single-world projection on two people. A bit of G at
   4*d+2*b+c describes that exact ordered tuple. *)
let small_relations () =
  let has set x=set land (1 lsl x)<>0 in
  let some f=f 0 || f 1 in
  let relates g d first second =
    some (fun b->has first b && some (fun c ->
        has second c && has g (4*d+2*b+c))) in
  let total=ref 0 and satisfied=ref 0 in
  for g=0 to 255 do for a=0 to 3 do for b=0 to 3 do for c=0 to 3 do
    for d=0 to 3 do for e=0 to 3 do
      incr total;
      if not (some (fun x->has a x && not (relates g x b c))) &&
         some (fun x->has d x && has a x) && b land e=b then (
        incr satisfied;
        check (some (fun x->has d x && relates g x e c)) "bad relational projection")
    done done
  done done done done;
  check (!total=262144 && !satisfied>0) "empty relation census";
  Printf.printf "%d of %d small structures satisfy the relation premises\n" !satisfied !total

(* Figure 11 on two worlds with five individuals. Vary the successful
   subjects and their book counts, including exactly the promised bounds. *)
let relation_models () =
  let count f=List.init 5 Fun.id |> List.filter f |> List.length in
  let block g d first second =
    count (fun b->first b && count (fun c->second c && g d b c)>0)>=4 in
  let random=Random.State.make [|1511|] and passing=ref 0 and tight=ref 0 in
  let pick n=Random.State.int random n in
  for _sample=1 to 2000 do
    let books=Array.init 2 (fun _->Array.init 5 (fun _->2+pick 4)) in
    let targets=Array.init 2 (fun _->Array.init 25 (fun _->pick 4)) in
    let give w d b c=b<books.(w).(d) && c=targets.(w).(5*d+b) in
    let b i=i<4 and e i=i<4 || i=4 and c i=i<4 in
    let major w=count (fun d->not (block (give w) d b c))<=2 in
    let goal w=count (fun d->block (give w) d e c) in
    (* D and A contain everyone everywhere, B and C the first
       four, and E everyone. The actual C supplies possible C. *)
    if major 0 && major 1 then (
      incr passing;
      check (goal 0>=3 || goal 1>=3) "false Table 5 conclusion";
      if goal 0=3 && goal 1=3 then incr tight)
  done;
  check (!passing>0 && !tight>0) "no tight Table 5 instances";
  Printf.printf "%d of 2000 satisfy the premises, %d tight in both worlds\n" !passing !tight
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
  test "each syllogistic match requires the right name, sign and quantity" (fun () ->
      (* Keep the arithmetic balanced while breaking one match at a time. *)
      let mismatches=[
        "-M+P","+S+M","+S+X"; "-M+P","+S+M","+X+P"; "-M+P","+S+X","+S+P";
        "-M+M","+S+M","+S+M"; "-M+S","+S+M","+S+S"; "-M+P","+M+M","+M+P";
        "-M+P","+S-M","+S+P"; "-M-P","+S+M","+S+P"; "-M+P","-S+M","-S-P"] in
      let check_family profile cases =
        List.iter (fun (a,b,q) ->
            List.iter (fun ps->missing (run profile ps q)) [[a;b];[b;a]]) cases in
      List.iter (fun profile->check_family profile mismatches) Synthetic.profiles;
      List.iter (fun profile->check_family profile
          ["+1M+P","+2S+M","+1S+P";"-1M+P","-S+M","+1S+P";
           "-1M+P","+2S+M","-1S+P"]) [Nu;Nu_rho;Nu_mu;Nu_mu_rho]);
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
  test "direct replay binds the argument but accepts a different valid role assignment" (fun () ->
      let profile=Nu_rho and goal="+3S+P" and major="-2M+P" and minor="+5S+M" in
      let premises=[major;minor;major;"+003S+P"] in
      let r=run profile premises goal in
      let p=proof r in
      check (p.major=1 && p.participation=Irrelevant {unused=[3;4];repeated=[4]})
        "goal repetition must use the normalized claim";
      let replay=verify_proof ~profile in
      let stale premises goal =
        check (not (ok (replay ~premises ~goal r.argument p))) "accepted stale source" in
      stale ("−2M+P"::List.tl premises) goal;
      stale premises "+03S+P";
      let alternative=proof (run profile ["-X+Y";minor;major;"+003S+P"] goal) in
      check (alternative.major=3 && ok (replay ~premises ~goal r.argument alternative))
        "second copy is independently usable";
      let rejects report =
        check (not (ok (verify ~profile ~premises ~goal report))) "accepted changed report" in
      rejects {r with work=r.work+1};
      rejects {r with outcome=Derived alternative};
      rejects {r with outcome=Derived {p with flags=[]}});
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
  test "request limits cover premises, canonical size, parsing and failed searches" (fun () ->
      let goal="+S+P" in
      let read ?max_work premises goal=compile ?max_work ~profile:Alpha ~premises ~goal () in
      let limited x=refused Safe.Resource_limit x in
      let ps=List.init 64 (fun _->"-X+Y") in
      ignore (ok (read ps goal));
      limited (read (goal::ps) goal);
      limited (read ~max_work:1 [] goal);
      let long sign=sign^String.make (Safe.max_source_bytes-3) 'S'^"+P" in
      ignore (ok (read [] (long "+")));
      limited (read [] (long "-")); (* Unicode minus expands. *)
      limited (read ~max_work:max_int (List.init 8 (fun _->long "+")) goal);
      let absent=run Alpha [] goal in
      check (absent.outcome=Not_derived) "empty input";
      let search ?max_work premises=derive ?max_work ~profile:Alpha ~premises
          ~goal:"+S+(G+E+C)" () in
      limited (search ps);
      let r=ok (search ["-X+Y"]) in
      missing r;
      limited (search ~max_work:(r.work-1) ["-X+Y"]);
      check (ok (search ~max_work:r.work ["-X+Y"])=r) "negative search recovery");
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
  test "eight named profiles, 512 triples and twelve single-feature reductions" lattice;
  test "Figure 11 and all projections keep all six closures in any premise order" (fun () ->
      check (project Nu_mu_rho=(table5,table5_goal) && name Nu_mu_rho="tfl-alpha-nu-mu-rho")
        "Table 5 spelling";
      List.iter (fun profile ->
          let ps,goal=project profile in
          List.iter (fun premises ->
              let r=run profile premises goal in
              let p=proof r in
              let source n=List.nth premises (n-1) in
              check ([source p.major;source p.minor;source (Option.get p.substitution)]=ps)
                "wrong premise role";
              check (List.map (fun t->t.name) p.tips=["A";"D";"G";"B";"E";"C"] &&
                     List.for_all (fun t->t.world=Actual) p.tips) "Figure 11 tips";
              check (p.flags=[Premise 1;Premise 2;Premise 3;Conclusion] &&
                     p.participation=(if meet profile Rho=Rho then Relevant else Untracked))
                "Figure 11 flags";
              check (vector p=(if meet profile Nu=Nu then [5;-2;4;-3;-4] else []))
                "Figure 11 arithmetic";
              check (Option.is_some p.indices=(meet profile Mu=Mu)) "Figure 11 indices")
            (permutations ps)) Synthetic.profiles;
      let r=run Nu_mu_rho table5 table5_goal in
      let p=proof r in
      check (r.argument.goal.claim.predicate=
             Relation {head="G";minimum=4;first="E";second="C";possible_second=true} &&
             r.argument.goal.claim.scope=Modal.De_dicto Possible &&
             List.length r.argument.goal.operators=2 &&
             r.argument.denial.scope=Modal.De_dicto Necessary &&
             r.argument.denial.count=2 && not r.argument.denial.positive) "scope of denial";
      check (List.map (fun t->t.individual) p.tips=
             [Member (Premise 2);Member (Premise 2);Tuple (Premise 2,Premise 1);
              Object_at (Premise 1,1);Object_at (Premise 1,1);Object_at (Premise 1,2)])
        "merged indices";
      let source i pos=Relevance.Premise i,pos and denial pos=Relevance.Conclusion,pos in
      check (List.map (fun t->t.left,t.right) p.tips=
             [source 2 Predicate,source 1 Subject;source 2 Subject,denial Subject;
              source 1 Predicate,denial Predicate;source 1 First_object,source 3 Subject;
              source 3 Predicate,denial First_object;source 1 Second_object,denial Second_object])
        "Figure 11 closure positions";
      List.iteri (fun j t->
          let alter t'=reject r {p with tips=List.mapi (fun i x->if i=j then t' else x) p.tips} in
          alter {t with left=t.right};
          alter {t with world=Common Relevance.Conclusion};
          alter {t with individual=Member Relevance.Conclusion}) p.tips;
      reject r {p with substitution=None};
      reject r {p with substitution=Some 2};
      reject r {p with vector=List.rev p.vector};
      let rec loop=List.hd p.tips::loop in
      reject r {p with tips=loop};
      let supplementary=proof (run Nu_mu_rho (table5@["-B+E"]) table5_goal) in
      check (supplementary.participation=Irrelevant {unused=[4];repeated=[]})
        "merged inclusion flags");
  test "separate counts, ordered objects and worlds constrain substitution" (fun () ->
      (* Four D and three E would still make the global sum zero. *)
      List.iter (fun g->missing (run Nu_mu_rho table5 g))
        ["◇(+4D+(G+3E+◇C))";"◇(+3D+(G+3E+◇C))";"◇(+3D+(G+5E+◇C))";
         "◇(+3D+(G+4C+◇E))";"◇(+3D+(H+4E+◇C))";
         "◇(+3D+(G+4E+◇X))";"□(+3D+(G+4E+◇C))"];
      let base=["□(-2A+(G+4B+C))";"+5D+□A"] in
      List.iter (fun ps ->missing (run Nu_mu_rho (base@ps) table5_goal))
        [[];["-1B+E"];["-0E+B"];["-0B-E"];["-0B+X"];["-0X+E"]];
      missing (run Nu_mu_rho (base@["-B+B"]) "◇(+3D+(G+4B+◇C))");
      (* One inclusion can fit both the minor and substitution,
         but the proof requires distinct occurrences. *)
      let ps=["-A+(G+D+C)";"-D+A"] and g="-D+(G+A+C)" in
      missing (run Nu_mu_rho ps g);
      let distinct=proof (run Nu_mu_rho (ps@["-D+A"]) g) in
      check (distinct.minor=2 && distinct.substitution=Some 3 &&
             distinct.participation=Relevant) "distinct roles";
      missing (run Nu_mu_rho ["◇(-2A+(G+4B+C))";"□(+5D+A)";"-B+E"] table5_goal);
      ignore (proof (run Nu_mu_rho ["◇(-2A+(G+4B+C))";"□(+5D+A)";"□(-B+E)"] table5_goal));
      let refuse premises goal =
        refused Safe.Outside_fragment (compile ~profile:Nu_mu_rho ~premises ~goal ()) in
      List.iter (refuse table5)
        ["+3D+(G+4E)";"+3D+(G+4E+C+X)";"+3D+(G+4E+2C)";
         "+3D+(G₁₃₂+4E+C)";"+3D+(G+4E+□C)";"+3D+(G+4E-C)";
         "+3D- (G+4E+C)";"+3D+(G+4E+C*)";"+3D+(G+4E+C′)"];
      refuse [table5_goal] table5_goal;
      List.iter (fun profile->refused Safe.Outside_fragment
          (compile ~profile ~premises:table5 ~goal:table5_goal ())) [Nu_rho;Mu_rho];
      let q=run Nu_mu_rho ["-M+\"◇\"";"+S+M"] "+S+\"◇\"" in
      check (q.argument.goal.operators=[]) "quoted modal name";
      let r=run Nu_mu_rho table5 table5_goal in
      let derive max_work=derive ~max_work ~profile:Nu_mu_rho ~premises:table5 ~goal:table5_goal () in
      refused Safe.Resource_limit (derive (r.work-1));
      check (ok (derive r.work)=r) "top budget";
      refused Safe.Resource_limit (verify_proof ~max_work:1 ~profile:Nu_mu_rho
          ~premises:table5 ~goal:table5_goal r.argument (proof r)));
  test "diagnostics distinguish incomplete text, bad tokens and excluded features" (fun () ->
      let diagnostic text kind left right =
        let check_at where = function
          | Ok _ -> failwith ("unexpectedly admitted "^text)
          | Error (e:Safe.failure) ->
              let range=Source.range ~start_offset:left ~end_offset:right in
              let span=Source.span_of_range text range in
              check (e.kind=kind && e.where=Some where && e.span=Some span &&
                     e.source_line=Source.line_text text span.start_pos.line &&
                     (if kind=Safe.Outside_fragment then e.pos=None && e.end_pos=None
                      else e.pos=Some left && e.end_pos=Some right))
                (Printf.sprintf "%s %S: %s" where text (Safe.kind_name e.kind)) in
        let parse=compile ~profile:Nu_mu_rho in
        check_at "query" (parse ~premises:[] ~goal:text ());
        check_at "premise 2" (parse ~premises:["-A+B";text] ~goal:"+S+P" ()) in
      List.iter (fun text ->
          let n=Source.codepoint_length text in diagnostic text Safe.Syntactic n n)
        ["";" \t";"-";"-S";"-S+\n";"+3D+□";"◇(";"□(-A+B";"-S+(";"+S+(G";
         "-S+(G+B";"-S+(G+B+";"-S+(G+B+C";"◇(+2D+(G+B+C)"];
      List.iter (fun (s,l,r)->diagnostic s Safe.Syntactic l r)
        ["S+P",0,1;"-S P",3,4;"-S+P)",4,5;"□-S+P",1,2;"-S+P\n\t]",6,7;
         "◇(-S+)",5,6;"-S+P Q",5,6;"-A+(G+B+C D)",10,11];
      diagnostic "-S+@" Safe.Lexical 3 4;
      diagnostic "-S+\xff" Safe.Lexical 3 3;
      List.iter (fun marker->
          let at kind before after =
            let i=Source.codepoint_length before in
            diagnostic (before^marker^after) kind i (i+Source.codepoint_length marker) in
          at Safe.Syntactic "+S+P" "";
          at Safe.Syntactic "+S+(G+B+C" ")";
          at Safe.Outside_fragment "+" "S+P";
          at Safe.Outside_fragment "-S+□" "P";
          at Safe.Outside_fragment "+S+(G+" "B+C)")
        ["[]";"□";"<>";"◇";"◊"];
      List.iter (fun suffix ->
          let prefix="+S+(G+B+C"^suffix in
          let stop=Source.codepoint_length prefix in
          diagnostic prefix Safe.Syntactic stop stop;
          diagnostic (prefix^")") Safe.Syntactic stop (stop+1))
        ["+";"-";"+2";"+D+";"+2D-1";"+D+E+F+ "];
      diagnostic "-S+(G+B+C+D+E)" Safe.Outside_fragment 9 10;
      List.iter (fun (s,l,r)->diagnostic s Safe.Outside_fragment l r)
        ["-S+P*",3,5;"-S²+P",2,3;"-S+P′",3,5;"-S+(G₀+B+C)",4,6;
         "-S+(G+B)",7,8;"-S+(G+B+C+D)",9,10;"-S+(G+B+□C)",8,9]);
  test "only relation heads forbid trailing role digits, even inside quotes" (fun () ->
      let major h="-A₁+("^h^"+B₂+C₃)" and goal h="+D₄+("^h^"+E₅+C₃)" in
      let ps h=[major h;"+D₄+A₁";"-B₂+E₅"] in
      List.iter (fun profile ->
          List.iter (fun (h,expected)->
              let p=proof (run profile (ps h) (goal h)) in
              check (List.map (fun t->t.name) p.tips=["A₁";"D₄";expected;"B₂";"E₅";"C₃"])
                ("subscript or head changed in "^h))
            ["G","G";"G2","G2";"G₁x","G₁x";"\"give₁ books\"","give₁ books"];
          missing (run profile [major "G";"+D₄+A";"-B₂+E₅"] (goal "G"));
          List.iter (fun suffix ->
              let h="G"^suffix in
              List.iter (fun head ->
                  let deny premises goal =
                    refused Safe.Outside_fragment (derive ~profile ~premises ~goal ()) in
                  deny (ps head) (goal "G");
                  deny (ps "G") (goal head);
                  deny (ps head) (goal head)) [h;"\""^h^"\""])
            ["₀";"₁";"₁₂";"₁₁₃";"₁₂₃";"₃₂₁";"₁₂₃₄";"₉₉₉"])
        Synthetic.profiles);
  test "direct evaluation of the relational schema and Table 5" (fun () ->
      let ps,goal=project Alpha in
      ignore (proof (run Alpha ps goal));
      small_relations ();
      ignore (proof (run Nu_mu_rho table5 table5_goal));
      relation_models ());
  finish "synthetic TFL"
