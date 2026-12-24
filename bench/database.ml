(* Offline, single-process measurements. Validate the complete wire record
   outside the timed loop, including the deterministic work cutoff. *)
open Tfl
open Answer_policy
module D = Evidence_data
module G = Runtime.Ground
module S = Runtime.Signed
module R = Rule_engine

let read path =
  match Source_file.read_text path with
  | Ok text -> text
  | Error e -> failwith e.message

let compile text = Result.get_ok (Runtime.compile text)
let require label ok = if not ok then failwith label
let get = function Ok v -> v | Error (f:Safe.failure) -> failwith f.message
let ceiling = Derive.default_max_work

let records = ref false
let reference = ref false
let sample label source batch run inspect =
  let status,work,wire = inspect (run ()) in
  if !records then Printf.printf "%s\t%s\t%s\n" label status wire
  else (
    let samples = Array.init 11 (fun _ ->
        Gc.full_major ();
        let start = Unix.gettimeofday () in
        for _ = 1 to batch do ignore (Sys.opaque_identity (run ())) done;
        (Unix.gettimeofday () -. start) *. 1000. /. float batch) in
    Array.sort Float.compare samples;
    Printf.printf "%-19s %7d %-16s %9s %8d %10.4f\n%!"
      label (String.length source) status work (String.length wire) samples.(5))

let record status work request proof =
  let checked = Result.get_ok (Evidence.check request proof) in
  let wire = Result.get_ok (Evidence.export checked) in
  ignore (Result.get_ok (Evidence.replay ~expected:request wire));
  status, string_of_int work, wire

let readers source =
  let program = compile source and query = "±?who+Reader" in
  let scan label limit expected suffix =
    sample label source 50 (fun () -> S.find ~max_work:limit program query)
      (fun r ->
        let r : S.bindings = get r in
        let unchecked = match r.coverage with
          | Complete -> []
          | Partial {reason=Work_limit;unchecked} ->
              List.map (fun (e:Object_catalog.entry) -> e.key) unchecked
          | _ -> failwith label in
        require label (unchecked=suffix &&
          List.map (fun (b:S.binding) -> verdict b.evidence.result.answer) r.rows=expected);
        record (if unchecked=[] then "3/3" else "1/3") r.spent
          (D.Signed_find {source;query;limit}) (D.Signed_rows r))
  in
  scan "readers" ceiling [Yes;No;Open] [];
  scan "readers-20k" 20000 [Yes] ["Ben",true;"Cal",true]

let relations () =
  let source = "±Ada*+(Reads±Book*)\n±Ben*−(Reads±Book*)\n±X'+Ada*\n@object \"?who\"*" in
  let program = compile source in
  let query = "±Book*+(Reads₂₁±Ada*)" in
  sample "ground-converse" source 100 (fun () -> G.ask program query)
    (fun r ->
      let r : G.question G.report = get r in
      require "ground" (verdict r.result.answer=Yes);
      record "yes" r.work (D.Ground_ask {source;query}) (D.Ground_answer r));
  let query = "±?who+(Reads±?what)" in
  sample "pairs" source 5 (fun () -> G.find program query)
    (fun r ->
      let r : G.bindings = get r in
      require "pairs" (r.coverage=Complete && List.length r.rows=25);
      record "25/25" r.spent (D.Ground_find {source;query;limit=ceiling}) (D.Ground_rows r))

let library source =
  sample "compile-library" source 100 (fun () -> compile source)
    (fun p -> require "catalog" (List.length (Runtime.named_objects p)=3); "compiled","-","");
  let program = compile source in
  let query = G.[Class "±?reader+(+Reader−Staff)"; Relation "±?reader+(Reads±?book)";
                 Class "±?book+Book"] in
  sample "library-join" source 5 (fun () -> G.join program query)
    (fun r ->
      let r : G.joined = get r in
      require "join" (r.coverage=Complete && List.length r.rows=9 &&
        List.length (List.filter (fun (c:G.combined) -> c.verdict=Yes) r.rows)=2);
      record "9/9" r.spent (D.Ground_join {source;query;limit=ceiling}) (D.Join r))

let rules = Rule_syntax.[
  {body=["±?x+(Edge±?y)"]; head="±?x+(Path±?y)"};
  {body=["±?x+(Path±?m)";"±?m+(Edge±?y)"]; head="±?x+(Path±?y)"}
]

let graph edges =
  String.concat "\n" (["@relation Edge 2";"@relation Path 2";
        "@object a*";"@object b*";"@object c*";"@object d*"] @
      List.map (fun (x,y) -> "±"^x^"*+(Edge±"^y^"*)") edges)

let paths label edges goal expected limit =
  let source = graph edges in
  let mode = R.Incremental in
  let ask = if !reference then R.ask_reference else R.ask in
  sample label source 1 (fun () -> ask ~mode ~max_work:limit ~source ~rules ~goal ())
    (fun result -> match expected,result with
      | None,Error {Safe.kind=Resource_limit;_} -> "resource_limit","-",""
      | None,_ -> failwith (label ^ " expected a work refusal")
      | Some expected,r ->
          let r : R.report = get r in
          let rounds = r.evidence.rounds in
          let count = List.fold_left (fun n (s:R.round) -> n+List.length s.additions) 0 rounds in
          require label (count=expected && verdict r.evidence.answer=Yes);
          record (Printf.sprintf "%d paths" count) r.work
            (D.Rules (mode,{source;rules;goal})) (D.Rule_rounds r.evidence))

let chain = ["a","b";"b","c";"c","d"]
let cycle = chain @ ["d","a"]
let cycle_goal = "±d*+(Path±d*)"

let show_plan () =
  let p = get (R.plan ~mode:Incremental ~indexed:(not !reference)
                 ~source:(graph cycle) ~rules ~goal:cycle_goal ()) in
  let replay = match p.replay_strategy with
    | Indexed_atoms -> "indexed atoms" | Source_terms -> "source terms" in
  Printf.printf "%s, %s, %d names, %d initial assignments, %d planning units\n"
    p.rule_profile replay p.catalog_size p.total_assignments p.planning_work;
  List.iteri (fun i group ->
      List.iter (fun (r:R.planned_rule) ->
          Printf.printf "Component %d  rule %d  order %s  assignments %d  stable inputs %s\n"
            (i+1) r.definition.id (String.concat " " r.definition.variables) r.assignments
            (String.concat "," (List.map string_of_int r.stable_conditions))) group)
    p.components

let measure () =
  if not !records then print_endline "workload             source status                work    bytes  median-ms";
  library (read "examples/library.tfl");
  readers (read "examples/readers.tfl");
  relations ();
  paths "chain" chain "±a*+(Path±d*)" (Some 6) ceiling;
  paths "diamond" ["a","b";"a","c";"b","d";"c","d"] "±a*+(Path±d*)" (Some 5) ceiling;
  paths "cycle" cycle cycle_goal (Some 16) ceiling;
  paths "chain-limit" chain "±a*+(Path±d*)" None 1

let () =
  let plan = ref false in
  Arg.parse ["--records", Arg.Set records, "write stable evidence instead of timings";
             "--plan", Arg.Set plan, "show the four-cycle schedule";
             "--reference", Arg.Set reference, "use direct source replay for rule evaluation"]
    (fun _ -> raise (Arg.Bad "unexpected argument")) "database [--reference] [--records | --plan]";
  if !plan && !records then (prerr_endline "Choose either --plan or --records"; exit 2);
  if !plan then show_plan () else measure ()
