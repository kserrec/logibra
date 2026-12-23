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
  finish "synthetic TFL"
