open Harness
open Tfl
open Relevance

let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let error kind = function
  | Error {Safe.kind=k;_} when k=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"

let proofs r=match r.validity with
  | Valid p->p::r.alternatives
  | Countermodel _->
      check (r.alternatives=[] && r.usage=[] && r.relevance=Non_sequitur &&
             r.coverage=Complete) "countermodel with inconsistent evidence";
      []
let valid r=match r.validity with Valid _->true | Countermodel _->false
let run ?max_proofs premises goal =
  let r=ok (analyze ?max_proofs ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r)) "report replay";
  List.iter (fun p -> check (ok (verify_proof ~premises ~goal r.argument p)) "trace replay")
    (proofs r);
  r
let proof r=match r.validity with Valid p->p | _->failwith "expected validity"
let relevant r=match r.relevance with Relevant _ -> true | _ -> false
let used r i=List.assoc (Premise i) r.usage

open Relevance_reference

let census label expected =
  let inputs=forms label and count=ref 0 and proved=ref 0 and relevant_count=ref 0 in
  List.iter (fun x->List.iter (fun y->List.iter (fun z->
      incr count;
      let premises=[x.input;y.input] and goal=z.input in
      let r=ok (analyze ~premises ~goal ()) in
      check_reference label [x;y] z r;
      match r.validity with
      | Countermodel _ -> ()
      | Valid _ ->
          incr proved;
          if relevant r then incr relevant_count;
          (* With three distinct endpoints per triangle, the two
             premises must cancel at the middle with opposite signs. *)
          if not label && List.for_all (fun t->t.input.[1]<>t.input.[3]) [x;y;z] then (
            let delta t n =
              let side i=if t.input.[i]<>n then 0 else if t.input.[i-1]='+' then 1 else -1 in
              side 1+side 3 in
            let balanced=List.for_all (fun n->delta x n+delta y n=delta z n) ['S';'M';'P'] in
            let one=Bool.to_int (not x.every)+Bool.to_int (not y.every)=Bool.to_int (not z.every) in
            check (relevant r=(balanced && one)) "categorical triangle")
      ) inputs) inputs) inputs;
  Printf.printf "%d arguments, %d valid, %d relevant\n" !count !proved !relevant_count;
  check (!proved=expected) "unexpected census"

let longer_arguments () =
  let random=Random.State.make [|1402|] in
  List.iter (fun label ->
      let pool=Array.of_list (forms label) in
      let pick ()=pool.(Random.State.int random (Array.length pool)) in
      for _case=1 to 6000 do
        let ps=List.init (3+Random.State.int random 6) (fun _->pick ()) and z=pick () in
        let goal=z.input in
        let solve items =
          let premises=List.map (fun x -> x.input) items in
          let r=ok (analyze ~premises ~goal ()) in
          check_reference label items z r;
          check (ok (verify ~premises ~goal r)) "reordered report replay";
          r in
        let a=solve ps and b=solve (List.rev ps) in
        check (a.relevance=b.relevance || relevant a && relevant b) "relevance after reversal";
        let used r=List.filter_map (function
            | Premise _,v->Some (v<>Unused) | _->None) r.usage in
        check (used a=List.rev (used b)) "premise use after reversal"
      done) [false;true]

