open Harness
open Tfl
open Answer_policy
open Counted_general
let ok=function Ok x->x | Error e->failwith e.Safe.message
let refused kind=function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"
let run premises goal =
  let r=ok (ask ~premises ~goal ()) in
  check (ok (verify ~premises ~goal r.certificate)) "replay";r
let expect v ps q=check (verdict (run ps q).certificate.answer=v) q
let two="+1T+(G+=2B+1S)"
let one="+1T+(G+1B+1S)"
let three="+1T+(G+3B+1S)"

(* No saturation algorithm here. For |B| above six each row's numbers
   of hits and misses can be clipped at three and padded back to six.
   To preserve two outer truth values keep up to three witnesses per
   comparison, including exceptional witnesses and excesses. A and B
   can be disjoint. Only the multiset of row sums then matters. *)
let quantities=[
  "+1",(fun hits _->hits>=1);"+2",(fun hits _->hits>=2);
  "+=0",(fun hits _->hits=0);"+=1",(fun hits _->hits=1);"+=2",(fun hits _->hits=2);
  "−0",(fun hits n->hits=n);"−1",(fun hits n->n-hits<=1)]
let populations =
  let all=ref [] in
  let rec choose books remaining start rows =
    all:=(books,rows):: !all;
    if remaining>0 then for i=start to books do choose books (remaining-1) i (i::rows) done in
  for n=0 to 6 do choose n 6 0 [] done;
  Array.of_list !all
let claims =
  List.concat_map (fun (sign,outer)->
      List.concat_map (fun (quantity,inner)->
          List.map (fun positive ->
              let text=sign^"A"^(if positive then "+" else "−")^"(R"^quantity^"B)" in
              let holds (n,rows) =
                let hits=List.length (List.filter (fun t->inner t n=positive) rows) in
                outer hits (List.length rows) in
              text,Array.map holds populations) [true;false]) quantities) quantities

