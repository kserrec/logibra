(* Keep original field and token positions beside the linked text. Only
   identifiers and host separators are new. The core and rule parsers
   still decide the grammar, roles, binding order and fragment. *)
open Module_graph
module R = Rule_syntax
module Symbols = Map.Make (struct
  type t = bool * Atomic.atom  (* relation namespace, qualified key *)
  let compare = compare
end)

type declaration = {
  origin : site;
  name : site;
  exported : bool;
  kind : Declarations.kind;
  key : Atomic.atom;
}

type reference = { at : site; key : Atomic.atom; offset : int }
type field = { original : site; linked : string; refs : reference list }
type rule = { origin : site; conditions : field list; head : field }
type line = Declaration of declaration | Claim of field
type t = {
  files : unit_ list;
  entry : unit_;
  symbols : declaration Symbols.t;
  lines : line list;
  rules : rule list;
  source : string;
  sources : R.source list;
  locations : (site * field option) Names.t;
  tuples : int list;
}

let qualify budget owner (name, singular) =
  R.pay budget (64 + String.length owner + String.length name);
  owner ^ "." ^ name, singular

let print (name,singular) = Notation.print_term (Atom {name;singular})

let declaration budget origin cps exported last =
  let code,span =
    if exported then (
      let first = skip cps ~space:true last in
      let keyword,_ = word cps first in
      if not (List.mem keyword ["object";"term";"relation"]) then
        fail origin Syntactic "Expected object, term or relation after @export";
      (* Replace the last separator with @ so the existing declaration
         reader reports the original name and arity columns. *)
      "@" ^ slice cps first (Array.length cps),
      Source.within_line origin.span ~start_offset:(first-1) ~end_offset:(Array.length cps))
    else origin.text,origin.span in
  match Declarations.parse ~code ~span ~raw:origin.source_line ~next_id:1 with
  | Error (_,e) ->
      let at = {origin with span=Option.value e.span ~default:origin.span} in
      safe ~at origin.path e
  | Ok d ->
      let relative p = p.Source.column - origin.span.start_pos.column in
      let name = part origin cps (relative d.name_span.start_pos) (relative d.name_span.end_pos) in
      (match d.kind with
       | Relation 2 when Ground_terms.plain_base (fst d.key) -> ()
       | Relation _ -> fail name Outside_fragment "Expected an unindexed binary relation base"
       | Object | Term -> ());
      {origin;name;exported;kind=d.kind;key=qualify budget origin.owner d.key}

let declaration_text (d:declaration) =
  let key = print d.key in
  match d.kind with
  | Declarations.Term -> "@term " ^ key
  | Object -> "@object " ^ key
  | Relation _ -> "@relation " ^ key ^ " 2"

