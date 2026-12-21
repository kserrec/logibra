open Harness
open Tfl.Proportions
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function
  | Error e when e.Tfl.Safe.kind=kind -> ()
  | Error e -> failwith ("wrong refusal: " ^ e.Tfl.Safe.message)
  | Ok _ -> failwith "expected a refusal"
let name = function
  | Derived _ -> "derived" | Denied _ -> "denied"
  | Conflict _ -> "conflict" | Not_derived -> "not derived"
let st quantity body={quantity;body}
let plain=Peterson {many=None} and context n d=Peterson {many=Some (n,d)}
let run system premises goal =
  let r=ok (ask ~system ~premises ~goal ()) in
  check (ok (verify ~system ~premises ~goal r.certificate)) "proof failed verification";
  r.certificate
let expect system wanted premises goal = check_eq (name (run system premises goal).outcome) wanted
let region classes size:Tfl.Class_terms.region={classes;size}
let fails system premises goal model =
  expect system "not derived" premises goal;
  let r=ok (evaluate ~system ~model ~premises ~goal ()) in
  check (List.for_all Fun.id r.premises_hold && not r.goal_holds) "not a countermodel"

(* Direct products are safe for the small values here. *)
let share_holds quantity (many:int*int) part whole =
  let least (n,d)=part*d>=n*whole and more (n,d)=part*d>n*whole in
  let other=whole-part in
  let more_other (n,d)=other*d>n*whole in
  let n,d=many in
  match quantity with
  | At_least q -> least q | More_than q -> more q
  | At_most q -> not (more q) | Fewer_than q -> not (least q)
  | Every -> part=whole | Some_of -> part>0
  | Most -> 2*part>whole | Many -> least many
  | Almost_all -> more (d-n,d) | Few -> more_other (d-n,d)

