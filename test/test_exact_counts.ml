open Harness
open Tfl
open Answer_policy
open Numerical
module E = Exact_counting

let ok = function Ok v -> v | Error e -> failwith e.Safe.message
let refused kind = function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith ("wrong refusal: "^e.message)
  | Ok _ -> failwith "expected refusal"
let run premises goal =
  let r=ok (Exact.ask ~premises ~goal ()) in
  check (ok (Exact.verify ~premises ~goal r.certificate)) "replay";
  check (r.certificate.domain=E.Unrestricted && r.certificate.profile=profile) "reading";
  r
let expect v premises goal = check (E.verdict (run premises goal)=v) "wrong verdict"
let region classes size : region={classes;size}
let upper n=count n "−A−B"
let lower n=count n "+A+B"
let eq n=exactly n "+A+B"
let exceptions=[count 2 "−A+B";count 3 "−A+D"]
let bound n=count n "−A+(+B+D)"
let singletons=[exactly 1 "+A+A";exactly 1 "+B+B"]
let xor n=exactly n "+(−(+A+B))+(−(−A−B))"

let () =
  test "sharp intersection bound and the rule boundary" (fun () ->
      expect Yes exceptions (bound 5);
      expect Open exceptions (bound 4);
      check ((ok (ask ~premises:exceptions ~goal:(bound 5) ())).certificate.outcome=Not_derived)
        "rule result changed";
      let r=run exceptions (bound 4) in
      match r.certificate.answer with
      | Compared {positive=Model model;_} ->
          let e=ok (evaluate ~model ~premises:exceptions ~goal:(bound 4) ()) in
          check (e.premises_hold=[true;true] && not e.goal_holds) "countermodel"
      | _ -> failwith "no countermodel");
  test "integer sizes rule out half-members" (fun () ->
      expect No singletons (xor 1);
      expect Open singletons (xor 0);
      expect Open singletons (xor 2);
      expect Conflict (xor 1::singletons) (eq 0));
  test "both sides of exact denial, zero, and inconsistency" (fun () ->
      expect Open [lower 2] (eq 2); expect Open [upper 2] (eq 2);
      expect Yes [lower 2;upper 2] (eq 2); expect No [lower 3] (eq 2);
      expect Conflict [lower 3;upper 2] (eq 2);
      expect Yes [upper 0] (eq 0); expect No [lower 1] (eq 0);
      expect Yes [count ~denied:true 1 "−A−B"] (lower 2);
      expect No [eq 1] (count ~denied:true 1 "+A+B"));
  test "outside all classes and values above the input maximum" (fun () ->
      let out=exactly 3 "+(−A)−B" in
      let r=run [out] out in
      (match r.certificate.answer with
       | Compared {base=[{classes=[];size=3}];_} -> ()
       | _ -> failwith "lost all-false pattern");
      let big=count ~denied:true max_value "−A−B" in
      expect No [big] (upper max_value);
      expect Yes [eq max_value] (upper max_value);
      expect Open [] (eq max_value);
      refused Safe.Resource_limit (Exact.ask ~premises:[] ~goal:(eq (max_value+1)) ()));
  test "disjoint classes require simultaneous bits and large counts" (fun () ->
      (* Three occupied regions must all be odd. A shared omission in
         search and replay could otherwise certify a false conflict. *)
      let disjoint=[eq 0;exactly 0 "+A+C";exactly 0 "+B+C"] in
      let premises=singletons @ (exactly 1 "+C+C" :: disjoint) in
      let universe="+(−(+A−A))+(−(+A−A))" in
      expect Yes premises (count 3 universe);
      expect Open premises (count 4 universe);
      (* Neither a single region nor one bit per size can satisfy this. *)
      let large=[exactly max_value "+A+A";exactly 1 "+B+B";eq 0] in
      expect Yes large (count 1 "+B−A"));
  test "validate even irrelevant inputs" (fun () ->
      List.iter (fun s -> refused Safe.Outside_fragment
          (Exact.ask ~premises:[lower 3;upper 2;count 1 s] ~goal:(eq 1) ()))
        ["+A+a*";"+A^1+B";"+A+(R+B)";"+A'+B"];
      refused Safe.Outside_fragment (Exact.ask ~premises:[] ~goal:(lower 0) ()));
  test "source binding and both required denial branches" (fun () ->
      let premises=[eq 2] and goal=eq 2 in
      let c=(run premises goal).certificate in
      let verify=Exact.verify ~premises ~goal in
      let reject x=check (not (ok (verify x))) "forgery accepted" in
      reject {c with procedure="rules"}; reject {c with profile="szabolcsi-counts-0.1"};
      reject {c with domain=E.Finite}; reject {c with goal={c.goal with id=1}};
      reject {c with premises=[]};
      reject {c with answer=Inconsistent []};
      reject {c with answer=Inconsistent [[]]};
      check_sources (fun ~premises ~goal -> Exact.verify ~premises ~goal c)
        ~original:goal ~respelled:(exactly 2 "+B+A");
      match c.answer with
      | Compared ({positive=Closed [l;u];_} as a) ->
          List.iter (fun proof -> reject {c with answer=Compared {a with positive=Closed proof}})
            [[l];[u];[u;l];[l;u;l];[]];
          reject {c with answer=Inconsistent [l]};
          reject {c with answer=Compared {a with negative=Closed [l;u]}}
      | _ -> failwith "missing exact branches");
  test "incomplete, accepting, unordered and oversized refutations" (fun () ->
      let premises=exceptions and goal=bound 5 in
      let c=(run premises goal).certificate in
      match c.answer with
      | Compared ({positive=Closed [(head::tail as states)];_} as a) ->
          check (List.length states=12) "residual state count";
          let verify ?max_work proof =
            Exact.verify ?max_work ~premises ~goal
              {c with answer=Compared {a with positive=Closed [proof]}} in
          let reject xs=check (not (ok (verify xs))) "invalid state set" in
          List.iteri (fun i _ -> reject (List.filteri (fun j _ -> i<>j) states)) states;
          List.iter reject [head::states;List.rev states;[];[]::tail;[-1]::tail;
                            [min_int;0;0]::tail;List.sort compare ([0;0;0]::states)];
          let rec long=0::long in reject (long::tail);
          (* This budget covers parsing and the base model. Checking all
             transitions needs more than just rejecting a missing state. *)
          let rec threshold lo hi =
            if hi-lo=1 then hi else
            let n=(lo+hi)/2 in
            match verify ~max_work:n states with
            | Error {kind=Safe.Resource_limit;_} -> threshold n hi
            | Ok true -> threshold lo n
            | _ -> failwith "unexpected replay result" in
          let needed=threshold 0 100_000 in
          refused Safe.Resource_limit (verify ~max_work:(needed-1) states);
          check (not (ok (verify ~max_work:(needed-1) []))) "missing states";
          check (ok (verify ~max_work:needed states)) "tight replay";
          check (ok (verify states)) "replay after limit"
      | _ -> failwith "expected one closure");
  test "models are checked directly, including duplicates and polarity" (fun () ->
      let premises=[lower 1] and goal=eq 1 in
      let c=(run premises goal).certificate in
      match c.answer with
      | Compared a ->
          let verify ?(base=a.base) ?(positive=a.positive) ?(negative=a.negative) () =
            Exact.verify ~premises ~goal {c with answer=Compared {base;positive;negative}} in
          let ab n=region ["A";"B"] n in
          List.iter (fun base -> check (not (ok (verify ~base ()))) "bad base")
            [[];[ab 0];[ab (-1)];[ab 1;region ["B";"A"] 1];[region ["A";"A";"B"] 1];
             [region ["Z";"A";"B"] 1];[region ["A"] 1]];
          check (not (ok (verify ~positive:(Model [ab 1]) ()))) "wrong denial";
          check (not (ok (verify ~negative:(Model [ab 2]) ()))) "wrong question";
          check (ok (verify ~positive:(Model [ab 3]) ())) "alternative model";
          check (ok (verify ~base:[ab max_int] ())) "largest possible region";
          check (ok (verify ~base:[ab (max_int-1);region [] 1] ())) "largest total";
          refused Safe.Resource_limit (verify ~base:[ab max_int;region [] 1] ())
      | _ -> failwith "wrong shape");
  test "whole request budget, expansion refusal and recovery" (fun () ->
      let premises=exceptions and goal=bound 5 in
      let r=run premises goal in
      (* Four thousand units cover replay alone, or search alone.
         Giving the automatic replay fresh fuel would let both finish. *)
      check (ok (Exact.verify ~max_work:4000 ~premises ~goal r.certificate)) "separate replay";
      refused Safe.Resource_limit (Exact.ask ~max_work:4000 ~premises ~goal ());
      refused Safe.Resource_limit (Exact.ask ~max_work:(r.work-1) ~premises ~goal ());
      let again=ok (Exact.ask ~max_work:r.work ~premises ~goal ()) in
      check (again=r) "work is deterministic";
      let many=List.init 80 (fun i -> count 1 (Printf.sprintf "+A%d+B" i)) in
      refused Safe.Resource_limit (Exact.ask ~premises:many ~goal ());
      expect Yes premises goal);
  test "charge for repeated names in a supplied model" (fun () ->
      let name=String.make 2048 'Z' in
      let premises=[] and goal=count 1 ("+(+A+B+C+D+E+F+G)+"^name) in
      let c=(run premises goal).certificate in
      let verify ?max_work cert=Exact.verify ?max_work ~premises ~goal cert in
      match c.answer with
      | Compared a ->
          let base=List.init 128 (fun mask ->
              let parts=List.filteri (fun i _ -> mask land (1 lsl i)<>0)
                  ["A";"B";"C";"D";"E";"F";"G"] in
              region (name::parts) 1) in
          let large={c with answer=Compared {a with base}} in
          check (ok (verify ~max_work:100_000 c)) "small model";
          refused Safe.Resource_limit (verify ~max_work:100_000 large);
          check (ok (verify large)) "valid alternative model"
      | _ -> failwith "expected a consistent question");
  test "charge for reading and comparing wide proof states" (fun () ->
      (* Empty A and a positive minimum on A outside A. The last
         coordinate halves toward -1. All the other coordinates stay
         zero, so every comparison can traverse the entire vector. *)
      let width=128 and n=2350 in
      let premises=List.init (width-1) (fun _ -> count 0 "−A−A") @ [count n "+A−A"] in
      let goal=lower 1 in
      let c=(run premises goal).certificate in
      let states=List.init n (fun i ->
          List.init width (fun j -> if j=width-1 then i-n else 0)) in
      (* The full interval is closed too, but exceeds the default
         budget. The short reachable proof still fits on retry. *)
      let verify=Exact.verify ~premises ~goal in
      refused Safe.Resource_limit (verify {c with answer=Inconsistent [states]});
      check (ok (verify c)) "short proof after limit")

