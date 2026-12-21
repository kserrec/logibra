open Harness
open Tfl.Numerical
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function
  | Error e when e.Tfl.Safe.kind=kind -> ()
  | Error e -> failwith ("wrong refusal: " ^ e.Tfl.Safe.message)
  | Ok _ -> failwith "expected a refusal"
let name = function
  | Derived _ -> "derived" | Denied _ -> "denied"
  | Conflict _ -> "conflict" | Not_derived -> "not derived"
let run premises goal =
  let r=ok (ask ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r.certificate)) "proof failed verification";
  r.certificate
let expect wanted premises goal = check_eq (name (run premises goal).outcome) wanted
let region classes size={classes;size}

(* The premises hold in the model and the question does not. *)
let fails premises goal model =
  expect "not derived" premises goal;
  let r=ok (evaluate ~model ~premises ~goal ()) in
  check (List.for_all Fun.id r.premises_hold && not r.goal_holds) "not a countermodel"

let () =
  test "Murphree's universal and particular syllogisms and their next values" (fun () ->
      let barbara=[count 11 "−M+P";count 15 "−S+M"] in
      expect "derived" barbara (count 26 "−S+P");
      expect "derived" barbara (count 27 "−S+P");
      fails barbara (count 25 "−S+P") [region ["S";"M"] 11;region ["S"] 15];
      let darii=[count 11 "−M+P";count 30 "+S+M"] in
      expect "derived" darii (count 19 "+S+P");
      expect "derived" darii (count 18 "+S+P");
      fails darii (count 20 "+S+P") [region ["S";"M"] 11;region ["S";"M";"P"] 19];
      expect "denied" darii (count 18 "−S−P");
      fails [count 30 "−M+P";count 30 "+S+M"] (count 1 "+S+P") [region ["S";"M"] 30];
      expect "derived" [count 29 "−M+P";count 30 "+S+M"] (count 1 "+S+P"));
  test "Murphree's sorites and minimum memberships" (fun () ->
      expect "derived" [count 8 "+A+B";count 1 "−B+C";count 2 "−C+D";count 3 "−D+E"] (count 2 "+A+E");
      let exceptions=[count 2 "−M+P";count 3 "−S+M"] in
      let assume n=exceptions @ [count n "+S+S"] in
      expect "derived" (assume 11) (count 8 "+S+M");
      expect "derived" (assume 11) (count 6 "+S+P");
      expect "derived" (assume 93) (count 88 "+S+P");
      fails exceptions (count 1 "+S+P") [];
      expect "derived" [count 25 "−M+P";count 30 "−S+M";count 56 "+S+S"] (count 1 "+S+P"));
  test "Murphree's maximum memberships" (fun () ->
      let parts=[count 11 "+M+P";count 15 "+M+S"] in
      let full=parts @ [count 20 "−M−M"] in
      expect "derived" full (count 9 "−M+P");
      expect "derived" full (count 6 "+S+P");
      fails full (count 8 "−M+P") [region ["M";"P";"S"] 6;region ["M";"P"] 5;region ["M";"S"] 9];
      fails full (count 7 "+S+P") [region ["M";"P";"S"] 6;region ["M";"P"] 5;region ["M";"S"] 9];
      fails parts (count 1 "+S+P") [region ["M";"P"] 11;region ["M";"S"] 15];
      let large n=[count 200 "+M+P";count 300 "+M+S";count n "−M−M"] in
      expect "derived" (large 499) (count 1 "+S+P");
      fails (large 500) (count 1 "+S+P") [region ["M";"P"] 200;region ["M";"S"] 300];
      expect "derived" [count 5 "+M+P";count 5 "−M−M"] (count 0 "−M+P");
      expect "conflict" [count 6 "+M+P";count 5 "−M−M"] (count 0 "−A+B");
      expect "conflict" [count 6 "+M−P";count 5 "−M−M"] (count 0 "−A+B");
      (* The maximum and the part can both be derived first. *)
      expect "derived" [count 3 "−M+Q";count 4 "−M−Q";count 6 "+K+P";count 1 "−K+M"]
        (count 2 "−M+P"));
  test "an exact count needs both bounds" (fun () ->
      let three=[exactly 3 "+S+P"] in
      expect "derived" three (exactly 3 "+P+S");
      expect "derived" three (count 3 "+S+P");
      expect "derived" three (count 3 "−S−P");
      expect "denied" three (exactly 2 "+S+P");
      expect "denied" three (exactly 4 "+S+P");
      expect "denied" three (exactly 0 "+S+P");
      fails [count 3 "+S+P"] (exactly 3 "+S+P") [region ["S";"P"] 4];
      fails [count 3 "−S−P"] (exactly 3 "+S+P") [region ["S";"P"] 2];
      (* The formula printed in 2019 for exactly three allows two. *)
      fails [count 2 "+S+P";count 3 "−S−P"] (exactly 3 "+S+P") [region ["S";"P"] 2];
      expect "derived" [count 0 "−S−P"] (exactly 0 "+S+P");
      expect "conflict" [exactly 3 "+S+P";exactly 4 "+S+P"] (count 0 "−A+B");
      (* Ten members with six in P leave exactly four outside it. *)
      let ten=[exactly 10 "+M+M";exactly 6 "+M+P"] in
      expect "derived" ten (count 4 "−M+P");
      expect "derived" ten (count 4 "+M−P");
      expect "derived" ten (exactly 4 "+M−P");
      let c=run ten (exactly 4 "+M−P") in
      match c.outcome with
      | Derived [a;b] ->
          List.iter (fun outcome ->
              check (not (ok (verify ~premises:ten ~goal:(exactly 4 "+M−P") {c with outcome}))) "halves")
            [Derived [b;a];Derived [a;a];Derived [a];Derived [b;b]]
      | _ -> failwith "expected two lines");
  test "intersections keep one witness for all their parts" (fun () ->
      let red=[count 1 "+(+Red−Tall)+Ball"] in
      expect "derived" red (count 1 "+Red+Ball");
      expect "derived" red (count 1 "+Ball−Tall");
      let separate=[count 1 "+Red+Ball";count 1 "+Ball−Tall"] in
      fails separate (count 1 "+(+Red−Tall)+Ball")
        [region ["Red";"Tall";"Ball"] 1;region ["Ball"] 1];
      (* Counts pass from the whole to a part, never back. *)
      expect "derived" [count 5 "+(+A+B)+C";count 2 "−B+D"] (count 3 "+C+D");
      fails [count 3 "−(+A+B)+C"] (count 3 "−A+C") [region ["A"] 4];
      expect "derived" [count 3 "−A+C"] (count 3 "−(+A+B)+C");
      expect "derived" [] (count 0 "−(+A−B)−B");
      expect "conflict" [count 1 "+(+A−A)+C"] (count 1 "+C+C");
      expect "derived" [count 0 "−A+B"] (count 0 "−(+A+D)+B");
      (* This needs both parts at once, which is outside the rules. *)
      expect "not derived" [count 2 "−A+B";count 3 "−A+D"] (count 5 "−A+(+B+D)");
      let premises=red and goal=count 1 "+Red+Ball" in
      let c=run premises goal in
      List.iter (fun left ->
          let lines=List.map (fun l ->
              if l.rule=Simplify then {l with claim=claim At_most 0 left l.claim.right} else l) c.lines in
          check (not (ok (verify ~premises ~goal {c with lines}))) "invented part")
        [{cls=Class "Ball";positive=true};{cls=Class "Red";positive=true}];
      let bound=[count 5 "−M−Q"] and goal=count 5 "−M−P" in
      let argument=ok (compile ~premises:bound ~goal ()) in
      let m={cls=Class "M";positive=true} in
      let part name={cls=Class name;positive=true} in
      check (not (ok (verify ~premises:bound ~goal {argument;outcome=Derived [2];lines=
        [{number=1;claim=claim At_most 5 m (part "Q");rule=Source 1};
         {number=2;claim=claim At_most 5 m (part "P");rule=Within 1}]}))) "no maximum";
      check (List.exists (fun l -> l.rule=Simplify) c.lines) "no simplification");
  test "a maximum and an intersection also limit what they contain" (fun () ->
      let twenty=[count 20 "−M−M"] in
      expect "derived" twenty (count 20 "−M−P");
      expect "derived" twenty (count 20 "−M+P");
      expect "derived" twenty (count 20 "−(+M+A)−P");
      fails twenty (count 19 "−M−P") [region ["M";"P"] 20];
      fails [count 20 "−M−P"] (count 20 "−M−M") [region ["M";"P"] 20;region ["M"] 1];
      expect "denied" [] (count 1 "+A+(+B−B)");
      (* A smaller intersection contains a larger one. *)
      expect "derived" [] (count 0 "−(+(+A+B)+C)+(+A+B)");
      expect "derived" [count 2 "+(+(+A+B)+C)+D"] (count 2 "+(+A+B)+D");
      fails [] (count 0 "−(+A+B)+(+A+B+C)") [region ["A";"B"] 1];
      (* Unrelated maxima must not use up the budget. *)
      let many=List.init 500 (fun i -> count 9 (Printf.sprintf "−N%d−N%d" i i)) in
      expect "derived" (many @ twenty) (count 20 "−M−P"));
  test "maxima combine with exceptions that are derived later" (fun () ->
      let premises=[count 20 "−K−K";count 2 "−(−K)+M";count 1 "−M−L"] in
      List.iter (fun premises ->
          expect "derived" premises (count 23 "−L−L");
          expect "not derived" premises (count 22 "−L−L")) [premises;List.rev premises];
      let remainder=[count 20 "−K−K";count 10 "−(−K)−(−K)";count 4 "+(−K)−L"] in
      expect "derived" remainder (count 26 "−L−L");
      fails remainder (count 25 "−L−L") [region ["K";"L"] 20;region ["L"] 6;region [] 4];
      let argument=ok (compile ~premises:[] ~goal:(count 0 "−A−A") ()) in
      let a={cls=Class "A";positive=true} in
      let line value l={number=1;claim=claim At_most value a l;rule=Identity} in
      List.iter (fun (value,l) ->
          check (not (ok (verify ~premises:[] ~goal:(count 0 "−A−A")
                            {argument;lines=[line value l];outcome=Derived [1]}))) "identity")
        [0,a;-1,complement a]);
  test "large shared classes in a certificate are paid for first" (fun () ->
      let premises=[count 5 "−A+B"] and goal=count 0 "−A+B" in
      let a={cls=Class "A";positive=true} in
      let rec dag n=if n=0 then a else let x=dag (n-1) in {cls=Both [x;x];positive=true} in
      let argument=ok (compile ~premises ~goal ()) in
      let with_class l={argument;outcome=Derived [1];
                        lines=[{number=1;claim=claim At_most 0 a l;rule=Identity}]} in
      let quick what certificate wanted=
        let start=Sys.time () in
        wanted (verify ~premises ~goal certificate);
        if Sys.time () -. start>2. then failwith (what^" was not charged") in
      quick "shared" (with_class (dag 40)) (refused Resource_limit);
      let rec chain n l=if n=0 then l else chain (n-1) {cls=Both [l];positive=true} in
      quick "nested" (with_class (chain 5_000_000 a)) (refused Outside_fragment);
      (* Repeating a valid step pays for the class that cancels out. *)
      let wide="(+a"^String.concat "+a" (List.init 3000 string_of_int)^")" in
      let premises=[count 0 ("−A+"^wide);count 0 ("−"^wide^"+B")] in
      let c=(ok (ask ~premises ~goal ())).certificate in
      let last=List.nth c.lines (List.length c.lines-1) in
      let n=List.length c.lines in
      let repeated=c.lines @ List.init 55_000 (fun i -> {last with number=n+1+i}) in
      let start=Sys.time () in
      refused Resource_limit (verify ~premises ~goal {c with lines=repeated;outcome=Derived [n+55_000]});
      if Sys.time () -. start>2. then failwith "parents were not charged");
  test "zero and one give the ordinary dyads" (fun () ->
      expect "derived" [count 0 "−M+P";count 0 "−S+M"] (count 0 "−S+P");
      expect "derived" [count 0 "−M+P";count 1 "+S+M"] (count 1 "+S+P");
      fails [count 0 "−S+P"] (count 1 "+S+P") [];
      fails [count 1 "+M+P";count 1 "+S+M"] (count 1 "+S+P")
        [region ["M";"P"] 1;region ["S";"M"] 1];
      expect "derived" [] (count 0 "−S+S");
      expect "conflict" [count 1 "+S−S"] (count 1 "+S+P"));
  test "denial and conflict use adjacent values" (fun () ->
      expect "denied" [count 3 "+S+P"] (count 2 "−S−P");
      expect "conflict" [count 3 "+S+P";count 2 "−S−P"] (count 0 "−A+B");
      let exact=[count 3 "+S+P";count 3 "−S−P"] in
      expect "denied" exact (count 4 "+S+P");
      expect "derived" exact (count 3 "+S+P"));
  test "an unrelated premise cannot repair the total" (fun () ->
      let premises=[count 6 "−C+L";count 20 "−S+C";count 1 "+X+Y"] in
      fails premises (count 25 "−S+L")
        [region ["S"] 20;region ["S";"C"] 6;region ["X";"Y"] 1];
      let c=run premises (count 26 "−S+L") in
      check (List.for_all (fun l -> l.rule<>Source 3) c.lines) "irrelevant line kept";
      check (List.length c.lines=3) "proof is not minimal here");
  test "a true conclusion outside the rules is not called false" (fun () ->
      expect "not derived" [count 2 "−A+B";count 3 "−A+D"] (count 5 "−A+(+B+D)"));
  test "things in two classes are members of each" (fun () ->
      expect "derived" [count 3 "+S+P"] (count 3 "+S+S");
      expect "derived" [count 3 "+S−P"] (count 3 "+(−P)+(−P)");
      fails [count 3 "+S+P"] (count 4 "+S+S") [region ["S";"P"] 3];
      fails [count 3 "+S+S"] (count 1 "+S+P") [region ["S"] 3];
      let premises=[count 3 "+S+P"] and goal=count 3 "+Q+Q" in
      let argument=ok (compile ~premises ~goal ()) in
      let lit name={cls=Class name;positive=true} in
      let forged a b outcome=
        check (not (ok (verify ~premises ~goal {argument;outcome;lines=
          [{number=1;claim=claim At_least 3 (lit "S") (lit "P");rule=Source 1};
           {number=2;claim=claim At_least 3 a b;rule=Members 1}]}))) "members" in
      forged (lit "Q") (lit "Q") (Derived [2]));
  (* All claims over three classes with small values. For every pair of
     premises compare with all assignments of 0, 1 or 2 members to the
     eight regions, and with a separate closure of the same rules. *)
  let letters=["A";"B";"C"] in
  let forms=List.concat_map (fun (i,j) ->
      List.concat_map (fun (x,y) ->
          let term i yes=if yes then List.nth letters i else "(−"^List.nth letters i^")" in
          let dyad sign n=count n (sign^term i x^(if sign="−" then "−" else "+")^term j y),(sign="+",n,i,x,j,y) in
          [dyad "−" 0;dyad "−" 1;dyad "+" 1;dyad "+" 2])
        [true,true;true,false;false,true;false,false]) [0,1;1,2;0,2] in
  let forms=Array.of_list (forms @ List.map (fun (sign,n,i) ->
      let l=List.nth letters i in
      count n (sign^l^sign^l),(sign="+",n,i,true,i,true)) ["−",1,0;"−",2,1;"−",2,0;"−",3,2;"+",2,0;"+",1,2]) in
  let forms=Array.append forms (Array.of_list (List.map (fun (l,n,i) ->
      count n (Printf.sprintf "−(−%s)−(−%s)" l l),(false,n,i,false,i,false))
      ["A",1,0;"B",2,1;"C",0,2])) in
  let models=6561 in
  let truth=Array.map (fun (_,(least,n,i,x,j,y)) ->
      Bytes.init models (fun m ->
          let total=ref 0 and m=ref m in
          for r=0 to 7 do
            let bit k=(r lsr k) land 1=1 in
            if bit i=x && bit j=y then total:= !total + !m mod 3;
            m:= !m/3
          done;
          if (if least then !total>=n else !total<=n) then '\001' else '\000')) forms in
  let reference premises goal =
    (* Repeated sweeps over a full table, with no queue or proof. *)
    let low=Array.make_matrix 6 6 0 and high=Array.make_matrix 6 6 max_int in
    let code i x=2*i+(if x then 0 else 1) in
    let put (least,n,i,x,j,y)=
      let a=code i x and b=code j y in
      let t,f=if least then low,max else high,min in
      t.(a).(b) <- f t.(a).(b) n;t.(b).(a) <- t.(a).(b) in
    for i=0 to 2 do put (false,0,i,true,i,false) done;
    List.iter put premises;
    let clash=ref false in
    let maxima ()=for a=0 to 5 do for b=0 to 5 do
        if high.(a).(a)<high.(a).(b) then (high.(a).(b) <- high.(a).(a);high.(b).(a) <- high.(a).(a))
      done done in
    let minima ()=for a=0 to 5 do for b=0 to 5 do
        if low.(a).(b)>low.(a).(a) then low.(a).(a) <- low.(a).(b)
      done done in
    for _=1 to 20 do maxima (); minima (); for a=0 to 5 do for b=0 to 5 do for k=0 to 5 do
      let sum x y=if x=max_int || y=max_int then max_int else x+y in
      let u=sum high.(a).(k lxor 1) high.(k).(b) in
      if u<high.(a).(b) then (high.(a).(b) <- u;high.(b).(a) <- u);
      if high.(a).(a)<max_int && low.(a).(b)>0 then (
        let r=high.(a).(a)-low.(a).(b) in
        if r<0 then clash:=true
        else if r<high.(a).(b lxor 1) then (
          high.(a).(b lxor 1) <- r;high.(b lxor 1).(a) <- r));
      if high.(k).(b)<max_int then (
        let l=low.(a).(k)-high.(k).(b) in
        let b=b lxor 1 in
        if l>low.(a).(b) then (low.(a).(b) <- l;low.(b).(a) <- l))
    done done done done;
    Array.iteri (fun a -> Array.iteri (fun b l -> if l>high.(a).(b) then clash:=true)) low;
    let least,n,i,x,j,y=goal in
    let l=low.(code i x).(code j y) and h=high.(code i x).(code j y) in
    if !clash then "conflict"
    else if (if least then l>=n else h<=n) then "derived"
    else if (if least then h<n else l>n) then "denied" else "not derived" in
  let compare_models chosen k =
    let premises=List.map (fun i -> fst forms.(i)) chosen in
    let answer=name (ok (ask ~premises ~goal:(fst forms.(k)) ())).certificate.outcome in
    check_eq answer (reference (List.map (fun i -> snd forms.(i)) chosen) (snd forms.(k)));
    if answer="not derived" then 0
    else (
      for m=0 to models-1 do
        if List.for_all (fun i -> Bytes.get truth.(i) m='\001') chosen then
          let holds=Bytes.get truth.(k) m='\001' in
          if answer="conflict" || holds<>(answer="derived") then
            failwith (Printf.sprintf "premises %s and question %d"
                        (String.concat ", " (List.map string_of_int chosen)) k)
      done;
      1) in
  let n=Array.length forms in
  test "every pair of small claims agrees with the counts and a second closure" (fun () ->
      let asked=ref 0 and settled=ref 0 in
      for i=0 to n-1 do for j=i to n-1 do
        (* Seven questions per pair, moving through the whole list. *)
        for q=0 to 6 do
          incr asked;
          settled:= !settled + compare_models [i;j] ((i*5+j*3+q*8) mod n)
        done done done;
      Printf.printf "pairs: %d questions, %d settled\n" !asked !settled;
      check (!settled>1000) "too few settled questions");
  test "sampled triples agree with the counts and a second closure" (fun () ->
      let random=Random.State.make [|94|] and settled=ref 0 in
      let pick ()=Random.State.int random n in
      for _=1 to 20000 do
        settled:= !settled + compare_models [pick ();pick ();pick ()] (pick ())
      done;
      Printf.printf "triples: 20000 questions, %d settled\n" !settled;
      check (!settled>3000) "too few settled questions");
  test "zero and one never disagree with the complete signed decision" (fun () ->
      let terms=["A";"B";"C";"(+A−B)";"(+A+B)";"(−(+B+C))"] in
      let bodies=List.concat_map (fun x -> List.concat_map (fun y ->
          List.map (fun (q,s) -> q^x^s^y) ["−","+";"−","−";"+","+";"+","−"]) terms) terms in
      let bodies=Array.of_list bodies in
      let counted s=count (if String.starts_with ~prefix:"+" s then 1 else 0) s in
      let random=Random.State.make [|96|] and agreed=ref 0 and weaker=ref 0 in
      let pick ()=bodies.(Random.State.int random (Array.length bodies)) in
      for _=1 to 6000 do
        let premises=[pick ();pick ();pick ()] and goal=pick () in
        let budget=Tfl.Derive.create_work_budget () in
        let ordinary=match Tfl.Signed_terms.compile budget (List.map p (premises @ ["−A+A";"−B+B";"−C+C"])) with
          | Ok program -> Tfl.Answer_policy.verdict (Tfl.Signed_terms.ask budget program (p goal))
          | Error _ -> failwith "outside 7A" in
        match (run (List.map counted premises) (counted goal)).outcome,ordinary with
        | Derived _,(Yes | Conflict) | Denied _,(No | Conflict) | Conflict _,Conflict -> incr agreed
        | Not_derived,Open -> ()
        | Not_derived,_ -> incr weaker
        | _ -> failwith (String.concat "; " (premises @ [goal]))
      done;
      Printf.printf "7A: 6000 questions, %d settled alike, %d settled only by 7A\n" !agreed !weaker;
      check (!agreed>1000 && !weaker>0) "weak comparison");
  test "every part of a proof is checked" (fun () ->
      let premises=[count 11 "−M+P";count 30 "+S+M"] and goal=count 19 "+S+P" in
      let c=run premises goal in
      let reject what c=check (not (ok (verify ~premises ~goal c))) what in
      let edit n f={c with lines=List.map (fun l -> if l.number=n then f l else l) c.lines} in
      let last=List.length c.lines in
      let maximum=[count 11 "+M+P";count 20 "−M−M"] and rest=count 9 "−M+P" in
      let r=run maximum rest in
      List.iter (fun l -> match l.rule with
          | Remainder (x,y) ->
              let with_line l'={r with lines=List.map (fun l0 ->
                  if l0.number=l.number then l' else l0) r.lines} in
              List.iter (fun l' -> check (not (ok (verify ~premises:maximum ~goal:rest (with_line l'))))
                            "remainder")
                [{l with rule=Remainder (y,x)};{l with rule=Universal (x,y)};
                 {l with claim={l.claim with value=8}}]
          | _ -> ()) r.lines;
      check (List.exists (fun l -> match l.rule with Remainder _ -> true | _ -> false) r.lines)
        "no remainder line";
      check (c.outcome=Derived [last] && last=3) "expected three lines";
      List.iter (fun n ->
          reject "value" (edit n (fun l -> {l with claim={l.claim with value=l.claim.value+1}}));
          reject "side" (edit n (fun l -> {l with claim=deny l.claim}));
          reject "class" (edit n (fun l -> {l with claim={l.claim with left=complement l.claim.left}}));
          reject "missing" {c with lines=List.filter (fun l -> l.number<>n) c.lines}) [1;2;3];
      reject "rule" (edit 3 (fun l -> {l with rule=Universal (1,2)}));
      reject "swapped parents" (edit 3 (fun l -> match l.rule with
          | Particular (x,y) -> {l with rule=Particular (y,x)} | _ -> failwith "rule"));
      reject "own parent" (edit 3 (fun l -> {l with rule=Particular (3,3)}));
      reject "source" (edit 1 (fun l -> {l with rule=Source 0}));
      List.iter (fun outcome -> reject "outcome" {c with outcome})
        [Denied 3;Derived [1];Derived [4];Derived [];Derived [3;3];Conflict (3,1);Not_derived];
      reject "invented failure" {c with lines=[];outcome=Not_derived};
      check (not (ok (verify ~premises ~goal:(count 20 "+S+P") c))) "stale goal";
      check (not (ok (verify ~premises:(List.rev premises) ~goal c))) "stale premises");
  test "a forged proof with one unsupported line is rejected" (fun () ->
      let lit ?(positive=true) name={cls=Class name;positive} in
      let forged premises goal lines outcome =
        let argument=ok (compile ~premises ~goal ()) in
        let lines=List.mapi (fun i (claim,rule) -> {number=i+1;claim;rule}) lines in
        {argument;lines;outcome} in
      let check_forged wanted premises goal lines outcome =
        check (ok (verify ~premises ~goal (forged premises goal lines outcome))=wanted) "forged proof" in
      let s=lit "S" and p=lit "P" and m=lit "M" and q=lit "Q" in
      let not_p=complement p in
      let two=[count 2 "+S+P"] and three=count 3 "+S+P" in
      (* A source must supply the exact claim. *)
      check_forged false two three [claim At_least 3 s p,Source 1] (Derived [1]);
      check_forged true two (count 1 "+S+P") [claim At_least 2 s p,Source 1] (Derived [1]);
      (* A bound on the Ms that are Q is no maximum for M. *)
      let premises=[count 5 "−M−Q";count 3 "+M+P"] in
      let part x=[x,Source 1;claim At_least 3 m p,Source 2;claim At_most 2 m not_p,Remainder (1,2)] in
      check_forged false premises (count 2 "−M+P") (part (claim At_most 5 m q)) (Derived [3]);
      check_forged true [count 5 "−M−M";count 3 "+M+P"] (count 2 "−M+P")
        (part (claim At_most 5 m m)) (Derived [3]);
      (* Only a named part can be simplified out. *)
      let both={cls=Both (List.sort compare [s;m]);positive=true} in
      let simple part=[claim At_most 0 both (complement part),Simplify] in
      check_forged true [] (count 0 "−(+S+M)+S") (simple s) (Derived [1]);
      check_forged false [] (count 0 "−(+S+M)+P") (simple p) (Derived [1]);
      check_forged false [] (count 5 "+(+S+M)−S")
        [claim At_least 5 both (complement s),Simplify] (Derived [1]);
      (* A minimum cannot act as a universal, or exceed its maximum. *)
      check_forged false [count 0 "−M+P";count 1 "+S−M"] (count 1 "−S+P")
        [claim At_most 0 m not_p,Source 1;claim At_least 1 s (complement m),Source 2;
         claim At_most 1 s not_p,Universal (1,2)] (Derived [3]);
      check_forged false [count 5 "−M−M";count 6 "+M+P"] (count 0 "−M+P")
        [claim At_most 5 m m,Source 1;claim At_least 6 m p,Source 2;
         claim At_most (-1) m not_p,Remainder (1,2)] (Derived [3]);
      (* A minimum of zero is not a line, and a failure has no lines. *)
      let premises=[count 2 "−M+P";count 2 "+S+M"] in
      let shared=[claim At_most 2 m not_p,Source 1;claim At_least 2 s m,Source 2] in
      check_forged true premises (count 2 "+S+M") shared (Derived [2]);
      check_forged false premises (count 2 "+S+M")
        (shared @ [claim At_least 0 s p,Particular (1,2)]) (Derived [2]);
      check_forged true premises (count 1 "+S+P") [] Not_derived;
      check_forged false premises (count 1 "+S+P") shared Not_derived;
      let c=forged premises (count 2 "+S+M") shared (Derived [2]) in
      let c={c with lines=List.map (fun l -> {l with number=l.number+1}) c.lines;outcome=Derived [3]} in
      check (not (ok (verify ~premises ~goal:(count 2 "+S+M") c))) "line numbers";
      check_sources (fun ~premises ~goal ->
          let one=count 1 "+S+P" in
          verify ~premises ~goal (run [one] one))
        ~original:(count 1 "+S+P") ~respelled:(count 1 "+ S+P"));
  test "repeated use of a line cannot wrap its value" (fun () ->
      let a={cls=Class "A";positive=true} and b={cls=Class "B";positive=true} in
      let premises=[count max_value "−A+A";count 5 "−A+B"] and goal=count 0 "−A+B" in
      let argument=ok (compile ~premises ~goal ()) in
      let rec double number value lines =
        if value<0 then number,value,lines
        else double (number+1) (2*value)
            ({number=number+1;claim=claim At_most (2*value) a (complement a);
              rule=Universal (number,number)}::lines) in
      let first={number=1;claim=claim At_most max_value a (complement a);rule=Source 1} in
      let n,wrapped,lines=double 1 max_value [first] in
      check (n<30 && wrapped<0) "no wrapped value";
      let lines=List.rev lines @
        [{number=n+1;claim=claim At_most 5 a (complement b);rule=Source 2};
         {number=n+2;claim=claim At_most (wrapped+5) a (complement b);rule=Universal (n+1,n)}] in
      check (not (ok (verify ~premises ~goal {argument;lines;outcome=Derived [n+2]}))) "wrapped proof";
      (* The same doubling is accepted while its values stay exact. *)
      let goal=count max_value "−A+A" in
      let argument=ok (compile ~premises ~goal ()) in
      let lines=List.filteri (fun i _ -> i<5) lines in
      check (ok (verify ~premises ~goal {argument;lines;outcome=Derived [1]})) "exact doubling");
  test "slowly tightening memberships end in a conflict or a limit" (fun () ->
      let argument n=[count n "−A−A";count n "−(−A)−(−A)";count (n+1) "+B+B";
                      count n "+(−B)+(−B)";count (n/3) "+A+B"] in
      List.iter (fun n -> expect "conflict" (argument n) (count 1 "+C+C")) [3;10;60];
      let large=argument (max_value-1) in
      match ask ~premises:large ~goal:(count 1 "+C+C") () with
      | Error {kind=Resource_limit;_} -> ()
      | Ok {certificate={outcome=Conflict _;_};_} -> ()
      | _ -> failwith "missed conflict was reported as an outcome");
  test "sampled intersections agree with counts above one" (fun () ->
      let terms=[|"A",(fun r -> r land 1=1);"B",(fun r -> r land 2=2);"C",(fun r -> r land 4=4);
                  "(+A−B)",(fun r -> r land 3=1);"(+A+B)",(fun r -> r land 3=3);
                  "(+C+(−(+A+B)))",(fun r -> r land 4=4 && r land 3<>3)|] in
      let random=Random.State.make [|97|] and settled=ref 0 in
      let int=Random.State.int random in
      let pick ()=
        let x,inx=terms.(int 6) and y,iny=terms.(int 6) in
        let least=int 2=0 and plus=int 2=0 in
        let n=int 5+(if least then 1 else 0) in
        count n ((if least then "+" else "−")^x^(if plus then "+" else "−")^y),
        fun sizes ->
          let total=ref 0 in
          Array.iteri (fun r k ->
              (* A universal bounds what falls outside its predicate. *)
              if inx r && iny r=(plus=least) then total:= !total+k) sizes;
          if least then !total>=n else !total<=n in
      let models=List.init 400 (fun _ -> Array.init 8 (fun _ -> int 5*int 2)) in
      for _=1 to 8000 do
        let ps=[pick ();pick ();pick ()] in
        let q,holds=pick () in
        let answer=name (run (List.map fst ps) q).outcome in
        if answer<>"not derived" then (
          incr settled;
          List.iter (fun m ->
              if List.for_all (fun (_,f) -> f m) ps &&
                 (answer="conflict" || holds m<>(answer="derived")) then failwith "counted intersection")
            models)
      done;
      Printf.printf "intersections: 8000 questions, %d settled\n" !settled;
      check (!settled>1000) "too few settled questions");
  test "large values, long chains and work limits" (fun () ->
      let n=max_value in
      let chain size value=List.init size (fun i ->
          count value (Printf.sprintf "−A%d+A%d" i (i+1))) in
      let small=chain 3 n in
      expect "derived" (small @ [count n "+A0+A0"]) (count 0 "−Z+Z");
      expect "not derived" small (count n "−A0+A3");
      let long=chain 40 1 in
      let goal=count 40 "−A0+A40" in
      let r=ok (ask ~premises:long ~goal ()) in
      check (name r.certificate.outcome="derived") "long chain";
      check (ok (ask ~max_work:r.work ~premises:long ~goal ())=r) "exact work limit";
      refused Resource_limit (ask ~max_work:(r.work-1) ~premises:long ~goal ());
      refused Resource_limit (ask ~premises:(chain 1024 1) ~goal ());
      (* The sizes stated in docs/numerical-terms.md. *)
      expect "derived" (chain 80 1) (count 80 "−A0+A80");
      refused Resource_limit (ask ~premises:(chain 120 1) ~goal:(count 120 "−A0+A120") ());
      expect "derived" long goal);
  finish "numerical rules"
