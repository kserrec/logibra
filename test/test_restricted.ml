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
  finish "restricted models"
