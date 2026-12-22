open Harness
open Tfl
open Answer_policy
open Proportions
module E=Exact_counting
let ok=function Ok r -> r | Error e -> failwith e.Safe.message
let refused kind=function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"
let st quantity body={quantity;body}
let run system premises goal =
  let r=ok (Exact.ask ~system ~premises ~goal ()) in
  check (r.certificate.profile=profile system && r.certificate.domain=E.Finite) "reading";
  check (ok (Exact.verify ~system ~premises ~goal r.certificate)) "replay failed";
  r
let expect system expected premises goal =
  check (E.verdict (run system premises goal)=expected) "unexpected verdict"
let region classes size:Class_terms.region={classes;size}
let half strict=if strict then More_than (1,2) else At_least (1,2)
let halves p s=[st (half p) "+M+P";st (half s) "+M+S"]
let overlap=st Some_of "+(+M+P)+S"
let all=st Every "+A+B"
let majority=st (half true) "+A+B"
let witness=st Some_of "+A+A"
let peterson=Peterson {many=Some (1,3)}
let unspecified=Peterson {many=None}

let check_overlap system =
  List.iter (fun (p,s) ->
      let premises=halves p s and goal=overlap in
      let r=run system premises goal in
      check (E.verdict r=(if p || s then Yes else Open)) "inside M";
      let original=ok (ask ~system ~premises ~goal ()) in
      check (original.certificate.outcome=Not_derived) "rule boundary";
      match r.certificate.answer with
      | Compared ({positive=Model _;_} as a) ->
          let valid size =
            let positive=Model [region ["M";"P"] 1;region ["M";"S"] size] in
            ok (Exact.verify ~system ~premises ~goal
                  {r.certificate with answer=Compared {a with positive}}) in
          check (valid 1 && not (valid 2)) "disjoint halves"
      | Compared ({positive=Closed [states];_} as a) ->
          List.iteri (fun i _ ->
              let positive=Closed [List.filteri (fun j _ -> i<>j) states] in
              check (not (ok (Exact.verify ~system ~premises ~goal
                                {r.certificate with answer=Compared {a with positive}})))
                "missing state") states
      | _ -> failwith "wrong shape") [true,true;true,false;false,true;false,false]

(* Direct counts of A in B and outside B. For thresholds 0, 1/3, 1/2,
   2/3 and 1, sizes through five hit every threshold and every open
   interval between them (1/4, 2/5, 3/5, 3/4). An extra B outside A
   can satisfy import without changing the share. *)
let fractions =
  [Every,(fun p s -> p=s);Some_of,(fun p _ -> p>0);
   At_most (0,1),(fun p _ -> p=0);Fewer_than (1,1),(fun p s -> p<s)] @
  List.concat_map (fun (m,d) ->
      [At_least (m,d),(fun p s -> d*p>=m*s);
       More_than (m,d),(fun p s -> d*p>m*s);
       At_most (m,d),(fun p s -> d*p<=m*s);
       Fewer_than (m,d),(fun p s -> d*p<m*s)]) [1,3;1,2;2,3]

let census system quantities =
  let cases=List.concat_map (fun (q,f) ->
      [st q "+A+B",f;st q "+A−B",(fun p s -> f (s-p) s)]) quantities in
  let settled=ref 0 and total=ref 0 in
  List.iter (fun (p,assume) -> List.iter (fun (goal,test) ->
      let yes=ref false and no=ref false in
      for s=(if system=Szabolcsi then 0 else 1) to 5 do
        for part=0 to s do
          if assume part s then (if test part s then yes else no):=true
        done
      done;
      let expected=match !yes,!no with
        | true,true -> Open | true,false -> Yes | false,true -> No | _ -> Conflict in
      expect system expected [p] goal;
      incr total;
      match (ok (ask ~system ~premises:[p] ~goal ())).certificate.outcome with
      | Not_derived -> ()
      | Derived _ -> incr settled;check (not !no) "unsound rule"
      | Denied _ -> incr settled;check (not !yes) "unsound denial"
      | Conflict _ -> incr settled;check (expected=Conflict) "unsound conflict") cases) cases;
  Printf.printf "%s: %d decided, %d settled by rules\n" (profile system) !total !settled

