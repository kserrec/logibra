open Harness
open Tfl.Answer_policy
module G = Tfl.Runtime.Ground
module S = Tfl.Statements

let ok = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let cover = "−(−a*)+b*"
let exists = "+Reader+Reader"
let a = "±a*+Reader"
let b = "±b*+Reader"
let alert = "±a*+Alert"
let example = [cover;exists]

let program facts =
  let lines = ["@term Reader";"@term Alert"] @ facts in
  Tfl.Runtime.compile (String.concat "\n" lines) |> Result.get_ok

let ground k goal =
  let r = ok (G.ask k goal) in
  check (ok (G.verify_answer k goal r)) ("ground replay " ^ goal);
  verdict r.result.answer

(* Two ground instances with one common head. Neither body reads
   Alert, so after adding this one key there can be no new outputs. *)
let individual facts =
  let k = program facts in
  let left = ground k a and right = ground k b in
  let fired = left = Yes || right = Yes in
  let final = if fired then program (facts @ [alert]) else k in
  left, right, ground final alert

let assert_claim q = "+[" ^ q ^ "]"
let goal = assert_claim alert
let statements facts readers =
  List.map assert_claim facts @ List.map (fun q -> "−[" ^ q ^ "]" ^ goal) readers

let classical facts readers =
  let premises = statements facts readers in
  let r = ok (S.ask ~premises ~goal ()) in
  check (ok (S.verify ~premises ~goal r)) "conditional replay";
  verdict r.answer

(* Coverage forces the entire domain to be the image of a and b.
   Enumerate both predicate extensions directly, without TFL parsing. *)
type world = { same:bool; ra:bool; rb:bool; raised:bool }
let worlds =
  let all = ref [] in
  let member mask i = mask land (1 lsl i) <> 0 in
  for n = 1 to 2 do
    for x = 0 to n-1 do
      let y = n-1-x in
      for readers = 0 to (1 lsl n)-1 do
        for alerts = 0 to (1 lsl n)-1 do
          all := {same=x=y; ra=member readers x; rb=member readers y;
                  raised=member alerts x} :: !all
        done
      done
    done
  done;
  !all

let status holds models =
  match List.partition holds models with
  | [],[] -> Conflict | [],_ -> No | _,[] -> Yes | _ -> Open

let census () =
  let any = [],(fun _ -> true) in
  let signed yes no holds = [any; [yes],holds; [no],(fun m -> not (holds m))] in
  let choices = [
    [any; [exists],(fun m -> m.ra || m.rb)];
    signed "±a*+b*" "±a*−b*" (fun m -> m.same);
    signed a "±a*−Reader" (fun m -> m.ra);
    signed b "±b*−Reader" (fun m -> m.rb);
    signed alert "±a*−Alert" (fun m -> m.raised)
  ] in
  let extend cases options =
    List.concat_map (fun (facts,models) ->
        List.map (fun (extra,keep) -> facts @ extra, List.filter keep models) options)
      cases in
  let cases = List.fold_left extend [([cover],worlds)] choices in
  check (List.length worlds = 36 && List.length cases = 162) "coverage census";
  List.iter (fun (facts,models) ->
      let msg = String.concat " " facts in
      let ra = status (fun m -> m.ra) models and rb = status (fun m -> m.rb) models in
      (* Filter once for all worlds under the rules, separately in
         each world for the two classical implications. *)
      let rule_models =
        let established holds = models <> [] && List.for_all holds models in
        if established (fun m -> m.ra) || established (fun m -> m.rb)
        then List.filter (fun m -> m.raised) models else models in
      let conditional_models =
        List.filter (fun m -> not (m.ra || m.rb) || m.raised) models in
      let answer = status (fun m -> m.raised) in
      check (individual facts = (ra,rb,answer rule_models)) ("individual " ^ msg);
      check (classical facts [a;b] = answer conditional_models) ("classical " ^ msg))
    cases

let () =
  test "someone reads, neither membership follows, only the conditionals force the alert"
    (fun () ->
      check (ground (program example) exists = Yes) "reader existence";
      check (individual example = (Open,Open,Open)) "pooled rule bodies";
      check (classical example [a;b] = Yes && classical example [b;a] = Yes)
        "joint entailment");
  test "both alternatives and coverage are needed" (fun () ->
      List.iter (fun readers -> check (classical example readers = Open) "one branch")
        [[a];[b]];
      check (classical [exists] [a;b] = Open) "unnamed reader";
      check (classical [cover] [a;b] = Open) "empty readership");
  test "excluding a reader establishes the other and enables one rule" (fun () ->
      let facts = example @ ["±a*−Reader"] in
      check (individual facts = (No,Yes,Yes) && classical facts [a;b] = Yes)
        "inferred support");
  test "an opposed alert distinguishes no from a new conflict" (fun () ->
      let facts = example @ ["±a*−Alert"] in
      check (individual facts = (Open,Open,No) && classical facts [a;b] = Conflict)
        "wrong conflict policy");
  test "exhaustive covered models and signed premise variants" census;
  test "incomplete checks and a missing conditional cannot certify the alert" (fun () ->
      let premises = statements example [a;b] in
      let refuse = function
        | Error {Tfl.Safe.kind=Resource_limit;_} -> ()
        | _ -> failwith "expected work refusal" in
      refuse (G.ask ~max_work:1 (program example) a);
      refuse (S.ask ~limit:1 ~premises ~goal ());
      let r = ok (S.ask ~premises ~goal ()) in
      check (ok (S.verify ~premises ~goal r) &&
             not (ok (S.verify ~premises:(statements example [a]) ~goal r)))
        "report detached from its premises");
  finish "rule alternatives"
