(* Explicit existence policies on single categorical fields. No implication
   about existence is inferred from a spelling or a previous request. *)
open Ast
module F = Finite_structure
module G = Ground_terms
let ( let* ) = Result.bind
let pay = Derive.consume_work

type policy = Free | Model_adaptive of string list | Language_adaptive
type commitment = Unspecified | Inhabited | Empty | Complement_inhabited | Complement_empty
type statement =
  | Plain of string
  | Imported of {
      body:string; subject_import:commitment; predicate_import:commitment; denied:bool
    }
type source = { id:int; written:statement; span:Source.span; prop:prop }
type restriction = { number:int; field:string; location:Source.span; term:term }
type argument = {
  profile:string; policy:policy; premises:source list; goal:source;
  restrictions:restriction list;
  names:Atomic.atom list; classes:Atomic.atom list; relations:G.Relations.t
}
type evaluation = {
  argument:argument; structure:F.t; premises_hold:bool list; goal_holds:bool
}

let profile = function
  | Free -> "free-terms-0.1"
  | Model_adaptive _ -> "restricted-classes-0.1"
  | Language_adaptive -> "explicit-import-0.1"
let text = function Plain s -> s | Imported f -> f.body
let base = function Neg t -> t | t -> t
let existence = "X",false
let atom (name,singular) = Atom {name;singular}
let key = function
  | Atom {name;singular} -> name,singular
  | _ -> Infer.engine_error "Expected an atom"
let general = function
  | Atom {singular=false;_} | Neg (Atom {singular=false;_}) -> true
  | _ -> false

let validate p =
  Infer.validate_prop p;
  let outside () = Infer.engine_error "Expected a level-zero class dyad or fixed fact" in
  if p.subject.level<>0 then outside ();
  Ast.iter_prop_atoms (fun _ name _ ->
      if Infer.is_proterm_name name then outside ()) p;
  match p.subject.sign,p.subject.term,p.predicate.term with
  | (Minus|Plus),s,Atom _ when general s -> ()
  | Wild,Atom {singular=true;_},Atom _ -> ()
  | Wild,Atom {singular=true;_},
    Rel {head=Atom {singular=false;_};objects=[{sign=Wild;term=Atom {singular=true;_};_}]} ->
      ignore (G.classify p)
  | _ -> outside ()

let parse b policy ~where written =
  let s=text written in
  let* {Source.value=prop;range}=Safe.parse_located ~where s in
  Safe.guard ~where (fun () ->
      pay b (128 + 4 * String.length s);
      validate prop;
      (match written with
       | Plain _ -> ()
       | Imported f ->
           if policy<>Language_adaptive then Infer.engine_error "Import requires Language_adaptive";
           if not (general prop.subject.term && general prop.predicate.term) then
             Infer.engine_error "Import requires two general classes";
           if f.subject_import=Unspecified && f.predicate_import=Unspecified then
             Infer.engine_error "Specify at least one import condition");
      prop,Source.span_of_range s range,written)
  |> Result.map_error (Safe.locate s range)

let restrictions b policy premises goal =
  match policy with
  | Free | Language_adaptive -> Ok []
  | Model_adaptive fields ->
      if fields=[] then Infer.engine_error "Expected at least one required class";
      let remaining=ref (Safe.max_argument_bytes - String.length (text goal)) in
      let count=ref 0 in
      let reserve s =
        incr count;
        remaining:= !remaining - String.length s;
        if !count>Safe.max_argument_premises then
          Safe.refuse_limit "Required classes and premises exceed the premise count limit";
        if !remaining < 0 then Safe.refuse_limit "Required classes and premises exceed the argument byte limit" in
      List.iter reserve fields;
      List.iter (fun p -> reserve (text p)) premises;
      let module Terms=Set.Make(struct type t=Ast.term let compare=compare end) in
      let rec read number seen acc = function
        | [] -> Ok (List.rev acc)
        | field::rest ->
            let where=Printf.sprintf "required class %d" number in
            let* {Source.value=term;range}=Safe.parse_term_located ~where field in
            let* seen=Safe.guard ~where (fun () ->
                pay b (128 + 4 * String.length field);
                if not (general term) then Infer.engine_error "Expected a general class or its complement";
                let name,_=key (base term) in
                if Infer.is_proterm_name name then Infer.engine_error "A proterm is a fixed name";
                if Terms.mem term seen then Infer.engine_error "Repeated required class";
                Terms.add term seen)
              |> Result.map_error (Safe.locate field range) in
            let r={number;field;term;location=Source.span_of_range field range} in
            read (number+1) seen (r::acc) rest in
      read 1 Terms.empty [] fields

