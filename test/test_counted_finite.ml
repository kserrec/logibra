open Harness
open Tfl
open Answer_policy
open Counted_finite
let ok=function Ok x->x | Error e->failwith e.Safe.message
let refused kind=function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"
let run size premises goal =
  let r=ok (ask ~size ~premises ~goal ()) in
  check (ok (verify ~size ~premises ~goal r)) "replay";r
let expect v size premises goal =
  check (verdict (run size premises goal).answer=v) "decision"
let two="+1T+(G+=2B+1S)"
let one="+1T+(G+1B+1S)"
let common="+1T+(G+1B−0S)"
let separate="+1T+(G₁₃₂−0S+1B)"
let bit mask i=mask land (1 lsl i)<>0
let points=[0;1]
let count f=List.length (List.filter f points)
let t mask x=bit mask x
let b mask y=bit mask (2+y)
let s mask z=bit mask (4+z)
let g mask x y z=bit mask (6+4*x+2*y+z)
let model mask : Finite_structure.t =
  let members=List.concat_map (fun (name,f) ->
      List.filter_map (fun i -> if f mask i then Some ((name,false),i) else None) points)
      ["T",t;"B",b;"S",s] in
  let tuples=List.concat_map (fun i->List.concat_map (fun j ->
      List.filter_map (fun k -> if g mask i j k then Some (("G",3),[i;j;k]) else None)
        points) points) points in
  {size=2;owners=[];members;tuples}

(* Enumerate all unary interpretations and all 256 ternary tables.
   Count columns and rows directly in the original T,B,S order. *)
let reference m =
  let teachers f=count (fun i->t m i && f i) in
  let given i j=count (fun k -> s m k && g m i j k) in
  let recipients=count (s m) in
  let books i=count (fun j->b m j && given i j>0) in
  let shared i=count (fun j->b m j && given i j=recipients) in
  let exceptions i=count (fun j->b m j && recipients-given i j<=1) in
  let missed i=count (fun k->s m k &&
      count (fun j->b m j && g m i j k)=0) in
  [teachers (fun i->books i=2)>0;
   teachers (fun i->books i>=1)>0;
   teachers (fun i->shared i>=1)>0;
   teachers (fun i->missed i=0)>0;
   teachers (fun i->books i=1)=1;
   teachers (fun i->exceptions i<1)<=1;
   teachers (fun i->shared i<1)>0;
   teachers (fun i->books i>0)=0]

