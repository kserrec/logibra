(* Built from outside the checkout in the normal-install job. This project
   has only the installed logibra.tfl library as a direct dependency. *)
open Tfl
module S = Runtime.Signed
module G = Runtime.Ground

let get = function Ok x -> x | Error e -> failwith e.Safe.message
let compile text = match Runtime.compile text with
  | Ok p -> p
  | Error fs -> failwith (String.concat ", " (List.map (fun e -> e.Safe.message) fs))
let expect label ok = if not ok then failwith label
let yes label answer = expect label (Answer_policy.verdict answer = Yes)

let signed () =
  let p = compile "±Ada*+(+Reader−Staff)" and goal = "±Ada*+Reader" in
  let r = get (S.ask p goal) in
  yes "signed class" r.result.answer;
  expect "signed replay" (get (S.verify_answer p goal r));
  let proof = Signed_derivation.[Simp (Premise 1, (Infer.On_predicate, []), 1), goal] in
  expect "derivation" (get (S.verify_derivation p goal r proof));
  expect "signed base" (get (S.verify_consistency p (get (S.consistency p))));
  let left = "+A+B" and right = "+B+A" in
  let eq = get (S.equivalent ~left ~right ()) in
  expect "equivalence" (S.is_equivalent eq.result && get (S.verify_equivalence ~left ~right eq));
  let q = "±?who+Reader" in
  let rows = get (S.find p q) in
  expect "signed bindings" (rows.template = get (S.parse_find p q) &&
    rows.coverage = Complete && List.length rows.rows = 1)

let edge = "±a*+(R±b*)"
let query = "±?x+(R±b*)"

let named () =
  let p = compile ("@object a*\n@relation R 2\n" ^ edge) in
  expect "catalog" (List.length (Runtime.named_objects p) = 2 &&
    List.length (Runtime.declarations p) = 2);
  let r = get (G.ask p edge) in
  yes "ground" r.result.answer;
  expect "ground replay" (get (G.verify_answer p edge r));
  expect "ground base" (get (G.verify_consistency p (get (G.consistency p))));
  let rows = get (G.find p query) in
  expect "ground bindings" (rows.coverage = Complete && rows.total = 2);
  let conditions = G.[Relation query; Equal ("?x","?x")] in
  let joined = get (G.join p conditions) in
  let selection = get (G.select p conditions ~columns:["?x"]) in
  expect "join and projection" (joined.coverage = Complete &&
    List.length joined.rows = 2 && List.length selection.groups = 1)

let statements () =
  let premises = ["-[p]+[q]";"+[p]"] and goal = "+[q]" in
  let r = get (Statements.ask ~premises ~goal ()) in
  yes "statement" r.answer;
  expect "statement replay" (r.query = get (Statement.parse goal) &&
    get (Statements.verify ~premises ~goal r));
  let goal = "+[" ^ edge ^ "]" in
  let premises = [goal] in
  let r = get (Binary.Statements.ask ~premises ~goal ()) in
  yes "binary statement" r.answer;
  expect "binary statement replay" (get (Binary.Statements.verify ~premises ~goal r))

let relations () =
  let premises = [edge] and goal = "±b*+(R₂₁±a*)" in
  let r = get (Binary.ask ~premises ~goal ()) in
  yes "inverse relation" r.answer;
  expect "binary replay" (get (Binary.verify ~premises ~goal r));
  (match (get (Binary_query.find ~premises ~query ())).result with
   | Rows (_,[_;_]) -> ()
   | _ -> failwith "binary bindings");
  let premises = List.map (fun s -> Scoped.Plain s) [edge;"±b*+X";"±a*+(S±b*)"] in
  let pattern : Scoped.shared = {binder="j"; target="+X"; body="±a*+(+(R±j')+(S±j'))"} in
  let goal = Scoped.Shared pattern in
  let r = get (Scoped.ask ~premises ~goal ()) in
  yes "shared object" r.answer;
  expect "scoped replay" (get (Scoped.verify ~premises ~goal r));
  expect "scoped projection" (List.length (get (Scoped.project ~premises ~pattern ())).rows = 2)

let tuples () =
  let goal = "±a*+(G±b*±a*)" in
  let t = (get (Polyadic.parse goal)).term in
  expect "roles" (Polyadic.key t = ("G",3) && Polyadic.print t = goal &&
    Polyadic.nested t = "±a*{1}+(±b*{2}+(±a*{3}+G))");
  let shift = get (Polyadic.associate ~paired:1 "+X+(R+Y)") in
  expect "association" (not (Ast.prop_eq shift.original shift.shifted));
  let hide = [2] in
  let projection = get (Polyadic.project ~hide goal) in
  expect "projection" (get (Polyadic.licenses ~hide goal
    (Notation.print_proposition projection.conclusion)));
  let premises = [goal] in
  let r = get (Poly_ground.ask ~premises ~goal ()) in
  yes "tuple" r.answer;
  expect "tuple replay" (get (Poly_ground.verify ~premises ~goal r));
  let result = get (Poly_ground.find ~premises ~query:"±?x+(G±b*±?x)" ()) in
  expect "tuple bindings" (List.length result.rows = 2)