let prepare b policy ~premises ~goal =
  let* restrictions=restrictions b policy premises goal in
  let parse=parse b policy in
  let* ps,q=Statements.read_inputs ~bytes:(fun s -> String.length (text s))
      ~overflow:"Existence argument exceeds one MiB" parse parse premises goal in
  let keys=ref Atomic.Atoms.empty and relations=ref G.Relations.empty in
  (match policy with
   | Language_adaptive -> ()
   | Free -> keys:=Atomic.Atoms.singleton existence ()
   | Model_adaptive _ ->
       List.iter (fun r ->
           keys:=Atomic.Atoms.add (key (base r.term)) () !keys) restrictions);
  let source id (prop,span,written) =
    Ast.iter_prop_atoms (fun role name singular ->
        pay b (64 + String.length name);
        match role with
        | Relation_head n ->
            let base,_=G.head_roles name n in
            relations:=G.Relations.add (base,n) !relations
        | Individual | Other -> keys:=Atomic.Atoms.add (name,singular) () !keys) prop;
    {id;written;span;prop} in
  let premises=List.mapi (fun i p -> source (i+1) p) ps in
  let goal=source 0 q in
  let names,classes=List.partition snd (List.map fst (Atomic.Atoms.bindings !keys)) in
  Ok {profile=profile policy;policy;premises;goal;restrictions;names;classes;relations= !relations}

let run ?(max_work=Derive.default_max_work) ~policy ~premises ~goal f =
  if max_work<=0 then Error (Safe.resource_failure "No existence work available")
  else Safe.guard ~where:"existence" (fun () ->
      let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
      let* a=prepare b policy ~premises ~goal in
      Ok (f b a)) |> Result.join

let compile ?max_work ~policy ~premises ~goal () =
  run ?max_work ~policy ~premises ~goal (fun _ a -> a)

(* Direct interpretation of the original source, independent of the
   proof translation. Row numbers refer to the outer carrier. *)
let inhabited b (m:F.index) t =
  let k=key (base t) and positive=match t with Neg _ -> false | _ -> true in
  let rec witness i =
    i<m.n && (pay b (8 + String.length (fst k));
              F.Members.mem (k,i) m.unary=positive || witness (i+1)) in
  witness 0

let index b a (structure:F.t) =
  if a.policy=Free && structure.size=0 then
    Infer.engine_error "Free terms need a nonempty outer domain";
  let m=F.index_symbols b ~names:a.names ~classes:a.classes ~relations:a.relations structure in
  List.iter (fun r ->
      if not (inhabited b m r.term) then
        Infer.engine_error (Printf.sprintf "Required class %d is empty" r.number)) a.restrictions;
  m

let body_holds b policy (m:F.index) source =
  let p=source.prop in
  let existing i=policy<>Free || F.Members.mem (existence,i) m.unary in
  let owner t=Atomic.Atoms.find (key t) m.owner in
  let rec member i = function
    | Neg t -> not (member i t)
    | Atom {singular=true;_} as t -> owner t=i
    | t -> F.Members.mem (key t,i) m.unary in
  let signed value = value=(p.predicate.sign=Plus) in
  pay b (64 + String.length (text source.written));
  match p.subject.sign with
  | Wild ->
      let i=owner p.subject.term in
      signed (match p.predicate.term with
          | Rel {head;objects=[obj]} ->
              let name,roles=G.head_roles (fst (key head)) 2 in
              let j=owner obj.term in
              let tuple=if roles=[1;2] then [i;j] else [j;i] in
              F.Tuples.mem ((name,2),tuple) m.edges
          | Atom {singular=true;_} as t -> existing i && owner t=i
          | t -> member i t)
  | Plus | Minus ->
      let every=p.subject.sign=Minus in
      let rec scan i =
        if i=m.n then every
        else (
          pay b (8 + String.length (text source.written));
          if existing i && member i p.subject.term && signed (member i p.predicate.term)<>every
          then not every else scan (i+1)) in
      scan 0

let holds b policy m source =
  let body=body_holds b policy m source in
  let meets t = function
    | Unspecified -> true
    | Inhabited -> inhabited b m (base t)
    | Empty -> not (inhabited b m (base t))
    | Complement_inhabited -> inhabited b m (Neg (base t))
    | Complement_empty -> not (inhabited b m (Neg (base t))) in
  match source.written with
  | Plain _ -> body
  | Imported f ->
      let asserted=body && meets source.prop.subject.term f.subject_import &&
                          meets source.prop.predicate.term f.predicate_import in
      asserted<>f.denied

let evaluate ?max_work ~policy ~structure ~premises ~goal () =
  run ?max_work ~policy ~premises ~goal (fun b argument ->
      if structure.F.size<0 || structure.size>Binary_form.point_limit then
        Safe.refuse_limit "Supplied structure size must be between 0 and 32";
      let model=index b argument structure in
      {argument;structure;premises_hold=List.map (holds b policy model) argument.premises;
       goal_holds=holds b policy model argument.goal})
