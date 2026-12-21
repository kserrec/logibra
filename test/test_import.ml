open Harness
open Tfl.Existence
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function Error e when e.Tfl.Safe.kind=kind -> e
  | _ -> failwith "expected a refusal"
let policy=Language_adaptive
let with_import ?(subject=Inhabited) ?(predicate=Unspecified) ?(denied=false) body =
  Imported {subject_import=subject;predicate_import=predicate;body;denied}

(* One point for each occupied region SP, S outside P, P outside S,
   or neither. The bit tests here are independent of the tree evaluator. *)
let regions=List.init 16 Fun.id
let structure mask:Tfl.Finite_structure.t =
  let members=ref [] and size=ref 0 in
  List.iter (fun (bit,names) ->
      if mask land bit<>0 then (
        List.iter (fun name -> members:=((name,false),!size):: !members) names;
        incr size))
    [1,["S";"P"];2,["S"];4,["P"];8,[]];
  {size= !size;owners=[];members= !members;tuples=[]}

let forms,single =
  let result=ref [] in
  let commitments positive negative =
    [Unspecified,0,false; Inhabited,positive,true; Empty,positive,false;
     Complement_inhabited,negative,true; Complement_empty,negative,false] in
  let bodies=["−S+P",2,false; "−S−P",1,false; "+S+P",1,true; "+S−P",2,true;
              "−(−S)+P",8,false; "−(−S)−P",4,false;
              "+(−S)+P",4,true; "+(−S)−P",8,true] in
  List.iter (fun (subject,s,a) ->
      List.iter (fun (predicate,p,b) ->
          if subject<>Unspecified || predicate<>Unspecified then
            List.iter (fun (body,region,c) ->
                List.iter (fun denied ->
                    let claim=with_import ~subject ~predicate ~denied body in
                    let truth mask =
                      let has bits=mask land bits<>0 in
                      (has s=a && has p=b && has region=c)<>denied in
                    result:=(claim,truth):: !result) [false;true]) bodies)
        (commitments 5 10)) (commitments 3 12);
  List.partition (function
      | Imported f,_ -> f.subject_import<>Unspecified && f.predicate_import<>Unspecified
      | _ -> false) !result

