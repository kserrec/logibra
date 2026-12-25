open Harness
open Tfl
module S = Session
module I = Integrity

let reader = "±a*+Reader" and denial = "±a*−Reader" and book = "±b*+Book"
let rules = Rule_syntax.[
  {body=["±?x+Reader"]; head="±?x+Flag"};
  {body=["±?x+Flag"]; head="±?x+Reader"};
  {body=["±?x+Book"]; head="±?x−Flag"}]
let constraints = [["±?x+Flag"];["±?x+Reader";"±?x−Reader"];["±?x+Book"]]
let compile text = Result.get_ok (S.compile text)
let edit s e = Result.get_ok (S.apply s e)
let ok = function Ok r -> r | Error e -> failwith e.Safe.message

let compare_scan ?max_work s program rules cs =
  let actual = S.integrity ?max_work ~rules s cs in
  check (actual = I.check ?max_work ~rules program cs) "fresh scan differs";
  actual

let compare_version ?(rules=rules) ?(cs=constraints) s text =
  check_eq (S.source s) text;
  let fresh = Result.get_ok (Runtime.compile text) and actual = S.runtime s in
  check (Runtime.premises actual = Runtime.premises fresh &&
         Runtime.declarations actual = Runtime.declarations fresh &&
         Runtime.named_objects actual = Runtime.named_objects fresh &&
         Runtime.statements actual = Runtime.statements fresh) "compiled snapshot differs";
  let scan limit = compare_scan ~max_work:limit s fresh rules cs in
  let r = ok (compare_scan s fresh rules cs) in
  check (r.coverage=Complete && ok (I.verify ~rules fresh cs r)) "full replay";
  check (ok (scan r.work) = r) "exact work";
  let max_work = r.work-1 in
  let partial = ok (scan max_work) in
  check (partial.coverage <> Complete && partial.checked = r.total-1 &&
         partial.evidence = r.evidence && ok (I.verify ~max_work ~rules fresh cs partial))
    "wrong prefix or partial evidence";
  (match scan 1 with
   | Error {kind=Resource_limit;_} -> ()
   | _ -> failwith "early refusal");
  r

let written (r:I.report) =
  List.filter_map (fun (s:Support.step) -> match s.reason with
      | Written o -> Some (s.id,o.id,o.span.start_pos.line,o.text)
      | _ -> None) r.evidence.steps