let () =
  test "every quantity on small models in both systems" (fun () ->
      let quantities=List.concat_map (fun q -> [At_least q;More_than q;At_most q;Fewer_than q])
          [1,3;1,2;2,4;3,5] @ [At_least (1,1);More_than (0,5);At_most (0,1);Fewer_than (3,3);Every;Some_of] in
      let words=[Almost_all;Most;Many;Few] in
      for sp=0 to 5 do for s=0 to 5 do
        let model=[region ["S";"P"] sp;region ["S"] s;region ["P"] 1] in
        let one system quantity =
          List.iter (fun (body,part) ->
              let r=ok (evaluate ~system ~model ~premises:[] ~goal:(st quantity body) ()) in
              check (r.goal_holds=share_holds quantity (1,3) part (sp+s)) body)
            ["+S+P",sp;"+S−P",s] in
        List.iter (one Szabolcsi) quantities;
        if sp+s>0 then List.iter (one (context 1 3)) (words @ quantities)
        else refused Outside_fragment
            (evaluate ~system:plain ~model ~premises:[] ~goal:(st Every "+S+P") ())
      done done);
  test "existence separates the two systems" (fun () ->
      let all=[st Every "+S+P"] in
      fails Szabolcsi all (st (More_than (1,2)) "+S+P") [];
      expect plain "derived" all (st (More_than (1,2)) "+S+P");
      fails Szabolcsi all (st Some_of "+P+S") [];
      expect plain "derived" all (st Some_of "+P+S");
      expect Szabolcsi "derived" (st Some_of "+S+S" :: all) (st (More_than (1,2)) "+S+P");
      expect Szabolcsi "derived" all (st (At_least (1,2)) "+S+P");
      expect Szabolcsi "not derived" (st Every "+S−P" :: all) (st Some_of "+A+B");
      expect plain "conflict" (st Every "+S−P" :: all) (st Some_of "+A+B"));
  test "table 6 and shares that add up to one" (fun () ->
      expect Szabolcsi "derived" [st (More_than (73,100)) "+P+D";st Every "+D+S"]
        (st (Fewer_than (27,100)) "+P−S");
      expect Szabolcsi "derived" [st (More_than (1,2)) "+P+M";st Every "+M+S"] (st (More_than (1,2)) "+P+S");
      let halves q r=[st q "+M+P";st r "+M+S"] in
      let some=st Some_of "+S+P" in
      expect plain "derived" (halves (More_than (1,2)) (More_than (1,2))) some;
      expect plain "derived" (halves (At_least (1,2)) (More_than (1,2))) some;
      expect Szabolcsi "derived" (halves (At_least (1,2)) (More_than (1,2))) some;
      fails plain (halves (At_least (1,2)) (At_least (1,2))) some [region ["M";"P"] 1;region ["M";"S"] 1];
      fails Szabolcsi (halves (At_least (2,3)) (At_least (2,3))) some [];
      (* The inherited levels do not reach this conclusion. *)
      check ((arg ["+M^2+P";"+M^2+S"] "+S+P").verdict=Unknown) "inherited level");
  test "lines found late still combine with earlier ones" (fun () ->
      expect Szabolcsi "derived" [st (At_least (2,3)) "+S+M";st Every "+P−M"] (st (At_least (2,3)) "+S−P");
      let shares=[st (At_least (2,3)) "+M+P";st (At_least (2,3)) "+M+S"] in
      expect Szabolcsi "derived" (shares @ [st Some_of "+Q+M"]) (st Some_of "+S+P");
      expect Szabolcsi "derived" (shares @ [st Some_of "+Q+R";st Every "+R+T";st Every "+T+M"])
        (st Some_of "+S+P");
      (* C is empty, so a third of B being C is possible only while no B
         is known. The last two premises supply one. *)
      let empty=[st Every "+C−C";st (At_least (1,3)) "+B+C"] in
      expect Szabolcsi "not derived" empty (st Some_of "+A+B");
      expect Szabolcsi "conflict" (empty @ [st Some_of "+A+B";st Every "+A+B"]) (st Some_of "+D+D");
      expect Szabolcsi "not derived" (shares @ [st Some_of "+Q+S"]) (st Some_of "+S+P"));
  test "large denominators are compared exactly" (fun () ->
      let d=max_denominator in
      expect Szabolcsi "derived" [st (More_than (d-1,d)) "+S+P"] (st (At_least (d-2,d-1)) "+S+P");
      expect Szabolcsi "not derived" [st (At_least (d-2,d-1)) "+S+P"] (st (At_least (d-1,d)) "+S+P");
      expect Szabolcsi "derived" [st (At_least (500_000_000,d)) "+S+P"] (st (At_least (1,2)) "+S+P");
      let big=Tfl.Class_terms.max_value in
      let test_model part wanted =
        let r=ok (evaluate ~system:Szabolcsi ~model:[region ["S";"P"] part;region ["S"] (big-part)]
                    ~premises:[] ~goal:(st (More_than (333_333_333,d)) "+S+P") ()) in
        check (r.goal_holds=wanted) "exact ratio" in
      test_model 333_333_333_000 false; test_model 333_333_333_001 true;
      refused Resource_limit (compile ~system:Szabolcsi ~premises:[] ~goal:(st (At_least (1,d+1)) "+S+P") ()));
  (* Each line is a bound (strict, n) over six. Compare every three-term
     argument with Peterson's rules on p. 111 and with counted models. *)
  let letters=[|"S";"M";"P"|] in
  let quantities=[|true,0;false,2;true,2;false,3;true,3;false,4;true,4;false,6|] in
  let statement (strict,n) positive s p =
    st (if strict then More_than (n,6) else At_least (n,6))
      ("+"^letters.(s)^(if positive then "+" else "−")^letters.(p)) in
  let figures=[|(1,2),(0,1);(2,1),(0,1);(1,2),(1,0);(2,1),(1,0)|] in
  let filtered (x,xs) (y,ys) (z,zs) ((a,b),(c,d)) =
    let index (q,positive) (s,_) t=if t=s then q else if positive then true,0 else false,6 in
    let greater (g,n) (h,m)=n>m || n=m && g && not h in
    let ix=index (x,xs) (a,b) and iy=index (y,ys) (c,d) and iz=index (z,zs) (0,2) in
    let (g,n),(h,m)=ix 1,iy 1 in
    greater (g || h,n+m) (false,6) && (xs || ys) && (not zs)=(not xs || not ys) &&
    not (greater (iz 2) (ix 2)) && not (greater (iz 0) (iy 0)) in
  let models=
    let random=Random.State.make [|104|] in
    let sizes=[|0;0;1;2;3;4;6|] in
    let all=List.init 3000 (fun _ -> Array.init 8 (fun _ -> sizes.(Random.State.int random 7))) in
    let count m f=let n=ref 0 in Array.iteri (fun r k -> if f r then n:= !n+k) m; !n in
    Array.of_list (List.filter_map (fun m ->
        let within s p=count m (fun r -> r lsr s land 1=1 && r lsr p land 1=1) in
        if within 0 0=0 || within 1 1=0 || within 2 2=0 then None
        else Some (Array.init 3 (fun s -> Array.init 3 (within s)))) all) in
  let holds m (strict,n) positive s p =
    let whole=m.(s).(s) in
    let part=if positive then m.(s).(p) else whole-m.(s).(p) in
    if strict then 6*part>n*whole else 6*part>=n*whole in
  let forms f=
    Array.iter (fun x -> List.iter (fun xs ->
        Array.iter (fun y -> List.iter (fun ys ->
            Array.iter (fun z -> List.iter (fun zs -> f (x,xs) (y,ys) (z,zs)) [true;false]) quantities)
            [true;false]) quantities) [true;false]) quantities in
  test "all 16,384 three-term arguments agree with Peterson's four rules" (fun () ->
      let derived=ref 0 and asked=ref 0 in
      Array.iter (fun (((a,b),(c,d)) as figure) ->
          forms (fun (x,xs) (y,ys) (z,zs) ->
              let answer=name (ok (ask ~system:plain
                  ~premises:[statement x xs a b;statement y ys c d] ~goal:(statement z zs 0 2) ()))
                  .certificate.outcome in
              incr asked;
              if answer="derived" then incr derived;
              (* Denials are not part of his list. *)
              if (answer="derived")<>filtered (x,xs) (y,ys) (z,zs) figure then
                failwith (Printf.sprintf "%b%d%b %b%d%b %b%d%b in %d%d%d%d: %s" (fst x) (snd x) xs
                            (fst y) (snd y) ys (fst z) (snd z) zs a b c d answer);
              if answer<>"not derived" then
                Array.iter (fun m ->
                    if holds m x xs a b && holds m y ys c d &&
                       (answer="conflict" || holds m z zs 0 2<>(answer="derived")) then
                      failwith "unsound share") models)) figures;
      Printf.printf "three terms: %d arguments, %d derived\n" !asked !derived;
      check (!asked=16384 && !derived=240) "coverage");
  test "sampled longer arguments with intersections agree with models" (fun () ->
      let random=Random.State.make [|105|] in
      let int=Random.State.int random in
      let terms=[|"A",(fun r -> r land 1<>0);"B",(fun r -> r land 2<>0);"C",(fun r -> r land 4<>0);
                  "(+A+B)",(fun r -> r land 3=3);"(+C−A)",(fun r -> r land 5=4)|] in
      let pick ()=
        let x,inx=terms.(int 5) and y,iny=terms.(int 5) in
        let strict,n=quantities.(int 8) and positive=int 2=0 in
        let upper=int 3=0 in
        let quantity=match upper,strict with
          | false,true -> More_than (n,6) | false,false -> At_least (n,6)
          | true,true -> Fewer_than (6-n,6) | true,false -> At_most (6-n,6) in
        let positive'=if upper then not positive else positive in
        st quantity ("+"^x^(if positive then "+" else "−")^y),
        (fun m ->
           let whole=ref 0 and part=ref 0 in
           Array.iteri (fun r k -> if inx r then (
               whole:= !whole+k; if iny r=positive' then part:= !part+k)) m;
           if strict then 6* !part>n* !whole else 6* !part>=n* !whole),[inx;iny] in
      let models=List.init 500 (fun _ -> Array.init 8 (fun _ -> int 7*int 2)) in
      let settled=ref 0 in
      List.iter (fun system ->
          for _=1 to 6000 do
            let ps=[pick ();pick ();pick ()] and goal,holds,ts=pick () in
            let premises=List.map (fun (s,_,_) -> s) ps in
            let answer=name (run system premises goal).outcome in
            if answer<>"not derived" then (
              incr settled;
              let ts=ts @ List.concat_map (fun (_,_,t) -> t) ps in
              let inhabited m t=let n=ref 0 in Array.iteri (fun r k -> if t r then n:= !n+k) m; !n>0 in
              List.iter (fun m ->
                  if (system=Szabolcsi || List.for_all (inhabited m) ts) &&
                     List.for_all (fun (_,f,_) -> f m) ps &&
                     (answer="conflict" || holds m<>(answer="derived")) then
                    failwith ("unsound "^answer)) models)
          done) [Szabolcsi;plain];
      Printf.printf "shares: 12000 questions, %d settled\n" !settled;
      check (!settled>3000) "too few settled questions");
  test "Peterson's 105 printed forms and no others, in several contexts" (fun () ->
      let quality="AEPBTDKGIO" in
      let word=function
        | 'A' | 'E' -> Every | 'P' | 'B' -> Almost_all | 'T' | 'D' -> Most
        | 'K' | 'G' -> Many | _ -> Some_of in
      let categorical l s p=st (word l) ("+"^letters.(s)^
          (if String.contains "APTKI" l then "+" else "−")^letters.(p)) in
      let printed=Array.map (String.split_on_char ' ') [|
        "AAA AAP APP AAT APT ATT AAK APK ATK AKK AAI API ATI AKI AII \
         EAE EAB EPB EAD EPD ETD EAG EPG ETG EKG EAO EPO ETO EKO EIO";
        (* ADG and AEE below replace the misprints ADB and AAE. *)
        "AEE AEB ABB AED ABD ADD AEG ABG ADG AGG AEO ABO ADO AGO AOO \
         EAE EAB EPB EAD EPD ETD EAG EPG ETG EKG EAO EPO ETO EKO EIO";
        "AAI PAI TAI KAI IAI API PPI TPI KPI ATI PTI TTI AKI PKI AII \
         EAO BAO DAO GAO OAO EPO BPO DPO GPO ETO BTO DTO EKO BKO EIO";
        "AAI PAI TAI KAI IAI AEE AEB AED AEG AEO EAO EPO ETO EKO EIO"|] in
      let all=List.init 10 (String.get quality) in
      List.iter (fun system ->
          let total=ref 0 in
          Array.iteri (fun i ((a,b),(c,d)) ->
              List.iter (fun x -> List.iter (fun y -> List.iter (fun z ->
                  let mood=String.init 3 (function 0 -> x | 1 -> y | _ -> z) in
                  let answer=name (ok (ask ~system ~premises:[categorical x a b;categorical y c d]
                      ~goal:(categorical z 0 2) ())).certificate.outcome in
                  if answer="derived" then incr total;
                  if (answer="derived")<>List.mem mood printed.(i) then
                    failwith (Printf.sprintf "%s in figure %d: %s" mood (i+1) answer)) all) all) all)
            figures;
          check (!total=105) "number of forms") [context 1 3;context 1 1000;context 499 1000]);
  test "the square of opposition and explicit context" (fun () ->
      let system=context 1 5 in
      let square=[Every,Some_of;Almost_all,Many;Many,Almost_all;Some_of,Every] in
      List.iter (fun (x,y) ->
          expect system "denied" [st x "+S+P"] (st y "+S−P");
          expect system "conflict" [st x "+S+P";st y "+S−P"] (st Some_of "+A+B")) square;
      expect system "denied" [st Most "+S+P"] (st Most "+S−P");
      expect system "not derived" [st Many "+S+P"] (st Many "+S−P");
      let chain=[Every;Almost_all;Most;Many;Some_of] in
      List.iteri (fun i x -> List.iteri (fun j y ->
          expect system (if i<=j then "derived" else "not derived") [st x "+S+P"] (st y "+S+P")) chain) chain;
      expect system "derived" [st Few "+S+P"] (st Almost_all "+S−P");
      (* The context is part of the question once a fraction appears. *)
      expect system "derived" [st Many "+S+P"] (st (At_least (1,5)) "+S+P");
      expect (context 1 6) "not derived" [st Many "+S+P"] (st (At_least (1,5)) "+S+P");
      let refuse system goal=refused Outside_fragment (compile ~system ~premises:[] ~goal ()) in
      List.iter (fun w -> refuse plain (st w "+S+P");refuse Szabolcsi (st w "+S+P")) [Many;Almost_all;Few];
      refuse Szabolcsi (st Most "+S+P"); ignore (ok (compile ~system:plain ~premises:[] ~goal:(st Most "+S+P") ()));
      List.iter (fun s -> refuse s (st Every "+S+P")) [context 0 5;context 1 2;context 2 3;context 1 0;context (-1) 3]);
  test "refusals, forged lines and exact work" (fun () ->
      let refuse ?(system=Szabolcsi) goal=refused Outside_fragment (compile ~system ~premises:[] ~goal ()) in
      List.iter refuse
        [st (At_least (0,3)) "+S+P";st (More_than (3,3)) "+S+P";st (At_most (1,1)) "+S+P";
         st (Fewer_than (0,1)) "+S+P";st (At_least (4,3)) "+S+P";st (At_least (1,0)) "+S+P";
         st (At_least (-1,3)) "+S+P";st Every "−S+P";st Most "+S^2+P";st Every "+a*+P";st Every "+S+(R+P)"];
      refuse ~system:plain (st Every "+(−S)+P");
      ignore (ok (compile ~system:Szabolcsi ~premises:[] ~goal:(st Every "+(−S)+P") ()));
      let lit name:Tfl.Class_terms.literal={cls=Class name;positive=true} in
      let no l=Tfl.Class_terms.complement l in
      let share strict n d subject predicate={subject;predicate;numerator=n;denominator=d;strict} in
      let s,p,m=lit "S",lit "P",lit "M" in
      let forged wanted ?(system=Szabolcsi) premises goal lines outcome =
        let argument=ok (compile ~system ~premises ~goal ()) in
        let lines=List.mapi (fun i (claim,rule) -> {number=i+1;claim;rule}) lines in
        check (ok (verify ~system ~premises ~goal {argument;lines;outcome})=wanted) "forged proof" in
      let at i={line=i;witness=None} in
      let some=st Some_of "+S+P" in
      let import=[share true 0 1 s s,Import;share false 1 1 s p,Source 1] in
      forged true ~system:plain [st Every "+S+P"] some import (Derived {line=2;witness=Some 1});
      forged false ~system:plain [st Every "+S+P"] some import (Derived (at 2));
      forged false ~system:plain [st Every "+S+P"] some import (Derived {line=2;witness=Some 2});
      forged false [st Every "+S+P"] some import (Derived {line=2;witness=Some 1});
      forged false ~system:plain [st Every "+S+P"] some
        [share true 0 1 (no p) (no p),Import;share false 1 1 s p,Source 1;
         share true 0 1 s p,Overlap (2,2,1)] (Derived (at 3));
      let two n d=[st (At_least (n,d)) "+M+P";st (At_least (1,2)) "+M+S";st Some_of "+M+M"] in
      let overlap n d w=[share false n d m p,Source 1;share false 1 2 m s,Source 2;
                         share true 0 1 m m,Source 3;share true 0 1 s p,Overlap (2,1,w)] in
      forged true (two 2 3) some (overlap 2 3 3) (Derived (at 4));
      forged false (two 1 2) some (overlap 1 2 3) (Derived (at 4));
      forged false (two 2 3) some (overlap 2 3 2) (Derived (at 4));
      (* A witness for another class shows nothing about M. *)
      forged false [st (At_least (2,3)) "+M+P";st (At_least (1,2)) "+M+S";st Some_of "+P+P"] some
        [share false 2 3 m p,Source 1;share false 1 2 m s,Source 2;share true 0 1 p p,Source 3;
         share true 0 1 s p,Overlap (2,1,3)] (Derived (at 4));
      let other w=[share true 0 1 w w,Source 1;share false 1 1 s p,Source 2] in
      forged false [st Some_of "+M+M";st Every "+S+P"] some (other m) (Derived {line=2;witness=Some 1});
      forged true [st Some_of "+S+S";st Every "+S+P"] some (other s) (Derived {line=2;witness=Some 1});
      forged false [st (At_least (1,2)) "+S+M";st (At_least (2,3)) "+M+P"] (st (At_least (1,2)) "+S+P")
        [share false 1 2 s m,Source 1;share false 2 3 m p,Source 2;share false 1 2 s p,Chain (1,2)] (Derived (at 3));
      forged false [st (At_least (1,2)) "+S+P"] (st (At_least (1,2)) "+(−P)−S")
        [share false 1 2 s p,Source 1;share false 1 1 (no p) (no s),Contrapose 1] (Derived (at 2));
      forged false [st (At_least (1,2)) "+S+P"] (st (At_least (2,3)) "+S+P")
        [share false 2 3 s p,Source 1] (Derived (at 1));
      forged false [st Some_of "+S+P"] some [share true 0 1 s p,Source 1] (Conflict 1);
      forged false [st Every "+S+P"] some [] (Derived (at 1));
      forged false [st Some_of "+S+P"] some [] Not_derived;
      (* An open answer carries no lines, even valid ones. *)
      forged false [st Some_of "+S+P"] (st Some_of "+A+B") [share true 0 1 s p,Source 1] Not_derived;
      forged true [st Some_of "+S+P"] (st Some_of "+A+B") [] Not_derived;
      (* All S being non-S only says that S is empty. *)
      forged false [st Every "+S−S"] (st Some_of "+A+B") [share false 1 1 s (no s),Source 1] (Conflict 1);
      (* A class shared many times is paid for while it is walked. *)
      let a=lit "A" in
      let rec dag n=if n=0 then a else let x=dag (n-1) in {Tfl.Class_terms.cls=Both [x;x];positive=true} in
      let premises=[st Every "+A+B"] and goal=st Every "+A+B" in
      let argument=ok (compile ~system:Szabolcsi ~premises ~goal ()) in
      let line={number=1;rule=Identity;claim=share false 1 1 (dag 22) (dag 22)} in
      refused Resource_limit
        (verify ~system:Szabolcsi ~premises ~goal {argument;lines=[line];outcome=Derived (at 1)});
      let premises=[st Most "+M+P";st Most "+M+S"] in
      let r=ok (ask ~system:plain ~premises ~goal:some ()) in
      check (ok (ask ~max_work:r.work ~system:plain ~premises ~goal:some ())=r) "exact limit";
      refused Resource_limit (ask ~max_work:(r.work-1) ~system:plain ~premises ~goal:some ());
      let twin=context 1 3 in
      let c=(ok (ask ~system:twin ~premises ~goal:some ())).certificate in
      check (not (ok (verify ~system:(context 1 4) ~premises ~goal:some c))) "another context";
      (* Connected chains below and well above the sizes stated in
         docs/quantities.md. *)
      let chain n=List.init n (fun i -> st Every (Printf.sprintf "+A%d+A%d" i (i+1))) in
      let goal n=st Every (Printf.sprintf "+A0+A%d" n) in
      expect Szabolcsi "derived" (chain 60) (goal 60);
      refused Resource_limit (ask ~system:Szabolcsi ~premises:(chain 100) ~goal:(goal 100) ());
      expect plain "derived" (chain 30) (goal 30);
      refused Resource_limit (ask ~system:plain ~premises:(chain 50) ~goal:(goal 50) ()));
  finish "proportions"