let limits system =
  let premises=halves true true and goal=overlap in
  let t=Sys.time () in
  let r=ok (Exact.ask ~system ~premises ~goal ()) in
  Printf.printf "%s overlap: %d work, %d bytes, %.0f us\n" (profile system) r.work
    (Bytes.length (Marshal.to_bytes r.certificate [])) ((Sys.time ()-.t)*.1e6);
  refused Safe.Resource_limit (Exact.ask ~max_work:(r.work-1) ~system ~premises ~goal ());
  refused Safe.Resource_limit (Exact.verify ~max_work:1 ~system ~premises ~goal r.certificate);
  refused Safe.Outside_fragment (Exact.ask ~domain:E.Unrestricted ~system ~premises ~goal ());
  check (r=run system premises goal) "recovery"

let () =
  test "strict majorities inside M and disjoint halves" (fun () ->
      check_overlap Szabolcsi;
      match (run Szabolcsi (halves true true) overlap).certificate.answer with
      | Compared {positive=Closed [states];_} ->
          check (states=[[-1;-1;0];[-1;0;0];[0;-1;0]]) "worked proof"
      | _ -> failwith "missing proof");
  test "closed sets must also respect both coordinate bounds" (fun () ->
      let premises=halves true true and goal=overlap in
      let c=(run Szabolcsi premises goal).certificate in
      match c.answer with
      | Compared ({positive=Closed [states];_} as a) ->
          let accepts extra =
            let positive=Closed [List.sort compare (states @ extra)] in
            ok (Exact.verify ~system:Szabolcsi ~premises ~goal
                  {c with answer=Compared {a with positive}}) in
          (* On the first coordinate the bound is max(1,2). Both
             extensions stay closed, but only the first is in range. *)
          let edge=[[-2;-1;0];[-2;0;0]] in
          check (accepts edge) "rejected valid extra states at the bound";
          check (not (accepts ([-3;-1;0]::edge))) "accepted a state past the bound";
          (* The last row of the reduced inequalities is zero in
             every region. Copies at +1 lead back to the original set,
             copies at -1 stay in the copy. Both unions are closed. *)
          List.iter (fun z ->
              let copy=List.map (function
                  | [x;y;0] -> [x;y;z]
                  | _ -> failwith "expected a zero final coordinate") states in
              check (not (accepts copy)) "accepted a closed set outside the state bounds")
            [-1;1]
      | _ -> failwith "expected refutation");
  test "empty class and zero denominator are different" (fun () ->
      expect Szabolcsi Open [all] majority;
      expect Szabolcsi Yes [all;witness] majority;
      expect Szabolcsi Yes [all] (st (half false) "+A+B");
      let empty=st Every "+A−A" in
      expect Szabolcsi No [empty] majority;
      expect Szabolcsi Yes [empty] (st (At_most (1,2)) "+A+B");
      expect Szabolcsi No [empty] (st (Fewer_than (1,2)) "+A+B");
      List.iter (fun q -> refused Safe.Outside_fragment
          (Exact.ask ~system:Szabolcsi ~premises:[st q "+A+B"] ~goal:all ()))
        [At_least (1,0);At_most (0,0);More_than (0,0);Fewer_than (1,0);Most;Many]);
  test "direct replay of a near-boundary share beyond machine products" (fun () ->
      let system=Szabolcsi and premises=[] in
      let goal=st (More_than (333_333_333,1_000_000_000)) "+A+B" in
      let c=(run system premises goal).certificate in
      match c.answer with
      | Compared a ->
          let verify ?(whole=1_000_000_000_000) part =
            let negative=Model [region ["A";"B"] part;region ["A"] (whole-part)] in
            ok (Exact.verify ~system ~premises ~goal {c with answer=Compared {a with negative}}) in
          check (not (verify 333_333_333_000) && verify 333_333_333_001) "rounding";
          (* Exactly one cross product would overflow a signed OCaml
             integer, reversing the comparison in each direction. *)
          check (verify ~whole:10_000_000_000 5_000_000_000) "lost a true half";
          check (not (verify ~whole:16_000_000_000 1_000_000_000)) "false sixteenth"
      | _ -> failwith "empty base impossible");
  test "all one-premise fixed fractions of one class" (fun () -> census Szabolcsi fractions);
  test "fractional work limit and recovery" (fun () -> limits Szabolcsi);
  test "Peterson overlap with required instances" (fun () ->
      check_overlap peterson;
      expect unspecified Yes [all] majority;
      expect unspecified Yes [all] (st Most "+A+B");
      expect peterson Conflict [st Every "+A−A"] majority;
      expect peterson No [st Every "+A−B"] (st Some_of "+A+B");
      let q=st Some_of "+(+A−B)+A" in
      expect Szabolcsi No [all] q;
      expect peterson Conflict [all] q);
  test "only outer signs are removed from imported terms" (fun () ->
      let base goal model =
        let c=(run peterson [] goal).certificate in
        match c.answer with
        | Inconsistent _ -> failwith "consistent question"
        | Compared a ->
            ok (Exact.verify ~system:peterson ~premises:[] ~goal
                  {c with answer=Compared {a with base=model}}) in
      let a=[region ["A"] 1] and ab=[region ["A";"B"] 1] in
      let negative=st Every "+A−B" and inside=st Every "+A+(+A−B)" in
      check (not (base negative a) && base negative ab) "B must exist";
      check (base inside a && not (base inside ab)) "A outside B must exist";
      let c=(run peterson [all;all] (st Some_of "+A−B")).certificate in
      match c.answer with
      | Compared {negative=Closed [states];_} ->
          (* Two premises, two distinct imported terms and the question. *)
          check (List.for_all (fun s -> List.length s=5) states) "duplicate import"
      | _ -> failwith "missing refutation");
  test "all three context words use the supplied numerator" (fun () ->
      let two_fifths=Peterson {many=Some (2,5)} in
      let at share word expected =
        let premises=[st (At_least share) "+A+B";st (At_most share) "+A+B"] in
        let r=run two_fifths premises (st word "+A+B") in
        check (r.certificate.many=Some (2,5)) "lost the supplied numerator";
        check (E.verdict r=expected) "wrong threshold for two fifths" in
      at (1,3) Many No; at (2,5) Many Yes;
      at (1,3) Few Yes; at (2,5) Few No;
      at (3,5) Almost_all No; at (2,3) Almost_all Yes);
  test "many includes the boundary, few lies below it" (fun () ->
      let goal=st Many "+A+B" and few=st Few "+A+B" in
      expect peterson Yes [st (At_least (1,3)) "+A+B"] goal;
      expect peterson No [st (At_most (3,10)) "+A+B"] goal;
      expect peterson No [goal] few;
      expect peterson Yes [st (Fewer_than (1,3)) "+A+B"] few;
      let c=(run peterson [] goal).certificate in
      match c.answer with
      | Compared a ->
          let model p=Model [region ["A";"B"] p;region ["A"] (30-p)] in
          let valid yes no =
            let answer=Compared {a with positive=model no;negative=model yes} in
            ok (Exact.verify ~system:peterson ~premises:[] ~goal {c with answer}) in
          check (valid 10 9 && not (valid 9 9) && not (valid 10 10)) "one member"
      | _ -> failwith "many needs both models");
  test "Peterson context is explicit and bound to the evidence" (fun () ->
      let c=(run peterson [all] majority).certificate in
      let valid system cert=ok (Exact.verify ~system ~premises:[all] ~goal:majority cert) in
      check (c.many=Some (1,3) && not (valid peterson {c with many=None})) "context";
      List.iter (fun system -> check (not (valid system c)) "different reading")
        [Szabolcsi;unspecified;Peterson {many=Some (2,6)};Peterson {many=Some (1,4)}];
      List.iter (fun q ->
          let goal=st q "+A+B" in
          refused Safe.Outside_fragment (Exact.ask ~system:unspecified ~premises:[all] ~goal ());
          refused Safe.Outside_fragment (Exact.ask ~system:unspecified ~premises:[goal] ~goal:all ()))
        [Many;Almost_all;Few];
      List.iter (fun q ->
          refused Safe.Outside_fragment (Exact.ask ~system:(Peterson {many=Some q})
                                           ~premises:[] ~goal:all ())) [0,1;1,2;2,3;1,0];
      refused Safe.Outside_fragment (Exact.ask ~system:peterson ~premises:[all]
                                       ~goal:(st (More_than (1,0)) "+A+B") ()));
  test "Peterson fractions and words compared to direct counts" (fun () ->
      census peterson (fractions @ [
          Most,(fun p s -> 2*p>s);Many,(fun p s -> 3*p>=s);
          Almost_all,(fun p s -> 3*p>2*s);Few,(fun p s -> 3*p<s)]));
  test "Peterson work limit and recovery" (fun () -> limits peterson);
  finish "exact shares"