let () =
  test "disputed duplicates keep both directions of current source references" (fun () ->
      let cs = [["±?x+Reader";"±?x−Reader"];["±?x+Book"]] in
      let initial = String.concat "\n" [reader;denial;book;reader] in
      let s = compile initial in
      let check_ids s text positive negative lines =
        let r = compare_version ~rules:[] ~cs s text in
        check (written r=lines) "stale ID, span or input";
        match r.violations with
        | [{constraint_id=1;row={checks=[p;n];_}};{constraint_id=2;_}] ->
            check (p.support=positive && n.opposition=positive &&
                   p.opposition=negative && n.support=negative) "dispute references"
        | _ -> failwith "expected both violations" in
      check_ids s initial [1;4] [2] [1,1,1,reader;2,2,2,denial;3,3,3,book;4,4,4,reader];
      let changed = edit s (Replace (1,"-- 🦉")) in
      let text = String.concat "\n" [denial;book;reader] in
      check_ids changed ("-- 🦉\n" ^ text) [3] [1] [1,1,2,denial;2,2,3,book;3,3,4,reader];
      let moved = edit changed (Retract 1) in
      let current () = check_ids moved text [3] [1] [1,1,1,denial;2,2,2,book;3,3,3,reader] in
      current ();
      check (Result.is_error (S.apply moved (Replace (3,"±a*+")))) "accepted bad line";
      current ();
      let last = edit moved (Retract 3) in
      let r = compare_version ~rules:[] ~cs last (denial ^ "\n" ^ book ^ "\n") in
      check (List.map (fun (v:I.violation) -> v.constraint_id) r.violations=[2])
        "a dispute outlived the final positive source");
  test "a recursive cycle loses its last external parent and can be seeded again" (fun () ->
      let base = "@object a*\n@term Reader\n@term Flag\n@term Book\n" in
      let original = compile (base ^ reader ^ "\n" ^ reader) in
      let check_cycle s text parents =
        let r = compare_version s text in
        let edges = List.filter_map (fun (step:Support.step) -> match step.reason with
            | Applied a -> Some (step.id,a.round,a.rule_id,List.map snd a.parents)
            | _ -> None) r.evidence.steps in
        check (edges=parents && List.length r.violations = (if parents=[] then 0 else 1))
          "wrong recursive support" in
      let both = [4,1,1,[2];5,2,2,[4]] and one = [3,1,1,[1];4,2,2,[3]] in
      check_cycle original (base ^ reader ^ "\n" ^ reader) both;
      let single = edit original (Retract 6) in
      check_cycle single (base ^ reader ^ "\n") one;
      let empty = edit single (Retract 5) in
      check_cycle empty base [];
      check_cycle (edit empty (Add reader)) (base ^ reader) one;
      check_cycle original (base ^ reader ^ "\n" ^ reader) both);
  test "a late right edge joins the newest left proof across alias and cycle edits" (fun () ->
      let base = String.concat "\n" [
        "@object a*";"@object b*";"@object c*";"@object longer*";
        "@relation Seed 2";"@relation Left 2";"@relation Right 2";"@relation Reach 2";
        "±a*+(Left±b*)"] in
      let late = "±a*+(Seed±b*)" and trigger = "±b*+(Seed±c*)" and alias = "±b*+longer*" in
      let seed = "±?x+(Seed±?y)" and left = "±?x+(Left±?y)" in
      let right = "±?x+(Right±?y)" and reach = "±?x+(Reach±?y)" in
      let rules = Rule_syntax.[
        {body=[seed];head=left}; {body=[seed];head=right};
        {body=[left;"±?y+(Right±?z)"];head="±?x+(Reach±?z)"};
        {body=[right];head=seed}; {body=[reach];head=reach}] in
      let check_edges s text middles =
        let r = compare_version ~rules ~cs:[[reach]] s text in
        let applications id = List.filter_map (fun (step:Support.step) ->
            match step.reason with
            | Applied a when a.rule_id=id -> Some (step,a)
            | _ -> None) r.evidence.steps in
        let joins = applications 3 in
        check (List.map (fun (_, (a:Support.application)) -> fst (List.assoc "?y" a.binding))
                 joins = middles) "stale or duplicate join";
        match List.rev joins,applications 5,r.violations with
        | [],[],[] -> ()
        | (last,_)::_,[(_,cycle)],[_] ->
            let newest id starts = List.find_map (fun ((step:Support.step),_) ->
                match step.conclusion.names with
                | (name,_)::_ when List.mem name starts -> Some step.id
                | _ -> None) (List.rev (applications id)) |> Option.get in
            let parents = [newest 1 ["a"];newest 2 middles] in
            List.iter (fun (_, (a:Support.application)) ->
                check (a.round=2 && List.map snd a.parents=parents) "stale join parents") joins;
            check (cycle.round=3 && List.map snd cycle.parents=[last.id])
              "final alternative proof"
        | _ -> failwith "wrong closure after edit" in
      let initial = base ^ "\n" ^ late in
      let s = compile initial in
      check_edges s initial [];
      let enabled = edit s (Add trigger) and text = initial ^ "\n" ^ trigger in
      check_edges enabled text ["b"];
      let merged = edit enabled (Add alias) in
      check_edges merged (text ^ "\n" ^ alias) ["b";"longer"];
      let split = edit merged (Retract 12) in
      check_edges split (text ^ "\n") ["b"];
      check_edges (edit split (Retract 11)) (initial ^ "\n") [];
      check_edges enabled text ["b"]);
  test "an alias changes lookup costs even when every rule condition misses" (fun () ->
      let text = "@object a*\n@object long*\n@term Reader\n@term Flag\n@term Book" in
      let initial = compile text in
      let before = compare_version initial text in
      let alias = "±a*+long*" in
      let joined = edit initial (Add alias) in
      let after = compare_version joined (text ^ "\n" ^ alias) in
      check (before.violations=[] && after.violations=[] &&
             (List.assoc ("long",true) after.evidence.identities).root=("a",true))
        "alias should shorten the representative";
      check (compare_version (edit joined (Retract 6)) (text ^ "\n") = before)
        "stale representative after retraction");
  test "a cached rule pass never masks the first failing work charge" (fun () ->
      let text = "@term Flag\n" ^ reader ^ "\n" ^ denial ^ "\n" ^ book in
      let s = compile text and p = Result.get_ok (Runtime.compile text) in
      let r = compare_version s text in
      for n=0 to r.work / 31 do
        ignore (compare_scan ~max_work:(n*31) s p rules constraints)
      done;
      ignore (compare_scan s p [] constraints);
      ignore (compare_scan s p (List.rev rules) constraints);
      ignore (compare_scan s p rules [["±?x+Unknown"]]);
      ignore (compare_scan s p Rule_syntax.[{body=[reader];head="±a*+Unknown"}] constraints);
      check (compare_version s text=r) "refusal contaminated recovery");
  test "consistency is tied to the ordered premises even across branches" (fun () ->
      let initial = compile ("-- note\n" ^ reader) in
      let check_state s expected =
        let r = ok (S.check_consistency s) in
        check (r.status=expected && r=ok (Runtime.check_consistency (S.runtime s)))
          "stale consistency evidence" in
      check_state initial Consistent;
      let moved = edit initial (Retract 1) in
      check_state moved Consistent;
      let conflict = edit moved (Add denial) in
      check_state conflict Inconsistent;
      check_state (edit conflict (Replace (2,reader))) Consistent;
      check_state initial Consistent);
  test "random edits match fresh sources, proofs, work and failures after every attempt" (fun () ->
      let fixed = ["@object a*";"@object b*";"@term Reader";"@term Flag";"@term Book"] in
      let pool = [| reader;denial;book;"±c*+Book";"±a*+b*";"±c*+a*";"±a*−b*";
                    "±c*−Flag";"  ±a*+Flag";"±b*+Reader";"-- 🦉";"  "; "±a*+";"@term Reader" |] in
      let accepted = ref 0 and rejected = ref 0 in
      for seed=1 to 8 do
        let rng = Random.State.make [|28;seed|] in
        let choose n = Random.State.int rng n in
        let model lines trailing = String.concat "\n" (fixed @ lines) ^ (if trailing then "\n" else "") in
        let lines = ref [reader;denial;book;reader] and trailing = ref false in
        let s = ref (compile (model !lines false)) in
        for i=1 to 100 do
          let n = List.length !lines and line = pool.(choose (Array.length pool)) in
          let j = choose (max 1 n) in
          let target = List.length fixed + j + 1 in
          let operation,candidate,ends = match choose 3 with
            | _ when n=0 -> S.Add line,[line],false
            | 0 when n<14 -> S.Add line,!lines@[line],false
            | 1 -> S.Replace (target,line),
                   List.mapi (fun k old -> if k=j then line else old) !lines,!trailing
            | _ -> S.Retract target,List.filteri (fun k _ -> k<>j) !lines,(!trailing || j=n-1)
          in
          let text = model candidate ends in
          (match S.apply !s operation, Source_file.compile ~path:"<session>" text with
           | Ok next, Ok _ -> incr accepted; s := next; lines := candidate; trailing := ends
           | Error a, Error b when a=b -> incr rejected
           | _ -> failwith (Printf.sprintf "edit outcome seed %d step %d" seed i));
          let rules = if i mod 11=0 then List.rev rules else rules in
          ignore (compare_version ~rules !s (model !lines !trailing))
        done
      done;
      check (!accepted > 600 && !rejected > 40) "missing outcome class";
      Printf.printf "Random edits: %d accepted, %d rejected\n" !accepted !rejected);
  finish "session integrity"
