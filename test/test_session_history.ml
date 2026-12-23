open Tfl
open Harness
module S = Session
module I = Integrity

let rules = Rule_syntax.[
  {body=["±?x+Reader";"±?x+(Likes±?y)"];head="±?y+Flag"};
  {body=["±?y+Flag"];head="±?y+Seen"};
  {body=["±?y+Seen"];head="±?y+Flag"}]
let constraints = [["±?y+Flag";"±?y−Flag"];["±?y+Seen"]]
let header = ["-- 🦉";"@object a*";"@object long*";"@term Reader";
              "@term Flag";"@term Seen";"@relation Likes 2"]
let facts = [|"±a*+Reader";"±a*+(Likes±long*)";"±long*−Flag";
              "±a*+Reader";"±long*+(Likes±a*)";"±a*+long*"|]
let text rows = String.concat "\n" (header @ Array.to_list rows)
let compiled s = Result.get_ok (S.compile s)
let change s e = Result.get_ok (S.apply s e)
let ok = function Ok x -> x | Error e -> failwith e.Safe.message

(* Expected proof computed directly for this two-name graph. Both names
   denote the same object, but they still yield distinct substitutions.
   The last Reader and the last Likes occurrence supply every first round
   proof. A reflexive step follows the six written facts. *)
let check_proof (r:I.report) =
  let open Rule_syntax in
  let a = "a",true and b = "long",true in
  let person = function 0 -> a | _ -> b in
  let key symbol names = {symbol;names;positive=true} in
  let unary name x = key (Class name) [x] in
  let edge x y = key (Edge "Likes") [x;y] in
  let steps = Array.of_list r.evidence.steps in
  check (Array.length steps=15) "missing or duplicate step";
  Array.iteri (fun i (step:Support.step) -> check (step.id=i+1) "step order") steps;
  let written = [|unary "Reader" a;edge a b;{(unary "Flag" b) with positive=false};
                  unary "Reader" a;edge b a;key Identity [a;b]|] in
  let offset = ref (Source.codepoint_length (String.concat "\n" header) + 1) in
  Array.iteri (fun i conclusion ->
      let line = i + 8 and len = Source.codepoint_length facts.(i) in
      let pos n : Source.position = {line;column=n+1;codepoint_offset= !offset+n} in
      let span : Source.span = {start_pos=pos 0;end_pos=pos len} in
      let input : Runtime.occurrence = {id=i+6;text=facts.(i);span} in
      check (List.nth r.evidence.inputs (i+5) = input &&
             steps.(i).reason=Written input && steps.(i).conclusion=conclusion)
        "mislocated written parent";
      offset := !offset+len+1) written;
  check (steps.(6).reason=Reflexive a && steps.(6).conclusion=key Identity [a;a] &&
         (List.assoc b r.evidence.identities).via=Some (a,11)) "identity proof";
  let applied id round assignment binding parents conclusion =
    let step = steps.(id-1) in
    check (step.conclusion=conclusion &&
           step.reason=Applied {round;rule_id=round;assignment;binding;parents})
      (Printf.sprintf "wrong source, binding or parents at step %d" id)
  in
  for i=0 to 3 do
    let x = person (i/2) and y = person (i mod 2) in
    applied (8+i) 1 i ["?x",x;"?y",y] [unary "Reader" x,4;edge x y,5] (unary "Flag" y)
  done;
  for i=0 to 1 do
    let y = person i in
    applied (12+i) 2 i ["?y",y] [unary "Flag" y,11] (unary "Seen" y);
    applied (14+i) 3 i ["?y",y] [unary "Seen" y,13] (unary "Flag" y)
  done;
  let flag = [8;9;10;11;14;15] in
  let citations = List.map (fun (v:I.violation) ->
      v.constraint_id,v.row.index,v.row.binding,
      List.map (fun (c:Support.answer) -> c.support,c.opposition) v.row.checks) r.violations in
  let rows id checks = List.init 2 (fun i -> id,i,["?y",person i],checks) in
  check (citations=rows 1 [flag,[3];[3],flag] @ rows 2 [[12;13],[]]) "wrong citations"

