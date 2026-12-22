open Harness
open Tfl
open Counted_rules
let ok=function Ok x->x | Error e->failwith e.Safe.message
let limit=function Error {Safe.kind=Resource_limit;_}->() | _->failwith "work limit"
let run premises goal =
  let r=ok (derive ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r.certificate)) "replay";
  r
let derived ps q=match (run ps q).certificate.outcome with
  | Derived _ -> true | _ -> false
let teachers=["−3T+(G+4B−5S)";"−2T+U";"−0B+E";"−7S+I";"+50S+S";"+10T+T"]
let result="+5U+(G+4E+38I)"
let () =
  test "Murphree page 360, every substitution and its source" (fun () ->
      let r=run teachers result in
      let c=r.certificate in
      let check_proof ps q cert=ok (verify ~premises:ps ~goal:q cert) in
      let reject outcome=check (not (check_proof teachers result {c with outcome})) "forgery" in
      match c.outcome with
      | Derived {first=1;steps} ->
          check (List.map (fun l -> l.number,l.parent,l.role,l.rule,l.conclusion) steps=[
              7,1,1,Population 6,"+7T+(G+4B−5S)";
              8,7,3,Population 5,"+7T+(G+4B+45S)";
              9,8,1,Transfer 2,"+5U+(G+4B+45S)";
              10,9,2,Transfer 3,"+5U+(G+4E+45S)";
              11,10,3,Transfer 4,result]) "proof differs";
          reject Not_derived;
          List.iteri (fun i line ->
              List.iter (fun change ->
                  let steps=List.mapi (fun j s->if j=i then change else s) steps in
                  reject (Derived {first=1;steps}))
                [{line with parent=0};{line with role=2+line.role};
                 {line with conclusion="+6U+(G+4E+38I)"};{line with rule=Transfer 1}]) steps;
          List.iter (fun q->check (not (derived teachers q)) q)
            ["+6U+(G+4E+38I)";"+5U+(G+5E+38I)";"+5U+(G+4E+39I)";
             "+5U+(G₁₃₂+38I+4E)"];
          check (derived ("−3T+(G₁₃₂−5S+4B)"::List.tl teachers) "+5U+(G₁₃₂+38I+4E)")
            "same proof under the other fixed order";
          Printf.printf "teachers: %d work, %d certificate bytes\n" r.work
            (Bytes.length (Marshal.to_bytes c []))
      | _->failwith "missing source proof");
  test "more than eighteen with six exceptions, exact side premise" (fun () ->
      let ps=["−3A+(H+19C)";"−8F+A";"+=6C−L"] in
      check (derived ps "−11F+(H+13L)") "corrected Table 4";
      check (not (derived ps "−11F+(H+14L)")) "lost exceptions";
      check (not (derived ps "+11F+(H+13L)")) "lost universal";
      check (not (derived ["−3A+(H+19C)";"−8F+A";"+=6C+L"] "−11F+(H+13L)"))
        "wrong side of C");
  test "countermodels to changing scope or weakening under equality" (fun () ->
      let premises=["+=1T+(R+2B)"] and goal="+=1T+(R+1B)" in
      let structure:Finite_structure.t={size=2;owners=[];
        members=[("T",false),0;("T",false),1;("B",false),0;("B",false),1];
        tuples=[("R",2),[0;0];("R",2),[0;1];("R",2),[1;1]]} in
      let e=ok (Counted_finite.evaluate ~structure ~premises ~goal ()) in
      check (e.premises_hold=[true] && not e.goal_holds && not (derived premises goal))
        "exact prefix not monotone";
      check (derived premises "+1T+(R+1B)") "after weakening the prefix";
      check (not (derived ["+1T−(R+2B)"] "+1T−(R+1B)")) "predicate sign";
      check (not (derived ["+1T+(G₁₃₂−0S+1B)"] "+1T+(G+1B−0S)")) "permutation";
      check (not (derived ["+1T+(R+2B)";"−2B+E"] "+1T+(R+1E)")) "nonpositive residual");
  test "all small local counts and arbitrary suffix truth sets" (fun () ->
      (* Fix an arbitrary prefix. X, Y and the people satisfying the
         suffix can be any three subsets of a three-point universe. *)
      let size x=List.fold_left (fun n i->n+((x lsr i) land 1)) 0 [0;1;2] in
      let tests=ref 0 and checks=ref 0 in
      let establish ps q valid =
        check (derived ps q) q;incr tests;
        for x=0 to 7 do for y=0 to 7 do for t=0 to 7 do
          if not (valid x y t) then failwith q;
          incr checks
        done done done in
      let minimum n x="+1A+(R+"^string_of_int n^x^")" in
      let all n x="+1A+(R−"^string_of_int n^x^")" in
      let outside x y=size (x land (lnot y)) in
      for n=1 to 3 do
        establish ["+1A+(R+="^string_of_int n^"X)"] (minimum n "X")
          (fun x _ t->size (x land t)<>n || size (x land t)>=n);
        for k=0 to n-1 do
          if k>0 then establish [minimum n "X"] (minimum k "X")
              (fun x _ t->size (x land t)<n || size (x land t)>=k);
          establish [all k "X";"+"^string_of_int n^"X+X"] (minimum (n-k) "X")
            (fun x _ t->outside x t>k || size x<n || size (x land t)>=n-k);
          establish [minimum n "X";"−"^string_of_int k^"X+Y"] (minimum (n-k) "Y")
            (fun x y t->size (x land t)<n || outside x y>k || size (y land t)>=n-k);
          establish [all k "X";"−"^string_of_int (n-k)^"Y+X"] (all n "Y")
            (fun x y t->outside x t>k || outside y x>n-k || outside y t<=n);
          establish [all k "X"] (all n "X") (fun x _ t->outside x t>k || outside x t<=n)
        done
      done;
      Printf.printf "%d transformations, %d point-set checks\n" !tests !checks);
  test "partial derivations stay separate from semantics, refusal and recovery" (fun () ->
      let p=["+1T+(G+1B−0S)"] and q="+1T+(G₁₃₂−0S+1B)" in
      check (not (derived p q)) "unlicensed scope exchange";
      check (Answer_policy.verdict (ok (Counted_finite.ask ~size:2 ~premises:p ~goal:q ())).answer=Yes)
        "semantically true at two";
      let r=run teachers result in
      limit (derive ~max_work:(r.work-1) ~premises:teachers ~goal:result ());
      limit (verify ~max_work:1 ~premises:teachers ~goal:result r.certificate);
      check (run teachers result=r) "retry");
  finish "counted rules"