let scan budget file site cps ~rule start =
  let n = Array.length cps and buffer = Buffer.create 80 in
  let refs = ref [] and body = ref [] and arrow = ref false in
  let first = ref (skip cps ~space:true start) and delta = ref 0 in
  let emit text =
    if Buffer.length buffer + String.length text > Safe.max_source_bytes then
      fail site Resource_limit "Qualified field exceeds 65536 bytes";
    Buffer.add_string buffer text in
  let finish stop =
    let rec trim i =
      if i > !first && Notation.is_whitespace cps.(i-1) then trim (i-1) else i in
    let last = trim stop in
    if last <= !first then fail site Syntactic "Expected a nonempty field";
    let original = part site cps !first last in
    let linked = Buffer.contents buffer in
    let field = {original;linked;refs=List.rev !refs} in
    refs := []; delta := 0; Buffer.clear buffer; field in
  let take i =
    match Notation.first_token ~start:i cps with
    | t -> t
    | exception Notation.Parse_error {message;pos;end_pos} ->
        fail (part site cps pos end_pos) Lexical message in
  let name i (t:Notation.token) =
    let owner,token =
      if t.end_pos<n && cps.(t.end_pos)=0x2e then (
        let prefix = slice cps i t.end_pos in
        let at = part site cps i t.end_pos in
        if not (identifier prefix) then fail at Syntactic "Expected a module qualifier";
        if not (Names.mem prefix file.imports) then
          fail at Name_resolution ("No direct import of " ^ prefix);
        let tok = take (t.end_pos+1) in
        if tok.pos<>t.end_pos+1 then fail at Syntactic "Unexpected space after qualifier";
        prefix,tok)
      else site.owner,t in
    match token.kind with
    | Tok_name {text;singular} ->
        let key = qualify budget owner (text,singular) in
        let at = part site cps i token.end_pos in
        let rendered = print key in
        refs := {at;key;offset=i - !first + !delta} :: !refs;
        delta := !delta + Source.codepoint_length rendered - (token.end_pos-i);
        emit rendered;
        token.end_pos
    | _ -> fail site Syntactic "Expected a name after the module qualifier" in
  let rec scan i =
    let j = skip cps ~space:true i in
    let is_arrow = j+1<n && cps.(j)=0x3d && cps.(j+1)=0x3e in
    if j=n then (
      if rule && not !arrow then fail site Syntactic "Expected => and a rule head";
      List.rev !body,finish j)
    else if rule && (cps.(j)=0x26 || is_arrow) then (
      if !arrow then fail site Syntactic "Expected only one rule head";
      body := finish j :: !body;
      arrow := is_arrow;
      first := skip cps ~space:true (j + if is_arrow then 2 else 1);
      scan !first)
    else (
      if j>i then emit (slice cps i j);
      if rule && cps.(j)=0x3f then (
        let rec variable k =
          if k<n && (Notation.is_ascii_letter cps.(k) || Notation.is_ascii_digit cps.(k)
                     || cps.(k)=0x5f) then variable (k+1) else k in
        let last = variable (j+1) in
        emit (slice cps j last); scan last)
      else
        let t = take j in
        match t.kind with
        | Tok_name _ -> scan (name j t)
        | _ -> emit (slice cps j t.end_pos); scan t.end_pos) in
  scan !first

let check ?(arity=2) (symbols:declaration Symbols.t) (r:reference) relation =
  let name,singular = r.key in
  let key = if relation then fst (Infer.head_roles name 2),singular else r.key in
  match Symbols.find_opt (relation,key) symbols with
  | None -> fail r.at Name_resolution ("Undeclared " ^ (if relation then "relation" else "name"))
  | Some d when d.origin.owner<>r.at.owner && not d.exported ->
      fail r.at Name_resolution ("Private name in " ^ d.origin.owner)
  | Some d when relation && arity<>2 ->
      fail r.at Name_resolution (Printf.sprintf "Expected arity 2 as declared in %s at line %d"
          d.name.path d.name.span.start_pos.line)
  | Some _ -> ()

(* Only name tokens change length. Outside those ranges the distance
   from the previous name is the same in the written and linked fields. *)
let field_error field (e:Safe.failure) =
  let site = field.original in
  let offset pos =
    match List.find_opt (fun r -> r.offset<=pos) (List.rev field.refs) with
    | None -> pos
    | Some r ->
        let after = r.offset + Source.codepoint_length (print r.key) in
        let first = site.span.start_pos.column in
        if pos<after then r.at.span.start_pos.column - first
        else r.at.span.end_pos.column - first + pos - after in
  let at = match e.span with
    | None -> site
    | Some span ->
        let start_offset = offset (span.start_pos.column-1) in
        let end_offset = offset (span.end_pos.column-1) in
        {site with span=Source.within_line site.span ~start_offset ~end_offset} in
  let message = match e.pos with
    | None -> e.message
    | Some pos ->
        let suffix = Printf.sprintf " (at position %d)" pos in
        if String.ends_with ~suffix e.message then
          String.sub e.message 0 (String.length e.message - String.length suffix)
        else e.message in
  fail at (F.safe_kind e.kind) message

let check_claim symbols field =
  match Safe.parse field.linked with
  | Error e -> field_error field e
  | Ok p ->
      let refs = ref field.refs in
      Ast.iter_prop_atoms (fun role _ _ ->
          match !refs with
          | [] -> failwith "Missing module token"
          | r::rest ->
              refs := rest;
              match role with
              | Relation_head arity -> check ~arity symbols r true
              | _ -> check symbols r false) p;
      if !refs<>[] then failwith "Unconsumed module token"

