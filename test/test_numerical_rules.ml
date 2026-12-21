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
      expect "not derived" [count 3 "+S+P"] (count 3 "+S+S"));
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
    for _=1 to 20 do for a=0 to 5 do for b=0 to 5 do for k=0 to 5 do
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
  test "large values, long chains and work limits" (fun () ->
      let n=Tfl.Numerical_syntax.max_value in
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
      expect "derived" long goal);
  finish "numerical rules"
