open Tfl
open Evidence_data
open Tour_check

let counts () =
  let open Numerical in
  let premises = [count 11 "−M+P"; count 30 "+S+M"] and goal = count 19 "+S+P" in
  replay "At least 30 S are M, at most 11 M lack P. At least 19 S are P?"
    (Numerical {premises;goal}) (Numerical_lines (ok (ask ~premises ~goal ())).certificate)
    "derived";
  let model = [{classes=["S";"M"];size=11}; {classes=["S";"M";"P"];size=19}] in
  let goal = count 20 "+S+P" in
  replay "Could we guarantee 20? Try exactly 11 exceptions"
    (Numerical_evaluate (model,{premises;goal})) (Numerical_values (ok (evaluate ~model ~premises ~goal ())))
    "countermodel";
  say "At most two applicants lack a badge and at most three lack a diploma.";
  let premises = [count 2 "−A+B"; count 3 "−A+D"] in
  let missing n = count n "−A+(+B+D)" in
  let goal = missing 5 in
  replay "At most five lack one or both, by the rules?" (Numerical {premises;goal})
    (Numerical_lines (ok (ask ~premises ~goal ())).certificate) "not derived";
  List.iter (fun (n,expected) ->
      let goal = missing n in
      replay (Printf.sprintf "At most %d, over all models?" n) (Numerical_exact {premises;goal})
        (Numerical_decision (ok (Exact.ask ~premises ~goal ())).certificate) expected)
    [5,"yes"; 4,"open"]

let comparison () =
  let open Szabolcsi in
  let strict = quantified 3 "+Reader+Member" and inclusive = quantified 3 ~starred:true "+Reader+Member" in
  let premises = [strict] and goal = inclusive in
  replay "More than three reader-members implies at least three" (Szabolcsi {premises;goal})
    (Szabolcsi_lines (ok (ask ~premises ~goal ())).certificate) "derived";
  let model = [{Class_terms.classes=["Reader";"Member"];size=3}] in
  let premises = [inclusive] and goal = strict in
  replay "Does exactly three satisfy the strict reading?"
    (Szabolcsi_evaluate (model,{premises;goal})) (Szabolcsi_values (ok (evaluate ~model ~premises ~goal ())))
    "countermodel";
  let premises = [quantified 0 "−B+A"; quantified 0 "+A−B"] and goal = more "+A+A" "+B+B" in
  let domain = Exact_counting.Finite in
  replay "Every B is A, some A is outside B. More A than B?"
    (Szabolcsi_exact (domain,{premises;goal}))
    (Szabolcsi_decision (ok (Exact.ask ~domain ~premises ~goal ())).certificate) "yes";
  refusal "Include infinite sizes in this comparison" Outside_fragment
    "Szabolcsi's counts require finite models"
    (Exact.ask ~domain:Unrestricted ~premises ~goal ())

let shares () =
  let open Proportions in
  let domain = Exact_counting.Finite in
  let exact label system premises goal expected =
    replay label (Proportions_exact (system,domain,{premises;goal}))
      (Proportion_decision (ok (Exact.ask ~domain ~system ~premises ~goal ())).certificate) expected in
  let overlap quantity = [{quantity;body="+M+P"}; {quantity;body="+M+S"}] in
  let goal = {quantity=Some_of;body="+(+M+P)+S"} in
  exact "Do two strict majorities of M overlap?" Szabolcsi (overlap (More_than (1,2))) goal "yes";
  exact "What about two halves?" Szabolcsi (overlap (At_least (1,2))) goal "open";
  let system = Peterson {many=Some (1,3)} in
  let share quantity = {quantity;body="+Student+Pass"} in
  let premises = [share Most] and goal = share Many in
  replay "If most pass, do many pass with a threshold of one third?"
    (Proportions (system,{premises;goal}))
    (Proportion_lines (ok (ask ~system ~premises ~goal ())).certificate) "derived";
  let premises = [share (At_least (1,3))] in
  exact "Does one third suffice?" system premises goal "yes";
  let model = [{Class_terms.classes=["Student";"Pass"];size=1}; {classes=["Student"];size=2}] in
  replay "One student passes out of three" (Proportions_evaluate (system,model,{premises;goal}))
    (Proportion_values (ok (evaluate ~system ~model ~premises ~goal ()))) "premises true, goal true";
  refusal "Many without a threshold" Outside_fragment
    "Many needs an explicit share for “many”"
    (ask ~system:(Peterson {many=None}) ~premises ~goal ())

let teachers () =
  let premises = ["+1T+(G+=2B+1S)"] and goal = "+1T+(G+1B+1S)" in
  say "A teacher gave exactly two books to at least one student each.";
  replay "Did a teacher give at least one?" (Counted_rules {premises;goal})
    (Counted_lines (ok (Counted_rules.derive ~premises ~goal ())).certificate) "derived";
  let goal = "+1T+(G+3B+1S)" and size = 2 in
  replay "Did any teacher give at least three?" (Counted_general {premises;goal})
    (Counted_decision (ok (Counted_general.ask ~premises ~goal ())).certificate) "open";
  replay "At least three in a universe of two?" (Counted_finite (size,{premises;goal}))
    (Counted_carrier (ok (Counted_finite.ask ~size ~premises ~goal ()))) "no";
  let structure : Finite_structure.t =
    {size=5;owners=[];members=[("T",false),0; ("B",false),1; ("B",false),2;
                               ("S",false),3; ("S",false),4];
     tuples=[("G",3),[0;1;3]; ("G",3),[0;2;4]]} in
  replay "One teacher, two books, different recipients" (Counted_evaluate (structure,{premises;goal}))
    (Counted_values (ok (Counted_finite.evaluate ~structure ~premises ~goal ()))) "countermodel"