(* Every Boolean class on two atoms, as the intersection of the
   complements of the excluded cells. At three or more members a cell
   can be truncated to three without changing a comparison with 0..2. *)
let subset mask =
  let cells=["(−A−B)";"(+A−B)";"(−A+B)";"(+A+B)"] in
  let absent=List.filteri (fun i _ -> mask land (1 lsl i)=0) cells in
  match absent with
  | [] -> "(−(+A−A))"
  | _ -> "("^String.concat "" (List.map (fun t -> "−"^t) absent)^")"

let claims =
  List.concat_map (fun mask ->
      let t=subset mask in
      let pos="+"^t^"+"^t and neg="−"^t^"−"^t in
      let claim s pred =
        s,Array.init 256 (fun model ->
            let total=ref 0 in
            for i=0 to 3 do
              if mask land (1 lsl i)<>0 then total:= !total+((model lsr (2*i)) land 3)
            done;
            pred !total) in
      List.init 2 (fun i -> claim (count (i+1) pos) (fun x -> x>=i+1)) @
      List.init 3 (fun i -> claim (count i neg) (fun x -> x<=i)) @
      List.init 3 (fun i -> claim (exactly i pos) (fun x -> x=i)))
    (List.init 16 Fun.id)

let () =
  test "all 16384 one-premise questions on two atoms" (fun () ->
      let yes=ref 0 and no=ref 0 and both=ref 0 and conflicts=ref 0 and settled=ref 0 in
      List.iter (fun (premise,p) -> List.iter (fun (goal,q) ->
          let holds=ref false and fails=ref false in
          Array.iteri (fun i v -> if v then (if q.(i) then holds else fails):=true) p;
          let expected=match !holds,!fails with
            | true,false -> incr yes;Yes | false,true -> incr no;No
            | true,true -> incr both;Open | false,false -> incr conflicts;Conflict in
          expect expected [premise] goal;
          let rule=ok (ask ~premises:[premise] ~goal ()) in
          match rule.certificate.outcome with
          | Not_derived -> ()
          | Derived _ -> incr settled; check (not !fails) "invalid derived"
          | Denied _ -> incr settled; check (not !holds) "invalid denied"
          | Conflict _ -> incr settled; check (expected=Conflict) "invalid conflict") claims) claims;
      check ((!yes,!no,!both,!conflicts)=(1826,2056,11990,512)) "reference totals";
      Printf.printf "16384 decided, %d settled by the rules\n" !settled);
  List.iter (fun (label,ps,q) ->
      let t=Sys.time () in
      let r=ok (Exact.ask ~premises:ps ~goal:q ()) in
      Printf.printf "%s: %d work, %d certificate bytes, %.0f us\n"
        label r.work (Bytes.length (Marshal.to_bytes r.certificate [])) ((Sys.time ()-.t)*.1e6))
    ["bound 5",exceptions,bound 5;"bound 4",exceptions,bound 4;"parity",singletons,xor 1];
  finish "exact Murphree"
