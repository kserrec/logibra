open Harness
module M = Tfl.Numerical
open Tfl.Szabolcsi
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function
  | Error e when e.Tfl.Safe.kind=kind -> ()
  | Error e -> failwith ("wrong refusal: " ^ e.Tfl.Safe.message)
  | Ok _ -> failwith "expected a refusal"
let name = function
  | M.Derived _ -> "derived" | Denied _ -> "denied"
  | Conflict _ -> "conflict" | Not_derived -> "not derived"
let run premises goal =
  let r:_ M.report=ok (ask ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r.certificate)) "proof failed verification";
  r.certificate
let expect wanted premises goal = check_eq (name (run premises goal).outcome) wanted
let murphree wanted premises goal =
  check_eq (name (ok (M.ask ~premises ~goal ())).certificate.outcome) wanted
let region classes size:M.region={classes;size}
let fails premises goal model =
  expect "not derived" premises goal;
  let r:_ M.evaluation=ok (evaluate ~model ~premises ~goal ()) in
  check (List.for_all Fun.id r.premises_hold && not r.goal_holds) "not a countermodel"
let q=quantified and star n=quantified ~starred:true n

let () =
  test "the same written form differs from Murphree at the boundary" (fun () ->
      expect "conflict" [q 1 "+S+P";q 1 "−S−P"] (q 0 "−A+B");
      murphree "derived" [M.count 1 "+S+P";M.count 1 "−S−P"] (M.exactly 1 "+S+P");
      expect "derived" [q 2 "+S+P"] (star 3 "+S+P");
      murphree "not derived" [M.count 2 "+S+P"] (M.count 3 "+S+P");
      expect "derived" [q 0 "+S+P"] (q 0 "+P+S");
      refused Outside_fragment (M.compile ~premises:[] ~goal:(M.count 0 "+S+P") ());
      (* The printed exact form is right here and wrong for Murphree. *)
      expect "derived" [q 2 "+S+P";q 3 "−S−P"] (exactly 3 "+S+P");
      murphree "not derived" [M.count 2 "+S+P";M.count 3 "−S−P"] (M.exactly 3 "+S+P"));
  test "readings of plain, starred, exact and denied values on models" (fun () ->
      for sp=0 to 4 do for s=0 to 4 do for n=0 to 5 do
        let model=[region ["S";"P"] sp;region ["S"] s;region ["P"] 2] in
        let expect goal wanted =
          let r:_ M.evaluation=ok (evaluate ~model ~premises:[] ~goal ()) in
          check (r.goal_holds=wanted) (string_of_int n) in
        expect (q n "+S+P") (sp>n);expect (q n "+S−P") (s>n);
        expect (q n "−S+P") (s<=n);expect (q n "−S−P") (sp<=n);
        expect (q ~denied:true n "+S+P") (sp<=n);expect (q ~denied:true n "−S+P") (s>n);
        expect (star (n+1) "+S+P") (sp>=n+1);expect (star (n+1) "−S−P") (sp<n+1);
        expect (exactly n "+S+P") (sp=n);
        expect (more "+S+P" "+S−P") (sp>s);
        expect (more ~denied:true "+S+P" "+S−P") (sp<=s);
        expect (more "+S−P" "+P−S") (s>2)
      done done done);
  test "tables 1 to 3 and their next values" (fun () ->
      expect "derived" [q 0 "−M+P";q 0 "−S+M"] (q 0 "−S+P");
      let table2=[q 7 "−M+P";q 30 "+S+M"] in
      expect "derived" table2 (q 23 "+S+P");
      fails table2 (q 24 "+S+P") [region ["S";"M"] 7;region ["S";"M";"P"] 24];
      expect "derived" [q 7 "−M+P";star 30 "+S+M"] (star 23 "+S+P");
      let table3=[q 10 "−M+P";q 5 "−S+M"] in
      expect "derived" table3 (q 15 "−S+P");
      fails table3 (q 14 "−S+P") [region ["S";"M"] 10;region ["S"] 5]);
  test "table 5 compares counts before any is known" (fun () ->
      let million=1_000_000 in
      let premises=[more "+S+P" "+S+B";more "+P+C" "+P+S";exactly (2*million) "+B+S";
                    q (10*million) "−P−P"] in
      expect "derived" premises (star (8*million) "−P+C");
      (* The printed derivation gives up one. Two strict comparisons
         put C at least two above the two million. *)
      expect "derived" premises (star (8*million-1) "−P+C");
      fails premises (star (8*million-2) "−P+C")
        [region ["B";"S"] (2*million);region ["S";"P";"C"] (2*million+1);
         region ["P";"C"] 1;region ["P"] (8*million-2)];
      expect "derived" premises (more "+P+C" "+S+B");
      expect "denied" premises (more "+S+B" "+P+C"));
  test "comparisons give and use bounds" (fun () ->
      expect "derived" [more "+S+P" "+M+P"] (q 0 "+S+P");
      fails [more "+S+P" "+M+P"] (q 0 "+M+P") [region ["S";"P"] 1];
      expect "derived" [more "+S+P" "+M+P";q 4 "+M+P"] (q 5 "+S+P");
      expect "derived" [more "+S+P" "+M+P";q 4 "−S−P"] (q 3 "−M−P");
      expect "conflict" [more "+S+P" "+M+P";q 0 "−S−P"] (q 0 "−A+B");
      expect "derived" [q 4 "+S+P";q 4 "−M−P"] (more "+S+P" "+M+P");
      fails [star 4 "+S+P";q 4 "−M−P"] (more "+S+P" "+M+P")
        [region ["S";"P"] 4;region ["M";"P"] 4];
      expect "derived" [star 4 "+S+P";q 4 "−M−P"] (more ~denied:true "+M+P" "+S+P");
      expect "derived" [q 0 "−M−P"] (more ~denied:true "+M+P" "+S+P");
      expect "denied" [] (more "+S+P" "+P+S");
      expect "derived" [] (more ~denied:true "+S+P" "+S+P");
      expect "conflict" [more "+A+A" "+B+B";more "+B+B" "+C+C";more "+C+C" "+A+A"] (q 0 "−A+B");
      let equal=[more ~denied:true "+A+A" "+B+B";more ~denied:true "+B+B" "+A+A"] in
      expect "derived" (equal @ [q 3 "+A+A"]) (q 3 "+B+B");
      expect "denied" equal (more "+A+A" "+B+B");
      (* All S are M, so S can have no more P than M. *)
      let inside=[q 0 "−S+M"] in
      expect "denied" inside (more "+S+P" "+M+P");
      expect "conflict" (more "+S+P" "+M+P" :: inside) (q 0 "−A+B");
      expect "conflict" [q 0 "−S+M";q 0 "−P+Q";more "+S+P" "+M+Q"] (q 0 "−A+B");
      fails inside (more "+M+P" "+S+P") [];
      (* The minimum for A and B is found after the maximum for K was used. *)
      let late=[q 4 "−K−K";more "+A+B" "+C+C";star 10 "+C+C"] in
      expect "derived" late (star 7 "+A−K");
      fails late (star 8 "+A−K") [region ["A";"B";"K"] 4;region ["A";"B"] 7;region ["C"] 10];
      (* Nothing in both S and M is left out of M. *)
      expect "denied" [] (more "+S+M" "+M+M");
      expect "conflict" [more "+S+M" "+M+M"] (q 0 "−A+B");
      fails [] (more "+M+M" "+S+M") [];
      (* The exception is counted once when both classes are M. *)
      let one=[q 1 "−S+M";more "+S+S" "+T+T"] in
      expect "conflict" (one @ [more "+T+T" "+M+M"]) (q 0 "−A+B");
      expect "conflict" (one @ [more "+T+T" "+S+M"]) (q 0 "−A+B");
      expect "not derived" (one @ [more ~denied:true "+M+M" "+T+T"]) (q 0 "−A+B");
      (* With one exception S can lead by one, so that S is a P outside
         M. Finding it takes the separate regions. *)
      let one=[q 1 "−S+M";more "+S+P" "+M+P"] in
      expect "not derived" one (star 1 "+S−M");
      expect "derived" [q 1 "−S+M";more "+S+P" "+M+P";more "+M+P" "+T+T"] (more "+S+P" "+T+T");
      expect "conflict" [q 1 "−S+M";more "+S+P" "+T+T";more "+T+T" "+M+P"] (q 0 "−A+B"));
  test "sampled arguments agree with counts on random models" (fun () ->
      let bits=["A",1;"B",2;"C",4] in
      let random=Random.State.make [|102|] in
      let int=Random.State.int random in
      let one ()=
        let (x,i),(y,j)=List.nth bits (int 3),List.nth bits (int 3) and yes=int 2=0 in
        "+"^x^(if yes then "+" else "−")^y,
        fun sizes ->
          let n=ref 0 in
          Array.iteri (fun r k -> if r land i<>0 && (r land j<>0)=yes then n:= !n+k) sizes; !n in
      let pick ()=
        let body,size=one () and denied=int 4=0 in
        let flip holds sizes=holds sizes<>denied in
        match int 5 with
        | 0 | 1 ->
            let right,size'=one () in
            more ~denied body right,flip (fun m -> size m>size' m)
        | 2 -> let n=int 5 in q ~denied n body,flip (fun m -> size m>n)
        | 3 ->
            let n=int 5 in
            let lower=String.concat "" ["−";String.sub body 1 (String.length body-1)] in
            (* The universal bounds the things outside its predicate. *)
            let other=if String.ends_with ~suffix:("−"^String.sub body (String.length body-1) 1) body
              then "minus" else "plus" in
            let x=String.sub body 1 1 and y=String.sub body (String.length body-1) 1 in
            let i=List.assoc x bits and j=List.assoc y bits in
            q ~denied n lower,flip (fun m ->
                let total=ref 0 in
                Array.iteri (fun r k ->
                    if r land i<>0 && (r land j<>0)=(other="minus") then total:= !total+k) m;
                !total<=n)
        | _ -> let n=int 5 in exactly n body,(fun m -> size m=n) in
      let models=List.init 600 (fun _ -> Array.init 8 (fun _ -> int 6*int 2)) in
      let settled=ref 0 in
      for _=1 to 12000 do
        let ps=[pick ();pick ();pick ()] in
        let goal,holds=pick () in
        let answer=name (run (List.map fst ps) goal).outcome in
        if answer<>"not derived" then (
          incr settled;
          List.iter (fun m ->
              if List.for_all (fun (_,f) -> f m) ps &&
                 (answer="conflict" || holds m<>(answer="derived")) then
                failwith ("unsound "^answer)) models)
      done;
      Printf.printf "szabolcsi: 12000 questions, %d settled\n" !settled;
      check (!settled>2000) "too few settled questions");
  test "forged difference lines are rejected" (fun () ->
      let lit name:M.literal={cls=Class name;positive=true} in
      let s=lit "S" and m=lit "M" and p=lit "P" in
      let pair a b=if compare a b<=0 then a,b else b,a in
      let gap n (a,b) (c,d)=let c,d=pair c d in M.claim (Above (c,d)) n a b in
      let forged wanted premises goal lines outcome =
        let argument=ok (compile ~premises ~goal ()) in
        let lines=List.mapi (fun i (claim,rule):M.line -> {number=i+1;claim;rule}) lines in
        check (ok (verify ~premises ~goal {argument;lines;outcome})=wanted) "forged proof" in
      let sp=s,p and mp=m,p in
      (* An inclusion between pairs that no statement compares. *)
      forged false [q 1 "−S+M"] (q 1 "−S+M")
        [M.claim At_most 1 s {m with positive=false},M.Source 1;gap (-1) mp sp,Include (Some 1,None)]
        (Derived [1]);
      let premises=[more "+S+P" "+M+P";q 4 "+M+P";q 9 "−S−P"] in
      let base=[gap 1 sp mp,M.Source 1;M.claim At_least 5 m p,Source 2;M.claim At_most 9 s p,Source 3] in
      let try_line wanted goal line=forged wanted premises goal (base @ [line]) (M.Derived [4]) in
      try_line true (q 5 "+S+P") (M.claim At_least 6 s p,Raise (1,Some 2));
      try_line false (q 6 "+S+P") (M.claim At_least 7 s p,Raise (1,Some 2));
      try_line false (q 5 "+S+P") (M.claim At_least 6 s p,Raise (1,None));
      try_line false (q 5 "+S+P") (M.claim At_least 6 s p,Raise (1,Some 3));
      try_line true (q 0 "+S+P") (M.claim At_least 1 s p,Raise (1,None));
      try_line true (q 8 "−M−P") (M.claim At_most 8 m p,Lower (1,3));
      try_line false (q 7 "−M−P") (M.claim At_most 7 m p,Lower (1,3));
      try_line false (q 8 "−M−P") (M.claim At_most 8 m p,Lower (1,2));
      let other=[q 1 "−S+M";q 2 "−P+Q";more "+A+B" "+S+P"] in
      let q'=lit "Q" and no l={l with M.positive=false} in
      let shared=[M.claim At_most 1 s (no m),M.Source 1;M.claim At_most 2 p (no q'),Source 2;
                  gap 1 (lit "A",lit "B") sp,Source 3] in
      let include_ wanted n rule=
        (* The last line repeats a source, so only the inclusion can fail. *)
        forged wanted (other @ [more "+M+Q" "+M+M"]) (more "+A+B" "+S+P")
          (shared @ [gap n (m,q') sp,rule;gap 1 (lit "A",lit "B") sp,Source 3]) (M.Derived [5]) in
      include_ true (-3) (Include (Some 1,Some 2));
      include_ true (-3) (Include (Some 2,Some 1));
      include_ false (-2) (Include (Some 1,Some 2));
      include_ false (-1) (Include (Some 1,None));
      include_ false (-2) (Include (Some 1,Some 1));
      include_ false 0 (Include (None,None));
      let whole wanted n rule (x,y)=
        forged wanted (other @ [more "+S+S" "+S+M";more "+M+M" "+T+T"]) (more "+A+B" "+S+P")
          (shared @ [gap n (m,m) (x,y),rule;gap 1 (lit "A",lit "B") sp,Source 3]) (M.Derived [5]) in
      whole true (-1) (Include (Some 1,None)) (s,s);
      whole true 0 (Include (None,None)) (s,m);
      whole false 0 (Include (Some 1,None)) (s,s);
      whole false (-1) (Include (None,Some 1)) (s,s);
      whole false (-2) (Include (Some 2,None)) (s,s);
      whole false 0 (Include (None,None)) (s,s);
      try_line false (more "+M+P" "+S+P") (gap 1 mp sp,Compose (1,1));
      (* The bound and the second difference concern other pairs. *)
      let a=lit "A" and b=lit "B" in
      forged false [more "+S+P" "+M+P";q 3 "−A−B"] (q 2 "−M−P")
        [gap 1 sp mp,Source 1;M.claim At_most 3 a b,Source 2;M.claim At_most 2 m p,Lower (1,2)] (Derived [3]);
      forged false [more "+S+P" "+M+P";more "+A+A" "+B+B"] (more "+S+P" "+B+B")
        [gap 1 sp mp,Source 1;gap 1 (a,a) (b,b),Source 2;gap 2 sp (b,b),Compose (1,2)] (Derived [3]);
      forged false [q 0 "−A+B"] (more "+S+P" "+S+P") [gap 1 sp sp,Identity] (Derived [1]);
      try_line false (more "+M+P" "+S+P") (gap 1 mp sp,Separate (Some 2,3));
      try_line false (more ~denied:true "+S+P" "+M+P") (gap 0 mp sp,Separate (None,3));
      try_line false (more ~denied:true "+S+P" "+M+P") (gap 0 mp sp,Identity);
      forged false [more "+S+P" "+M+P"] (q 0 "−A+B") [gap 1 sp mp,Source 1] (Conflict (1,1));
      forged true [more "+S+P" "+P+S"] (q 0 "−A+B") [gap 1 sp sp,Source 1] (Conflict (1,1));
      forged false [more ~denied:true "+S+P" "+P+S"] (q 0 "−A+B") [gap 0 sp sp,Source 1] (Conflict (1,1));
      forged true [q 5 "+S+P";q 4 "−M−P"] (more "+S+P" "+M+P")
        [M.claim At_least 6 s p,Source 1;M.claim At_most 4 m p,Source 2;gap 2 sp mp,Separate (Some 1,2)]
        (Derived [3]);
      forged false [q 5 "+S+P";q 4 "−M−P"] (more "+S+P" "+M+P")
        [M.claim At_least 6 s p,Source 1;M.claim At_most 4 m p,Source 2;gap 3 sp mp,Separate (Some 1,2)]
        (Derived [3]);
      (* A conflict needs a minimum above the maximum, in the same pair or
         in the membership of one of its classes. *)
      let conflict wanted premises lines=forged wanted premises (q 0 "−A+B") lines (Conflict (1,2)) in
      let q'=lit "Q" in
      conflict true [q 3 "+S+P";q 3 "−S−P"] [M.claim At_least 4 s p,Source 1;M.claim At_most 3 s p,Source 2];
      conflict false [q 2 "+S+P";q 3 "−S−P"] [M.claim At_least 3 s p,Source 1;M.claim At_most 3 s p,Source 2];
      conflict true [q 4 "+S+P";q 3 "−S−S"] [M.claim At_least 5 s p,Source 1;M.claim At_most 3 s s,Source 2];
      conflict false [q 4 "+S+P";q 3 "−Q−Q"] [M.claim At_least 5 s p,Source 1;M.claim At_most 3 q' q',Source 2];
      (* A maximum for another pair that shares a class bounds nothing here. *)
      conflict false [q 4 "+S+P";q 3 "−S−T"] [M.claim At_least 5 s p,Source 1;M.claim At_most 3 s (lit "T"),Source 2];
      (* A maximum membership bounds a part by the same value, not less. *)
      let within wanted n=
        forged wanted [q 5 "−S−S"] (q n "−S−P")
          [M.claim At_most 5 s s,Source 1;M.claim At_most n s p,Within 1] (Derived [2]) in
      within true 5; within false 4; within false 6;
      (* An inclusion line scans the compared pairs, so a long list of
         them makes each line expensive. Repeating one must be paid for:
         a thousand repeats exceed the default budget only when it is. *)
      let x i=Printf.sprintf "X%d" i and y i=Printf.sprintf "Y%d" i in
      let premises=List.init 1024 (fun i -> more ("+"^x i^"+"^y i) ("+"^y i^"+"^y i)) in
      let goal=more ~denied:true "+S+M" "+M+M" in
      let into a b=gap 0 (lit b,lit b) (lit a,lit b) in
      let lines=List.init 1_000 (fun i:M.line -> {number=i+1;claim=into (x 1023) (y 1023);rule=Include (None,None)}) in
      let lines=lines @ [{number=1_001;claim=into "S" "M";rule=Include (None,None)}] in
      let argument=ok (compile ~premises ~goal ()) in
      check (ok (verify ~premises ~goal {argument;lines=[List.nth lines 1_000 |> fun l -> {l with M.number=1}];
                                         outcome=Derived [1]})) "inclusion control";
      refused Resource_limit (verify ~premises ~goal {argument;lines;outcome=Derived [1_001]}));
  test "refusals, limits and separation of profiles" (fun () ->
      let goal=q 1 "+S+P" in
      List.iter (fun g -> refused Outside_fragment (compile ~premises:[] ~goal:g ()))
        [star 0 "+S+P";star 0 "−S+P";q (-1) "+S+P";exactly 2 "−S+P";more "−S+P" "+S+P";
         more "+S+P" "−S+P";q 1 "+S^2+P";more "+S+P" "+a*+P";q 1 "+S+(R+P)"];
      refused Resource_limit (compile ~premises:[] ~goal:(q (M.max_value+1) "+S+P") ());
      ignore (ok (compile ~premises:[] ~goal:(q M.max_value "+S+P") ()));
      let premises=[more "+S+P" "+M+P";q 4 "+M+P"] in
      let r:_ M.report=ok (ask ~premises ~goal ()) in
      refused Resource_limit (ask ~max_work:(r.work-1) ~premises ~goal ());
      check (ok (ask ~max_work:r.work ~premises ~goal ())=r) "exact limit";
      check_eq r.certificate.argument.profile "szabolcsi-counts-0.1";
      (* Below and well above the size stated in docs/quantities.md. *)
      let a i=Printf.sprintf "+A%d+A%d" i i in
      let chain n=List.init n (fun i -> more (a i) (a (i+1))) in
      expect "derived" (chain 35) (more (a 0) (a 35));
      refused Resource_limit (ask ~premises:(chain 60) ~goal:(more (a 0) (a 60)) ()));
  finish "szabolcsi counts"
