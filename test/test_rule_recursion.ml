open Harness
open Tfl.Rule_syntax
open Tfl.Rule_engine
open Tfl.Answer_policy
let get = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let edge a b = "±"^a^"*+(Edge±"^b^"*)"
let path a b = "±"^a^"*+(Path±"^b^"*)"
let rules = [
  {body=["±?x+(Edge±?y)"];head="±?x+(Path±?y)"};
  {body=["±?x+(Path±?m)";"±?m+(Edge±?y)"];head="±?x+(Path±?y)"}
]
let graph nodes edges =
  String.concat "\n" (["@relation Edge 2";"@relation Path 2"] @
    List.map (fun n -> "@object "^n^"*") nodes @ List.map (fun (x,y) -> edge x y) edges)
let checked source rules goal =
  let r = get (ask ~mode:Recursive ~source ~rules ~goal ()) in
  check (get (verify ~mode:Recursive ~source ~rules ~goal r.evidence)) "recursive replay";
  r
let outputs p =
  List.concat_map (fun r -> List.map (fun a -> List.map fst a.conclusion.names) r.additions)
    p.rounds |> List.sort compare
let rounds r = List.map (fun s -> List.length s.additions) r.evidence.rounds

let () =
  test "all 16 directed graphs on two names agree with the shortest paths" (fun () ->
      let nodes=["a";"b"] in
      let pairs=["a","a";"a","b";"b","a";"b","b"] in
      for mask=0 to 15 do
        let edges=List.filteri (fun i _ -> mask land (1 lsl i)<>0) pairs in
        let direct x y=List.mem (x,y) edges in
        let reaches x y=direct x y || List.exists (fun m -> direct x m && direct m y) nodes in
        let expected=List.filter_map (fun (x,y) -> if reaches x y then Some [x;y] else None) pairs in
        let p=(checked (graph nodes edges) rules (path "a" "a")).evidence in
        check (outputs p=expected && verdict p.answer=(if reaches "a" "a" then Yes else Open))
          ("wrong endpoints on graph "^string_of_int mask)
      done);
  test "diamond keeps one deduction and one other witness for the last edge" (fun () ->
      let source=graph ["a";"b";"c";"d"] ["a","b";"a","c";"b","d";"c","d"] in
      let r=checked source rules (path "a" "d") in
      check (rounds r=[4;1;0]) "diamond";
      let second=List.nth r.evidence.rounds 1 in
      let mid a=List.assoc "?m" a.binding in
      check (List.map mid second.additions=["b",true] &&
             List.map mid second.alternatives=["c",true]) "lost alternate");
  test "a seed crosses TFL and returns once, a cycle alone proves nothing" (fun () ->
      let src="@object a*\n−Linked+Ready\n−Accepted+Seed" in
      let rules=[{body=["±?x+Seed"];head="±?x+Linked"};
                 {body=["±?x+Ready"];head="±?x+Accepted"}] in
      let run suffix=checked (src^suffix) rules "±a*+Accepted" in
      let empty=run "" and full=run "\n±a*+Seed" in
      check (rounds empty=[0] && verdict empty.evidence.answer=Open &&
             rounds full=[1;1;0] && verdict full.evidence.answer=Yes) "feedback");
  test "forced separation enables a later rule unless the aliases conflict" (fun () ->
      let src="@term Alert\n@relation Edge 2\n@object b*\n±a*−Blocked" in
      let trigger = "±a*−Blocked" in
      let rules=[{body=[trigger];head=edge "a" "b"};
                 {body=[trigger];head="±b*−(Edge±b*)"};
                 {body=[trigger;"±a*−b*"];head="±a*+Alert"}] in
      let run suffix=checked (src^suffix) rules "±a*+Alert" in
      let yes=run "" and bad=run "\n±a*+b*" in
      check (rounds yes=[2;1;0] && verdict yes.evidence.answer=Yes &&
             rounds bad=[2;0] && verdict bad.evidence.answer=Conflict &&
             (List.nth bad.evidence.rounds 1).answers=[]) "conflicting batch");
  test "mutual recursion, work stop and recovery" (fun () ->
      let source="±a*+A\n@term B" in
      let rules=[{body=["±?x+A"];head="±?x+B"};{body=["±?x+B"];head="±?x+A"}] in
      let goal="±a*+B" in
      let run max_work=ask ~max_work ~mode:Recursive ~source ~rules ~goal () in
      let r=checked source rules goal in
      check (rounds r=[1;1;0]) "repeated proof";
      match run (r.work-1) with
      | Error {kind=Resource_limit;_} -> check (get (run r.work)=r) "recovery"
      | _ -> failwith "partial answer");
  finish "rule recursion"
