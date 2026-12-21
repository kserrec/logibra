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

let forms =
  let result=ref [] in
  let commitments positive negative =
    [Inhabited,positive,true; Empty,positive,false;
     Complement_inhabited,negative,true; Complement_empty,negative,false] in
  let bodies=["−S+P",2,false; "−S−P",1,false; "+S+P",1,true; "+S−P",2,true;
              "−(−S)+P",8,false; "−(−S)−P",4,false;
              "+(−S)+P",4,true; "+(−S)−P",8,true] in
  List.iter (fun (subject,s,a) ->
      List.iter (fun (predicate,p,b) ->
          List.iter (fun (body,region,c) ->
              List.iter (fun denied ->
                  let claim=with_import ~subject ~predicate ~denied body in
                  let truth mask =
                    let has bits=mask land bits<>0 in
                    (has s=a && has p=b && has region=c)<>denied in
                  result:=(claim,truth):: !result) [false;true]) bodies)
        (commitments 5 10)) (commitments 3 12);
  !result

let () =
  test "all 256 polarities and commitments on all 16 occupancy models" (fun () ->
      check (List.length (List.sort_uniq compare (List.map fst forms))=256) "formula count";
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
  finish "import models"
