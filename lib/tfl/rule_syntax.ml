(* Host rules have separate fields. Reuse the core lexer for names and
   signs, adding variables only at participant positions. *)
type source = { body : string list; head : string }
type symbol = Class of string | Edge of string | Identity
type key = { symbol : symbol; positive : bool; names : Atomic.atom list }
module Keys = Map.Make (struct type t = key let compare = compare end)
module Symbols = Set.Make (struct type t = symbol let compare = compare end)
type slot = { value : Relation_query.value; span : Source.span }
type pattern = {
  text : string; where : string; predicate : symbol; sign : bool;
  position : Source.span; slots : slot list; reverse : bool;
}
type rule = { id : int; conditions : pattern list; output : pattern; variables : string list }
type context = {
  program : Runtime.program;
  problem : Ground_terms.problem;
  catalog : Object_catalog.entry list;
}
type plan = { context : context; rules : rule list; instances : int }

exception Reject of Safe.failure
let get = function Ok x -> x | Error f -> raise (Reject f)
let reject ?(kind=Safe.Outside_fragment) ?(span:Source.span option) where text message =
  let offset f = Option.map (fun s -> (f s).Source.codepoint_offset) span in
  raise (Reject {Safe.kind;message;where=Some where;span;
    pos=offset (fun s -> s.start_pos); end_pos=offset (fun s -> s.end_pos);
    source_line=Option.bind span (fun s -> Source.line_text text s.start_pos.line)})

let run ?(max_work=Derive.default_max_work) f =
  if max_work <= 0 then Error (Safe.resource_failure "No rule work available")
  else
    Safe.guard ~where:"rules" (fun () ->
        try Ok (f (Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) ()))
        with Reject failure -> Error failure) |> Result.join

let pay = Derive.consume_work

let context budget program =
  let problem,_ = get (Runtime.Ground.prepare budget program) in
  {program; problem; catalog=Runtime.named_objects program}

let program budget source =
  pay budget (128 + String.length source);
  match Runtime.compile source with
  | Ok p -> p
  | Error (first::_) -> raise (Reject first)
  | Error [] -> failwith "Compilation failed without a diagnostic"

let parse budget ctx ~where text =
  let open Notation in
  Option.iter (fun f -> raise (Reject f)) (Safe.source_too_large ~where text);
  pay budget (128 + 4 * String.length text);
  let range start_offset end_offset =
    Source.span_of_range text (Source.range ~start_offset ~end_offset) in
  let fail ?kind span = reject ?kind ~span where text in
  let token_span (t:token) = range t.pos t.end_pos in
  let fixed (name,singular) = Infer.is_fixed_ref (Ast.Atom {name;singular}) in
  let known key span =
    if not (Atomic.Atoms.mem key (Ground_terms.vocabulary ctx.problem).indices) then
      fail ~kind:Name_resolution span "Unknown name or class in rule" in
  try
    let cps = decode text and i = ref 0 in
    let n = Array.length cps in
    let space () = while !i < n && is_whitespace cps.(!i) do incr i done in
    let take () =
      let t = first_token ~start:!i cps in
      i := t.end_pos; t in
    let need kind message =
      let t = take () in
      if t.kind <> kind then fail ~kind:Syntactic (token_span t) message in
    let variable () = space (); !i<n && cps.(!i)=0x3f in
    let participant () =
      if variable () then (
        let start = !i in
        incr i;
        while !i<n && (is_ascii_letter cps.(!i) || is_ascii_digit cps.(!i)
                       || cps.(!i)=0x5f) do incr i done;
        let span = range start !i in
        if !i=start+1 || not (is_ascii_letter cps.(start+1)) then
          fail ~kind:Syntactic span "Expected a named variable beginning with a letter";
        let name = Program.cps_to_string (Array.sub cps start (!i-start)) in
        {value=Variable name;span})
      else
        let t = take () in
        let span = token_span t in
        match t.kind with
        | Tok_name {text=name;singular} when fixed (name,singular) ->
            known (name,singular) span; {value=Fixed (name,singular);span}
        | _ -> fail span "Expected a variable or a known fixed name" in
    need Tok_wild "Expected ± before the subject";
    let left = participant () in
    let t = take () in
    let sign = match t.kind with
      | Tok_plus -> true | Tok_minus -> false
      | _ -> fail ~kind:Syntactic (token_span t) "Expected a signed condition" in
    let predicate,position,slots,reverse =
      if variable () then
        let right = participant () in Identity,token_span t,[left;right],false
      else
        let tok = take () in
        let at = token_span tok in
        match tok.kind with
        | Tok_name {text=name;singular} ->
            let key = name,singular in
            known key at;
            if fixed key then Identity,token_span t,[left;{value=Fixed key;span=at}],false
            else Class name,at,[left],false
        | Tok_lparen ->
            let head = take () in
            let loc = token_span head in
            let base,roles = match head.kind with
              | Tok_name {text=name;singular=false} ->
                  (try Ground_terms.head_roles name 2
                   with Infer.Engine_error msg -> fail loc msg)
              | _ -> fail loc "Expected a binary relation" in
            if not (Ground_terms.Relations.mem (base,2) (Ground_terms.relations ctx.problem)) then
              fail ~kind:Name_resolution loc "Unknown binary relation or wrong arity";
            need Tok_wild "Expected ± before the object";
            let right = participant () in
            need Tok_rparen "Expected the end of the binary fact";
            Edge base,loc,[left;right],roles=[2;1]
        | _ -> fail at "Expected a class, identity test or binary relation" in
    need Tok_eof "Unexpected input after a rule field";
    {text;where;predicate;sign;position;slots;reverse}
  with Parse_error {message;pos;end_pos} -> fail ~kind:Lexical (range pos end_pos) message

