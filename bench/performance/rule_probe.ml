(* Private observer of the actual support callbacks. No kernel edits. *)
open Tfl
open Rule_syntax
module J = Yojson.Basic
open J.Util

external now : unit -> float = "logibra_monotonic"

let require ok message = if not ok then failwith message
let str x = `String x
let int x = `Int x
let list f xs = `List (List.map f xs)
let optional f = function Some x -> f x | None -> `Null
let atom (s,singular) = require singular "non-singular fixture"; str s
let binding xs = list (fun (v,x) -> `List [str v;atom x]) xs

let key k =
  let name = match k.symbol with Edge s -> s | Identity -> "=" | Class _ -> failwith "class" in
  `List (str ((if k.positive then "+" else "-") ^ name) :: List.map atom k.names)

let step (s:Support.step) =
  let reason = match s.reason with
    | Written occurrence -> `List [str "written";str occurrence.text]
    | Reflexive name -> `List [str "reflexive";atom name]
    | Applied a ->
        let parent (k,id) = `List [key k;int id] in
        `List [str "applied";int a.round;int a.rule_id;int a.assignment;
               binding a.binding;list parent a.parents] in
  `List [int s.id;key s.conclusion;reason]

let row (r:Support_query.row) =
  let check (a:Support.answer) =
    `List [key a.question;list int a.support;list int a.opposition;str (Support.name a.state)] in
  `List [int r.index;binding r.binding;list check r.checks;str (Support.name r.state)]

let group (g:Support_query.group) =
  `List [list atom g.values;list int g.members;list int g.witnesses;
         list int g.opponents;str (Support.name g.state)]

let trace program rules expected =
  let budget = Derive.create_work_budget () in
  let used () = budget.limit - budget.remaining in
  let db = Support.index budget program in
  let index = used () in
  let plan = prepare budget db.ctx rules in
  let start = used () and passes = ref [] in
  let evaluate (r:rule) run =
    let reads = ref [] and before = used () in
    let outputs = run (fun k id ->
        reads := `List [key k;optional int id;int (used () - start)] :: !reads) in
    passes := `List [int r.id;int (before-start);int (used ()-start);
                     `List (List.rev !reads)] :: !passes;
    outputs in
  Support.saturate budget db plan evaluate;
  require (Support.evidence db rules = expected) "observer changed evidence";
  ["index",int index; "prepare",int (start-index); "passes",`List (List.rev !passes);
   "closure",int (used ()-start)]

let peak_kib () =
  In_channel.with_open_text "/proc/self/status" (fun ic ->
      let rec loop () =
        let line = input_line ic in
        if String.starts_with ~prefix:"VmHWM:" line then
          Scanf.sscanf line "VmHWM: %d kB" Fun.id
        else loop () in
      loop ())

let solve request source rules conditions columns =
  let program = Result.get_ok (Runtime.compile source) in
  let select budget = Support_query.select ~rules ?max_work:budget program conditions ~columns in
  Gc.full_major ();
  let alloc = Gc.allocated_bytes () and cpu = Sys.time () in
  let start = now () in
  let answer = select None in
  let wall = now () -. start in
  let cpu = Sys.time () -. cpu and allocated = Gc.allocated_bytes () -. alloc in
  let live = (Gc.stat ()).live_words in
  let result = match answer with
    | Ok r -> r
    | Error f -> failwith ("unexpected selection failure: " ^ f.message) in
  let work = result.work in
  let below = match select (Some (work-1)) with
    | Error ({kind=Safe.Resource_limit;_} as f) ->
        let pos (p:Source.position) = `List [int p.codepoint_offset;int p.line;int p.column] in
        let span (s:Source.span) = `List [pos s.start_pos;pos s.end_pos] in
        `List [str (Safe.kind_name f.kind);str f.message;optional str f.where;
               optional span f.span;optional str f.source_line;optional int f.pos;optional int f.end_pos]
    | _ -> failwith "missing refusal below completion" in
  require (select (Some work) = answer) "exact completion after refusal";
  require (select (Some (work+1)) = answer) "above completion";
  require (select None = answer) "recovery";
  let history = trace program rules result.evidence in
  let checked = Result.get_ok (Evidence.check request (Evidence_data.Groups result)) in
  let wire = Result.get_ok (Evidence.export checked) in
  `Assoc (["work",int work; "below",below; "wire",str wire;
           "steps",list step result.evidence.steps; "rows",list row result.rows;
           "groups",list group result.groups;
           "metrics",`List [`Float (1000.*.wall);`Float (1000.*.cpu);`Float allocated;
                            int live;int (peak_kib ())]]
          @ history)

let process cross j =
  let field k x = member k x |> to_string in
  let strings k x = member k x |> to_list |> List.map to_string in
  let source = field "source" j in
  let rules = member "rules" j |> to_list |> List.map (fun r ->
      {body=strings "body" r;head=field "head" r}) in
  let conditions = strings "conditions" j and columns = strings "columns" j in
  let request cols = Evidence_data.Selection (source,rules,conditions,cols) in
  let expected = request columns in
  if cross then (
    let wire = field "wire" j in
    let record = Result.get_ok (Evidence.replay ~expected wire) in
    require (Evidence.export record = Ok wire) "changed re-export";
    require (Evidence.replay ~expected:(request (List.rev columns)) wire =
             Error Evidence.Different_request) "wrong request";
    require (Evidence.replay ~expected ~max_work:1 wire = Error Evidence.Limit) "low work";
    `Bool true)
  else solve expected source rules conditions columns

let () =
  let cross = match Sys.argv.(1) with
    | "cross" -> true | "solve" -> false | _ -> invalid_arg "mode" in
  try while true do
    let input = J.from_string (read_line ()) in
    print_endline (J.to_string (process cross input))
  done with End_of_file -> ()