let check_pattern symbols field (p:R.pattern) =
  List.iter (fun r ->
      check symbols r (match p.predicate with
          | Edge _ -> r.offset=p.position.start_pos.codepoint_offset
          | _ -> false)) field.refs

let site_of_line = function Declaration d -> d.origin | Claim field -> field.original
let locate t ?question (e:Safe.failure) =
  let at = match e.where with
    | Some "query" -> Option.map (fun f -> f.original, Some f) question
    | Some where -> Names.find_opt where t.locations
    | None -> None in
  match at with
  | Some (_,Some f) -> field_error f e
  | Some (at,None) -> safe ~at at.path e
  | None -> safe t.entry.header.path e

let validate budget t =
  List.iter (function Claim f -> check_claim t.symbols f | Declaration _ -> ()) t.lines;
  try
    let ctx = R.context budget (R.program budget t.source) in
    let plan = R.prepare budget ctx t.sources in
    List.iter2 (fun r (parsed:R.rule) ->
        List.iter2 (check_pattern t.symbols) r.conditions parsed.conditions;
        check_pattern t.symbols r.head parsed.output) t.rules plan.rules;
    if t.entry.mode=Acyclic then (
      R.pay budget (List.length plan.rules * Safe.max_argument_premises);
      R.check_order ctx plan.rules);
    Runtime.premises ctx.program |> List.filter_map (fun ((o:Runtime.occurrence),p) ->
        R.pay budget (Derive.prop_work p);
        match Ground_terms.classify p with Tuple _ -> Some o.id | Unary _ -> None)
  with R.Reject e -> locate t e

let link budget files =
  let entry = List.hd (List.rev files) in
  let symbols = ref Symbols.empty and lines = ref [] and rules = ref [] in
  let locations = ref Names.empty and count = ref 0 and rule_count = ref 0 in
  let fields = ref 0 and bytes = ref 0 and source = Buffer.create 256 in
  let remember ?field label site = locations := Names.add label (site,field) !locations in
  let field label f =
    incr fields;
    bytes := !bytes + String.length f.linked;
    if !fields>Safe.max_argument_premises || !bytes>Safe.max_argument_bytes then
      fail f.original Resource_limit "Linked rule fields exceed the argument limits";
    remember ~field:f label f.original in
  let add line text =
    let at = site_of_line line in
    incr count;
    if !count>Safe.max_program_propositions || String.length text>Safe.max_source_bytes
       || Buffer.length source + String.length text + (if !count=1 then 0 else 1)
          > Safe.max_program_bytes then fail at Resource_limit "Linked program exceeds the limits";
    remember (Printf.sprintf "line %d" !count) at;
    if !count>1 then Buffer.add_char source '\n';
    Buffer.add_string source text;
    lines := line :: !lines in
  List.iter (fun file -> List.iter (fun origin ->
      let cps = Notation.decode origin.text in
      let keyword,last = word cps 0 in
      if keyword="@rule" then (
        let conditions,head = scan budget file origin cps ~rule:true last in
        incr rule_count;
        let label = Printf.sprintf "rule %d" !rule_count in
        remember label origin;
        List.iteri (fun i -> field (Printf.sprintf "%s condition %d" label (i+1))) conditions;
        field (label ^ " head") head;
        rules := {origin;conditions;head} :: !rules)
      else if origin.text.[0]='@' then (
        let d = declaration budget origin cps (keyword="@export") last in
        let k = (match d.kind with Relation _ -> true | _ -> false),d.key in
        (match Symbols.find_opt k !symbols with
         | Some prev -> fail d.name Name_resolution (Printf.sprintf
             "Duplicate declaration, first at line %d" prev.name.span.start_pos.line)
         | None -> symbols := Symbols.add k d !symbols);
        add (Declaration d) (declaration_text d))
      else (
        let _,claim = scan budget file origin cps ~rule:false 0 in
        add (Claim claim) claim.linked)) file.body) files;
  let rules = List.rev !rules in
  let sources = List.map (fun r ->
      {R.body=List.map (fun f -> f.linked) r.conditions;head=r.head.linked}) rules in
  let t = {files;entry;symbols= !symbols;lines=List.rev !lines;rules;sources;
           source=Buffer.contents source;locations= !locations;tuples=[]} in
  {t with tuples=validate budget t}