let () =
  test "teachers books students census" (fun () ->
      let premises=[two;one;common;separate;"+=1T+(G+=1B+1S)";"−1T+(G+1B−1S)";
                    "+1T−(G+1B−0S)"] and goal="+=0T+(G+1B+1S)" in
      let cases=ref [] in
      for mask=0 to 16383 do
        let e=ok (evaluate ~structure:(model mask) ~premises ~goal ()) in
        let expected=reference mask in
        if e.premises_hold @ [e.goal_holds]<>expected then failwith (string_of_int mask);
        cases:=expected:: !cases
      done;
      List.iter (fun (i,j) ->
          let yes=ref false and no=ref false in
          List.iter (fun truths -> if List.nth truths i then
              (if List.nth truths j then yes else no):=true) !cases;
          let wanted=match !yes,!no with
            | true,true->Open | false,false->Conflict | true,false->Yes | false,true->No in
          let r=run 2 [List.nth premises i] (List.nth premises j) in
          Printf.printf "case %d to %d: %d ranks, %d work\n%!" i j r.count r.work;
          check (r.count=16384 && verdict r.answer=wanted) "different from enumeration")
        [0,1;2,3;3,2;4,0;5,6]);
  test "a separate choice for each recipient need not be shared" (fun () ->
      let structure:Finite_structure.t={
        size=5;owners=[];members=[("T",false),0;("B",false),1;("B",false),2;
                                 ("S",false),3;("S",false),4];
        tuples=[("G",3),[0;1;3];("G",3),[0;2;4]]} in
      let truth structure =
        let e=ok (evaluate ~structure ~premises:[separate;two;"+1T+(G+2B−1S)"]
                    ~goal:common ()) in
        check (e.premises_hold=[true;true;true]) "separate choices";e.goal_holds in
      check (not (truth structure)) "accidental sharing";
      check (truth {structure with tuples=(("G",3),[0;1;4])::structure.tuples}) "shared book");
  test "empty restrictions, empty universe and negation scope" (fun () ->
      let structure:Finite_structure.t={size=1;owners=[];members=[("T",false),0];tuples=[]} in
      let e=ok (evaluate ~structure ~premises:[separate;common;"+1T+(G+=0B+1S)"]
                  ~goal:"+1T−(G−0B+1S)" ()) in
      check (e.premises_hold=[true;false;true] && not e.goal_holds) "empty books";
      expect Yes 0 [] "+=0T+(G+1B−0S)";
      expect Yes 0 [] "−0T+(G+1B−0S)";
      expect No 0 [] one;
      expect Conflict 0 [] "±t*+(R+B)";
      expect Conflict 1 [two] one);
  test "each participant can occupy any tuple coordinate" (fun () ->
      (* Leave point zero unused so an unwritten coordinate cannot match.
         Rotate distinct members, then exchange adjacent tuple entries. *)
      for arity=2 to 9 do
        let name i=String.make 1 (Char.chr (65+i)) in
        let members=List.init arity (fun i->(name i,false),i+1) in
        let objects=String.concat "" (List.init (arity-1) (fun i->"+1"^name (i+1))) in
        for offset=0 to arity-1 do
          let roles=List.init arity (fun i->1+(offset+i) mod arity) in
          let head=Infer.make_head_name "R" roles in
          let goal="+1A+("^head^objects^")" in
          let holds args =
            let structure:Finite_structure.t={size=arity+1;owners=[];members;tuples=[("R",arity),args]} in
            (ok (evaluate ~structure ~premises:[] ~goal ())).goal_holds in
          let point i=1+(i+arity-offset) mod arity in
          check (holds (List.init arity point)) goal;
          for j=1 to arity-1 do
            let swap i=point (if i=j then j-1 else if i=j-1 then j else i) in
            check (not (holds (List.init arity swap))) (goal^" swap "^string_of_int j)
          done
        done
      done);
  test "counted unary side premises count failures after predicate negation" (fun () ->
      let structure:Finite_structure.t={size=2;owners=[];tuples=[];
        members=[("X",false),0;("X",false),1;("Y",false),0;("Y",false),1]} in
      let e=ok (evaluate ~structure ~premises:["+=0X−Y";"−0X−Y";"+2X+Y"] ~goal:"+1X−Y" ()) in
      check (e.premises_hold=[true;false;true] && not e.goal_holds) "unary sign";
      let partial={structure with members=[("X",false),0;("X",false),1;("Y",false),0]} in
      let e=ok (evaluate ~structure:partial ~premises:["+=1X−Y";"−1X−Y"] ~goal:"+1X−Y" ()) in
      check (e.premises_hold=[true;true] && e.goal_holds) "partial overlap";
      expect Conflict 2 ["+=0X−Y";"+1X−Y"] "+1X+(R+1Y)");
  test "aliases, repeated coordinates and malformed supplied facts" (fun () ->
      let premises=["±a*+(R±a*)"] and goal="±a*+(R±b*)" in
      expect Yes 1 premises goal;
      expect Open 2 premises goal;
      let structure:Finite_structure.t={size=2;owners=[("a",true),1;("b",true),1];
        members=[];tuples=[("R",2),[1;1]]} in
      let run structure=evaluate ~structure ~premises ~goal () in
      check (ok (run structure)).goal_holds "aliased owner";
      List.iter (fun m->refused Safe.Outside_fragment (run m))
        [{structure with owners=[]};{structure with tuples=[("R",2),[1;2]]};
         {structure with tuples=structure.tuples @ structure.tuples};
         {structure with members=[("T",false),1]}]);
  test "replay binds rank, coverage, size, scope and sources" (fun () ->
      let premises=["+1T+(R+=1B)"] and goal="+1T+(R+1B)" and size=2 in
      let r=run size premises goal in
      (* Reconstructing the 256 excluded ranks and both witnesses
         costs 2,322 units of this 31,121-unit request. *)
      check (ok (verify ~max_work:30_000 ~size ~premises ~goal r)) "standalone finite replay";
      refused Resource_limit (ask ~max_work:30_000 ~size ~premises ~goal ());
      let reject f=check (not (ok (verify ~size ~premises ~goal f))) "forgery" in
      reject {r with profile="finite-universe-0.1"};reject {r with count=r.count-1};
      reject {r with size=3};
      check (not (ok (verify ~size ~premises ~goal:"+T+(R+B)" r))) "respelling";
      match r.answer with
      | Compared ({positive=Closed p;_} as a) ->
          reject {r with answer=Inconsistent p};
          reject {r with answer=Compared {a with positive=Closed {exhausted=p.exhausted-1}}};
          reject {r with answer=Compared {a with base={a.base with rank= -1}}};
          let structure={a.base.structure with tuples=[]} in
          reject {r with answer=Compared {a with base={a.base with structure}}}
      | _ -> failwith "expected positive proof");
  test "work and size are refusals with recovery" (fun () ->
      let premises=[two] and goal=one in
      refused Resource_limit (ask ~size:3 ~premises ~goal ());
      refused Resource_limit (ask ~size:33 ~premises:[] ~goal ());
      let r=run 2 premises goal in
      refused Resource_limit (ask ~max_work:(r.work-1) ~size:2 ~premises ~goal ());
      refused Resource_limit (verify ~max_work:100 ~size:2 ~premises ~goal r);
      check (r=ok (ask ~max_work:r.work ~size:2 ~premises ~goal ())) "recovery");
  finish "counted finite"
