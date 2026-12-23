open Harness
open Tfl
open Relevance

let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let error kind = function
  | Error {Safe.kind=k;_} when k=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"

let proofs r=match r.validity with Valid p->p::r.alternatives | Countermodel _->[]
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

(* There are eight membership patterns over three classes. A domain
   is a nonempty subset of these patterns. For statements choose one
   valuation. Neither computation below uses the tableau algorithm. *)
let names=["S";"M";"P"]
let signed label (name,mask) =
  let s=if label then "["^name^"]" else name in
  ["+"^s,mask; "-"^s,255 lxor mask]

type item = {input:string; every:bool; bits:int}
let forms label =
  let atoms=List.combine names [170;204;240] in
  let literals=List.concat_map (signed label) atoms in
  let singles=if label then List.map (fun (input,bits)->{input;bits;every=true}) literals else [] in
  let pairs=List.concat_map (fun (left,a) ->
      List.map (fun (right,b)->
          let every=left.[0]='-' in
          {input=left^right;every;bits=if every then a lor b else a land b})
        literals) literals in
  singles @ pairs

let population label rows =
  check (rows<>[] && (not label || List.length rows=1)) "empty or multi-valuation model";
  List.fold_left (fun set row ->
      let bit n i=if List.mem n row then 1 lsl i else 0 in
      let pattern=bit "S" 0 + bit "M" 1 + bit "P" 2 in
      set lor (1 lsl pattern)) 0 rows

let census label expected =
  let inputs=forms label and count=ref 0 and proved=ref 0 and relevant_count=ref 0 in
  let holds p t=if t.every then p land t.bits=p else p land t.bits<>0 in
  List.iter (fun x->List.iter (fun y->List.iter (fun z->
      incr count;
      let bad p=holds p x && holds p y && not (holds p z) in
      let refuted=ref false in
      for i=1 to (if label then 8 else 255) do
        if bad (if label then 1 lsl (i-1) else i) then refuted:=true
      done;
      let premises=[x.input;y.input] and goal=z.input in
      let r=ok (analyze ~premises ~goal ()) in
      if r.coverage<>Complete || valid r= !refuted then
        failwith (x.input^", "^y.input^" => "^goal);
      match r.validity with
      | Countermodel m ->
          check (bad (population label m) && r.relevance=Non_sequitur &&
                 r.usage=[] && r.alternatives=[]) "bad countermodel"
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

let () =
  test "three-class ordinary validity and signed cancellation" (fun ()->census false 18153);
  test "three-label ordinary validity over all truth assignments" (fun ()->census true 36885);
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
  test "reported coverage, usage, alternatives, verdicts and models are certified" (fun () ->
      let premises=["-A+B";"-B+C";"-X+Y"] and goal="-A+C" in
      let r=run premises goal in
      let reject r=check (not (ok (verify ~premises ~goal r))) "forged report" in
      reject {r with alternatives=[]};
      reject {r with usage=[]};
      reject {r with relevance=Relevant 1};
      reject {r with work=0};
      reject {r with argument={r.argument with profile="other"}};
      reject {r with argument={r.argument with denial=r.argument.goal.claim}};
      let short=run ~max_proofs:1 premises goal in
      reject {short with coverage=Complete;relevance=Irrelevant;usage=r.usage};
      let r=run ["-A+B"] "-B+A" in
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
         "-S+(+P+Q)";"-S+(L+P)";"+[+S+P]";"+X";"+[A]+B";"-[A]+[-[B]+[C]]"];
      error Outside_fragment (analyze ~premises:["+[P]"] ~goal:"-A+B" ());
      error Outside_fragment (analyze ~premises:["-A+B"] ~goal:"+[P]" ()));
  test "work exhaustion and proof count limits remain separate" (fun () ->
      let premises=["-M+P";"-S+M";"-M+P"] and goal="-S+P" in
      let r=run premises goal in
      error Resource_limit (analyze ~max_work:(r.work-1) ~premises ~goal ());
      error Resource_limit (verify ~max_work:(r.work-1) ~premises ~goal r);
      check (r=ok (analyze ~max_work:r.work ~premises ~goal ())) "exact retry";
      List.iter (fun n->error Resource_limit (analyze ~max_proofs:n ~premises ~goal ()))
        [0;-1;1025;max_int];
      error Resource_limit (analyze ~premises:(List.init 65 (fun _->"-M+P")) ~goal ());
      let rec cyclic="-A+B"::cyclic in
      error Resource_limit (analyze ~premises:cyclic ~goal ());
      check (r=run premises goal) "recovery");
  finish "relevance"
