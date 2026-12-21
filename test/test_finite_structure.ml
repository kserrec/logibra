open Harness
open Tfl.Finite_structure
let p s=Tfl.Scoped.Plain s
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let gift=p "±a*+(G±b*±c*)"
let model : t = {size=3;owners=[("a",true),0;("b",true),1;("c",true),2];
                 members=[];tuples=[("G",3),[0;1;2]]}
let empty : t = {size=0;owners=[];members=[];tuples=[]}
let () =
  test "one relation cannot have two arities, in either source order" (fun () ->
      let binary=p "±a*+(G±b*)" in
      List.iter (fun (premise,goal) ->
          match evaluate ~structure:{model with tuples=[]} ~premises:[premise] ~goal () with
          | Error {kind=Outside_fragment;_} -> ()
          | _ -> failwith "expected an arity refusal before evaluation")
        [binary,gift;gift,binary]);
  test "complete giving table, repeated participants and missing tuples" (fun () ->
      let premises=[gift;p "±c*+(G₃₁₂±a*±b*)";p "±a*-(G±c*±b*)";
                    p "±b*+(G±b*±c*)"] in
      let check_table structure expected =
        let r=get (evaluate ~structure ~premises ~goal:gift ()) in
        check (r.premises_hold=expected && List.hd expected=r.goal_holds) "truth table" in
      check_table model [true;true;true;false];
      check_table {model with tuples=[]} [false;false;true;false];
      check_table {model with owners=[("a",true),1;("b",true),1;("c",true),2];
                              tuples=[("G",3),[1;1;2]]} [true;true;true;true]);
  test "quantifier order, case A and predicate negation" (fun () ->
      let all=p "±s*+(R-A+B)" in
      let premises=[all;p "±s*-(R-A+B)";p "+B+B";p "+B+(R₃₁₂±s*-A)"] in
      let rows members tuples =
        let structure={size=2;owners=[("s",true),0];members;tuples} in
        (get (evaluate ~structure ~premises ~goal:all ())).premises_hold in
      check (rows [] []=[true;false;false;false]) "empty A";
      let members=List.concat_map (fun s -> [(s,false),0;(s,false),1]) ["A";"B"] in
      check (rows members [("R",3),[0;0;0];("R",3),[0;1;1]]=[true;false;true;false])
        "shared B");
  test "the same world interprets self, a shared object and an ordinary edge" (fun () ->
      let open Tfl.Scoped in
      let structure={size=2;owners=[("a",true),0];members=[("Book",false),1];
         tuples=[("C",2),[0;1];("K",2),[0;1];("S",2),[0;0]]} in
      let premises=[Self {binder="s";body="±a*+(S±s')"};
         Shared {binder="x";target="+Book";body="±a*+(+(C±x')+(K±x'))"}] in
      let r=get (evaluate ~structure ~premises ~goal:(p "+Book+(C₂₁±a*)") ()) in
      check (r.goal_holds && r.premises_hold=[true;true]) "different structures");
  test "validate every supplied coordinate and exact owner coverage" (fun () ->
      let reject structure =
        match evaluate ~structure ~premises:[] ~goal:gift () with
        | Error {kind=Outside_fragment;_} -> () | _ -> failwith "invalid structure" in
      List.iter reject [empty;{model with owners=List.tl model.owners};
        {model with owners=model.owners@model.owners};{model with size=2};
        {model with tuples=model.tuples@model.tuples};{model with tuples=[("G",3),[0;1]]};
        {model with tuples=[("G",2),[0;1]]};{model with tuples=[("G",3),[0;0;3]]};
        {model with members=[("X",false),0]}];
      let r=get (evaluate ~structure:empty ~premises:[p "-A+B"] ~goal:(p "+A+B") ()) in
      check (r.premises_hold=[true] && not r.goal_holds) "empty domain");
  test "work refused before a complete high-arity scan, then recovered" (fun () ->
      let structure={empty with size=8;
         members=List.init 8 (fun i -> ("X",false),i)} in
      (match evaluate ~limit:500 ~structure ~premises:[] ~goal:(p "+X+(R+X+X+X+X+X)") () with
      | Error {kind=Resource_limit;_} -> () | _ -> failwith "work cap");
      check (get (evaluate ~structure ~premises:[] ~goal:(p "+X+X") ())).goal_holds "recovery");
  test "long coordinates and repeated lookups share the evaluation budget" (fun () ->
      let check_cost make =
        let trial n =
          let structure,goal=make (String.make n 'R') in
          evaluate ~limit:20000 ~structure ~premises:[] ~goal:(p goal) () in
        (match trial 1024 with
         | Error {kind=Resource_limit;_} -> () | _ -> failwith "uncharged symbol");
        check (get (trial 1)).goal_holds "short name after refusal" in
      let full=List.init 8 (fun i -> ("A",false),i) in
      let carrier={empty with size=8;members=full} in
      check_cost (fun name ->
          {carrier with owners=[(name,true),7];tuples=[("R",3),[7;7;7]]},
          "+A+(R+A±"^name^"*)");
      check_cost (fun name ->
          {carrier with members=((name,false),7)::full;tuples=[("R",3),[7;7;7]]},
          "+A+(R+A+"^name^")");
      check_cost (fun name ->
          {carrier with tuples=[(name,3),[7;7;7]]},"+A+("^name^"+A+A)");
      check_cost (fun name ->
          {carrier with tuples=[(name,2),[7;7]]},"+A+("^name^"+A)"));
  test "reader acceptance census over 256 independently assigned choices" (fun () ->
      let open Tfl.Scoped in
      let rule=Each {binder="r";guard="+Reader-Staff";
        effect=Same {binder="b";target="+Book";body="±r'+(+(C±b')+(K±b'))"}} in
      let weak=p "-(+Reader-Staff)+(+(C+Book)+(K+Book))" in
      let goal=Shared {binder="b";target="+Book";body="±Ada*+(+(K±b')+(C±b'))"} in
      let accepted=ref 0 and separate=ref 0 in
      for code=0 to 255 do
        let bits i=code lsr (2*i) land 3 in
        let tuples=ref [] in
        for i=0 to 3 do for book=0 to 1 do
          if bits i land (1 lsl book)<>0 then
            let verb=if i mod 2=0 then "C" else "K" in
            tuples:=((verb,2),[i/2;book+2]):: !tuples
        done done;
        let structure={size=4;owners=[("Ada",true),0];tuples= !tuples;
          members=[("Reader",false),0;("Reader",false),1;("Book",false),2;("Book",false),3]} in
        let r=get (evaluate ~structure ~premises:[rule;weak] ~goal ()) in
        let ada=bits 0 land bits 1<>0 in
        let both=ada && bits 2 land bits 3<>0 in
        let independent=List.for_all (fun i -> bits i<>0) [0;1;2;3] in
        check (r.premises_hold=[both;independent] && r.goal_holds=ada) "witness identity";
        if both then incr accepted;
        if independent then incr separate
      done;
      check (!accepted=49 && !separate=81) "wrong census");
  finish "finite_structure"
