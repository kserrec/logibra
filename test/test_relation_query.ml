open Harness
open Tfl.Answer_policy
module R = Tfl.Runtime
module G = R.Ground
module Q = Tfl.Relation_query

let compile text = R.compile text |> Result.get_ok
let ok = function Ok value -> value | Error (f:Tfl.Safe.failure) -> failwith f.message
let claims = "±Ada*+(Reads±Book*)\n±Ben*−(Reads±Book*)\n±X'+Ada*\n@object \"?who\"*"
let k = compile claims
let candidates = ["Ada*";"Book*";"Ben*";"X'";"\"?who\"*"]
let find k q = ok (G.find k q)
let check_row k binding text (row:G.row) =
  let ground = ok (G.ask k text) in
  check (row.binding = binding && row.evidence = ground && ok (G.verify_answer k text row.evidence))
    ("different assignment or evidence for " ^ text)
let results (r:G.bindings) = List.map (fun (row:G.row) -> verdict row.evidence.result.answer) r.rows
let variable = "±?who+(Reads±Book*)"

let () =
  test "the two free positions preserve role order and explicit negatives" (fun () ->
      let trial q ground expected =
        let r = find k q in
        check (r.catalog = R.named_objects k && r.base = ok (G.consistency k)
               && r.coverage = G.Complete && r.total = 5 && results r = expected)
          ("query "^q);
        List.iter2 (fun (entry,text) -> check_row k ["?who",entry] (ground text))
          (List.combine r.catalog candidates) r.rows
      in
      let left x = "±"^x^"+(Reads±Book*)" in
      let right x = "±Book*+(Reads₂₁±"^x^")" in
      let neg x = "±"^x^"−(Reads±Book*)" in
      let direct x = "±Ada*+(Reads±"^x^")" in
      let order = [Yes;Open;No;Yes;Open] in
      trial variable left order;
      trial (right "?who") right order;
      trial (neg "?who") neg [No;Open;Yes;No;Open];
      trial (direct "?who") direct [Open;Yes;Open;Open;Open]);
  test "original slot locations and quoted lookalikes" (fun () ->
      let r = find k " ±\"?who\"*+(Reads₂₁±?who) " in
      match r.template.slots with
      | [ {value=Q.Fixed ("?who",true);role=2;_}; {value=Variable "?who";role=1;span} ] ->
          check (span.start_pos.column=20 && span.end_pos.column=24) "variable span"
      | _ -> failwith "changed roles or interpreted a quotation as a variable");
  test "unknown, ground, malformed and misplaced slots" (fun () ->
      let reject kind s = match G.find k s with
        | Error f when f.kind=kind -> ()
        | Error f -> failwith (s^" "^f.message)
        | Ok _ -> failwith ("accepted "^s) in
      List.iter (reject Tfl.Safe.Syntactic)
        ["+?x+(Reads±Ada*)";"±?_+(Reads±Ada*)";"±Ada*+(Reads±Book*)";
         "±?who+(Reads+Book*)";"±?who+(Reads±Book*)+X"];
      List.iter (reject Name_resolution)
        ["±?who+(Read±Book*)";"±?who+(Reads±B*)"];
      reject Outside_fragment "±?who+(Reads₁₁±Book*)";
      reject Lexical "±?who+(Reads±\"X)";
      check (Result.is_error (R.compile variable) && Result.is_error (G.ask k variable))
        "variable admitted into a fact or a ground check");
  test "the shared limit can interrupt a row without inventing an open verdict" (fun () ->
      let full = find k variable in
      let r = ok (G.find ~max_work:(full.spent-1) k variable) in
      check (r.coverage=Partial {next=4;reason=Work_limit} && List.length r.rows=4 &&
             r.spent=r.limit && r.rows=List.filteri (fun i _ -> i<4) full.rows)
        "lost partial coverage";
      check (ok (G.find ~max_work:full.spent k variable) = {full with limit=full.spent})
        "exact allowance";
      check (results (find (compile (claims^"\n±Ada*−(Reads±Book*)")) variable)
             = List.init 5 (fun _ -> Conflict)) "hid conflict";
      let long = String.make 65522 'Z' in
      let k = compile ("@object "^long^"*\n@object Book*\n@relation Reads 2") in
      let large = find k variable in
      check (large.coverage = Partial {next=0;reason=Ground_size} && large.rows=[])
        "grounded size failure hidden");
  test "distinct variables preserve written order in both orientations" (fun () ->
      List.iter (fun (head,quality) ->
          let text a b = "±"^a^quality^"("^head^"±"^b^")" in
          let r = find k (text "?z" "?a") in
          check (r.template.variables=["?z";"?a"] && r.total=25 && r.coverage=Complete)
            "wrong product";
          let catalog = List.combine r.catalog candidates in
          let expected = List.concat_map (fun (x,a) ->
              List.map (fun (y,b) -> ["?z",x;"?a",y],text a b) catalog) catalog in
          List.iter2 (fun (binding,claim) -> check_row k binding claim) expected r.rows)
        ["Reads","+";"Reads₂₁","+";"Reads","−"];
      let q = "±?z+(Reads±?a)" in
      let r = find k q in
      let last = List.nth r.rows 7 in
      (* Locate the first allowance that includes the eighth row,
         without copying the production cost formula into this test. *)
      let rec threshold lo hi =
        if lo=hi then lo else
        let mid = lo + (hi-lo)/2 in
        match G.find ~max_work:mid k q with
        | Ok prefix when List.length prefix.rows >= 8 -> threshold lo mid
        | Ok _ | Error {kind=Resource_limit;_} -> threshold (mid+1) hi
        | Error f -> failwith f.message
      in
      let cost = threshold 1 r.spent in
      let cut = ok (G.find ~max_work:(cost-1) k q) in
      check (cut.coverage=Partial {next=7;reason=Work_limit} && cut.total=25
             && cut.rows=List.filteri (fun i _ -> i<7) r.rows) "wrong interior cutoff";
      let exact = ok (G.find ~max_work:cost k q) in
      check (List.nth exact.rows 7=last && exact.coverage=Partial {next=8;reason=Work_limit})
        "skipped or split the boundary row");
  test "a repeated variable binds once, aliases can support the same loop" (fun () ->
      let k = compile "±a*+(R±a*)\n±b*+a*\n±c*−(R±c*)" in
      let r = find k "±?x+(R₂₁±?x)" in
      check (r.total=3 && r.template.variables=["?x"] && results r=[Yes;Yes;No])
        "repeated variable drift";
      List.iter2 (fun (e:Tfl.Object_catalog.entry) ->
          let name = fst e.key in
          check_row k ["?x",e] ("±"^name^"*+(R₂₁±"^name^"*)")) r.catalog r.rows;
      let pairs = find k "±?x+(R±?y)" in
      check (List.length pairs.rows=9 && List.nth (results pairs) 1=Yes)
        "aliased answer names collapsed");
  test "empty catalog, no known edges and conflict without a row" (fun () ->
      let q = "±?x+(R±?y)" in
      let empty = find (compile "@relation R 2") q in
      check (empty.coverage=Complete && empty.total=0 && empty.rows=[]) "empty names";
      let conflict = find (compile "@relation R 2\n+A−A") q in
      check (conflict.rows=[] && match conflict.base.result with Closed _ -> true | _ -> false)
        "empty product hid a conflict";
      let names = compile "@relation R 2\n@object a*\n@object b*" in
      check (results (find names q)=List.init 4 (fun _ -> Open)) "unknown edges treated as absent";
      check (Result.is_error (G.find (compile "") q)) "unknown head accepted");
  finish "relational queries"
