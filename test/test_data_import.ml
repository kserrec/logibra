open Harness
open Tfl
open Data_import

let base_text="@object Ada*\n@object Ben*\n@term Reader\n@term Member\n@relation Knows 2"
let compile s=Result.get_ok (Session.compile s)
let base=compile base_text
let mapping={key="person";columns=["reads",Flag "Reader";"friend",Link ("Knows",Positive)]}
let csv_text="person,reads,friend\nAda*,true,Ben*\nBen*,false,\n"
let csv ?(spec=mapping) ?(base=base) text=csv ~label:"roster" spec base text
let accepted = function Ok x -> x | Error (e:error) -> failwith e.message
let refused kind = function
  | Error (e:error) when e.kind=kind -> e
  | Error e -> failwith ("wrong refusal: "^e.message)
  | Ok _ -> failwith "import succeeded"
let reject kind result=ignore (refused kind result)
let source data=Session.source (session data)
let expected=base_text^"\n±Ada*+Reader\n±Ada*+(Knows±Ben*)\n±Ben*−Reader"
let () =
  test "mapped CSV reproduces the hand-written program with real premise IDs" (fun () ->
      let data=accepted (csv csv_text) in
      check_eq (source data) expected;
      check (records data=2 && Runtime.premises (Session.runtime (session data))=
          Runtime.premises (Session.runtime (compile expected))) "compiled facts";
      let row (o:origin)=o.premise,o.record,o.key,o.subject.column,o.value.field,o.value.line,o.value.column in
      check (List.map row (origins data)=[
        5,1,"Ada*",Some 1,"reads",Some 2,Some 2;
        6,1,"Ada*",Some 1,"friend",Some 2,Some 3;
        7,2,"Ben*",Some 1,"reads",Some 3,Some 2]) "wrong origin";
      check_eq (Session.source base) base_text);
  test "quoted header and cell coordinates use physical lines and input columns" (fun () ->
      let spec={mapping with key="k,\n\"ey"} in
      let data=accepted (csv ~spec
          "friend,\"k,\n\"\"ey\",reads\r\n\"Ben*\",Ada*,\"true\"\r\n,\"Ben*\",false") in
      check_eq (source data) expected;
      let first=List.hd (origins data) in
      check (first.subject.line=Some 3 && first.subject.column=Some 2 &&
          first.value.column=Some 3 && first.value.line=Some 3) "header changed order");
  test "missing fields produce nothing, opposite signs and repetitions retain occurrences" (fun () ->
      List.iter (fun text ->
          let data=accepted (csv text) in
          check (origins data=[] && source data=base_text) "implicit fact")
        ["person,reads,friend";"person,reads,friend\nAda*,\"\",\n"];
      let spec={key="id";columns=["a",Flag "Reader";"b",Flag "Reader";
          "c",Flag "Reader";"d",Link ("Knows",Negative)]} in
      let data=accepted (csv ~spec "id,a,b,c,d\nAda*,true,false,true,Ben*") in
      check_eq (source data) (base_text^"\n±Ada*+Reader\n±Ada*−Reader\n±Ada*+Reader\n±Ada*−(Knows±Ben*)");
      let r=Result.get_ok (Support.ask (Session.runtime (session data)) "±Ada*+Reader") in
      check (r.result.state=Both && List.length r.result.support=2) "lost contradictory support");
  test "declarations and mapping validated without data" (fun () ->
      List.iter (fun columns -> reject Name_resolution (csv ~spec:{mapping with columns}
          "person,reads")) [["reads",Flag "Ada*"];["reads",Flag "Knows"];
            ["reads",Link ("Reader",Positive)];["reads",Flag "Absent"]];
      reject Name_resolution (csv ~base:(compile "@relation Knows 3\n@term Reader") "person,reads,friend");
      List.iter (fun columns -> reject Syntactic (csv ~spec:{mapping with columns} csv_text))
        [[];["person",Flag "Reader"];["x",Flag "Reader";"x",Flag "Reader"]];
      let base=compile (base_text^"\n±Cal*+Reader") in
      reject Name_resolution (csv ~base "person,reads,friend\nCal*,true,"));
  test "cells never supply syntax, a late refusal withholds the entire import" (fun () ->
      let prefix="person,reads,friend\nAda*,true,\n" in
      let e=refused Syntactic (csv (prefix^"Ada*,false,")) in
      check (e.record=Some 2 && e.field=Some "person" && e.line=Some 3) "duplicate location";
      List.iter (fun row -> reject Name_resolution (csv (prefix^row)))
        ["Ben*,false,Cal*";"Ben*,true,\"Ada*\n±Ben*+Member\"";" Ada*,true,"];
      let e=refused Syntactic (csv (prefix^"Ben*,SECRET,")) in
      check (e.field=Some "reads" && e.column=Some 2 &&
        e.message="Expected a boolean flag or object link") "diagnostic";
      check_eq (Session.source base) base_text;
      check_eq (source (accepted (csv csv_text))) expected);
  test "CSV structure, UTF-8 and resource refusals are distinct" (fun () ->
      List.iter (fun text -> reject Syntactic (csv text))
        ["";"person,reads";"person,reads,reads";"person,reads,alien";
         "person,reads,friend\nAda*,true";"person,reads,friend\nAda*,true,,extra";
         "person,reads,friend\nAda*,\"true";"person,reads,friend\nAda*,\"true\" ,";
         "person,reads,friend\nAda*,tr\"ue,";"person,reads,friend\rAda*,true,"];
      reject Lexical (csv "person,reads,friend\nAda*,\255,");
      reject Resource_limit (csv (String.make 1_048_577 'x'));
      let name=String.make 256 'k' in
      ignore (accepted (csv ~spec:{mapping with key=name} (name^",reads,friend")));
      reject Resource_limit (csv ~spec:{mapping with key=name^"x"} csv_text);
      let wide=List.init 127 (fun i->string_of_int i,Flag "Reader") in
      let spec={key="id";columns=wide} in
      ignore (accepted (csv ~spec (String.concat "," ("id"::List.map fst wide))));
      reject Resource_limit (csv ~spec:{spec with columns=("z",Flag "Reader")::wide} csv_text));
  test "generated entries share the base ceiling" (fun () ->
      let full n=compile (base_text^String.concat "" (List.init n (fun _->"\n±Ada*+Reader"))) in
      ignore (accepted (csv ~base:(full 1016) csv_text));
      let error=refused Resource_limit (csv ~base:(full 1017) csv_text) in
      check (error.record=Some 2 && error.field=Some "reads") "lost overflow location");
  finish "data imports"
