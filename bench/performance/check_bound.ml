(* Private client. Compare the full exception payload and the mutated budget,
   including cases outside the grammar but accepted by the OCaml type. *)
open Tfl
open Rule_syntax

let direct budget p assignment =
  within p (fun () ->
      let k = ground p assignment in
      ignore (render budget k);
      k)

let observe f limit p assignment =
  let budget = Derive.create_work_budget ~limit () in
  let result =
    try Ok (f budget p assignment) with
    | (Reject _ | Invalid_argument _ | Not_found | Notation.Parse_error _) as ex -> Error ex in
  result,budget.remaining

let text = "source\n±?x−(R₂₁±?y)"
let position = Source.span_of_range text (Source.range ~start_offset:11 ~end_offset:14)
let slot value = {value;span=position}
let fixed a = slot (Relation_query.Fixed a)
let var name = slot (Relation_query.Variable name)
let entry key = Object_catalog.{key;first={statement_id=1;span=position};later=[]}
let count = ref 0

let compare_case ?(assignment=[]) predicate slots =
  List.iter (fun sign -> List.iter (fun reverse ->
      let p = {text;where="rule 3 body 2";predicate;sign;position;slots;reverse} in
      let charge = try 4 * weight (ground p assignment) with Not_found -> 256 in
      List.iter (fun limit ->
          incr count;
          let expected = observe direct limit p assignment in
          let actual = observe Support.instantiate limit p assignment in
          if actual <> expected then
            failwith (Printf.sprintf "ground differential case %d at work %d" !count limit))
        [1;charge-1;charge;charge+1;Derive.default_max_work])
      [false;true]) [false;true]

let boundaries () =
  let other = "名 前",true in
  let case symbol tail =
    let make n = ("λ " ^ String.make (n-3) 'U',true)::tail in
    let key n = {symbol;names=make n;positive=false} in
    let printed n = String.length (print_key (key n)) in
    let test measure delta =
      let target = Safe.max_source_bytes + delta in
      let n = target - (measure 4 - 4) in
      if measure n <> target then failwith "unexpected boundary";
      compare_case symbol (List.map fixed (make n)) in
    List.iter (test printed) [-1;0;1];
    List.iter (test (fun n -> weight (key n))) [-1;0;1] in
  case (Class "two words") [];
  case Identity [other];
  case (Edge "R R") [other]

let () =
  let a = fixed ("a",true) and b = fixed ("b",false) in
  let strings = ["";"A";"two words";"a\"b";"λ";"🦊";"x₁";"\000";"\239\191\189";
                 "\192\128";"bad \237\160\128";"\244\144\128\128";"a\226\130"] @
                List.init 256 (fun i -> "λ " ^ String.make 1 (Char.chr i)) in
  List.iter (fun s ->
      let x = fixed (s,true) in
      compare_case (Class s) [a];
      compare_case (Class "T") [x];
      compare_case (Edge s) [a;b];
      compare_case (Edge "R") [x;b];
      compare_case Identity [a;x]) strings;
  List.iter (fun symbol ->
      List.iter (compare_case symbol) [[];[a];[a;b];[a;b;a]];
      compare_case symbol [var "absent";b])
    [Class "T"; Edge "R"; Identity];
  let assignment = ["x",entry ("名 前",true);"y",entry (String.make 33000 'Z',true)] in
  compare_case ~assignment (Edge "R") [var "x";var "y"];
  compare_case ~assignment (Edge "R") [var "y";var "y"];
  compare_case ~assignment Identity [var "x";var "x"];
  compare_case ~assignment (Class "K") [var "x"];
  compare_case (Edge "R") [fixed (String.make 65536 'a' ^ "\255",true);b];
  boundaries ();
  Printf.printf "%d ground comparisons\n" !count
