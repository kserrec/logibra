open Module_graph
module L = Module_link
type t = L.t

let load ?max_work ~root ~entry () =
  run ?max_work entry (fun budget -> Module_graph.load budget ~root ~entry |> L.link budget)

let files (t:t) = List.map (fun file -> file.header.owner,file.header.path) t.files
let profile (t:t) = Rule_engine.profile t.entry.mode

type project = {
  snapshot : t;
  entry : string;
  data : string list;
  fingerprint : string;
  max_work : int;
  work : int;
}

let compiler = Compiler_id.identity
let language = Project_manifest.language
let project_schema = Project_manifest.schema

let build ?max_work path =
  run ?max_work path (fun budget ->
      let snapshot,data,fingerprint = Project_build.build budget path in
      {snapshot;entry=snapshot.entry.header.path;data;fingerprint;
       max_work=budget.limit;work=budget.limit-budget.remaining})

let program (t:t) = t.source,t.sources

type origin = { owner : string; path : string; span : Source.span; text : string }
type source = { header : origin; contents : string }
type declaration = {
  site : origin;
  name : origin;
  kind : Declarations.kind;
  key : Atomic.atom;
  exported : bool;
  premise_id : int option;
}
type rule = { site : origin; conditions : origin list; head : origin }
type grounding = {
  round : int;
  rule_id : int;
  assignment : int;
  bindings : (string * int) list;
  premise_id : int option;
}

(** Premises and rules are in one-based proof order. Bindings cite the
    object declaration's premise. Alternative derivations have no new ID.
    The source records include private text and comments. *)
type provenance = {
  sources : source list;
  premises : origin list;
  tuples : int list;
  declarations : declaration list;
  rules : rule list;
  question : origin;
  groundings : grounding list;
}

type evidence = { provenance : provenance; proof : Rule_engine.certificate }
type report = { evidence : evidence; work : int }

let question budget (t:t) text =
  let path = "<query>" in
  if String.length text>Safe.max_source_bytes then
    stop Resource_limit path "Module question exceeds 65536 bytes";
  Derive.consume_work budget (64 + 2 * String.length text);
  let site span source_line = {owner=t.entry.header.owner;path;span;source_line;text} in
  let cps = match Notation.decode text with
    | cps -> cps
    | exception Notation.Parse_error {message;pos;end_pos} ->
        let span = Source.span_of_range text (Source.range ~start_offset:pos ~end_offset:end_pos) in
        let line = Source.line_text text span.start_pos.line |> Option.value ~default:"" in
        fail (site span line) Lexical (message_at_source (Some pos) message) in
  (match String.index_opt text '\n' with
   | None -> ()
   | Some byte ->
       let source_line = String.sub text 0 byte in
       let start_offset = Source.codepoint_length source_line in
       let span = Source.span_of_range text (Source.range ~start_offset
           ~end_offset:(start_offset+1)) in
       fail (site span source_line) Syntactic "Expected a single-line question");
  let span = Source.span_on_line ~line:1 ~line_offset:0 ~column_offset:0
      (Source.range ~start_offset:0 ~end_offset:(Array.length cps)) in
  let site = site span text in
  let _,field = L.scan budget t.entry site cps 0 in
  L.check_claim t.symbols field;
  site,field

let provenance budget (t:t) goal (proof:Rule_engine.certificate) =
  let pay = Derive.consume_work budget in
  let origin (s:site) =
    pay (64 + String.length s.owner + String.length s.path + String.length s.text);
    {owner=s.owner;path=s.path;span=s.span;text=s.text} in
  let sources = List.map (fun (file:unit_) ->
      pay (String.length file.contents);
      {header=origin file.header;contents=file.contents}) t.files in
  let rules = List.map (fun (r:L.rule) ->
      let field (f:L.field) = origin f.original in
      {site=origin r.origin;conditions=List.map field r.conditions;head=field r.head}) t.rules in
  let objects = ref Atomic.Atoms.empty and next = ref 0 and declarations = ref [] in
  let allocate () = incr next; !next in
  let premises = List.filter_map (fun line ->
      let site = origin (L.site_of_line line) in
      match line with
      | L.Claim _ -> ignore (allocate ()); Some site
      | Declaration d ->
          let premise_id = match d.kind with
            | Relation _ -> None
            | Term -> Some (allocate ())
            | Object ->
                let id = allocate () in
                objects := Atomic.Atoms.add d.key id !objects;
                Some id in
          declarations := {site;name=origin d.name;kind=d.kind;key=d.key;
                           exported=d.exported;premise_id} :: !declarations;
          Option.map (fun _ -> site) premise_id) t.lines in
  (* Only first producers extend the snapshot. Match exactly the order
     in which Rule_engine.snapshot appends their conclusions. *)
  let groundings = ref [] in
  List.iteri (fun i (r:Rule_engine.round) ->
      let record fresh (a:Rule_engine.application) =
        pay 64;
        let bindings = List.map (fun (variable,atom) ->
            pay (32 + String.length variable + String.length (fst atom));
            variable,Atomic.Atoms.find atom !objects) a.binding in
        let premise_id = if fresh then Some (allocate ()) else None in
        groundings := {round=i+1;rule_id=a.rule_id;assignment=a.assignment;
                       bindings;premise_id} :: !groundings in
      List.iter (record true) r.additions;
      List.iter (record false) r.alternatives) proof.rounds;
  {sources;premises;tuples=t.tuples;declarations=List.rev !declarations;rules;
   question=origin goal;groundings=List.rev !groundings}

let evaluate budget cancelled (t:t) text supplied =
  let goal,field = question budget t text in
  let proof =
    try Rule_engine.evaluate t.entry.mode cancelled budget supplied
        ~source:t.source ~rules:t.sources ~goal:field.linked
    with Rule_syntax.Reject e -> L.locate t ~question:field e in
  let provenance = provenance budget t goal proof in
  {proof;provenance}

let ask ?max_work ?(cancelled=fun () -> false) (t:t) text =
  run ?max_work t.entry.header.path (fun budget ->
      let evidence = evaluate budget cancelled t text None in
      {evidence;work=budget.limit-budget.remaining})

let replay budget cancelled t text evidence =
  try
    let checked = evaluate budget cancelled t text (Some evidence.proof) in
    checked.provenance = evidence.provenance
  with Rule_engine.Invalid -> false

let verify ?max_work ?(cancelled=fun () -> false) (t:t) text evidence =
  run ?max_work t.entry.header.path (fun budget -> replay budget cancelled t text evidence)

let sources (t:t) =
  t.entry.header.path,List.map (fun (f:unit_) -> f.header.path,f.contents) t.files

let verify_sources ?max_work ~entry ~files text evidence =
  run ?max_work entry (fun budget ->
      let t = restore budget ~entry files |> L.link budget in
      replay budget (fun () -> false) t text evidence)
