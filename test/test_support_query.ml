open Harness
open Tfl.Support
open Tfl.Support_query
let ok = function Ok v -> v | Error e -> failwith e.Tfl.Safe.message
let compile facts = Tfl.Runtime.compile (String.concat "\n" facts) |> Result.get_ok
let () =
  test "all four signed row pairs use existential support and universal opposition" (fun () ->
      let conditions=["±?x+P"] in
      for mask=0 to 15 do
        let bit i=mask land (1 lsl i)<>0 in
        let lines=List.filteri (fun i _ -> bit i) ["±a*+P";"±a*−P";"±b*+P";"±b*−P"] in
        let k=compile (["@object a*";"@object b*";"@term P"] @ lines) in
        let r=ok (select k conditions ~columns:[]) in
        check (ok (verify k conditions ~columns:[] r)) "selection replay";
        match r.groups with
        | [g] ->
            check (g.members=[0;1] && g.values=[] &&
                   supports g.state=(bit 0 || bit 2) && opposes g.state=(bit 1 && bit 3))
              "projected truth";
            check (g.witnesses=List.filter (fun i -> bit (2*i)) [0;1] &&
                   g.opponents=List.filter (fun i -> bit (2*i+1)) [0;1]) "lost row"
        | _ -> failwith "empty tuple"
      done);
  test "a joined identity filter retains disputed rows, recursive results and aliases" (fun () ->
      let k=compile ["±a*+(R±a*)";"±a*+b*";"±a*−b*";"@term P"] in
      let rules=Tfl.Rule_syntax.[{body=["±?x+(R±?x)"];head="±?x+P"}] in
      let terms=["±?x+(R±?y)";"±?y+P";"±?x−?y"] in
      let columns=["?y"] in
      let r=ok (select ~rules k terms ~columns) in
      check (List.map (fun (g:group) -> g.values,g.state,g.witnesses) r.groups =
             [["a",true],Both,[0;2];["b",true],Both,[1;3]]) "alias grouping";
      check (List.for_all (fun row -> List.length row.checks=3) r.rows) "parents";
      check (not (ok (verify ~rules k terms ~columns {r with rows=[]}))) "missing rows";
      match select ~max_work:(r.work-1) ~rules k terms ~columns with
      | Error {kind=Resource_limit;_} -> () | _ -> failwith "partial group");
  test "opposition in a later condition, unknown filters and empty catalogs" (fun () ->
      let k=compile ["@term A";"±a*−B"] in
      let r=ok (select k ["±?x+A";"±?x+B"] ~columns:[]) in
      check ((List.hd r.groups).state=Opposed_only) "stopped at neither";
      check (Result.is_error (select k ["±?x+A";"±?x+?y"] ~columns:[])) "free filter";
      check (Result.is_error (select k ["±?x+A"] ~columns:["?x";"?x"])) "duplicate";
      let empty=ok (select (compile ["@term A"]) ["±?x+A"] ~columns:[]) in
      check (empty.rows=[] && empty.groups=[]) "invented empty group");
  finish "support query"