let () =
  test "same language, different scopes of the answers" (fun () ->
      let premises=[two] in
      let compare goal general finite rule =
        expect general premises goal;
        let small=ok (Counted_finite.ask ~size:1 ~premises ~goal ()) in
        check (verdict small.answer=Conflict) "size one";
        let fixed=ok (Counted_finite.ask ~size:2 ~premises ~goal ()) in
        check (verdict fixed.answer=finite) "size two";
        let r=ok (Counted_rules.derive ~premises ~goal ()) in
        check ((r.certificate.outcome<>Counted_rules.Not_derived)=rule) "rule" in
      compare one Yes Yes true;
      compare three Open No false;
      expect Open [one] two;
      expect Yes ["+1A+(R+2B)"] "+1A+(R+1B)";
      expect Open ["+1A+(R+1B)"] "+1A+(R+2B)";
      expect Yes [one;two] one;
      expect Conflict [two;"+=0T+(G+=2B+1S)"] one;
      expect No ["−0T−(G+1B+1S)"] two;
      expect Open [] "+1A+(R+5B)";
      expect Open [] "+1A−(R−0B)");
  test "one class size across different prefixes" (fun () ->
      (* One gift proves S is nonempty even for a different teacher.
         Without that premise, giving to every S can hold vacuously. *)
      let everyone="+2T+(G+1B−0S)" and someone="+2T+(G+1B+1S)" in
      expect Yes [one;everyone] someone;
      expect Open [everyone] someone;
      expect Conflict [everyone;one;"+=1T+(G+1B+1S)"] three;
      expect Yes ["+1A+(R+1B)";"+2A+(R−0B)"] "+2A+(R+1B)");
  test "full row sums for both signs and exact counts" (fun () ->
      check (Array.length populations=3431 && List.length claims=98) "coverage";
      let total=ref 0 in
      List.iter (fun (p,ps)->List.iter (fun (q,qs)->
          let yes=ref false and no=ref false in
          Array.iteri (fun i holds->if holds then (if qs.(i) then yes else no):=true) ps;
          let expected=match !yes,!no with
            | true,true->Open | true,false->Yes | false,true->No | _->Conflict in
          let r=run [p] q in
          if verdict r.certificate.answer<>expected then failwith (p^" => "^q);
          incr total) claims) claims;
      Printf.printf "%d binary questions against %d populations\n%!" !total (Array.length populations));
  test "check actual witnesses, common widths and full proof layers" (fun () ->
      let premises=["+1A+(R+1B)"] and goal="+1A+(R+1B)" in
      let c=(run premises goal).certificate in
      let valid answer=ok (verify ~premises ~goal {c with answer}) in
      check (not (ok (verify ~premises ~goal:"+A+(R+B)" c))) "stale source";
      check (not (ok (verify ~premises ~goal {c with profile="counted-universe-0.1"}))) "profile";
      match c.answer with
      | Compared ({positive=Closed p;_} as a) ->
          let base tree=valid (Compared {a with base=tree}) in
          let bad tree=check (not (base tree)) "invalid model" in
          let yes=Members [Edge true] and no=Members [Edge false] in
          check (base (Members [no;yes])) "different valid tree";
          bad (Members [Members [];yes]);bad (Members [no]);bad (Edge true);
          bad (Members [yes;Edge true]);bad (Members [Members [yes]]);
          check (not (valid (Compared {a with positive=Model (Members [yes])}))) "wrong side";
          check (not (valid (Compared {a with negative=Model (Members [no])})))
            "model fails the question";
          check (not (valid (Inconsistent p))) "false conflict";
          check (not (valid (Inconsistent {layers=[]}))) "empty conflict";
          List.iteri (fun i _ ->
              let layers=List.filteri (fun j _->i<>j) p.layers in
              check (not (valid (Compared {a with positive=Closed {layers}}))) "missing level";
              let layers=List.mapi (fun j level->
                  if i=j then List.map (List.map (fun mask->mask lxor 1)) level else level)
                  p.layers in
              check (not (valid (Compared {a with positive=Closed {layers}}))) "changed masks")
            p.layers;
          let rec endless=yes::endless in
          refused Resource_limit (verify ~max_work:10_000 ~premises ~goal
              {c with answer=Compared {a with base=Members endless}})
      | _->failwith "missing refutation");
  test "both witness branches must also satisfy every premise" (fun () ->
      let goal="+2A+(R+1B)" in
      let one_book=Members [Edge true] and two_books=Members [Edge true;Edge true] in
      let ps=["+1A+(R+1B)";"+1A+(R+2B)"] in
      List.iter (fun premises ->
          let c=(run premises goal).certificate in
          match c.answer with
          | Compared a ->
              let accepts no yes =
                let answer=Compared {a with positive=Model (Members [no]);
                                            negative=Model (Members [yes;yes])} in
                ok (verify ~premises ~goal {c with answer}) in
              (* One row denies the question and two affirm it. Either
                 width satisfies the weaker premise, only two satisfy both. *)
              check (accepts two_books two_books) "alternate valid pair";
              check (not (accepts one_book two_books)) "denial lost a premise";
              check (not (accepts two_books one_book)) "affirmation lost a premise"
          | _ -> failwith "expected two witnesses")
        [ps;List.rev ps]);
  test "the same book has one student population across teachers" (fun () ->
      let premises=[one] and goal=one in
      let c=(run premises goal).certificate in
      match c.answer with
      | Compared a ->
          let accepts row =
            let base=Members [Members [Members [Edge true]];Members [Members row]] in
            ok (verify ~premises ~goal {c with answer=Compared {a with base}}) in
          check (accepts [Edge false]) "valid alternative";
          check (not (accepts [])) "missing student";
          check (not (accepts [Edge false;Edge false])) "extra student"
      | _ -> failwith "expected a consistent base");
  test "predicate negation on a three-place witness covers the entire object block" (fun () ->
      let premises=[] and goal="+1T−(G+1B+1S)" in
      let c=(run premises goal).certificate in
      let given=Members [Edge true] and missed=Members [Edge false] in
      let tree books=Members [Members books] in
      match c.answer with
      | Compared a ->
          let accepts yes no =
            let answer=Compared {a with positive=Model (tree no);negative=Model (tree yes)} in
            ok (verify ~premises ~goal {c with answer}) in
          (* No books suffices. One undelivered book alongside a gift does not. *)
          check (accepts [] [given;missed]) "empty object class";
          check (accepts [missed] [given]) "one book";
          check (not (accepts [given;missed] [given])) "negation moved inside";
          check (not (accepts [] [missed])) "wrong denial"
      | _ -> failwith "expected an open question");
  test "reject unsupported mixtures before consistency" (fun () ->
      List.iter (fun goal->refused Safe.Outside_fragment
          (ask ~premises:["+=0A+(R+B)";"+A+(R+B)"] ~goal ()))
        ["+A+(R₂₁+B)";"+A+(S+B)";"+A+(R+C)";"+A+B";"+A+(R+T*)";"+A+(R+(+B+C))"];
      List.iter (fun goal->refused Safe.Outside_fragment (ask ~premises:[] ~goal ()))
        ["+A+(R+A)";"±a*+(R+B)";"+1A+(R+2B^2)";"+A'+(R+B)";"+A+(R+2B′)"];
      refused Safe.Outside_fragment (ask ~premises:[two] ~goal:"+1T+(G₁₃₂+1S+2B)" ()));
  test "work, bit limits, retry and reversed role labels" (fun () ->
      let premises=[two] and goal=one in
      let r=run premises goal in
      Printf.printf "general two books: %d work, %d certificate bytes\n" r.work
        (Bytes.length (Marshal.to_bytes r.certificate []));
      refused Safe.Resource_limit (ask ~max_work:(r.work-1) ~premises ~goal ());
      check (ok (verify ~max_work:3500 ~premises ~goal r.certificate)) "standalone replay";
      refused Safe.Resource_limit (ask ~max_work:3500 ~premises ~goal ());
      refused Safe.Resource_limit (verify ~max_work:100 ~premises ~goal r.certificate);
      let repeated n=List.init n (fun _->two) in
      (* The question occupies the last source bit. *)
      expect Yes (repeated (Sys.int_size-3)) goal;
      refused Safe.Resource_limit (ask ~premises:(repeated (Sys.int_size-2)) ~goal ());
      refused Safe.Resource_limit (ask ~premises:(repeated 64) ~goal ());
      refused Safe.Resource_limit (ask ~max_work:20_000 ~premises:[]
                                       ~goal:"+1T+(R+1000000000000B)" ());
      check (r=ok (ask ~max_work:r.work ~premises ~goal ())) "retry";
      expect Yes ["+1T+(G₃₂₁+=2B+1S)"] "+1T+(G₃₂₁+1B+1S)");
  finish "counted general"
