open Harness
open Tfl.Answer_policy
module G = Tfl.Runtime.Ground
module R = Tfl.Runtime

let ok = function Ok v -> v | Error (e:Tfl.Safe.failure) -> failwith e.message
let compile s = R.compile s |> Result.get_ok
let join k terms = ok (G.join k terms)
let verdicts (r:G.joined) = List.map (fun (row:G.combined) -> row.verdict) r.rows
let library =
  let root = if Sys.file_exists "../examples/library.tfl" then "../" else "" in
  let input = open_in_bin (root ^ "examples/library.tfl") in
  Fun.protect ~finally:(fun () -> close_in input)
    (fun () -> really_input_string input (in_channel_length input))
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
  test "group once and keep each contributing book and its three reports" (fun () ->
      let k = compile (library^"\n±Ada*+(Reads±Blue*)") in
      let project columns = ok (G.select k conditions ~columns) in
      let r = project ["?reader"] in
      check (r.groups=[{values=["Ada",true];witnesses=[1;2]}] && r.conflicts=[]
             && not r.inconsistent && r.checked.rows=(join k conditions).rows)
        "lost contributors or duplicated a name";
      check ((project []).groups=[{values=[];witnesses=[1;2]}]) "zero columns";
      check ((project ["?book";"?reader"]).groups =
             [{values=["Blue",true;"Ada",true];witnesses=[1]};
              {values=["Gold",true;"Ada",true];witnesses=[2]}]) "column order";
      List.iter (fun columns -> match G.select k conditions ~columns with
          | Error {kind=Name_resolution;where=Some "projection";_} -> ()
          | _ -> failwith "bad columns")
        [["?reader";"?reader"];["?missing"];["?_1"]]);
  test "aliases stay separate and hidden choices remain visible to verification" (fun () ->
      let k = compile "±a*+b*\n±a*+(R±a*)" in
      let terms = G.[Relation "±?x+(R±?_)"] in
      let r = ok (G.select k terms ~columns:["?x"]) in
      check (r.groups = [{values=["a",true];witnesses=[0;1]};
                         {values=["b",true];witnesses=[2;3]}]) "aliases collapsed";
      check (Result.is_error (G.select k terms ~columns:["?_1"])) "exposed hidden name");
  test "a last-row positive on a partial page cannot imply absence" (fun () ->
      let k = compile "@object a*\n@object b*\n±c*+P" in
      let select ?max_work () = ok (G.select ?max_work k [G.Class "±?x+P"] ~columns:["?x"]) in
      let full = select () in
      let cut = select ~max_work:(full.checked.spent-1) () in
      check (full.groups=[{values=["c",true];witnesses=[2]}] &&
             cut.groups=[] && cut.checked.coverage=Partial {next=2;reason=Work_limit})
        "late answer or cutoff lost";
      let large = String.make 65522 'Z' in
      let k = compile ("@object "^large^"*\n@term A\n@relation LongerRelation 2") in
      let r = ok (G.select k G.[Class "±?x+A";Relation "±?x+(LongerRelation±?x)"]
                    ~columns:[]) in
      check (r.checked.coverage=Partial {next=0;reason=Ground_size} &&
             r.checked.rows=[] && r.groups=[]) "incomplete row counted");
  test "a late conflict stays visible alongside groups and a closed empty base" (fun () ->
      (* A coherent, consistent checked file cannot produce a conflict
         late. Exercise the aggregation policy with mixed statuses. *)
      let groups,conflicts = Tfl.Projection.collect []
          [[] ,Yes; [],Open; [],Yes; [],Conflict] in
      check (groups=[{values=[];witnesses=[0;2]}] && conflicts=[3]) "late conflict";
      let k = compile "+A−A" in
      let r = ok (G.select k [G.Class "±?x+A"] ~columns:[]) in
      check (r.inconsistent && r.checked.total=0 && r.groups=[]) "empty conflict";
      let k = compile "±a*+A\n±a*−A" in
      let r = ok (G.select k [G.Class "±?x+A"] ~columns:[]) in
      check (r.inconsistent && r.conflicts=[0] && r.groups=[]) "conflict published as support");
  test "all individuals named, reader exists, no named reader is certain" (fun () ->
      let k = compile "−(−a*)+b*\n+Reader+Reader" in
      let r = ok (G.select k [G.Class "±?x+Reader"] ~columns:["?x"]) in
      check (r.groups=[] && r.checked.coverage=Complete && verdicts r.checked=[Open;Open])
        "wrong empty projection";
      check (verdict (ok (G.ask k "+Reader+Reader")).result.answer=Yes) "existence lost";
      List.iter (fun mask ->
          let model : Atomic_reference.model =
            {size=2; names=[Tfl.Notation.parse_term "a*",0; Tfl.Notation.parse_term "b*",1];
             predicates=[Tfl.Notation.parse_term "Reader",mask]} in
          let holds s = Atomic_reference.holds model (p s) in
          check (holds "−(−a*)+b*" && holds "+Reader+Reader" &&
                 holds "±a*+Reader" = (mask=1) && holds "±b*+Reader" = (mask=2))
            "wrong sole reader") [1;2]);
  finish "named filters"
