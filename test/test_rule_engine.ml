open Harness
open Tfl.Rule_syntax
open Tfl.Rule_engine
open Tfl.Answer_policy
module G = Tfl.Runtime.Ground
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let join = {body=["±?x+(Edge±?y)";"±?y+(Edge±?z)"];head="±?x+(Path±?z)"}
let source = "@relation Path 2\n±a*+(Edge±b*)\n±b*+(Edge±c*)"
let goal = "±a*+(Path±c*)"
let compile s = Tfl.Runtime.compile s |> Result.get_ok
let run source rules goal =
  let r = ok (ask ~source ~rules ~goal ()) in
  check (ok (verify ~source ~rules ~goal r.evidence)) "replay"; r
let () =
  test "one join matches selection and independently expanded premises" (fun () ->
      let proof = (run source [join] goal).evidence in
      let select = ok (G.select (compile source) G.[Relation "±?x+(Edge±?y)";
        Relation "±?y+(Edge±?z)"] ~columns:["?x";"?z"]) in
      let a,b,c = ("a",true),("b",true),("c",true) in
      check (select.checked.coverage=Complete &&
             select.groups=[{values=[a;c];witnesses=[5]}]) "ground join";
      let expanded = compile (source^"\n"^goal) in
      check (proof.answer=(ok (G.ask expanded goal)).result.answer) "expanded evidence";
      match proof.rounds with
      | [{additions=[app];_};{additions=[];_}] ->
          check (app.rule_id=1 && app.assignment=5 &&
                 app.binding=["?x",a;"?y",b;"?z",c] &&
                 app.parents=List.map (fun names -> {symbol=Edge "Edge";positive=true;names})
                    [[a;b];[b;c]] &&
                 app.conclusion={symbol=Edge "Path";positive=true;names=[a;c]}) "join parents"
      | _ -> failwith "rounds");
  test "aliases supply separate substitutions for one conclusion" (fun () ->
      let src="@relation Path 2\n±a*+(Edge±b*)\n±b*+t*\n±t*+(Edge±c*)" in
      let r=run src [join] goal in
      let first=List.hd r.evidence.rounds in
      let middle app = app.assignment, List.assoc "?y" app.binding in
      check (List.map middle first.additions=[7,("b",true)] &&
             List.map middle first.alternatives=[11,("t",true)] &&
             verdict r.evidence.answer=Yes) "alias witnesses");
  test "indirect support, signed guard, negative head and two strata" (fun () ->
      let src="@term Mark\n@term Alarm\n±a*+A\n−A−Red\n±a*−b*" in
      let rules=[{body=["±?x−Mark"];head="±?x+Alarm"};
                 {body=["±?x−Red";"±?x−b*"];head="±?x−Mark"}] in
      let p=(run src rules "±a*+Alarm").evidence in
      check (List.map (fun r -> List.length r.additions) p.rounds=[1;1;0] &&
             verdict p.answer=Yes) "synchronous chain";
      check (verdict (run src rules "±b*+Alarm").evidence.answer=Open) "missing proof");
  test "uncertain memberships cannot pool, inconsistent bases stop immediately" (fun () ->
      let src="@term Alert\n−(−a*)+b*\n+Reader+Reader" in
      let rules=[{body=["±?x+Reader"];head="±a*+Alert"}] in
      let ask extra = (run (src^extra) rules "±a*+Alert").evidence in
      check (verdict (ask "").answer=Open && verdict (ask "\n±a*−Reader").answer=Yes)
        "classical alternatives leaked";
      let r=ask "\n±a*+Reader\n±a*−Reader" in
      check (verdict r.answer=Conflict && match r.rounds with
          | [{answers=[];additions=[];_}] -> true | _ -> false) "conflict");
  test "replay rejects changed assignments, missing evidence and forged closure" (fun () ->
      let rules=[join] in
      let p=(run source rules goal).evidence in
      let first=List.hd p.rounds and rest=List.tl p.rounds in
      let app=List.hd first.additions in
      let reject evidence =
        check (not (ok (verify ~source ~rules ~goal evidence))) "accepted tamper" in
      List.iter (fun app -> reject {p with rounds={first with additions=[app]}::rest})
        [{app with rule_id=0}; {app with binding=[]}; {app with assignment=0};
         {app with parents=[]}; {app with conclusion={app.conclusion with positive=false}}];
      List.iter (fun r -> reject {p with rounds=r::rest})
        [{first with answers=List.tl first.answers}; {first with additions=[]};
         {first with alternatives=[app]}];
      let corrupt = function
        | Compared c -> Compared {c with base={Tfl.Ground_terms.rows=[];tuples=[]}}
        | Inconsistent _ -> failwith "unexpected conflict" in
      let k,v = List.hd first.answers in
      reject {p with rounds={first with answers=(k,corrupt v)::List.tl first.answers}::rest};
      reject {p with rounds=[first;{(List.hd rest) with consistency=first.consistency}]};
      reject {p with answer=corrupt p.answer};
      reject {p with profile="other"};
      reject {p with rounds=[first]}; reject {p with source=source^" "};
      reject {p with rules=[]}; reject {p with goal=goal^" "});
  test "one allowance covers subsequent rounds and bounded recovery" (fun () ->
      let rules=[join] in
      let r=run source rules goal in
      match ask ~max_work:(r.work-1) ~source ~rules ~goal () with
      | Error {kind=Resource_limit;_} ->
          check (ok (ask ~max_work:r.work ~source ~rules ~goal ())=r) "exact allowance"
      | _ -> failwith "partial closure");
  test "ground admission includes structural work and declaration checks" (fun () ->
      let src="@term A\n@relation Edge 2" in
      List.iter (fun (goal,kind) ->
          match G.ask (compile src) goal,ask ~source:src ~rules:[] ~goal () with
          | Error f,Error e ->
              check (e.kind=kind && f.kind=kind && e.span=f.span && e.where=Some "query")
                "query location"
          | _ -> failwith "query guard skipped")
        ["−A+(Edge+A)",Outside_fragment; "−A+(Edge+A+A)",Name_resolution;
         "−(" ^ String.concat "" (List.init 3000 (fun _ -> "+A")) ^ ")+A",Resource_limit]);
  test "generated fields keep their original rule location" (fun () ->
      let source="@object " ^ String.make 33000 'a' ^ "*\n@relation Edge 2\n@term Mark" in
      let edge="±?x+(Edge±?x)" and mark="±?x+Mark" in
      List.iter (fun (field,body,head) ->
          match ask ~source ~rules:[{body=[body];head}] ~goal:"−Mark+Mark" () with
          | Error {kind=Resource_limit;where=Some w;span=Some s;_} ->
              check (w="rule 1 "^field && s.start_pos.column=6) "lost field location"
          | _ -> failwith "expected located expansion refusal")
        ["condition 1",edge,mark; "head",mark,edge]);
  test "work stops inside generated queries return the original field" (fun () ->
      let rules=[join] in
      let full=(run source rules goal).work and located=ref false in
      for i=0 to (full-1)/1024 do
        match ask ~max_work:(i*1024+1) ~source ~rules ~goal () with
        | Error {kind=Resource_limit;where=Some "query";source_line=Some line;_} ->
            check (line=goal) "generated query escaped"
        | Error {kind=Resource_limit;where=Some "rule 1 condition 1";source_line;_} ->
            check (source_line=Some (List.hd join.body)) "lost original field";
            located:=true
        | Error {kind=Resource_limit;_} -> ()
        | Ok r -> check (r.work=full) "early completion"
        | Error e -> failwith e.message
      done;
      check !located "no rule locations");
  finish "rule engine"
