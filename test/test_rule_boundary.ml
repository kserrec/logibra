open Harness
open Tfl.Answer_policy
module R = Tfl.Runtime
module G = R.Ground
module B = Tfl.Binary
module Q = Tfl.Binary_query

let ok = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let compile lines = Result.get_ok (R.compile (String.concat "\n" lines))
let fact rel x y = "±" ^ x ^ "*+(" ^ rel ^ "±" ^ y ^ "*)"
let edge = fact "Edge"
let chain = [edge "a" "b"; edge "b" "c"; edge "c" "d"]
let names = ["a"; "b"; "c"; "d"]

(* Two ordinary inclusions per source. Path has no other premises. *)
let from x =
  let reached = "(Path₂₁±" ^ x ^ "*)" in
  ["−(Edge₂₁±" ^ x ^ "*)+" ^ reached;
   "−(Edge₂₁+" ^ reached ^ ")+" ^ reached]

let binary premises goal expected =
  let r = ok (B.ask ~premises ~goal ()) in
  check (verdict r.answer = expected && ok (B.verify ~premises ~goal r)) goal

let pairs keys = List.concat_map (fun x -> List.map (fun y -> x,y) keys) keys

let table premises rel keys supported =
  let query = "±?x+(" ^ rel ^ "±?z)" in
  let r = ok (Q.find ~premises ~query ()) in
  match r.result with
  | Conflict _ -> failwith "unexpected conflict"
  | Rows (_,rows) ->
      List.iter2 (fun (x,z) (row:Q.row) ->
          let goal = fact rel x z in
          let expected = if supported (x,z) then Yes else Open in
          check (row.values = ["?x",(x,true); "?z",(z,true)] &&
                 verdict row.answer = expected) ("binding for " ^ goal);
          check (ok (B.verify ~premises ~goal
              {profile=Tfl.Binary_form.profile; premises=r.premises;
               goal=row.goal; answer=row.answer})) ("replay " ^ goal))
        (pairs keys) rows

let conditions = G.[Relation "±?x+(Edge±?y)"; Relation "±?y+(Edge±?z)"]
let select p = G.select p conditions ~columns:["?x";"?z"]

let join lines expected =
  let p = compile lines in
  let r = ok (select p) in
  let rows = Array.of_list r.checked.rows in
  check (r.checked.coverage = Complete && r.checked.total = 64 &&
         Array.length rows = 64 && not r.inconsistent && r.conflicts = []) "coverage";
  Array.iter (fun (row:G.combined) ->
      let name v = fst (List.assoc v row.assignment).key in
      let x,y,z = name "?x", name "?y", name "?z" in
      List.iter2 (fun goal report ->
          check (ok (G.verify_answer p goal report)) ("join replay " ^ goal))
        [edge x y; edge y z] row.checks) rows;
  let witnesses (g:Tfl.Projection.group) =
    let middle i = (List.assoc "?y" rows.(i).assignment).key in
    g.values, List.map middle g.witnesses in
  check (List.map witnesses r.groups = expected) "projected pairs or witnesses"

let census () =
  (* On two vertices a shortest nonempty path is an edge or a two-edge
     return. This reference never invokes a TFL operation. *)
  let keys = ["a";"b"] in
  let choices = pairs keys in
  for mask = 0 to 15 do
    let edges = List.filteri (fun i _ -> mask land (1 lsl i) <> 0) choices in
    let linked x y = List.mem (x,y) edges in
    let path (x,z) =
      linked x z || List.exists (fun y -> linked x y && linked y z) keys in
    let premises = List.map (fun (x,y) -> edge x y) edges @ List.concat_map from keys in
    try table premises "Path" keys path
    with Failure msg -> failwith (Printf.sprintf "graph %d: %s" mask msg)
  done

let () =
  let core = compile ["−Reader+Member"; "±a*+Reader"] in
  let goal = "±a*+Member" in
  let original = ok (R.ask core goal) in
  test "classification needs only the core universal" (fun () ->
      check (verdict original.answer = Yes && ok (R.verify_answer core goal original)) goal);
  test "a named join retains the witnesses including aliases" (fun () ->
      let a,b,c,d = ("a",true),("b",true),("c",true),("d",true) in
      join chain [[a;c],[b]; [b;d],[c]];
      join [edge "a" "b";edge "c" "d";"±b*+c*"] [[a;d],[b;c]]);
  test "a fixed pair can also be a classical statement consequence" (fun () ->
      let module S = B.Statements in
      let premises = ["+[±a*+(Edge±b*)]"; "+[±b*+(Edge±c*)]";
        "−[+[±a*+(Edge±b*)]+[±b*+(Edge±c*)]]+[±a*+(Path±c*)]"] in
      let goal = "+[±a*+(Path±c*)]" in
      let r = ok (S.ask ~premises ~goal ()) in
      check (verdict r.answer = Yes && ok (S.verify ~premises ~goal r)) goal);
  test "nonempty paths preserve direct edges and source scope" (fun () ->
      binary chain "±a*+(Edge+(Edge±c*))" Yes;
      binary chain (fact "Path" "a" "d") Open;
      binary (chain @ from "a") (fact "Path" "a" "d") Yes;
      binary (chain @ from "a") (fact "Path" "b" "d") Open;
      let premises = chain @ List.concat_map from names in
      let direct = ["a","b"; "b","c"; "c","d"] in
      let paths = direct @ ["a","c"; "a","d"; "b","d"] in
      table premises "Path" names (fun pair -> List.mem pair paths);
      table premises "Edge" names (fun pair -> List.mem pair direct);
      match Q.find ~limit:1 ~premises ~query:"±?x+(Path±?z)" () with
      | Error {kind=Resource_limit;_} -> ()
      | _ -> failwith "work exhaustion gave an answer");
  test "all two-name graphs including cycles and isolated names" census;
  test "a forced two-step path need have no named middle" (fun () ->
      let premises = ["±a*+(Edge+(Edge±c*))"] in
      table premises "Edge" ["a";"c"] (fun _ -> false);
      binary (premises @ ["−(Edge+(Edge±c*))+(Path±c*)"]) (fact "Path" "a" "c") Yes;
      match select (compile premises) with
      | Error {kind=Outside_fragment;_} -> ()
      | _ -> failwith "ground query silently accepted a quantified premise");
  test "the original core answer still replays" (fun () ->
      check (ok (R.ask core goal) = original && ok (R.verify_answer core goal original)) goal);
  finish "rule boundary"
