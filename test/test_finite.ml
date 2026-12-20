open Harness
open Tfl.Finite
open Tfl.Answer_policy
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let p s=Tfl.Scoped.Plain s
let decide size premises goal expected count =
  let report=get (ask ~size ~premises ~goal ()) in
  check (verdict report.answer=expected && report.count=count &&
         get (verify ~size ~premises ~goal report)) "finite answer"
let () =
  test "size changes entailment without closing the model to its names" (fun () ->
      let ps=[p "+A+A";p "+B+B"] in
      decide 1 ps (p "+A+B") Yes 4;
      decide 2 ps (p "+A+B") Open 16;
      decide 0 [] (p "-X+Y") Yes 1;
      decide 0 [] (p "±a*+X") Conflict 0;
      decide 1 [] (p "±a*+b*") Yes 1;
      decide 2 [] (p "±a*+b*") Open 4;
      decide 2 [] (p "±a*+(R±b*)") Open 64;
      decide 2 [] (p "±a*+(R±b*±a*)") Open 1024);
  test "rank covers all owner functions and all tuple extensions exactly once" (fun () ->
      let b=Tfl.Derive.create_work_budget () in
      let argument=get (Tfl.Finite_structure.prepare b ~premises:[] ~goal:(p "±a*+(R±b*±a*)")) in
      let sp=space b 2 argument in
      let rows=List.init sp.count (unrank b sp) in
      check (List.length (List.sort_uniq compare rows)=1024) "duplicate interpretation";
      let edges=List.fold_left (fun n m -> n+List.length m.Tfl.Finite_structure.tuples) 0 rows in
      check (edges=4096) "unbalanced extensions");
  test "certificate ties exhaustion, polarity, size and actual model to sources" (fun () ->
      let premises=[p "+A+A";p "+B+B"] and goal=p "+A+B" in
      let r=get (ask ~size:1 ~premises ~goal ()) in
      let reject size r=check (not (get (verify ~size ~premises ~goal r))) "forgery" in
      reject 2 r;reject 1 {r with count=0};
      match r.answer with
      | Compared c ->
          let reject answer=reject 1 {r with answer} in
          reject (Compared {c with positive=Closed {exhausted=3}});
          reject (Compared {c with negative=c.positive});
          reject (Compared {c with base={c.base with rank=0}});
          reject (Compared {c with base={c.base with structure={c.base.structure with members=[]}}})
      | _ -> failwith "missing model");
  test "shared witness and existential projection across all finite cases" (fun () ->
      let goal=Tfl.Scoped.Shared {binder="x";target="+B";body="±a*+(+(C±x')+(K±x'))"} in
      let ps=[p "±a*+(C+B)";p "±a*+(K+B)"] in
      decide 1 ps goal Yes 8;
      decide 2 ps goal Open 2048;
      let full="±a*+(G±b*±a*)" in
      let projected=get (Tfl.Polyadic.project ~hide:[2] full) in
      let q=p (Tfl.Notation.print_proposition projected.conclusion) in
      decide 2 [p full] q Yes 4096;
      decide 2 [q] (p full) Open 4096);
  test "case A remains vacuous under exhaustive interpretation" (fun () ->
      decide 1 [p "±s*+(R-A+B)";p "-B-B"] (p "+B+B") No 8);
  test "carrier, exponential and work bounds refuse without partial evidence" (fun () ->
      let limited ?limit size goal =
        match ask ?limit ~size ~premises:[] ~goal:(p goal) () with
        | Error {kind=Resource_limit;_} -> () | _ -> failwith goal in
      limited (-1) "+A+A"; limited 33 "+A+A";limited 32 "+A+(G+A+A+A+A+A+A+A+A)";
      limited 2 "+A+(R+B+C+D)"; limited ~limit:80 2 "±a*+(R±b*)";
      decide 2 [] (p "+A+A") Open 4);
  test "size-two conditional on independent ternary truth columns" (fun () ->
      let columns=["±a*+(G±b*±a*)";"±b*+(G₃₁₂±a*±b*)";"±a*-(G±a*±b*)";
                   "±b*-(G₂₃₁±a*±b*)"] in
      let pairs=Semantics.all_tuples 2 3 in
      List.iter (fun left -> List.iter (fun right ->
          let yes=ref false and no=ref false in
          let premise=Harness.p left and question=Harness.p right in
          for a=0 to 1 do for b=0 to 1 do for mask=0 to 255 do
            let m:Semantics.model={n=2;full=3;singular=["a",a;"b",b];unary=[];
              rels=["G/3",Semantics.subset pairs mask]} in
            if Semantics.eval_prop premise m then
              (if Semantics.eval_prop question m then yes else no):=true
          done done done;
          decide 2 [p left] (p right)
            (match !yes,!no with true,true->Open | true,false->Yes | false,true->No | _->Conflict)
            1024) columns) columns);
  test "capacity is inclusive before enumeration" (fun () ->
      let build n =
        let parts=List.init n (fun i -> "+X"^string_of_int i) in
        let goal=p ("+X0+(" ^ String.concat "" parts ^ ")") in
        let b=Tfl.Derive.create_work_budget () in
        let argument=get (Tfl.Finite_structure.prepare b ~premises:[] ~goal) in
        guard (fun () -> (space b 1 argument).count) in
      check (get (build 17)=131072) "exact cap";
      match build 18 with
      | Error {kind=Resource_limit;_} -> () | _ -> failwith "over cap");
  finish "finite"
