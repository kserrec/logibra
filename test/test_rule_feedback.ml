(* Hand-grounded traces for Step 22.2. No rule syntax or evaluator.
   Every snapshot goes through the public ground checker. *)
open Harness
open Tfl.Answer_policy
module R = Tfl.Runtime
module G = R.Ground

let ok = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let compile lines = Result.get_ok (R.compile (String.concat "\n" lines))
let program facts = compile ("@relation Edge 2" :: facts)

(* A relation declaration adds no constraint. Count the models of the
   written facts and query, including aliases and both truth values. *)
let compare_models facts goal answer =
  let census = Ground_reference.enumerate ~cap:2000 (List.map p facts) (p goal) in
  let m = Result.get_ok census in
  let expected = match m.yes, m.no with
    | 0,0 -> Conflict | 0,_ -> No | _,0 -> Yes | _ -> Open in
  check (verdict answer = expected) ("model disagreement on " ^ goal)

let checked facts goal =
  let k = program facts in
  let r = ok (G.ask k goal) in
  check (ok (G.verify_answer k goal r)) ("replay " ^ goal);
  compare_models facts goal r.result.answer;
  r.result.answer

let ask facts goal = verdict (checked facts goal)

let consistent facts =
  let k = program facts in
  let r = ok (G.consistency k) in
  check (ok (G.verify_consistency k r)) "consistency replay";
  match r.result with Model _ -> true | Closed _ -> false

let seed = "±a*+Seed"
let linked = "±a*+Linked"
let ready = "±a*+Ready"
let accepted = "±a*+Accepted"
let cycle = ["±a*+a*"; "−Linked+Ready"; "−Accepted+Seed"]

(* Seed gives Linked, Ready gives Accepted. Both bodies see precisely
   the same snapshot, even when the order of the two rules changes. *)
let trace order =
  let round facts expected =
    check (consistent facts) "cycle conflict";
    let fresh = List.filter_map (fun (body,head) ->
        if ask facts body = Yes && not (List.mem head facts) then Some head
        else None) order in
    check (fresh = expected) ("wrong batch after " ^ String.concat ", " facts)
  in
  round cycle [];
  let start = cycle @ [seed] in
  round start [linked];
  let second = start @ [linked] in
  round second [accepted];
  let final = second @ [accepted] in
  round final [];
  check (ask final accepted = Yes && ask cycle accepted = Open) "seed leaked"

let base = ["±a*+a*"; "±b*+b*"; "−Blocked+Blocked"; "−Alert+Alert"]
let clear = "±a*−Blocked"
let edge = "±a*+(Edge±b*)"
let ban = "±b*−(Edge±b*)"
let different = "±a*−b*"
let same = "±a*+b*"
let alert = "±a*+Alert"

(* The two edge heads have the same signed guard. Only the alert
   additionally requires a proof of difference in this snapshot. *)
let batch facts =
  check (consistent facts) "cannot read a conflicting snapshot";
  let clear_status = ask facts clear and difference = ask facts different in
  let enabled =
    if clear_status <> Yes then []
    else if difference = Yes then [edge;ban;alert] else [edge;ban] in
  clear_status, difference, List.filter (fun h -> not (List.mem h facts)) enabled

let () =
  test "a TFL feedback cycle needs a seed and takes two distinct rounds" (fun () ->
      let order = [seed,linked; ready,accepted] in
      trace order;
      trace (List.rev order));
  test "a negative condition requires support for the signed claim" (fun () ->
      check (batch base = (Open,Open,[])) "absence";
      check (batch (base @ ["±a*+Blocked"]) = (No,Open,[])) "opposition";
      check (batch (base @ ["−Blocked−Blocked"]) = (Yes,Open,[edge;ban]))
        "derived exclusion");
  test "opposite edges force difference and enable the alert next round" (fun () ->
      let first = base @ [clear] in
      check (batch first = (Yes,Open,[edge;ban])) "initial conditions";
      let second = first @ [edge;ban] in
      check (batch second = (Yes,Yes,[alert]) && ask second alert = Open)
        "guard or premature alert";
      let final = second @ [alert] in
      check (batch final = (Yes,Yes,[]) && ask final alert = Yes) "alert";
      check (ask final "±b*−(Edge₂₁±a*)" = No && ask final ban = Yes)
        "edge orientation or sign");
  test "two independently consistent outputs conflict under identity" (fun () ->
      let first = base @ [clear;same] in
      check (batch first = (Yes,No,[edge;ban])) "alias guard";
      List.iter (fun h -> check (consistent (first @ [h])) h) [edge;ban];
      List.iter (fun outputs ->
          let facts = first @ outputs in
          check (not (consistent facts)) "joint conflict missed";
          match checked facts alert with
          | Inconsistent _ -> ()
          | Compared _ -> failwith "unrelated query on conflicting premises")
        [[edge;ban];[ban;edge]]);
  test "aliases keep distinct catalog keys and empty products stay empty" (fun () ->
      let assignments facts variables =
        let catalog = R.named_objects (program facts) in
        let n,at = ok (Tfl.Binding_space.product ~where:"test" catalog variables) in
        List.init n (fun i -> List.map (fun (_,e) -> e.Tfl.Object_catalog.key) (at i)) in
      let a,b = ("a",true),("b",true) in
      check (assignments [same] ["?x";"?y"] = [[a;a];[a;b];[b;a];[b;b]]) "keys";
      check (assignments [same] [] = [[]]) "one variable-free grounding";
      check (assignments [] ["?x"] = []) "invented witness");
  test "a report cannot cross snapshots or change its sign" (fun () ->
      let k = program (base @ [clear]) in
      let r = ok (G.ask k clear) in
      check (ok (G.verify_answer k clear r)) "original proof";
      check (not (ok (G.verify_answer k "±a*+Blocked" r))) "wrong sign";
      check (not (ok (G.verify_answer (program (base @ [clear;edge])) clear r)))
        "later snapshot");
  test "rejected checks supply no rule evidence" (fun () ->
      let refuse kind = function
        | Error e when e.Tfl.Safe.kind = kind -> ()
        | _ -> failwith "expected refusal" in
      let k = program (base @ [clear]) in
      refuse Resource_limit (G.ask ~max_work:1 k clear);
      refuse Name_resolution (G.ask k "±c*−Blocked");
      refuse Outside_fragment (G.ask k "±a*+(Edge+Blocked)");
      check (ask (base @ [clear]) clear = Yes) "recovery");
  finish "rule feedback"