let finite () =
  let goal = Scoped.Plain edge in
  let premises = [goal] in
  let structure : Finite_structure.t =
    {size=2;owners=[("a",true),0; ("b",true),1];members=[];tuples=[("R",2),[0;1]]} in
  let evaluation = get (Finite_structure.evaluate ~structure ~premises ~goal ()) in
  expect "finite truth" (evaluation.goal_holds && evaluation.premises_hold=[true]);
  let r = get (Finite.ask ~size:2 ~premises ~goal ()) in
  yes "finite argument" r.answer;
  expect "finite replay" (get (Finite.verify ~size:2 ~premises ~goal r));
  let selection = get (Finite.find ~size:2 ~premises ~query ~select:["?x"] ()) in
  expect "finite projection" (List.length selection.supported = 1)

let session () =
  let open Session in
  let start = Result.get_ok (compile "@object a*\n@term Reader") in
  let goal = "±a*+Reader" in
  let yes = Result.get_ok (Result.get_ok
      (Operation.run ~timeout_ms:5000 (fun () -> apply start (Add goal)))) in
  expect "cancellation" (Operation.run ~timeout_ms:5000 ~cancelled:(fun () -> true)
      (fun () -> apply start (Add goal)) = Error Cancelled);
  let no = Result.get_ok (apply yes (Replace (3,"±a*−Reader"))) in
  let cleared = Result.get_ok (apply no (Retract 3)) in
  let verdict s = Answer_policy.verdict (get (S.ask (runtime s) goal)).result.answer in
  expect "atomic session edits"
    (Result.is_error (apply yes (Replace (3,"±a*+"))) &&
     verdict start = Open && verdict yes = Yes && verdict no = No && verdict cleared = Open)

let planned_rules () =
  let module R = Rule_engine in
  let source="@relation Path 2\n±a*+(Edge±b*)\n±b*+(Edge±c*)" in
  let rules=Rule_syntax.[{body=["±?x+(Edge±?m)";"±?m+(Edge±?y)"];head="±?x+(Path±?y)"}] in
  let goal="±a*+(Path±c*)" in
  let plan=get (R.plan ~source ~rules ~goal ()) in
  expect "rule plan" (plan.replay_strategy=Indexed_atoms && plan.total_assignments=27);
  let result=get (R.ask ~source ~rules ~goal ()) in
  yes "planned rule" result.evidence.answer;
  expect "same rule report" (get (R.ask_reference ~source ~rules ~goal ())=result);
  expect "direct replay" (get (R.verify_reference ~source ~rules ~goal result.evidence))

let imported_records () =
  let module E=Embedding.V1 in
  let open Data_import in
  let accept=Result.get_ok in
  expect "embedding version" (Embedding.negotiate ["logibra-embed-1"]=Ok V1);
  let base=accept (E.compile
      "@object Ada*\n@object Ben*\n@term Reader\n@term Member\n@relation Knows 2") in
  let mapping={key="person";columns=["reads",Flag "Reader";"friend",Link ("Knows",Positive)]} in
  let rules=Rule_syntax.[{body=["±?x+Reader"];head="±?x+Member"}] in
  let goal="±Ada*+Member" in
  let run (format,contents) =
    let loaded=accept (E.load base {format;label="roster";mapping;contents}) in
    let duplicate=match format with
      | E.Csv -> "person,reads,friend\nAda*,false,\nAda*,true,\n"
      | E.Json -> {|[{"person":"Ada*","reads":false},{"person":"Ada*"}]|} in
    expect "transactional duplicate" (match E.load loaded
        {format;label="roster";mapping;contents=duplicate} with
      | Error (Import {kind=Syntactic;field=Some "person";_})->true | _->false);
    let report=accept (E.ask ~rules loaded goal) in
    let ask q=(accept (E.ask ~rules loaded q)).result.state in
    expect "record questions" (report.result.state=Supported_only &&
        ask "±Ada*+Reader"=Supported_only &&
        ask "±Ben*+Member"=Neither && ask "±Ben*+Reader"=Opposed_only &&
        ask "±Ada*+(Knows±Ben*)"=Supported_only);
    let step id=List.find (fun (s:Support.step) -> s.id=id) report.evidence.steps in
    let premise=match (step (List.hd report.result.support)).reason with
      | Applied {parents=[_,parent];_} ->
          (match (step parent).reason with Written o->o.id | _->failwith "expected written fact")
      | _ -> failwith "expected membership rule" in
    let from=List.find (fun (o:origin)->o.premise=premise) (E.origins loaded) in
    expect "imported field" (from.key="Ada*" && from.record=1 && from.value.field="reads");
    let proof=accept (E.evidence ~rules loaded goal) in
    expect "record replay" (E.replay ~rules loaded goal proof=Ok report) in
  List.iter run [
    E.Csv,"person,reads,friend\nAda*,true,Ben*\nBen*,false,\n";
    E.Json,{|[{"person":"Ada*","reads":true,"friend":"Ben*"},{"person":"Ben*","reads":false}]|}]

let () =
  imported_records (); session (); planned_rules ();
  signed (); named (); statements (); relations (); tuples (); finite ();
  print_endline "Installed Logibra library checks passed"
