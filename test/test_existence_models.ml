open Harness
open Tfl.Existence
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function
  | Error e when e.Tfl.Safe.kind=kind -> e
  | _ -> failwith "expected a refusal"
let plain xs=List.map (fun s -> Plain s) xs
let model ?(size=1) ?(owners=[]) ?(edges=[]) members:Tfl.Finite_structure.t =
  {size;owners=List.map (fun (n,i) -> (n,true),i) owners;
   members=List.map (fun (n,i) -> (n,false),i) members;
   tuples=List.map (fun (x,y) -> ("R",2),[x;y]) edges}
let eval structure ps goal =
  ok (evaluate ~policy:Free ~structure ~premises:(plain ps) ~goal:(Plain goal) ())
let () =
  test "a property on an absent item gives no existing witness" (fun () ->
      List.iter (fun exists ->
          let structure=model ~owners:["a",0] (("P",0)::if exists then ["X",0] else []) in
          let r=eval structure ["±a*+P";"±a*+X";"±a*−X";"−X−P"] "+P+P" in
          check (r.premises_hold=[true;exists;not exists;not exists] && r.goal_holds=exists)
            "outer membership";
          check (r.argument.profile="free-terms-0.1" && r.argument.goal.id=0 &&
                 r.argument.names=["a",true]) "profile or owner")
        [false;true]);
  test "a bare universal covers only existing items, including for complements" (fun () ->
      let structure=model ~size:2 ~owners:["a",0] ["X",1;"P",1;"A",0] in
      let r=eval structure ["−X+P";"−(−A)+P";"+A+A";"+X+a*";"−X−a*"] "±a*+P" in
      check (r.premises_hold=[true;true;false;false;true] && not r.goal_holds) "vacuity");
  test "existing identity, its denial and passive roles on the outer domain" (fun () ->
      List.iter (fun (i,existing) ->
          let structure=model ~size:2 ~owners:["a",0;"b",i] ~edges:[0,i]
              (if existing then ["X",0] else []) in
          let r=eval structure ["±a*+b*";"±b*−a*";"±a*+a*";"±a*+(R±b*)";
                                "±b*+(R±a*)"] "±b*+(R₂₁±a*)" in
          let same=i=0 && existing in
          check (r.premises_hold=[same;not same;existing;true;i=0] && r.goal_holds)
            "identity or order") [0,true;0,false;1,true;1,false]);
  test "the work limit covers supplied keys before indexing, including misses" (fun () ->
      let goal key=Plain ("±a*+"^key) in
      let check_keys make =
        let trial n =
          let structure,field=make (String.make n 'R') in
          evaluate ~max_work:20000 ~policy:Free ~structure ~premises:[] ~goal:(goal field) () in
        ignore (refused Resource_limit (trial 1024));
        check (ok (trial 1)).goal_holds "short keys after refusal" in
      let carrier=model ~size:32 ~owners:["a",0] [] in
      let check_unknown make =
        let unknown n=
          let structure=make (String.make n 'b') in
          evaluate ~max_work:1000 ~policy:Free ~structure ~premises:[] ~goal:(goal "P") () in
        ignore (refused Resource_limit (unknown 1024));
        ignore (refused Outside_fragment (unknown 1)) in
      check_unknown (fun key -> {carrier with owners=[(key,true),0]});
      check_unknown (fun key -> {carrier with members=[(key,false),0]});
      check_unknown (fun key -> {carrier with tuples=[(key,2),[0;0]]});
      check_keys (fun key ->
          {carrier with members=List.init 32 (fun i -> (key,false),i)},key);
      check_keys (fun key ->
          {carrier with tuples=List.init 32 (fun i -> (key,2),[0;i])},"("^key^"±a*)"));
  test "every supplied carrier stops at 32 points before indexing owners" (fun () ->
      let supplied policy size =
        let structure=model ~size ~owners:["a",31] ["S",31] in
        evaluate ~policy ~structure ~premises:[] ~goal:(Plain "±a*+S") () in
      List.iter (fun policy ->
          check (ok (supplied policy 32)).goal_holds "last admissible owner";
          List.iter (fun n -> ignore (refused Resource_limit (supplied policy n))) [-1;33])
        [Free;Model_adaptive ["S"];Language_adaptive]);
  test "reject malformed models and unsupported combinations at their source" (fun () ->
      List.iter (fun structure ->
          ignore (refused Outside_fragment (evaluate ~policy:Free ~structure ~premises:[]
              ~goal:(Plain "±a*+P") ())))
        [model [];model ~owners:["a",0;"a",0] [];model ~owners:["a",1] [];
         model ~owners:["a",0] ["Q",0];model ~owners:["a",0] ~edges:[0,0] []];
      ignore (refused Outside_fragment (evaluate ~policy:Free ~structure:(model ~size:0 [])
          ~premises:[] ~goal:(Plain "−X+P") ()));
      List.iter (fun s ->
          let err=refused Outside_fragment (compile ~policy:Free
              ~premises:(plain ["−X+P";"  "^s]) ~goal:(Plain "−X+P") ()) in
          check (err.where=Some "premise 2" && (Option.get err.span).start_pos.column=3)
            "bad premise span")
        ["+A²+P";"±x'+P";"±a*+(R+b*)";"±a*+(R±b*±c*)";"+a*+P";"−A+(+P+Q)"];
      ignore (refused Resource_limit (compile ~policy:Free ~premises:[]
          ~goal:(Plain (String.make 65537 'A')) ()));
      ignore (refused Resource_limit (compile ~policy:Free ~premises:(List.init 1025 (fun _ ->
          Plain "−A+B")) ~goal:(Plain "−A+B") ())));
  finish "existence models"
