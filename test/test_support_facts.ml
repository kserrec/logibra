open Harness
open Tfl.Support
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let compile facts = Tfl.Runtime.compile (String.concat "\n" facts) |> Result.get_ok
let reader="±a*+Reader" and denial="±a*−Reader" and book="±b*+Book"
let check_state k text state =
  let r=ok (ask k text) in
  check (r.result.state=state && ok (verify k text r)) text;
  r
let () =
  test "each sign retains its sources even when the classical program conflicts" (fun () ->
      List.iter (fun (lines,expected) ->
          let k=compile lines in
          let both=check_state k reader Both in
          let plus=check_state k book Supported_only in
          let minus=check_state k "±b*−Book" Opposed_only in
          let neither=check_state k "±a*+Book" Neither in
          let origins ids = List.map (fun id ->
              match (List.nth both.evidence.steps (id-1)).reason with
              | Written o -> o.text | _ -> failwith "expected written occurrence") ids in
          check (both.result.support=expected && origins both.result.support=[reader;reader] &&
                 origins both.result.opposition=[denial] &&
                 plus.result.support=minus.result.opposition &&
                 neither.result.support=[] && neither.result.opposition=[]) "wrong reasons";
          let classical=ok (Tfl.Runtime.Ground.ask k book) in
          check (Tfl.Answer_policy.verdict classical.result.answer=Conflict) "classical leak")
        [[reader;book;denial;reader],[1;4]; [denial;reader;reader;book],[2;3]]);
  test "ground edges keep role order and the predicate decides polarity" (fun () ->
      let k=compile ["±b*+(Edge₂₁±a*)";"±a*−(Edge±b*)";"±b*+(Edge−a*)"] in
      ignore (check_state k "±a*+(Edge±b*)" Both);
      ignore (check_state k "±b*−(Edge±a*)" Opposed_only));
  test "unknown, incomplete and unsupported questions give no state" (fun () ->
      let k=compile [reader;book] in
      let reject kind = function Error e when e.Tfl.Safe.kind=kind -> ()
        | _ -> failwith "expected refusal" in
      reject Name_resolution (ask k "±z*+Reader");
      reject Outside_fragment (ask (compile [reader;"−Reader+Book"]) reader);
      reject Outside_fragment (ask (compile [reader;"±a*+(+Reader+Book)"]) reader);
      let r=check_state k reader Supported_only in
      reject Resource_limit (ask ~max_work:(r.work-1) k reader);
      check (not (ok (verify k reader {r with result={r.result with opposition=[1]}})))
        "forged opposition";
      check (not (ok (verify k (reader^" ") r))) "changed source");
  test "positive identity paths transport both signs, retaining disputed equality" (fun () ->
      let k=compile ["±a*+b*";"±c*+b*";"±a*−c*";reader;"±c*−Reader";
                     "±b*+(Edge±a*)";"±c*−(Edge±b*)";"@object d*"] in
      let r=check_state k "±c*+a*" Both in
      ignore (check_state k "±a*−a*" Both);
      ignore (check_state k "±b*+Reader" Both);
      ignore (check_state k "±a*+(Edge±c*)" Both);
      ignore (check_state k "±d*+Reader" Neither);
      ignore (check_state k "±d*+d*" Supported_only);
      let link=List.assoc ("c",true) r.evidence.identities in
      check (link.root=("a",true) && link.via=Some (("b",true),2)) "identity path";
      check (not (ok (verify k "±c*+a*" {r with evidence={r.evidence with identities=[]}})))
        "lost equality justification");
  test "negative identity is symmetric only and opposing facts never imply difference" (fun () ->
      let k=compile ["±a*−b*";"±b*−c*";reader;"±c*−Reader"] in
      ignore (check_state k "±b*−a*" Supported_only);
      ignore (check_state k "±a*−c*" Neither);
      ignore (check_state k "±b*+Reader" Neither));
  finish "support facts"
