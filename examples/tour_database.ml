open Tfl
open Evidence_data
open Tour_check
module S = Runtime.Signed
module G = Runtime.Ground

let core () =
  let premises = ["±Ada*+Reader"; "−Reader+Member"] and goal = "±Ada*+Member" in
  let source = String.concat "\n" premises in
  let p = Result.get_ok (Runtime.compile source) in
  let q = {source;query=goal} in
  say "Ada is a reader. Every reader is a member.";
  replay goal (Ask q) (Atomic_answer (ok (Runtime.ask p goal))) "yes";
  replay "Does the argument follow?" (Legacy_argument {premises;goal})
    (Argument_result (ok (Safe.check ~premises ~conclusion:goal))) "valid";
  replay goal (Legacy_query q) (Query_result (ok (Runtime.query p goal))) "yes";
  replay "Describe Ada*" (Legacy_describe {source;query="Ada*"})
    (Description (ok (Runtime.describe p "Ada*"))) "2 answers, incomplete";
  replay "Can the premises hold together?" (Legacy_consistency source)
    (Consistency (ok (Runtime.check_consistency p))) "consistent";
  let left = "+Reader+Member" and right = "+Member+Reader" in
  replay "Can the two classes exchange places in a particular assertion?"
    (Legacy_equivalence (left,right)) (Equivalence (ok (Runtime.equivalent ~left ~right)))
    "equivalent, incomplete";
  say "  A rewrite proves this case. The rewrite search itself is bounded."

let readers () =
  let source,p = program "readers" in
  replay "readers.tfl" (Signed_consistency source) (Signed_check (ok (S.consistency p)))
    "consistent";
  let query = "±Ada*+Reader" in
  let answer = ok (S.ask p query) in
  replay query (Signed_ask {source;query}) (Signed_answer answer) "yes";
  let step = Signed_derivation.Simp (Premise 1,(Infer.On_predicate,[]),1) in
  replay "Take Reader from the intersection on line 1" (Signed_derivation {source;query})
    (Derivation (answer,[step,query])) "1 step";
  let right = "±Ada*+(+Reader−Staff)" in
  replay "Is being a reader equivalent to being a non-staff reader?"
    (Signed_equivalence (query,right)) (Comparison (ok (S.equivalent ~left:query ~right ())))
    "different";
  let query = "±?who+Reader" in
  let scan limit expected =
    let rows = ok (S.find ~max_work:limit p query) in
    replay query (Signed_find {source;query;limit}) (Signed_rows rows) expected;
    List.map (fun (r:S.binding) ->
        r.candidate.key,Answer_policy.verdict r.evidence.result.answer) rows.rows in
  let ada = ("Ada",true),Answer_policy.Yes in
  require (scan Derive.default_max_work "consistent, 3 rows, complete" =
           [ada; ("Ben",true),No; ("Cal",true),Open]) "Unexpected named readers";
  say "  Ada yes, Ben no, Cal open. The existential premise adds no name.";
  require (scan 20000 "consistent, 1 row, partial" = [ada]) "Unexpected prefix";
  say "  With 20,000 work units, Ben and Cal remain unchecked.";
  refusal "A relation in a class-only question" Outside_fragment
    Signed_terms.unsupported (S.ask p "±Ada*+(Reads+Book)")

let books () =
  let source,p = program "library" in
  replay "library.tfl" (Ground_consistency source) (Ground_check (ok (G.consistency p)))
    "consistent";
  let query = "±Blue*+(Reads₂₁±Ada*)" in
  replay query (Ground_ask {source;query}) (Ground_answer (ok (G.ask p query))) "yes";
  let query = "±?reader+(Reads±?book)" and limit = Derive.default_max_work in
  replay query (Ground_find {source;query;limit}) (Ground_rows (ok (G.find p query)))
    "consistent, 9 assignments checked, complete";
  let conditions = G.[Class "±?reader+(+Reader−Staff)"; Relation query; Class "±?book+Book"] in
  let scan = {source;query=conditions;limit} and columns = ["?reader"] in
  replay "Which non-staff readers read which books?" (Ground_join scan)
    (Join (ok (G.join p conditions))) "consistent, 9 assignments checked, complete";
  let selection = ok (G.select p conditions ~columns) in
  replay "Keep just the reader" (Ground_select (scan,columns)) (Projection selection)
    "1 group, 0 conflicts, consistent, 9 assignments checked, complete";
  let rows = Array.of_list selection.checked.rows in
  let books = List.map (fun (g:Projection.group) ->
      g.values,List.map (fun i -> (List.assoc "?book" rows.(i).assignment).key) g.witnesses)
      selection.groups in
  require (books = [["Ada",true],["Blue",true;"Gold",true]]) "Lost a book witness";
  say "  Ada appears once, with both Blue and Gold as witnesses."

