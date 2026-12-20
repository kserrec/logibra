open Harness
open Tfl.Answer_policy
module G = Tfl.Runtime.Ground
module R = Tfl.Runtime

let ok = function Ok v -> v | Error (e:Tfl.Safe.failure) -> failwith e.message
let compile s = R.compile s |> Result.get_ok
let join k terms = ok (G.join k terms)
let verdicts (r:G.joined) = List.map (fun (row:G.combined) -> row.verdict) r.rows
let library = {file|±Ada*+(+Reader−Staff)
±Ada*+(Reads±Blue*)
±Ada*+(Reads±Gold*)
±Blue*+Book
±Gold*+Book|file}
let conditions = G.[Class "±?reader+(+Reader−Staff)"; Relation "±?reader+(Reads±?book)";
                    Class "±?book+Book"]
let expect k (row:G.combined) assignment texts =
  check (row.assignment=assignment) "assignment";
  List.iter2 (fun text report ->
      check (report=ok (G.ask k text) && ok (G.verify_answer k text report))
        ("evidence for "^text)) texts row.checks

let () =
  test "combine every pair, including conflict after no and open" (fun () ->
      let order = [Yes;No;Open;Conflict] in
      List.iter2 (fun v expected ->
          check (List.map (Tfl.Query_plan.combine v) order = expected) "support table")
        order [order; [No;No;No;Conflict]; [Open;No;Open;Conflict]; List.init 4 (fun _->Conflict)]);
  test "two open conditions can have a refuted compound" (fun () ->
      let terms = G.[Class "±?x+A"; Class "±?x+B"] in
      List.iter (fun (source,compound) ->
          let k = compile source in
          let r = join k terms in
          check (verdicts r=[Open]) "open components";
          check (verdict (ok (G.ask k "±a*+(+A+B)")).result.answer = compound) "compound")
        ["±a*−(+A+B)", No; "@object a*\n@term A\n@term B",Open]);
  test "join equals the full product of independent substitutions" (fun () ->
      let k = compile library in
      let r = join k conditions in
      check (r.coverage=Complete && r.variables=["?reader";"?book"] &&
             r.base=ok (G.consistency k) && r.total=9 && r.conditions=conditions)
        "catalog or coverage";
      let objects = List.combine r.catalog ["Ada*";"Blue*";"Gold*"] in
      let pairs = List.concat_map (fun x -> List.map (fun y -> x,y) objects) objects in
      List.iter2 (fun row ((x,a),(y,b)) ->
          expect k row ["?reader",x;"?book",y]
            ["±"^a^"+(+Reader−Staff)";"±"^a^"+(Reads±"^b^")";"±"^b^"+Book"])
        r.rows pairs;
      check (verdicts r=[Open;Yes;Yes;Open;Open;Open;Open;Open;Open]) "wrong join";
      let partial = ok (G.join ~max_work:(r.spent-1) k conditions) in
      check (partial.coverage=Partial {next=8;reason=Work_limit} &&
             partial.rows=List.filteri (fun i _->i<8) r.rows) "partial row leaked");
  test "logical filters require proof even for different spellings" (fun () ->
      let base = "±a*+P\n±b*+P" in
      List.iter (fun (extra,eq,ne) ->
          let k = compile (base^extra) in
          List.iter (fun (filter,sign,v,self) ->
              let r = join k G.[Class "±?x+P";Class "±?y+P";filter] in
              check (verdicts r=[self;v;v;self]) "filter verdict";
              let x=List.hd r.catalog and y=List.nth r.catalog 1 in
              expect k (List.nth r.rows 1) ["?x",x;"?y",y]
                ["±a*+P";"±b*+P";"±a*"^sign^"b*"])
            [G.Equal ("?x","?y"),"+",eq,Yes;G.Different ("?x","?y"),"−",ne,No])
        ["",Open,Open; "\n±a*+b*",Yes,No; "\n±a*−b*",No,Yes]);
  test "each anonymous slot is fresh, including across types of condition" (fun () ->
      let k = compile "±a*+(R±b*)\n±a*+P" in
      let r = join k G.[Relation "±?_+(R±?_)";Class "±?_+P"] in
      check (r.total=8 && r.variables=["?_1";"?_2";"?_3"] &&
             List.filteri (fun i _ -> i=2) (verdicts r)=[Yes]) "anonymous scope";
      let x=List.hd r.catalog and y=List.nth r.catalog 1 in
      expect k (List.nth r.rows 2) ["?_1",x;"?_2",y;"?_3",x] ["±a*+(R±b*)";"±a*+P"];
      check (Result.is_error (G.find k "±?_+(R±b*)")) "ground template accepted hidden slot");
  test "validate before enumeration, including empty catalogs" (fun () ->
      let k = compile "@term A\n@relation R 2" in
      let reject where kind terms = match G.join k terms with
        | Error f when f.kind=kind && f.where=Some where -> ()
        | Error f -> failwith f.message
        | Ok _ -> failwith "accepted bad condition" in
      reject "query" Syntactic [];
      reject "condition 1" Name_resolution G.[Equal ("?x","?y");Class "±?x+A"];
      reject "condition 2" Name_resolution G.[Class "±?_+A";Different ("?_1","?_1")];
      reject "condition 2" Name_resolution G.[Class "±?x+A";Class "±?x+B"];
      reject "condition 2" Syntactic G.[Class "±?x+A";Relation "±?x+(R+A)"];
      reject "condition 1025" Resource_limit (List.init 1025 (fun _ -> G.Class "±?x+A"));
      check ((join k [G.Class "±?x+A"]).rows=[]) "invented name";
      let k = compile "@term A\n@object a*\n@object b*" in
      let many = List.init 64 (fun i -> G.Class (Printf.sprintf "±?x%d+A" i)) in
      (match G.join k many with Error {kind=Resource_limit;_} -> ()
       | _ -> failwith "product overflow"));
  finish "named filters"
