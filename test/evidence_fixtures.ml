(* Frozen at 33c971c, one complete version 1 record per operation. For
   each record keep the expected display, one request edit and one edit
   inside the native evidence. Neither edit changes the wire types. *)
open Tfl
open Harness

let case = function
  | "Ask" -> "yes",
      ("±a*+B", "±a*−B"), ({|"Closed",1|}, {|"Closed",999|})
  | "Binary" -> "yes",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"size":1|}, {|"size":0|})
  | "Binary_find" -> "2 rows",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"size":1|}, {|"size":0|})
  | "Binary_statements" -> "yes",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"mask":0|}, {|"mask":99|})
  | "Counted_evaluate" -> "premises false, goal false",
      ("+2B", "+3B"), ({|"goal_holds":false|}, {|"goal_holds":true|})
  | "Counted_finite" -> "conflict",
      ("+2B", "+3B"), ({|"exhausted":8|}, {|"exhausted":7|})
  | "Counted_general" -> "yes",
      ("+2B", "+3B"), ({|"Edge",true|}, {|"Edge",false|})
  | "Counted_rules" -> "derived",
      ("+2B", "+3B"), ({|"parent":1|}, {|"parent":2|})
  | "Existence" -> "yes",
      ("±a*+(Z", "±a*−(Z"), ({|"rows":[[],[2],[3]]|}, {|"rows":[[],[2],[]]|})
  | "Existence_evaluate" -> "premises false, goal false",
      ("±a*+(Z", "±a*−(Z"), ({|"goal_holds":false|}, {|"goal_holds":true|})
  | "Finite" -> "open",
      ("-A+B", "+A+B"), ({|"rank":1|}, {|"rank":0|})
  | "Finite_evaluate" -> "premises true, goal true",
      ("-A+B", "+A+B"), ({|"goal_holds":true|}, {|"goal_holds":false|})
  | "Finite_find" -> "2 groups, consistent, 8 assignments checked",
      ("?who", "?receiver"), ({|"columns":["?giver"]|}, {|"columns":["?who"]|})
  | "Ground_ask" -> "yes",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"Separate",0,1|}, {|"Separate",0,0|})
  | "Ground_consistency" -> "consistent",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ("[0,1]", "[1,0]")
  | "Ground_find" -> "consistent, 2 assignments checked, complete",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"total":2|}, {|"total":1|})
  | "Ground_join" -> "consistent, 2 assignments checked, complete",
      ("±a*+(R±b*)", "±a*−(R±b*)"), ({|"total":2|}, {|"total":1|})
  | "Ground_select" -> "0 groups, 2 conflicts, inconsistent, 2 assignments checked, complete",
      ("±a*+", "±a*−"), ({|"inconsistent":true|}, {|"inconsistent":false|})
  | "Integrity" -> "1 violation, complete",
      ("?x+A", "?x+B"), ({|"checked":1|}, {|"checked":0|})
  | "Legacy_argument" -> "valid",
      ("-M+P", "-P+M"), ({|"Valid"|}, {|"Invalid"|})
  | "Legacy_consistency" -> "consistent",
      ("±a*+A", {|±a*+A\n±a*−A|}), ({|"Consistent"|}, {|"Inconsistent"|})
  | "Legacy_describe" -> "3 answers, incomplete",
      ({|"A"|}, {|"B"|}), ({|"complete":false|}, {|"complete":true|})
  | "Legacy_equivalence" -> "equivalent, incomplete",
      ("±a*+B", "±a*−B"), ({|"equivalent":true|}, {|"equivalent":false|})
  | "Legacy_query" -> "yes",
      ("±a*+B", "±a*−B"), ({|"Yes"|}, {|"No"|})
  | "Modal" -> "derived",
      ("[](-M+P)", "<>(-M+P)"), ({|"parent":3|}, {|"parent":4|})
  | "Modal_evaluate" -> "premises true, goal true",
      ("[](-M+P)", "<>(-M+P)"), ({|"goal_holds":true|}, {|"goal_holds":false|})
  | "Modules" -> "yes",
      ("±a*+Lib.P", "±a*−Lib.P"), ({|"owner":"Lib"|}, {|"owner":"Main"|})
  | "Moss" -> "open",
      ("all(A,B)", "all(B,A)"), ({|"size":0|}, {|"size":-1|})
  | "Numerical" -> "derived",
      ("+S+P", "+P+S"), ({|"Derived",[1]|}, {|"Derived",[2]|})
  | "Numerical_evaluate" -> "premises true, goal true",
      ("+S+P", "+P+S"), ({|"goal_holds":true|}, {|"goal_holds":false|})
  | "Numerical_exact" -> "yes",
      ("+S+P", "+P+S"), ({|"classes":["P","S"]|}, {|"classes":["P"]|})
  | "Polyadic" -> "yes",
      ("Ada*+", "Ada*−"), ("[0,1,2]", "[0,2,1]")
  | "Polyadic_find" -> "consistent, 5 rows",
      ("Ada*+", "Ada*−"), ({|"?x",["Ada"|}, {|"?x",["Book"|})
  | "Proportions" -> "derived",
      ("+S+P", "+P+S"), ({|"line":1|}, {|"line":2|})
  | "Proportions_evaluate" -> "premises true, goal true",
      ("+S+P", "+P+S"), ({|"goal_holds":true|}, {|"goal_holds":false|})
  | "Proportions_exact" -> "yes",
      ("+S+P", "+P+S"), ({|"classes":["P","S"]|}, {|"classes":["P"]|})
  | "Relevance" -> "relevant, complete",
      ("-M+P", "-P+M"), ({|"Relevant",1|}, {|"Relevant",999|})
  | "Rules" -> "yes",
      ("?x+A", "?x+B"), ({|"Impossible",3|}, {|"Impossible",99|})
  | "Scoped" -> "open",
      ("Chose", "Read"), ({|"size":1|}, {|"size":0|})
  | "Scoped_projection" -> "open, 1 row",
      ("Chose", "Read"), ({|"key":["Ada"|}, {|"key":["Book"|})
  | "Selection" -> "1 group",
      ("?x+A", "?x+B"), ({|"witnesses":[0]|}, {|"witnesses":[]|})
  | "Signed_ask" -> "yes",
      ("−Staff", "+Staff"), ({|"Fails",1|}, {|"Fails",99|})
  | "Signed_consistency" -> "consistent",
      ("−Staff", "+Staff"), ("[[1,2]]", "[[1]]")
  | "Signed_derivation" -> "2 steps",
      ("−Staff", "+Staff"), ({|"Line",1|}, {|"Line",2|})
  | "Signed_equivalence" -> "equivalent",
      ("+Reader", "−Reader"), ({|"Fails",1|}, {|"Fails",99|})
  | "Signed_find" -> "consistent, 1 row, partial",
      ("?x+A", "?x+B"), ({|"Impossible",3|}, {|"Impossible",99|})
  | "Statements" -> "yes",
      ("+[p]", "-[p]"), ({|"mask":3|}, {|"mask":0|})
  | "Support" -> "supported-only",
      ("?x+A", "?x+B"), ({|"support":[3]|}, {|"support":[]|})
  | "Synthetic" -> "derived",
      ("-M+P", "-P+M"), ({|"major":1|}, {|"major":2|})
  | "Szabolcsi" -> "derived",
      ("+S+P", "+P+S"), ({|"Derived",[1]|}, {|"Derived",[2]|})
  | "Szabolcsi_evaluate" -> "premises true, goal true",
      ("+S+P", "+P+S"), ({|"goal_holds":true|}, {|"goal_holds":false|})
  | "Szabolcsi_exact" -> "yes",
      ("+S+P", "+P+S"), ({|"classes":["P","S"]|}, {|"classes":["P"]|})
  | tag -> failwith ("unexpected request " ^ tag)

(* Build the envelope independently. An edited request gets a matching
   identifier so the semantic checker has to reject the stale proof. *)
let record request evidence =
  let id=Digestif.SHA256.(to_hex (digest_string ("logibra-evidence-1\000" ^ request))) in
  Printf.sprintf {|{"schema":"logibra-evidence-1","source_id":"sha256:%s","request":%s,"evidence":%s}|}
    id request evidence

(* A JSON escape for the first ASCII letter of the constructor preserves
   the decoded string. Hash the escaped request so only canonical quoting
   can distinguish it from the frozen request. *)
let escape_tag variant =
  Printf.sprintf {|["\u%04x%s|} (Char.code variant.[2])
    (String.sub variant 3 (String.length variant-3))

let run ~replace ~checked =
  let path="evidence-v1.records" in
  let path=if Sys.file_exists path then path else Filename.concat "test" path in
  let lines=In_channel.with_open_bin path (fun ic ->
      let rec loop acc = match In_channel.input_line ic with
        | Some line -> loop (line::acc)
        | None -> List.rev acc in
      loop []) in
  let tags=List.map (fun text ->
      let open Yojson.Basic in
      let obj=from_string text in
      let request=Util.member "request" obj in
      let tag=Util.index 0 request |> Util.to_string in
      test ("v1 replay and independent edits of " ^ tag) (fun () ->
          let outcome,(input,changed),(original,forgery)=case tag in
          let request=to_string request and proof=to_string (Util.member "evidence" obj) in
          check (record request proof=text) "independent v1 encoding or identity differs";
          let v=checked (Evidence.replay text) in
          let summary=Evidence.summary v in
          let method_name=String.map (function '_' -> '-' | c -> Char.lowercase_ascii c) tag in
          check_eq summary.operation method_name;
          check_eq summary.outcome outcome;
          check (summary.bytes=String.length text) "incorrect byte count";
          check (Evidence.export v=Ok text) "re-export changed bytes";
          check (Evidence.replay (record (escape_tag request) proof)=Error Invalid)
            "noncanonical request with matching identifier";
          check (Evidence.replay (record request (escape_tag proof))=Error Invalid)
            "noncanonical evidence";
          let expected=Evidence.request v in
          let stale=record (replace request input changed) proof in
          check (Evidence.replay ~expected stale=Error Different_request) "wrong external request";
          check (Evidence.replay stale=Error Invalid) "stale proof with recomputed identifier";
          let forged=record request (replace proof original forgery) in
          check (Evidence.replay ~expected forged=Error Invalid) "altered proof");
      tag) lines in
  test "one frozen record per operation" (fun () ->
      check (List.length tags=52 && List.sort_uniq String.compare tags=tags)
        "incomplete, duplicated or unsorted corpus")
