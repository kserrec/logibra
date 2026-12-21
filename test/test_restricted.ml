open Harness
open Tfl.Existence
let ok = function Ok v -> v | Error e -> failwith e.Tfl.Safe.message
let refused kind = function Error e when e.Tfl.Safe.kind=kind -> e
  | _ -> failwith "expected a refusal"
let plain xs=List.map (fun s -> Plain s) xs
let model ?(owners=[]) n members:Tfl.Finite_structure.t =
  {size=n;owners;members=List.map (fun (x,i) -> (x,false),i) members;tuples=[]}
let eval terms structure ps goal =
  evaluate ~policy:(Model_adaptive terms) ~structure ~premises:(plain ps) ~goal:(Plain goal) ()
let () =
  test "the required class may have its own unnamed witness" (fun () ->
      let m=model 2 ["S",1;"P",1] in
      let r=ok (eval ["S";"(−S)"] m ["−S+P"] "+S+P") in
      check (r.premises_hold=[true] && r.goal_holds &&
             r.argument.profile="restricted-classes-0.1" &&
             List.map (fun x -> x.number) r.argument.restrictions=[1;2]) "mixed model";
      List.iter (fun m -> ignore (refused Outside_fragment
          (eval ["S";"(−S)"] m [] "−S+P")))
        [model 0 [];model 1 [];model 1 ["S",0];model 2 ["S",0;"S",1]];
      let r=ok (eval ["P"] (model 1 ["P",0]) ["−S+P"] "+S+P") in
      check (r.premises_hold=[true] && not r.goal_holds) "wrong class restricted");
  test "a model restriction leaves every starred name denoting" (fun () ->
      let m=model ~owners:[("a",true),0;("b",true),0] 1 ["S",0] in
      let r=ok (eval ["S"] m ["±a*+b*";"±a*−X"] "±b*+b*") in
      check (r.premises_hold=[true;true] && r.goal_holds) "X leaked from Free");
  test "validate the restriction list before use" (fun () ->
      let parse xs=compile ~policy:(Model_adaptive xs) ~premises:[] ~goal:(Plain "−S+P") () in
      ignore (refused Outside_fragment (parse []));
      List.iter (fun s ->
          let e=refused Outside_fragment (parse ["S";"  "^s]) in
          check (e.where=Some "required class 2" && (Option.get e.span).start_pos.column=3)
            "wrong restriction")
        ["S";"t*";"P'";"(+A+B)"];
      ignore (refused Resource_limit (parse (List.init 1025 string_of_int)));
      ignore (refused Resource_limit (parse (List.init 17 (fun _ -> String.make 62000 'S')))));
  test "all categorical pairs under five restrictions agree with occupancy models" (fun () ->
      let open Tfl.Answer_policy in
      (* Region bits stand for SP, S without P, P without S and neither. *)
      let forms=["−S+P",2,false; "−S−P",1,false; "+S+P",1,true; "+S−P",2,true;
                 "−(−S)+P",8,false; "−(−S)−P",4,false;
                 "+(−S)+P",4,true; "+(−S)−P",8,true] in
      let present mask bits=mask land bits<>0 in
      let truth mask (_,bits,positive)=present mask bits=positive in
      let possibilities=List.init 16 Fun.id in
      List.iter (fun (classes,conditions) ->
          let allowed=List.filter (fun mask -> List.for_all (present mask) conditions) possibilities in
          let policy=Model_adaptive classes in
          List.iter (fun ((s,_,_) as premise) ->
              let models=List.filter (fun m -> truth m premise) allowed in
              List.iter (fun ((t,_,_) as query) ->
                  let expected=if models=[] then Conflict
                    else if List.for_all (fun m -> truth m query) models then Yes
                    else if List.exists (fun m -> truth m query) models then Open else No in
                  let premises=[Plain s] and goal=Plain t in
                  let r=ok (ask ~policy ~premises ~goal ()) in
                  check (verdict r.certificate.answer=expected &&
                         ok (verify ~policy ~premises ~goal r.certificate)) (s^" / "^t))
                forms) forms)
        [["S"],[3];["(−S)"],[12];["P"],[5];["(−P)"],[10];
         ["S";"(−S)";"P";"(−P)"],[3;12;5;10]]);
  test "proof lines identify each required class in source order" (fun () ->
      let open Tfl.Answer_policy in
      let policy=Model_adaptive ["S";"(−S)";"P"] and goal=Plain "−S+P" in
      let c=(ok (ask ~policy ~premises:[] ~goal ())).certificate in
      match c.answer with
      | Compared ({base;_} as sides) ->
          let ids=List.filter_map (fun l -> match l.origin with
              | Required i -> Some i | _ -> None) base.lines in
          check (ids=[1;2;3]) "lost requirement number";
          let lines=List.map (fun l -> if l.origin=Required 2 then
              {l with origin=Required 1} else l) base.lines in
          let answer=Compared {sides with base={base with lines}} in
          check (not (ok (verify ~policy ~premises:[] ~goal {c with answer})))
            "accepted duplicate number"
      | _ -> failwith "expected a mixed model");
  test "restriction proofs cannot be reused under another policy" (fun () ->
      let open Tfl.Answer_policy in
      let policy=Model_adaptive ["S"] and premises=[Plain "−S+P"] and goal=Plain "+S+P" in
      let r=ok (ask ~policy ~premises ~goal ()) in
      check (verdict r.certificate.answer=Yes) "missing witness";
      List.iter (fun policy ->
          check (not (ok (verify ~policy ~premises ~goal r.certificate))) "foreign policy")
        [Free; Model_adaptive ["P"];Model_adaptive [" S"]];
      let conflict=ok (ask ~policy ~premises:[Plain "−S−S"] ~goal ()) in
      check (verdict conflict.certificate.answer=Conflict) "empty required class";
      let open_goal=ok (ask ~policy ~premises:[] ~goal:(Plain "±a*+S") ()) in
      check (verdict open_goal.certificate.answer=Open) "arbitrary named witness";
      let alias=ok (ask ~policy ~premises:(plain ["±a*+b*";"±a*−X"])
          ~goal:(Plain "±b*−X") ()) in
      check (verdict alias.certificate.answer=Yes) "ordinary identity";
      ignore (refused Resource_limit (ask ~max_work:(r.work-1) ~policy ~premises ~goal ())));
  finish "restricted models"
