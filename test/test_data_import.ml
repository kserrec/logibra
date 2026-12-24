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
  test "CSV syntax failures name the correct header after column reordering" (fun () ->
      List.iter (fun bad ->
          let failure=refused Syntactic (csv
              ("friend,person,reads\nBen*,Ada*,true\n,Ben*,"^bad)) in
          check (failure.record=Some 2 && failure.field=Some "reads" &&
                 failure.line=Some 3 && failure.column=Some 3) "lost CSV field")
        ["tr\"ue";"\"false";"\"false\"X";"true\rX"]);
  test "ragged multiline records point to the first extra or missing cell" (fun () ->
      let location text field line column =
        let e=refused Syntactic (csv text) in
        check (e.record=Some 1 && e.line=Some line && e.column=Some column && e.field=field)
          "ragged cell coordinates" in
      List.iter (fun ending ->
        location ("person,reads,friend\nAda*,true,\"Ben*\n\",extra"^ending) None 3 4;
        location ("person,reads,friend\nAda*,true,Ben*,\"extra\n\",more"^ending) None 2 4;
        location ("person,reads,friend\nAda*,\"true\n\""^ending) (Some "friend") 3 3;
        location ("friend,person,reads\n\"Ben*\r\n\",Ada*"^ending) (Some "reads") 3 3)
        ["";"\n";"\r\n"]);
  test "expanded line counts include the separator and identify the overflowing field" (fun () ->
      let base n suffix=compile (String.make n '\n'^base_text^suffix) in
      let load base text=csv ~base ("person,reads,friend\n"^text) in
      let check_limit expected result =
        let e=refused Resource_limit result in
        check (e.record=Some 1 && e.field=Some expected &&
               e.message="Imported facts exceed the 10000-line limit") "line diagnostic" in
      List.iter (fun suffix ->
          ignore (accepted (load (base 9994 suffix) "Ada*,true,"));
          check_limit "friend" (load (base 9994 suffix) "Ada*,true,Ben*")) ["";"\n"];
      check_limit "reads" (load (base 9995 "") "Ada*,true,");
      check_limit "reads" (Data_import.json ~label:"json" mapping (base 9995 "")
          {|[{"person":"Ada*","reads":true}]|}));
  let json ?(spec=mapping) text=json ~label:"json" spec base text in
  test "JSON field order and explicit null reproduce CSV facts and premise numbers" (fun () ->
      let data=accepted (json {|[{"friend":"Ben*","person":"Ada*","reads":true},
        {"person":"Ben*","reads":false,"friend":null}]|}) in
      check_eq (source data) expected;
      check (List.map (fun (o:origin) -> o.premise,o.label,o.record,o.key,o.value.field,
                 o.value.column,o.value.line) (origins data)=
          [5,"json",1,"Ada*","reads",None,None;6,"json",1,"Ada*","friend",None,None;
           7,"json",2,"Ben*","reads",None,None]) "JSON origin";
      let data=accepted (json {|[{"person":"Ada*"}]|}) in
      check (records data=1 && origins data=[] && source data=base_text) "fabricated fact");
  test "equivalent sign, link and missing combinations give identical programs" (fun () ->
      let flags=["","null";"true","true";"false","false"] in
      let links=["","null";"Ada*",{| "Ada*" |};"Ben*",{|"Ben*"|}] in
      let rows k=List.concat_map (fun (f,j) ->
          List.map (fun (l,s) -> k^","^f^","^l,
              Printf.sprintf {|{"reads":%s,"friend":%s,"person":"%s"}|} j s k) links) flags in
      List.iter (fun polarity ->
        let spec={mapping with columns=["friend",Link ("Knows",polarity);"reads",Flag "Reader"]} in
        List.iter (fun (a,x) -> List.iter (fun (b,y) ->
            let one=accepted (csv ~spec ("person,reads,friend\n"^a^"\n"^b)) in
            let two=accepted (json ~spec ("["^x^","^y^"]")) in
            check_eq (source one) (source two)) (rows "Ben*")) (rows "Ada*"))
        [Positive;Negative]);
  test "JSON rejects duplicate decoded keys, coercions and extensions atomically" (fun () ->
      List.iter (fun s->reject Syntactic (json s)) [
        ""; "{}"; "[null]"; {|[{"person":"Ada*","per\u0073on":"Ben*"}]|};
        {|[{"person":"Ada*"},{"person":"\u0041da*"}]|};
        {|[{person:"Ada*"}]|}; {|[{"person":"Ada*","Reader":true}]|};
        {|[{"person":"Ada*","reads":"true"}]|}; {|[{"person":"Ada*","friend":false}]|};
        {|[{"person":null}]|}; {|[{"person":"Ada*","reads":1}]|};
        {|[{"person":"Ada*","reads":true},/*comment*/{}]|};
        {|[{"person":"Ada*","reads":true},]|}; {|[{"person":"\uD800"}]|} ];
      reject Name_resolution (json {|[{"person":"Ada*","friend":""}]|});
      reject Resource_limit (json {|[{"person":["Ada*"]}]|});
      reject Resource_limit (json (String.make 20000 '['));
      let boundary n="[]"^String.make (n-2) ' ' in
      List.iter (fun n->ignore (accepted (json (boundary n)))) [1048575;1048576];
      reject Resource_limit (json (boundary 1048577));
      check_eq (source (accepted (json "[]"))) base_text);
  finish "data imports"