let check_current session expected =
  check_eq (S.source session) expected;
  let program = Result.get_ok (Runtime.compile expected) in
  let fresh = ok (I.check ~rules program constraints) in
  let check_at limit =
    check (S.integrity ~max_work:limit ~rules session constraints =
           I.check ~max_work:limit ~rules program constraints)
      (Printf.sprintf "different outcome at %d work units" limit)
  in
  check_at (fresh.work-1);
  check_at 1;
  check (ok (S.integrity ~max_work:fresh.work ~rules session constraints)=fresh)
    "exact work, evidence or answer changed";
  fresh

let () =
  test "all 720 edit orders preserve proof references, coverage and budget stops" (fun () ->
      let target = text facts in
      let expected = check_current (compiled target) target in
      check_proof expected;
      let count = ref 0 in
      let rec branch parent rows remaining =
        match remaining with
        | [] ->
            incr count;
            check (S.source parent=target &&
                   ok (S.integrity ~rules parent constraints)=expected) "history changed result"
        | choices ->
            List.iter (fun i ->
                let next = Array.copy rows in
                next.(i) <- facts.(i);
                let child = change parent (Replace (i+8,facts.(i))) in
                ignore (check_current child (text next));
                branch child next (List.filter ((<>) i) remaining)) choices;
            check_eq (S.source parent) (text rows)
      in
      let empty = Array.make 6 "--" in
      branch (compiled (text empty)) empty (List.init 6 Fun.id);
      check (!count=720) "missing history");
  test "simultaneous rules publish in source order before the next round" (fun () ->
      let edge x y = Rule_syntax.{body=["±?y+" ^ x]; head="±?y+" ^ y} in
      let rs = [edge "Seen" "Flag"; edge "Reader" "Flag"; edge "Reader" "Seen"] in
      let start = compiled "@term Flag\n@term Seen\n±a*+Reader\n--" in
      let verify s =
        let r = ok (S.integrity ~rules:rs s constraints) in
        let fired = List.filter_map (fun (step:Support.step) -> match step.reason with
            | Applied x -> Some (step.id,x.rule_id,x.round,List.map snd x.parents)
            | _ -> None) r.evidence.steps in
        check (fired=[3,2,1,[1]; 4,3,1,[1]; 5,1,2,[4]]) "wrong firing order or parent"
      in
      verify start;
      verify (change start (Replace (4,"-- keep the same facts"))));
  test "alternate retained siblings, failed edits, relocation and changed rules" (fun () ->
      let original = compiled (text facts) in
      let proof = check_current original (text facts) in
      let moved = change original (Retract 1) in
      let moved_text = String.concat "\n" (List.tl header @ Array.to_list facts) in
      let split = change original (Retract 13) in
      let split_text = text (Array.sub facts 0 5) ^ "\n" in
      let disputed = change original (Replace (11,"±a*−Reader")) in
      let changed = Array.copy facts in
      changed.(3) <- "±a*−Reader";
      let versions = [moved,moved_text; split,split_text; disputed,text changed;
                      original,text facts] in
      List.iter (fun (s,source) ->
          let p = Result.get_ok (Runtime.compile source) in
          let same = ok (I.verify ~rules p constraints proof) in
          check (same = (source=text facts)) "stale proof replay";
          List.iter (fun rs ->
              check (S.integrity ~rules:rs s constraints=I.check ~rules:rs p constraints)
                "different rule request";
              check (Result.is_error (S.apply s (Replace (2,"±a*+")))) "invalid edit";
              check_proof (check_current original (text facts)))
            [List.rev rules; []; Rule_syntax.[{body=["±?x+Missing"];head="±?x+Flag"}]];
          ignore (check_current s source)) (versions @ List.rev versions));
  finish "session histories"
