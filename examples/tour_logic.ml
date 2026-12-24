open Tfl
open Evidence_data
open Tour_check

let statements () =
  let premises = ["−[±Ada*+Reader]+[invited]"; "+[±Ada*+Reader]"] and goal = "+[invited]" in
  say "If Ada is a reader, she is invited. Ada is a reader.";
  replay goal (Statements {premises;goal})
    (Statement_table (ok (Statements.ask ~premises ~goal ()))) "yes";
  let premises = [] and goal = "−[±Ada*+(Reads±Blue*)]+[±Blue*+(Reads₂₁±Ada*)]" in
  replay goal (Binary_statements {premises;goal})
    (Binary_table (ok (Binary.Statements.ask ~premises ~goal ()))) "yes"

let relations () =
  let text = "+Reader+(Reads+Book)" in
  let shift = ok (Polyadic.associate ~paired:1 text) in
  let premises = [text] and goal = Notation.print_proposition shift.shifted in
  require (goal = "+(Reads₂₁+Reader)+Book") "Changed pair";
  say "Some reader reads a book. Regroup the pair around the book.";
  refusal "Open-domain search for this regrouping" Resource_limit
    "Binary search would exceed 32 points" (Binary.ask ~premises ~goal ());
  let size = 2 and premises = [Scoped.Plain text] and goal = Scoped.Plain goal in
  replay "On two points, does +(Reads₂₁+Reader)+Book follow?" (Finite (size,{premises;goal}))
    (Finite_answer (ok (Finite.ask ~size ~premises ~goal ()))) "yes";
  refusal "Regroup on the wrong role" Outside_fragment
    "Association requires a matching positive binary pair" (Polyadic.associate ~paired:2 text);
  let premises = ["±Ada*+Reader"; "−Reader+(Reads+Book)"] and query = "±Ada*+(Reads±?book)" in
  let goal = "±Ada*+(Reads+Book)" in
  replay goal (Binary {premises;goal}) (Binary_answer (ok (Binary.ask ~premises ~goal ()))) "yes";
  let r = ok (Binary_query.find ~premises ~query ()) in
  replay "Every reader reads a book. Which book does Ada read?" (Binary_find (premises,query))
    (Binary_rows r) "1 row";
  require (match r.result with
      | Rows (_,[row]) -> row.values = ["?book",("Ada",true)] &&
                          Answer_policy.verdict row.answer = Open
      | _ -> false) "An anonymous book became a named answer";
  say "  The only name is Ada. That instance stays open."

let scope () =
  let open Scoped in
  let ada = Plain "±Ada*+(+Reader−Staff)" in
  let rule = Each {binder="r";guard="+Reader-Staff";
                   effect=Same {binder="b";target="+Book";body="±r'+(+(Chose±b')+(Kept±b'))"}} in
  let pattern = {binder="b";target="+Book";body="±Ada*+(+(Kept±b')+(Chose±b'))"} in
  let premises = [ada;rule] in
  say "Each non-staff reader chose a book and kept that very book.";
  let report = ok (project ~premises ~pattern ()) in
  replay "Did Ada keep a book she chose?" (Scoped_projection (premises,pattern))
    (Scoped_rows report) "yes, 1 row";
  require (match report.rows with
      | [{key=("Ada",true);evidence;_}] -> Answer_policy.verdict evidence = Open
      | _ -> false) "Unexpected book binding";
  say "  The book exists. The only named candidate, Ada, stays open.";
  let premises = [ada;Plain "−(+Reader−Staff)+(+(Chose+Book)+(Kept+Book))"] in
  let goal = Shared pattern in
  replay "If she chose one and kept one, was it the same book?" (Scoped {premises;goal})
    (Scoped_answer (ok (ask ~premises ~goal ()))) "open";
  let self noun = Self {binder="s";body="+" ^ noun ^ "+(Shaves±s')"} in
  let premises = [self "Barber"; Plain "−Barber+Philosopher"] and goal = self "Philosopher" in
  replay "A barber shaves themself. All barbers are philosophers. A self-shaving philosopher?"
    (Scoped {premises;goal}) (Scoped_answer (ok (ask ~premises ~goal ()))) "yes"