let dispute () =
  let source,p = program "disputed" and rules = [] in
  List.iter (fun (goal,state) ->
      replay goal (Support {source;rules;goal})
        (Support_report (ok (Support.ask ~rules p goal))) state)
    ["±a*+Reader","both"; "±a*+Book","neither"; "±b*+Book","supported-only";
     "±b*−Book","opposed-only"];
  let conditions = ["±?who+Reader"] and columns = ["?who"] in
  replay "Reader support by name" (Selection (source,rules,conditions,columns))
    (Groups (ok (Support_query.select ~rules p conditions ~columns))) "2 groups";
  let query = [["±?who+Reader"; "±?who−Reader"]] and limit = Derive.default_max_work in
  replay "Forbid both signs on a reader" (Integrity (rules,{source;query;limit}))
    (Violations (ok (Integrity.check ~rules p query))) "1 violation, complete";
  let query = "±b*+Book" in
  replay "Classical check of the unrelated book" (Signed_ask {source;query})
    (Signed_answer (ok (S.ask p query))) "conflict"

let alternatives () =
  say "Everyone is a or b. Someone reads. Either reader would trigger an alert for a.";
  let source = "@term Reader\n@term Alert\n−(−a*)+b*\n+Reader+Reader" in
  let goal = "±a*+Alert" and mode = Rule_engine.Acyclic in
  let rules = [Rule_syntax.{body=["±?who+Reader"];head=goal}] in
  let report = ok (Rule_engine.ask ~mode ~source ~rules ~goal ()) in
  require (List.for_all (fun (r:Rule_engine.round) -> r.additions=[]) report.evidence.rounds)
    "Unexpected rule application";
  replay "Does a receive the alert under the named rule?" (Rules (mode,{source;rules;goal}))
    (Rule_rounds report.evidence) "open";
  let premises = ["+[−(−a*)+b*]"; "+[+Reader+Reader]";
                  "−[±a*+Reader]+[±a*+Alert]"; "−[±b*+Reader]+[±a*+Alert]"] in
  let goal = "+[±a*+Alert]" in
  replay "Does the alert follow from both classical conditionals?" (Statements {premises;goal})
    (Statement_table (ok (Statements.ask ~premises ~goal ()))) "yes"

let linked snapshot goal expected =
  let entry,files = Modules.sources snapshot in
  let report = loaded (Modules.ask snapshot goal) in
  replay goal (Modules {entry;files;goal}) (Linked_rounds report.evidence) expected

let club () =
  let project = loaded (Modules.build "examples/reading_club/logibra.json") in
  linked project.snapshot "±People.Ada*+Eligible" "yes";
  linked project.snapshot "±People.Ben*+Eligible" "open";
  let source,rules = Modules.program project.snapshot in
  let goal = "±\"People.Ada\"*+\"Main.Eligible\"" and mode = Rule_engine.Acyclic in
  let report = ok (Rule_engine.ask ~mode ~source ~rules ~goal ()) in
  replay "The linked rules also admit acyclic evaluation" (Rules (mode,{source;rules;goal}))
    (Rule_rounds report.evidence) "yes"

let load entry = loaded (Modules.load ~root:(Filename.concat (Sys.getcwd ()) "examples") ~entry ())

let family () =
  let snapshot = load "family.tfl" in
  say "Mei is Leo's parent. Leo is Eve's parent.";
  linked snapshot "±Mei*+(PathsV1.Reach±Eve*)" "yes";
  linked snapshot "±Mei*+(PathsV1.Direct±Eve*)" "open";
  let source,rules = Modules.program snapshot in
  let goal = "±\"Family.Mei\"*+(\"PathsV1.Reach\"±\"Family.Eve\"*)" in
  let mode = Rule_engine.Incremental in
  let plan = ok (Rule_engine.plan ~mode ~source ~rules ~goal ()) in
  require (plan.catalog_size = 3 && plan.total_assignments = 9 + 27) "Unexpected plan";
  say "  Three names give 9 direct and 27 extension assignments per full scan.";
  refusal "A one-unit budget" Resource_limit (Derive.work_limit_message 1)
    (Rule_engine.ask ~max_work:1 ~mode ~source ~rules ~goal ());
  let report = ok (Rule_engine.ask ~mode ~source ~rules ~goal ()) in
  replay "Ancestry with incremental evaluation" (Rules (mode,{source;rules;goal}))
    (Rule_rounds report.evidence) "yes"

let organization () =
  let snapshot = load "organization.tfl" in
  say "Desk escalates to Ops, then Lead. Lead is on call.";
  linked snapshot "±Desk*+Covered" "yes";
  linked snapshot "±Desk*+OnCall" "open"