let () =
  test "three-class ordinary validity and signed cancellation" (fun ()->census false 18153);
  test "three-label ordinary validity over all truth assignments" (fun ()->census true 36885);
  test "no proof with fewer than two premises establishes relevance" (fun () ->
      List.iter (fun label ->
          let pool=forms label in
          let compare ps goal =
            let premises=List.map (fun f->f.input) ps in
            let r=ok (analyze ~premises ~goal:goal.input ()) in
            check_reference label ps goal r;
            check (not (relevant r)) "too few premises" in
          List.iter (fun goal ->
              compare [] goal;
              List.iter (fun p -> compare [p] goal) pool) pool)
        [false;true]);
  test "three to eight premises in both orders, seed 1402" longer_arguments;
  test "first-figure moods use every source across their tips" (fun () ->
      List.iter (fun (a,b,c) ->
          List.iter (fun ps ->
              let r=run ps c in
              check (r.relevance=Relevant 1 && r.coverage=Complete) c;
              List.iter (fun p ->
                  check (p.flags=[Premise 1;Premise 2;Conclusion] && p.defects=[] &&
                         List.length p.tips=3) "flags across tips") (proofs r))
            [[a;b];[b;a]])
        ["-M+P","-S+M","-S+P";"-M-P","-S+M","-S-P";
         "-M+P","+S+M","+S+P";"-M-P","+S+M","+S-P"];
      let barbara=run ["-M+P";"-S+M"] "-S+P" in
      let c=Conclusion and a=Premise 1 and b=Premise 2 in
      check ((proof barbara).tips=[(c,Left),(b,Left);(b,Right),(a,Left);
                                    (a,Right),(c,Right)]) "Figure 5a";
      check (relevant (run ["-[a]+[b]";"+[a]"] "+[b]")) "Figure 7";
      check (relevant (run ["-[a]+[b]";"-[b]"] "-[a]")) "backwards split");
  test "explosion, verum ad, repetition and non causa" (fun () ->
      let expect premises goal d =
        let r=run premises goal in
        check (r.relevance=Irrelevant && List.exists (fun p->List.mem d p.defects) (proofs r))
          goal in
      expect ["-A+B";"+A-B"] "-A+A" Explosion;
      expect ["-A+B";"+A-B"] "-A+A" Verum_ad;
      expect ["-A+B";"+A-B"] "-X+Y" Explosion;
      expect ["+[p]";"-[p]"] "+[q]" Explosion;
      expect ["+[B]"] "-[A]+[A]" Verum_ad;
      expect ["-A+B";"-C+A"] " −C + A " (Petition [2]);
      expect ["+[A]"] "+[A]" (Petition [1]);
      expect ["-S+P";"−S+P"] "-S+P" (Petition [1;2]);
      expect ["-M+P";"-S+M";"-X+Y"] "-S+P" (Missing [3]);
      let r=run ["-M+P";"-S+M";"-X+Y"] "-S+P" in
      check (used r 3=Unused) "exhausted absence";
      check ((run ["-[A]+[B]";"+[B]"] "+[A]").relevance=Non_sequitur) "affirming consequent");
  test "one proof cannot borrow a flag from another" (fun () ->
      let ps=["-M+P";"-S+M";"-M+P"] and goal="-S+P" in
      let first=run ~max_proofs:1 ps goal and all=run ps goal in
      check (valid first && first.coverage=Partial && first.relevance=Unresolved &&
             used first 3=Unknown && used first 1=Used_in 1) "discarded alternative";
      check (first.validity=all.validity && all.relevance=Irrelevant &&
             all.coverage=Complete && used all 3=Used_in 2) "reuse first tree";
      check ((run ~max_proofs:(List.length (proofs all)) ps goal).coverage=Complete)
        "last proof exactly at bound";
      List.iter (fun p ->
          check (List.mem (Premise 1) p.flags<>List.mem (Premise 3) p.flags)
            "merged duplicates") (proofs all);
      let ps=["-A+B";"-B+C";"-A+D";"-D+C"] in
      List.iter (fun ps ->
          let r=run ps "-A+C" in
          check (List.for_all (function _,Used_in _->true | _->false) r.usage &&
                 r.relevance=Irrelevant) "pooled two paths")
        [ps;List.rev ps];
      let ps=["+[A]";"-[A]-[B]"] and goal="-[B]+[A]" in
      let prefix=run ~max_proofs:1 ps goal and longer=run ~max_proofs:2 ps goal in
      check (prefix.relevance=Unresolved && used prefix 2=Unknown) "negative from prefix";
      check (longer.coverage=Partial && longer.relevance=Relevant 2 &&
             longer.validity=prefix.validity && (run ps goal).relevance=Relevant 2)
        "missed later relevant proof");
  test "witnesses stay separate and contradictory sources stay visible" (fun () ->
      let r=run ["+S+M";"+M+P"] "+S+P" in
      (match r.validity with
       | Countermodel rows -> check (List.length rows=2) "combined witnesses"
       | _ -> failwith "two particulars");
      check ((run ["-S+M";"-M+P"] "+S+P").validity=Countermodel [[]])
        "unwarranted import";
      let r=run ["+S+M";"-M+P";"+X-X"] "+S+P" in
      check (r.relevance=Irrelevant &&
             List.for_all (fun p->List.mem Particular_count p.defects) (proofs r))
        "two witnesses counted as one";
      let p=proof (run ["-A+B";"-A-B"] "-A+P") in
      check (p.flags=[Premise 1;Premise 2;Conclusion] &&
             List.mem Unbalanced_terms p.defects) "flags without signed cancellation";
      check ((run ["-A+B";"-B+C";"-C+D"] "-A+D").relevance=Relevant 1)
        "longer chain");
  test "replay reconstructs every active literal and every branch" (fun () ->
      let premises=["-M+P";"-S+M"] and goal="-S+P" in
      let r=run premises goal in
      let p=proof r in
      let reject p=check (not (ok (verify_proof ~premises ~goal r.argument p)))
          "forged trace" in
      reject {p with point=Witness (Premise 1)};
      reject {p with point=Valuation};
      reject {p with flags=List.rev p.flags};
      reject {p with defects=[Verum_ad]};
      reject {p with tips=List.tl p.tips};
      reject {p with tips=List.rev p.tips};
      let rec cyclic=List.hd p.tips::cyclic in
      reject {p with tips=cyclic};
      List.iteri (fun i (active,closed) ->
          let mutate origin =
            let tips=List.mapi (fun j t->if i=j then origin else t) p.tips in
            reject {p with tips} in
          let wrong (f,side)=f,(if side=Left then Right else Left) in
          mutate (wrong active,closed);
          mutate (active,wrong closed);
          mutate (active,(Premise 3,Left));
          mutate (active,active)) p.tips;
      let ps=["-M+P";"-S+M";"-X+Y"] in
      let extra=run ps goal in
      let padded={(proof extra) with flags=[Premise 1;Premise 2;Premise 3;Conclusion];
                                     defects=[]} in
      check (not (ok (verify_proof ~premises:ps ~goal extra.argument padded))) "fake flag";
      check (not (ok (verify_proof ~premises:(List.rev premises) ~goal r.argument p)))
        "reordered sources";
      check (not (ok (verify_proof ~premises ~goal:"−S+P" r.argument p))) "stale spelling");
  test "a locally opposed pair cannot authorize a circular or already closed path" (fun () ->
      let p=Premise 1 and q=Premise 2 and c=Conclusion in
      let reject premises goal last =
        let r=run premises goal in
        let fake={point=Valuation; flags=[p;q;c]; defects=[];
                  tips=[(p,Left),(q,Left); (q,Right),(c,last)]} in
        check (not (ok (verify_proof ~premises ~goal r.argument fake)))
          (String.concat ", " premises ^ " => " ^ goal) in
      (* Every pair has opposite signs and the correct name. The first
         two routes repeat a literal of the initial fact. The third
         starts with a contradiction. *)
      reject ["+[A]";"-[A]+[A]"] "-[B]+[A]" Right;
      reject ["+[A]+[B]";"-[A]+[B]"] "+[B]" Left;
      reject ["+[A]-[A]";"-[A]+[B]"] "+[B]" Left;
      (* The same two-step shape is legal without either defect. *)
      let premises=["+[A]";"-[A]+[B]"] and goal="+[B]" in
      let r=run ~max_proofs:1 premises goal in
      let reverse={point=Valuation; flags=[p;q;c]; defects=[];
                   tips=[(c,Left),(q,Right); (q,Left),(p,Left)]} in
      check (reverse<>proof r && ok (verify_proof ~premises ~goal r.argument reverse))
        "independent replay rejected a valid omitted alternative");
  test "replay checks earlier steps even when the last pair is legal" (fun () ->
      let check_path premises goal tips expected =
        let r=run premises goal in
        let flags=List.mapi (fun i _->Premise (i+1)) premises @ [Conclusion] in
        let candidate={point=Valuation; flags; defects=[]; tips} in
        check (ok (verify_proof ~premises ~goal r.argument candidate)=expected)
          (String.concat ", " premises ^ " => " ^ goal) in
      (* Walk N0 to Nk. Returning to any earlier positive literal
         repeats it. Returning to its negative forces immediate
         closure. Only the fresh name permits both continuations. *)
      let name i=Printf.sprintf "[N%d]" i in
      for k=1 to 5 do
        let prefix="+[N0]" :: List.init k (fun i -> "-"^name i^"+"^name (i+1)) in
        let tips=List.init (k+1) (fun i ->
            (Premise (i+1),if i=0 then Left else Right),(Premise (i+2),Left)) in
        let last=Premise (k+2) and extra=Premise (k+3) in
        for j=0 to k+1 do
          let fresh=j=k+1 in
          check_path (prefix @ ["-"^name k^"+"^name j]) ("-[D]+"^name j)
            (tips @ [(last,Right),(Conclusion,Right)]) fresh;
          check_path (prefix @ ["-"^name k^"-"^name j;"-[D]+"^name j]) "-[D]"
            (tips @ [(last,Right),(extra,Right); (extra,Left),(Conclusion,Left)]) fresh
        done
      done);
  test "replay cannot borrow a fact from a different existing individual" (fun () ->
      let p=Premise 1 and q=Premise 2 in
      let premises=["+A+S";"+B-A"] and goal="+B+S" in
      let r=run premises goal in
      check (r.relevance=Non_sequitur) "merged individuals";
      let reject first second =
        let fake={point=Witness (fst first); flags=[p;q]; defects=[Explosion;Particular_count];
                  tips=[first,second]} in
        check (not (ok (verify_proof ~premises ~goal r.argument fake))) "crossed individuals" in
      reject (p,Left) (q,Right);
      reject (q,Right) (p,Left);
      let premises=["+A+M";"+X+Y";"-M+P"] and goal="+A+P" in
      let r=run premises goal in
      let original=proof r in
      check (original.point=Witness p &&
             not (ok (verify_proof ~premises ~goal r.argument {original with point=Witness q})))
        "moved valid proof to an unrelated individual");
  test "reported coverage, usage, alternatives, verdicts and models are certified" (fun () ->
      let premises=["-A+B";"-B+C";"-X+Y"] and goal="-A+C" in
      let r=run premises goal in
      let reject r=check (not (ok (verify ~premises ~goal r))) "forged report" in
      reject {r with alternatives=[]};
      reject {r with usage=[]};
      reject {r with relevance=Relevant 1};
      reject {r with work=0};
      reject {r with max_proofs=1025};
      reject {r with argument={r.argument with profile="other"}};
      reject {r with argument={r.argument with denial=r.argument.goal.claim}};
      let short=run ~max_proofs:1 premises goal in
      reject {short with coverage=Complete;relevance=Irrelevant;usage=r.usage};
      let r=run ["-A+B"] "-B+A" in
      check (not (ok (verify ~premises:["-A+B"] ~goal:"-B+A"
                        {r with max_proofs=0}))) "invalid limit on a countermodel";
      check (not (ok (verify ~premises:["-A+B"] ~goal:"-B+A"
                        {r with validity=Countermodel [[]]}))) "false witness");
  test "source spans, aliases, refusals and separation from other profiles" (fun () ->
      error Lexical (analyze ~premises:["-S+α"] ~goal:"-S+P" ());
      let r=run ["  −\"α\" + P  ";"-S+\"α\""] "-S+P" in
      let s=List.hd r.argument.premises in
      check (s.flag=Premise 1 && s.span.start_pos.codepoint_offset=2 &&
             s.span.end_pos.codepoint_offset=10 && relevant r) "character positions";
      check (relevant (run ["-\"□\"+P";"-S+\"□\""] "-S+P")) "quoted name";
      let unsupported premises goal =
        match analyze ~premises ~goal () with
        | Error {kind=(Outside_fragment|Lexical|Syntactic);_}->()
        | _->failwith ("unexpected input accepted: "^goal) in
      List.iter (fun text->
          unsupported ["-A+B";"+A-B"] text;
          unsupported [text] "-S+P")
        ["-S+[]P";"□(-S+P)";"+2S+P";"±a*+P";"-S+P²";"-S+P′";
         "-S+(+P+Q)";"-S+(L+P)";"+[+S+P]";"+X";"+[A]+B";"+A+[B]";
         "±A+B";"-A±B";"-[A]+[-[B]+[C]]"];
      List.iter (fun text -> unsupported ["+[A]";"-[A]"] text;
                             unsupported [text] "+[A]")
        ["±[A]";"-[A]±[B]";"-[A]+B";"-A+[B]"];
      error Outside_fragment (analyze ~premises:["+[P]"] ~goal:"-A+B" ());
      error Outside_fragment (analyze ~premises:["-A+B"] ~goal:"+[P]" ()));
  test "unsupported terms fail independently of mixed languages and wild signs" (fun () ->
      let outside premises goal text =
        error Outside_fragment (analyze ~premises ~goal:text ());
        error Outside_fragment (analyze ~premises:[text] ~goal ()) in
      List.iter (outside ["-A+B";"+A-B"] "-A+B")
        ["+a*+P";"-S+P*";"+S²+P"];
      List.iter (outside ["+[A]";"-[A]"] "+[A]")
        ["+[A*]";"-[A]+[B*]";"+[A′]";"+[A]²";"+[+A+B]";"-[A]+[-[B]+[C]]"]);
  test "work exhaustion and proof count limits remain separate" (fun () ->
      let premises=["-M+P";"-S+M";"-M+P"] and goal="-S+P" in
      let r=run premises goal in
      List.iter (fun max_work ->
          error Resource_limit (analyze ~max_work ~premises ~goal ());
          error Resource_limit (verify ~max_work ~premises ~goal r);
          error Resource_limit (verify_proof ~max_work ~premises ~goal r.argument (proof r)))
        [min_int;0;1];
      error Resource_limit (analyze ~max_work:(r.work-1) ~premises ~goal ());
      error Resource_limit (verify ~max_work:(r.work-1) ~premises ~goal r);
      check (r=ok (analyze ~max_work:r.work ~premises ~goal ())) "exact retry";
      List.iter (fun n->error Resource_limit (analyze ~max_proofs:n ~premises ~goal ()))
        [0;-1;1025;max_int];
      error Resource_limit (analyze ~premises:(List.init 65 (fun _->"-M+P")) ~goal ());
      let rec cyclic="-A+B"::cyclic in
      error Resource_limit (analyze ~premises:cyclic ~goal ());
      check (r=run premises goal) "recovery");
  test "largest premise list and proof limit, with alternatives still unseen" (fun () ->
      let step i=Printf.sprintf "-N%d+N%d" i (i+1) in
      let chain=run (List.init 64 step) "-N0+N64" in
      check (chain.relevance=Relevant 1 && chain.coverage=Complete &&
             List.length (proof chain).tips=65) "64-premise chain";
      let premises=List.init 64 (fun i -> if i mod 2=0 then "+[A]" else "-[A]") in
      let check_limit n r =
        check (r.max_proofs=n && List.length (proofs r)=n && r.coverage=Partial &&
               r.relevance=Unresolved && List.assoc Conclusion r.usage=Unknown)
          "proof prefix with unused conclusion" in
      let short=run premises "+[X]" and long=run ~max_proofs:1024 premises "+[X]" in
      check_limit 256 short;
      check_limit 1024 long;
      List.iteri (fun i p -> check (p=List.nth (proofs long) i) "unstable proof prefix")
        (proofs short));
  test "branching search, long names and proof replay share the work ceiling" (fun () ->
      let step i=Printf.sprintf "-N%d+N%d" i (i+1) in
      let branches n=List.init (2*n) (fun i -> step (i/2)) in
      let solve ?max_work depth =
        analyze ?max_work ~premises:(branches depth @ ["-N0+P";"-P+Q"]) ~goal:"-N0+Q" () in
      (* The short proof follows the dead ends in input order. *)
      error Resource_limit (solve 31);
      error Resource_limit (solve ~max_work:max_int 13);
      check ((ok (solve 11)).coverage=Complete) "recovery after branching";
      let repeated name =
        let goal="-"^name^"+P" in
        let premises=List.init 63 step @ [goal] in
        analyze ~premises ~goal () in
      error Resource_limit (repeated (String.make 60000 'A'));
      check (valid (ok (repeated "A"))) "short names";
      (* Nine duplicated steps yield 512 forward proofs and 512
         backward proofs. Checking all of them also costs work. *)
      let spare=List.init 44 (fun i->Printf.sprintf "-U%d+V%d" i i) in
      let premises=spare @ branches 9 @ [step 9;step 10] and goal="-N0+N11" in
      error Resource_limit (analyze ~premises ~goal ~max_proofs:1024 ());
      check ((ok (analyze ~premises ~goal ~max_proofs:512 ())).coverage=Partial)
        "smaller prefix after work refusal");
  finish "relevance"
