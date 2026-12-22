open Harness
open Tfl
open Answer_policy
open Szabolcsi
module E=Exact_counting

let ok=function Ok r -> r | Error e -> failwith e.Safe.message
let refused kind=function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"
let run premises goal =
  let r=ok (Exact.ask ~premises ~goal ()) in
  check (r.certificate.profile=profile && r.certificate.domain=E.Finite) "wrong reading";
  check (ok (Exact.verify ~premises ~goal r.certificate)) "failed replay";
  r
let expect v ps q = check (E.verdict (run ps q)=v) "wrong exact verdict"
let q=quantified
let star n=q ~starred:true n
let larger=more "+A+A" "+B+B"
let inside=q 0 "−B+A"
let extra=q 0 "+A−B"

let () =
  test "proper subsets, ties and finite scope" (fun () ->
      expect Yes [inside;extra] larger;
      expect Open [inside] larger;
      expect No [inside;q 0 "−A+B"] larger;
      expect Yes [inside;q 0 "−A+B"] (more ~denied:true "+A+A" "+B+B");
      expect Conflict [inside;extra;more ~denied:true "+A+A" "+B+B"] extra;
      expect Yes [more "+S+P" "+M+P";q 1 "−S+M"] (q 0 "+S−M");
      expect No [] (more "+A+B" "+B+A");
      refused Safe.Outside_fragment
        (Exact.ask ~domain:E.Unrestricted ~premises:[inside;extra] ~goal:larger ()));
  test "plain, starred and exact counts keep different boundaries" (fun () ->
      let one=exactly 1 "+A+B" in
      expect No [one] (q 1 "+A+B"); expect Yes [one] (star 1 "+A+B");
      expect No [one] (star 1 "−A−B"); expect Yes [one] (q 1 "−A−B");
      expect Yes [q 0 "+A+B";q 1 "−A−B"] one;
      expect Yes [q Numerical.max_value "+A+A"] (q ~denied:true Numerical.max_value "−A−A");
      refused Safe.Outside_fragment (Exact.ask ~premises:[] ~goal:(star 0 "+A+A") ());
      refused Safe.Outside_fragment (Exact.ask ~premises:[] ~goal:(more "+A+A" "+B+b*") ()));
  test "bind both occurrences and refuse incomplete work" (fun () ->
      let goal=more "+A+A" "  +B+B" and premises=[inside;extra] in
      let r=run premises goal in
      let c=r.certificate in
      check ((Option.get c.goal.second_span).start_pos.column=3) "second span";
      let reject c=check (not (ok (Exact.verify ~premises ~goal c))) "forgery" in
      reject {c with goal={c.goal with second_span=None}};
      reject {c with domain=E.Unrestricted};
      check (not (ok (Exact.verify ~premises ~goal:larger c))) "right spelling";
      refused Safe.Outside_fragment (Exact.verify ~domain:E.Unrestricted ~premises ~goal c);
      refused Safe.Resource_limit (Exact.ask ~max_work:(r.work-1) ~premises ~goal ());
      check (run premises goal=r) "recovery")

(* The explicit universal bound makes enumeration complete. The four
   numbers are A only, B only, both, neither. *)
let models =
  let ms=ref [] in
  for a=0 to 2 do for b=0 to 2-a do for ab=0 to 2-a-b do for outside=0 to 2-a-b-ab do
    ms:=(a,b,ab,outside):: !ms
  done done done done;
  !ms
let universe=q 2 "−(−(+A−A))−(−(+A−A))"
let pairs=[
  "+A+A",(fun (a,_,ab,_) -> a+ab);
  "+B+B",(fun (_,b,ab,_) -> b+ab);
  "+A+B",(fun (_,_,ab,_) -> ab);
  "+A−B",(fun (a,_,_,_) -> a);
  "+B−A",(fun (_,b,_,_) -> b);
  "+(−A)−B",(fun (_,_,_,o) -> o)]
let cases=List.concat_map (fun (s,f) ->
    [q 1 s,(fun m -> f m>1); star 1 s,(fun m -> f m>=1);
     exactly 1 s,(fun m -> f m=1);q ~denied:true 0 s,(fun m -> f m=0)] @
    List.concat_map (fun (t,g) ->
        [more s t,(fun m -> f m>g m);
         more ~denied:true s t,(fun m -> f m<=g m)]) pairs) pairs

let () =
  test "all count and comparison pairs in domains through two" (fun () ->
      let settled=ref 0 in
      check (List.length models=15 && List.length cases=96) "coverage";
      List.iter (fun (p,holds) ->
          let worlds=List.filter holds models and premises=[universe;p] in
          List.iter (fun (goal,truth) ->
              let yes=List.exists truth worlds and no=List.exists (fun m -> not (truth m)) worlds in
              let expected=match yes,no with
                | true,true -> Open | false,false -> Conflict | true,false -> Yes | _ -> No in
              expect expected premises goal;
              match (ok (ask ~premises ~goal ())).certificate.outcome with
              | Numerical.Not_derived -> ()
              | Derived _ -> incr settled;check (not no) "rule derived"
              | Denied _ -> incr settled;check (not yes) "rule denied"
              | Conflict _ -> incr settled;check (worlds=[]) "rule conflict") cases) cases;
      Printf.printf "9216 decided, %d settled by the rules\n" !settled);
  let start=Sys.time () in
  let report=ok (Exact.ask ~premises:[inside;extra] ~goal:larger ()) in
  Printf.printf "proper subset: %d work, %d bytes, %.0f us\n" report.work
    (Bytes.length (Marshal.to_bytes report.certificate [])) ((Sys.time ()-.start)*.1e6);
  finish "exact Szabolcsi counts"