let giving () =
  let premises = ["±Ada*+(Gives±Bea*±Book*)"] and goal = "±Book*+(Gives₃₁₂±Ada*±Bea*)" in
  say "Ada gives Bea a book. Put the gift first and retain the three roles.";
  replay goal (Polyadic {premises;goal}) (Tuple_answer (ok (Poly_ground.ask ~premises ~goal ()))) "yes";
  let query = "±?giver+(Gives±?recipient±?thing)" in
  let r = ok (Poly_ground.find ~premises ~query ()) in
  replay query (Polyadic_find (premises,query)) (Tuple_rows r) "consistent, 27 rows";
  let supported = List.filter_map (fun (row:Poly_ground.row) ->
      if Answer_policy.verdict row.report.answer = Yes then Some row.bindings else None) r.rows in
  require (supported = [["?giver",("Ada",true); "?recipient",("Bea",true); "?thing",("Book",true)]])
    "Unexpected participant assignments";
  say "  Only Ada, Bea, Book is supported."

let finite () =
  let premises = [Scoped.Plain "±Ada*+(Visits±Ben*)"] and goal = Scoped.Plain "±Ben*+(Visits±Ada*)" in
  say "Ada visits Ben. Must Ben visit Ada?";
  let ask size = Finite.ask ~size ~premises ~goal () in
  List.iter (fun (size,expected) ->
      replay (Printf.sprintf "Universe of size %d" size) (Finite (size,{premises;goal}))
        (Finite_answer (ok (ask size))) expected) [1,"yes"; 2,"open"];
  let size = 2 and query = "±?visitor+(Visits±Ben*)" and select = ["?visitor"] in
  replay query (Finite_find (size,premises,query,select))
    (Finite_rows (ok (Finite.find ~size ~premises ~query ~select ())))
    "1 group, consistent, 2 assignments checked";
  let structure : Finite_structure.t =
    {size;owners=[("Ada",true),0; ("Ben",true),1];members=[];tuples=[("Visits",2),[0;1]]} in
  replay "Separate people and just the original visit" (Finite_evaluate (structure,{premises;goal}))
    (Finite_values (ok (Finite_structure.evaluate ~structure ~premises ~goal ()))) "countermodel";
  refusal "Enumerate all visits over five points" Resource_limit
    "More than 131072 finite interpretations" (ask 5)

let existence () =
  let open Existence in
  let example policy label premises goal expected =
    replay label (Existence (policy,{premises;goal}))
      (Existence_answer (ok (ask ~policy ~premises ~goal ())).certificate) expected in
  let premises = [Plain "±Ada*+Reader"] and goal = Plain "+Reader+Reader" in
  example Free "Does membership alone supply an existing reader?" premises goal "open";
  example Free "With Ada in X" (Plain "±Ada*+X"::premises) goal "yes";
  let structure : Finite_structure.t =
    {size=1;owners=[("Ada",true),0];members=[("Reader",false),0];tuples=[]} in
  replay "A reader outside X" (Existence_evaluate (Free,structure,{premises;goal}))
    (Existence_values (ok (evaluate ~policy:Free ~structure ~premises ~goal ()))) "countermodel";
  let body = "−Reader+Member" and goal = Plain "+Reader+Member" in
  example (Model_adaptive ["Reader"]) "Require readers throughout the model"
    [Plain body] goal "yes";
  example Language_adaptive "Every reader is a member, with no import" [Plain body] goal "open";
  example Language_adaptive "Require readers on that statement"
    [Imported {body;subject_import=Inhabited;predicate_import=Unspecified;denied=false}] goal "yes"