let error pattern message =
  reject ~span:pattern.position pattern.where pattern.text message

(* A generated question is an implementation detail. Locate every
   refusal, including a work stop in search, at the user's rule field. *)
let within p f =
  let stop kind message = reject ~kind ~span:p.position p.where p.text message in
  try f () with
  | Reject e when e.kind<>Safe.Internal -> stop e.kind e.message
  | Derive.Work_limit_exceeded n -> stop Resource_limit (Derive.work_limit_message n)
  | Safe.Resource_exhausted (_,message) -> stop Resource_limit message

let bind vars ~introduce pattern =
  List.iter (fun slot -> match slot.value with
      | Relation_query.Fixed _ -> ()
      | Variable name when List.mem name !vars -> ()
      | Variable name when introduce -> vars := name :: !vars
      | Variable _ -> reject ~span:slot.span pattern.where pattern.text
          "Unbound variable. Bind it in a body fact first") pattern.slots

let parse_body budget ctx ~where fields =
  let vars = ref [] and fact = ref false in
  let conditions = List.mapi (fun i text ->
      let where = Printf.sprintf "%s condition %d" where (i+1) in
      let p = parse budget ctx ~where text in
      let introduce = p.predicate <> Identity in
      if introduce then fact := true;
      bind vars ~introduce p; p) fields in
  if not !fact then reject where "" "A rule body needs at least one signed fact";
  conditions,List.rev !vars

let parse_rule budget ctx index src =
  let id = index+1 in
  let where = Printf.sprintf "rule %d" id in
  let conditions,variables = parse_body budget ctx ~where src.body in
  let output = parse budget ctx ~where:(where^" head") src.head in
  if output.predicate=Identity then error output "Identity is only a body filter";
  bind (ref variables) ~introduce:false output;
  {id;conditions;output;variables}

let ground pattern assignment =
  let names = List.map (fun s -> match s.value with
      | Relation_query.Fixed k -> k
      | Variable x -> (List.assoc x assignment).Object_catalog.key) pattern.slots in
  {symbol=pattern.predicate;positive=pattern.sign;
   names=if pattern.reverse then List.rev names else names}

let binding budget assignment =
  List.map (fun (variable,entry) ->
      let key = entry.Object_catalog.key in
      (* Both strings recur in every serialized proof or answer row. *)
      pay budget (64 + 4 * (String.length variable + String.length (fst key)));
      variable,key) assignment

let weight key =
  let symbol = match key.symbol with Identity -> 0 | Class n | Edge n -> String.length n in
  List.fold_left (fun cost (name,_) -> cost+String.length name) (64+symbol) key.names

let print_key key =
  let atom (name,singular) = Ast.Atom {name;singular} in
  let subject,predicate = match key.symbol,key.names with
    | Class name,[x] -> x,atom (name,false)
    | Edge name,[x;y] -> x,Ast.Rel {head=atom (name,false);objects=[Infer.st Wild (atom y)]}
    | Identity,[x;y] -> x,atom y
    | _ -> invalid_arg "Invalid ground key" in
  Notation.print_proposition {subject=Infer.st Wild (atom subject);
      predicate=Infer.st (if key.positive then Plus else Minus) predicate}

let render budget key =
  pay budget (4 * weight key);
  let text = print_key key in
  Option.iter (fun f -> raise (Reject f)) (Safe.source_too_large ~where:"ground rule" text);
  text

(* Only declaration-only, single-polarity outputs can be scheduled
   without checking indirect dependencies through TFL. *)
let feedback ctx rules =
  let declared = List.fold_left (fun set (d:Declarations.declaration) ->
      match d.kind with
      | Term -> Symbols.add (Class (fst d.key)) set
      | Relation 2 -> Symbols.add (Edge (fst d.key)) set
      | _ -> set) Symbols.empty (Runtime.declarations ctx.program) in
  let used = List.fold_left (fun set ((o:Runtime.occurrence),p) ->
      if List.exists (fun (d:Declarations.declaration) -> d.statement_id=Some o.id)
          (Runtime.declarations ctx.program) then set
      else match Ground_terms.classify p with
        | Tuple t -> Symbols.add (Edge (fst t.relation)) set
        | Unary _ ->
            let found = ref set in
            Ast.iter_prop_atoms (fun _ name singular ->
                if not singular then found := Symbols.add (Class name) !found) p;
            !found) Symbols.empty (Runtime.premises ctx.program) in
  List.find_opt (fun r ->
      let h = r.output in
      not (Symbols.mem h.predicate declared) || Symbols.mem h.predicate used ||
      List.exists (fun s -> s.output.predicate=h.predicate && s.output.sign<>h.sign)
        rules) rules

let check_order ctx rules =
  let state = Array.make (List.length rules + 1) 0 in
  let rec visit rule =
    if state.(rule.id)=1 then error rule.output "Dependency cycle requires positive recursion";
    if state.(rule.id)=0 then (
      state.(rule.id) <- 1;
      List.iter (fun p ->
          List.iter (fun r -> if r.output.predicate=p.predicate then visit r) rules)
        rule.conditions;
      state.(rule.id) <- 2)
  in
  List.iter visit rules;
  match feedback ctx rules with
  | None -> ()
  | Some bad -> error bad.output "Possible feedback through TFL requires positive recursion"

let validate_fields iter =
  let count = ref 0 and left = ref Safe.max_argument_bytes in
  let field s =
    incr count;
    if !count > Safe.max_argument_premises then Safe.refuse_limit "Rule field count exceeds the premise limit";
    if String.length s > !left then Safe.refuse_limit "Rule fields exceed the argument byte limit";
    left := !left - String.length s in
  iter field

let validate_sources sources =
  validate_fields (fun field ->
      List.iter (fun r -> field r.head; List.iter field r.body) sources)

let prepare budget ctx sources =
  validate_sources sources;
  let rules = List.mapi (parse_rule budget ctx) sources in
  let instances = List.fold_left (fun total rule ->
      let count,_ = get (Binding_space.product ~where:rule.output.where ctx.catalog rule.variables) in
      if count > Limits.assignments-total then Safe.refuse_limit "Too many rule instances";
      total + count) 0 rules in
  {context=ctx;rules;instances}

let compile ?max_work program sources =
  run ?max_work (fun budget ->
      let ctx = context budget program in
      let plan = prepare budget ctx sources in
      check_order ctx plan.rules;
      plan)
