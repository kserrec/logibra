module F = Source_file

(* Never store a mutable proof table in a session. Capture its initial
   persistent maps and lists before rule closure can extend them. *)
type initial_index = {
  cost : int;
  problem : Ground_terms.problem;
  links : Support_identity.link Atomic.Atoms.t;
  by_key : int list Rule_syntax.Keys.t;
  reversed : Support.step list;
  count : int;
}

let initial_index cost {Support.ctx; links; by_key; reversed; count} =
  {cost; problem=ctx.problem; links; by_key; reversed; count}

let restore program {problem; links; by_key; reversed; count; cost=_} =
  let ctx = {Rule_syntax.program; problem; catalog=Runtime.named_objects program} in
  {Support.ctx; links; by_key; reversed; count}

type t = {
  loaded : F.loaded;
  mutable index : initial_index option;
  mutable closure : Session_rules.t option;
  mutable consistency : Runtime.consistency_result option;
}
type edit = Add of string | Replace of int * string | Retract of int

let of_loaded loaded = {loaded; index=None; closure=None; consistency=None}
let compile ?(path="<session>") text = Result.map of_loaded (F.compile ~path text)
let snapshot s = s.loaded
let source s = F.source s.loaded
let runtime s = F.runtime s.loaded

let check_consistency s =
  match s.consistency with
  | Some result -> Ok result
  | None ->
      Result.map (fun result -> s.consistency <- Some result; result)
        (Runtime.check_consistency (runtime s))

let index s (budget:Derive.work_budget) =
  match s.index with
  | Some base when base.cost <= budget.remaining ->
      if base.cost > 0 then Rule_syntax.pay budget base.cost;
      restore (runtime s) base
  | _ ->
      (* A short allowance must fail at the same field as a fresh scan. *)
      let before = budget.remaining in
      let db = Support.index budget (runtime s) in
      s.index <- Some (initial_index (before-budget.remaining) db);
      db

let integrity ?max_work ?(rules=[]) s constraints =
  Rule_syntax.run ?max_work (fun budget ->
      let close budget db = function
        | [] -> s.closure <- None
        | rules -> s.closure <- Some (Session_rules.close s.closure budget db rules)
      in
      Integrity.evaluate budget (index s budget) ~close rules constraints)

let inherit_results s loaded =
  let old = runtime s and next = F.runtime loaded in
  match s.index,s.consistency with
  | None,None -> {s with loaded}
  | index,consistency ->
      let before = Runtime.premises old and after = Runtime.premises next in
      (* Consistency uses ordered trees. The index also contains located
         proof inputs and is valid only with the same names and spans. *)
      let same_prop (_,p) (_,q) = Ast.prop_eq p q in
      let consistency = match consistency with
        | Some _ when List.equal same_prop before after -> consistency
        | _ -> None in
      let index = match index with
        | Some _ when before=after &&
                      Runtime.declarations old = Runtime.declarations next &&
                      Runtime.named_objects old = Runtime.named_objects next -> index
        | _ -> None in
      {loaded; index; closure=s.closure; consistency}

(* Locate LF boundaries in bytes. The compiler computes all public spans
   in code points, including those of lines after the edit. *)
let bounds text target =
  let size = String.length text in
  let rec find line start =
    if start >= size || line > target then None
    else
      let stop = Option.value ~default:size (String.index_from_opt text start '\n') in
      if line = target then Some (start,stop)
      else find (line+1) (stop+1)
  in
  find 1 0

let apply session edit =
  let text = source session and path = F.path session.loaded in
  let size = String.length text in
  let fail kind message =
    Error [{ F.kind; path; message; line=None; column=None; span=None; source_line=None }]
  in
  let splice start stop line =
    let length = size - (stop-start) + String.length line in
    if length > Safe.max_program_bytes then
      fail Resource_limit "Edit exceeds the program byte limit"
    else
      let candidate = Buffer.create length in
      Buffer.add_substring candidate text 0 start;
      Buffer.add_string candidate line;
      Buffer.add_substring candidate text stop (size-stop);
      Result.map (inherit_results session) (F.compile ~path (Buffer.contents candidate))
  in
  let at target change =
    match bounds text target with
    | None -> fail Syntactic (Printf.sprintf "No source line %d in this session" target)
    | Some (start,stop) -> change start stop
  in
  match edit with
  | Add line | Replace (_,line) when String.length line > Safe.max_source_bytes ->
      fail Resource_limit "Edit exceeds the program line byte limit"
  | Add line | Replace (_,line) when line = "" || String.contains line '\n' ->
      fail Syntactic "Expected one nonempty physical line"
  | Add line ->
      let prefix = if size = 0 || text.[size-1] = '\n' then "" else "\n" in
      splice size size (prefix ^ line)
  | Replace (target,line) -> at target (fun start stop -> splice start stop line)
  | Retract target -> at target (fun start stop -> splice start (min (stop+1) size) "")