let () =
  test "all two-sided and single commitments on all 16 occupancy models" (fun () ->
      let unique fs=List.length (List.sort_uniq compare (List.map fst fs)) in
      check (unique forms=256 && unique single=128) "formula count";
      let forms=forms @ single in
      List.iter (fun mask ->
          let r=ok (evaluate ~policy ~structure:(structure mask) ~premises:(List.map fst forms)
              ~goal:(Plain "−S+P") ()) in
          check (r.argument.profile="explicit-import-0.1" &&
                 r.premises_hold=List.map (fun (_,truth) -> truth mask) forms &&
                 r.goal_holds=(mask land 2=0)) (Printf.sprintf "regions %d" mask)) regions);
  test "deny the entire commitment, including when S is empty" (fun () ->
      let r=ok (evaluate ~policy ~structure:(structure 0)
          ~premises:[Plain "−S+P"; with_import "−S+P"; with_import ~denied:true "−S+P";
                     Plain "+S−P"; with_import ~subject:Empty "−S+P"]
          ~goal:(with_import ~subject:Unspecified ~predicate:Complement_empty "−S+P") ()) in
      check (r.premises_hold=[true;false;true;false;true] && r.goal_holds) "empty classes");
  test "no accidental policy mixture or inference from a spelling" (fun () ->
      List.iter (fun policy ->
          let e=refused Outside_fragment (compile ~policy ~premises:[Plain "−S+P"]
              ~goal:(with_import "  −S+P") ()) in
          check (e.where=Some "query" && (Option.get e.span).start_pos.column=3) "location")
        [Free; Model_adaptive ["S"]];
      List.iter (fun goal -> ignore (refused Outside_fragment (compile ~policy ~premises:[] ~goal ())))
        [with_import "±s*+P";with_import "−S+p*";with_import "±s*+(R±p*)";
         with_import ~subject:Unspecified "−S+P"]);
  let open Tfl.Answer_policy in
  let run premises goal =
    let r=ok (ask ~policy ~premises ~goal ()) in
    check (ok (verify ~policy ~premises ~goal r.certificate)) "replay";
    r in
  let expect premises goal result =
    check (verdict (run premises goal).certificate.answer=result) "wrong import verdict" in
  test "all 65536 ordered formula pairs agree with the 16-region-table valuations" (fun () ->
      let truths=List.mapi (fun i (f,test) ->
          let bits=List.fold_left (fun bits m -> if test m then bits lor (1 lsl m) else bits)
              0 regions in
          i,f,bits) forms in
      List.iter (fun (i,p,ps) ->
          List.iter (fun (j,q,qs) ->
              let wanted=if ps=0 then Conflict else if ps land qs=ps then Yes
                else if ps land qs=0 then No else Open in
              let r=ok (ask ~policy ~premises:[p] ~goal:q ()) in
              if verdict r.certificate.answer<>wanted then
                failwith (Printf.sprintf "forms %d and %d" i j)) truths) truths);
  test "one commitment on either side works as a premise and as a question" (fun () ->
      (* Each pair fixes one region to be occupied or empty. Together
         they determine all truth values, including on the empty carrier. *)
      List.iter (fun mask ->
          let choose (bit,yes,no)=Plain (if mask land bit=0 then no else yes) in
          let facts=List.map choose [1,"+S+P","−S−P";2,"+S−P","−S+P";
                                     4,"+(−S)+P","−(−S)−P";8,"+(−S)−P","−(−S)+P"] in
          List.iter (fun (claim,truth) ->
              let holds=truth mask in
              expect facts claim (if holds then Yes else No);
              expect (claim::facts) (List.hd facts) (if holds then Yes else Conflict))
            single) regions);
  test "bare, explicit and conditional readings give different judgments" (fun () ->
      let a=Plain "−S+P" and i=Plain "+S+P" and empty=Plain "−S−S" in
      let strong=with_import "−S+P" and weak=with_import ~denied:true "+S−P" in
      expect [a] i Open;
      expect [strong] i Yes;
      expect [empty] strong No;
      expect [empty] weak Yes;
      expect [empty] (Plain "+S−P") No;
      expect [empty;strong] i Conflict;
      expect [with_import ~denied:true "−S+P"] (Plain "+S−P") Open;
      expect [with_import ~denied:true "−S+P";Plain "+S+S"] (Plain "+S−P") Yes;
      expect [with_import ~denied:true "−S+P";a] empty Yes;
      expect [Plain "±a*−X"] (Plain "±a*+a*") Yes;
      expect [Plain "±a*+b*";Plain "±a*+(R±a*)"] (Plain "±b*+(R₂₁±a*)") Yes);
  test "the three subject-import squares retain both contradictory pairs and subalternation"
    (fun () ->
      let explicit s=with_import s and conditional opposite=with_import ~denied:true opposite in
      let a="−S+P" and e="−S−P" and i="+S+P" and o="+S−P" in
      List.iter (fun (a,e,i,o) ->
          List.iter (fun (x,y) -> expect [x] y No) [a,o;o,a;e,i;i,e;a,e;e,a];
          expect [a] i Yes; expect [e] o Yes; expect [i] o Open; expect [o] i Open)
        [explicit a,explicit e,conditional e,conditional a;
         explicit a,conditional i,explicit i,conditional a;
         conditional o,explicit e,conditional e,explicit o]);
  test "all ways a conjunction can fail must have distinct replayable refutations" (fun () ->
      let goal=with_import ~predicate:Inhabited "−S+P" in
      let premises=[Plain "+S+S";Plain "−S+P"] in
      let r=run premises goal in
      let c=r.certificate in
      let reject c=check (not (ok (verify ~policy ~premises ~goal c))) "incomplete proof" in
      check (not (ok (verify ~policy ~premises ~goal:(with_import "−S+P") c))) "lost import";
      (match c.answer with
       | Compared ({positive=Closed [s;p;body];_} as sides) ->
           let origin x=(List.hd (List.rev x.lines)).origin in
           check (List.map origin [s;p;body]=[Subject_import 0;Predicate_import 0;Source 0])
             "lost source of a commitment";
           List.iter (fun proofs -> reject {c with answer=Compared {sides with positive=Closed proofs}})
             [[s;p];[s;p;p];[p;s;body];[s;p;body;body]];
           let damaged x={x with evidence=Tfl.Ground_terms.Separate (1,1,[])} in
           List.iter (fun proofs -> reject {c with answer=Compared {sides with positive=Closed proofs}})
             [[damaged s;p;body];[s;damaged p;body];[s;p;damaged body]]
       | _ -> failwith "missing import cases");
      ignore (refused Resource_limit (ask ~max_work:(r.work-1) ~policy ~premises ~goal ()));
      check (ok (ask ~max_work:r.work ~policy ~premises ~goal ())=r) "recovery");
  test "two denied premises require the complete product, or a refusal" (fun () ->
      let neg=with_import ~predicate:Inhabited ~denied:true "−S+P" in
      let goal=Plain "−S+P" in
      let ps=[Plain "+S+P";goal;neg;neg] in
      (match (run ps goal).certificate.answer with
       | Inconsistent proofs -> check (List.length proofs=9) "pruned proof"
       | _ -> failwith "lost conflict");
      let premises=List.init 40 (fun _ -> neg) @ ps in
      ignore (refused Resource_limit (ask ~max_work:100000 ~policy ~premises ~goal ()));
      expect [Plain "+S+P";goal] neg No);
  test "a supplied model selects one complete path without searching its siblings" (fun () ->
      (* Empty S satisfies either denial of inhabited S. The claims
         coincide but each choice has its own source occurrence. *)
      let neg=with_import ~predicate:Inhabited ~denied:true "−S+S" in
      let premises=List.init 12 (fun _ -> neg) and goal=Plain "−A+B" in
      let r=run premises goal in
      let c=r.certificate in
      let later l=match l.origin with
        | Subject_import i -> {l with origin=Predicate_import i}
        | _ -> l in
      match c.answer with
      | Compared ({base;positive=Model p;negative=Model q} as sides) ->
          let choose w={w with lines=List.map later w.lines} in
          let base=choose base in
          let check_path lines expected =
            let answer=Compared {base={base with lines};
                                 positive=Model (choose p);negative=Model (choose q)} in
            check (ok (verify ~max_work:r.work ~policy ~premises ~goal {c with answer})=expected)
              "model path" in
          check_path base.lines true;
          let change_last f=match List.rev base.lines with
            | l::rest -> List.rev_append rest (f l)
            | [] -> failwith "missing import lines" in
          (* A tautology keeps the empty model valid. Only the check
             against the source can reject this replacement. *)
          let tautology=List.find (fun l -> l.origin=Vocabulary ("A",false)) base.lines in
          (* Denying the body is a legal choice, but the empty model
             cannot witness an S outside S. *)
          let wrong_path={origin=Source 12;claim=Tfl.Ground_terms.classify (Harness.p "+S−S")} in
          List.iter (fun lines -> check_path lines false)
            [[];List.tl base.lines;change_last (fun _ -> []);change_last (fun l -> [l;l]);
             change_last (fun l -> [{l with origin=Predicate_import 1}]);
             change_last (fun l -> [{l with claim=tautology.claim}]);
             change_last (fun _ -> [wrong_path])];
          check (sides.base.lines<>base.lines) "unchanged choice"
      | _ -> failwith "expected three models");
  finish "import models"
