(* Signed, flat clauses. All closure references identify occurrences in
   the original syntax, including the two positions of the denied goal. *)
type language = Classes | Statements
type flag = Premise of int | Conclusion
type literal = { name:string; positive:bool }
type claim = Unit of literal | Pair of literal * literal
type source = {
  flag:flag; written:string; span:Source.span; canonical:string; claim:claim;
}
type argument = {
  profile:string; language:language; premises:source list; goal:source; denial:claim;
}

type point = Witness of flag | Valuation
type side = Left | Right
type origin = flag * side
type tip = origin * origin
type defect =
  | Petition of int list
  | Too_few_premises
  | Explosion
  | Verum_ad
  | Missing of int list
  | Same_origin
  | Unbalanced_terms
  | Particular_count

type proof = { point:point; tips:tip list; flags:flag list; defects:defect list }
type validity = Valid of proof | Countermodel of string list list
type coverage = Complete | Partial
type use = Used_in of int | Unused | Unknown
type judgment = Relevant of int | Irrelevant | Unresolved | Non_sequitur
type report = {
  argument:argument;
  validity:validity;
  alternatives:proof list;
  coverage:coverage;
  usage:(flag * use) list;
  relevance:judgment;
  max_proofs:int;
  work:int;
}

let profile = "relevance-0.1"
let ( let* ) = Result.bind
let pay = Derive.consume_work
let flip l = {l with positive=not l.positive}
let deny = function
  | Unit x -> Unit (flip x)
  | Pair (x,y) -> Pair (flip x,flip y)

let parse b ~where written =
  let outside () = Infer.engine_error "Expected plain atomic dyads or flat bracketed labels" in
  let read (s:Ast.signed_term) =
    if s.level<>0 || s.sign=Wild then outside ();
    let language,name = match s.term with
      | Atom {singular=false;name} -> Classes,name
      | PropTerm (Inner_term (Atom {singular=false;name})) -> Statements,name
      | _ -> outside () in
    if Infer.is_proterm_name name then outside ();
    language,{name;positive=s.sign=Plus} in
  let* () = Safe.guard ~where (fun () ->
      if String.length written>Safe.max_source_bytes then Safe.refuse_limit "Source too large";
      pay b (128+12*String.length written)) in
  let* {Source.range;value} = Safe.parse_with ~where Statement.tokens written in
  Safe.guard ~where (fun () ->
      let language,claim = match value with
        | Statement.One s ->
            let lang,x=read s in
            if lang<>Statements then outside ();
            lang,Unit x
        | Statement.Pair p ->
            let lang,x=read p.subject and other,y=read p.predicate in
            if lang<>other then outside ();
            lang,Pair (x,y) in
      let canonical=Statement.print value in
      if String.length canonical>Safe.max_source_bytes then
        Safe.refuse_limit "Canonical statement too large";
      language,{flag=Conclusion;written;span=Source.span_of_range written range;
                canonical;claim})
  |> Result.map_error (Safe.locate written range)

let prepare b ~premises ~goal =
  let* ps,(language,goal)=Statements.inputs (parse b) premises goal in
  Safe.guard (fun () ->
      if List.length ps>Limits.relevance_premises then Safe.refuse_limit "Relevance accepts at most 64 premises";
      let premises=List.mapi (fun i (lang,s) ->
          if lang<>language then Infer.engine_error "Cannot mix classes and statement labels";
          {s with flag=Premise (i+1)}) ps in
      {profile;language;premises;goal;denial=deny goal.claim})

(* A point has its own available facts. No two existential witnesses
   can supply opposite ends of a single closure. *)
type entry = origin * literal
type context = {
  facts:(point * entry list) list;
  splits:(entry * entry) list;
  required:flag list;
  structural:defect list;
}

module Names = Map.Make(String)
module Flags = Set.Make(struct type t=flag let compare=compare end)

let compile b a =
  let roots=a.premises @ [{a.goal with claim=a.denial}] in
  let splits=ref [] and groups=ref [] and units=ref [] in
  let particular=ref 0 and sum=ref Names.empty in
  let record l =
    pay b (16+String.length l.name);
    let n=if l.positive then 1 else -1 in
    sum:=Names.update l.name (function Some old->Some (n+old) | None->Some n) !sum in
  List.iter (fun s ->
      let left x=(s.flag,Left),x and right y=(s.flag,Right),y in
      match s.claim with
      | Unit l -> units:=left l:: !units
      | Pair (x,y) ->
          record x; record y;
          if not x.positive then splits:=(left x,right y):: !splits
          else if a.language=Classes then (
            incr particular;
            groups:=(Witness s.flag,[left x;right y]):: !groups)
          else units:=right y::left x:: !units) roots;
  let facts=match a.language with
    | Classes -> List.rev !groups
    | Statements -> [Valuation,List.rev !units] in
  let repeated=List.filter_map (fun s ->
      pay b (8+String.length s.canonical);
      match s.flag with Premise i when s.claim=a.goal.claim -> Some i | _ -> None)
      a.premises in
  let structural=List.filter_map Fun.id [
      (if repeated=[] then None else Some (Petition repeated));
      (if List.length a.premises<2 then Some Too_few_premises else None);
      (if a.language=Classes && !particular<>1 then Some Particular_count else None);
      (if a.language=Classes && Names.exists (fun _ v->v<>0) !sum
       then Some Unbalanced_terms else None)] in
  {facts;splits=List.rev !splits;required=List.map (fun s->s.flag) roots;structural}

let classify b ctx point tips =
  let used=List.fold_left (fun flags ((p,_),(q,_)) ->
      pay b 32;
      Flags.add p (Flags.add q flags)) Flags.empty tips in
  let missing=List.filter_map (function
      | Premise i as p when not (Flags.mem p used) -> Some i
      | _ -> None) ctx.required in
  pay b (16*List.length ctx.required);
  let add cond d ds=if cond then d::ds else ds in
  let defects=ctx.structural
    |> add (List.exists (fun ((p,_),(q,_))->p=q) tips) Same_origin
    |> add (missing<>[]) (Missing missing)
    |> add (Flags.equal used (Flags.singleton Conclusion)) Verum_ad
    |> add (not (Flags.mem Conclusion used)) Explosion in
  {point;tips;flags=List.filter (fun f->Flags.mem f used) ctx.required;defects}

let opposed b x y =
  pay b (4+String.length x.name);
  x.positive<>y.positive && x.name=y.name

let repeated b x path =
  List.exists (fun (_,y)->pay b (4+String.length x.name); x=y) path

(* Select the full initial occurrence, even when starting with only
   its second literal. Other facts may supply the final clash. *)
let start (origin,_) facts =
  let own,others=List.partition (fun (o,_) -> fst o=fst origin) facts in
  List.filter (fun (o,_)->o<>origin) own,others

(* Each step closes one arm. Record both references, not just the
   surviving literal. Each continuation has a strictly longer simple path. *)
let enumerate b ctx limit =
  let proofs=ref [] and count=ref 0 in
  let exception Enough in
  let finish point tips =
    if !count=limit then raise Enough;
    pay b (16*List.length tips);
    let p=classify b ctx point (List.rev tips) in
    proofs:=p:: !proofs;
    incr count in
  let at_point (point,facts) =
    List.iter (fun seed ->
        pay b (8*List.length facts);
        let initial,others=start seed facts in
        let rec visit tips path ((ref_x,x) as current) =
          let terminal (ref_y,y) =
            if opposed b x y then finish point ((ref_x,ref_y)::tips) in
          List.iter terminal path;
          List.iter terminal others;
          if not (List.exists (fun (_,y)->opposed b x y) path) then (
            let path=current::path in
            let arm (ref_y,y) ((_,z) as next) =
              if opposed b x y && not (repeated b z path) then (
                pay b 32;
                visit ((ref_x,ref_y)::tips) path next) in
            List.iter (fun (l,r)->arm l r;arm r l) ctx.splits)
        in visit [] initial seed) facts in
  let coverage=try List.iter at_point ctx.facts;Complete with Enough->Partial in
  List.rev !proofs,coverage

(* Direct proof checker. Recover the demanded sibling from its parent.
   A closed arm can never supply the next active reference. *)
let replay b ctx p =
  let lookup key entries =
    List.find_opt (fun (o,_)->pay b 2;o=key) entries in
  let sibling key =
    List.find_map (fun (l,r) ->
        pay b 4;
        if fst l=key then Some (l,r) else if fst r=key then Some (r,l) else None)
      ctx.splits in
  match List.assoc_opt p.point ctx.facts,p.tips with
  | Some facts,(first,_)::_ ->
      (match lookup first facts with
       | None -> false
       | Some seed ->
           pay b (8*List.length facts);
           let initial,others=start seed facts in
           let rec check path ((o,x) as current) = function
             | [] -> false
             | [active,last] ->
                 active=o &&
                 (match lookup last (List.rev_append path others) with
                  | Some (_,y) -> opposed b x y
                  | None -> false)
             | (active,choice)::rest ->
                 active=o && not (List.exists (fun (_,y)->opposed b x y) path) &&
                 (match sibling choice with
                  | None -> false
                  | Some ((_,y),((_,z) as next)) ->
                      let path=current::path in
                      opposed b x y && not (repeated b z path) && check path next rest) in
           check initial seed p.tips && classify b ctx p.point p.tips=p)
  | _ -> false

(* Least interpretation at each witness. A counterexample must also
   satisfy the original statements and falsify the undenied conclusion. *)
let model b a ctx =
  let mem row l =
    pay b (12+String.length l.name); Names.mem l.name row in
  let add row l =
    if not l.positive || mem row l then row else Names.add l.name () row in
  let build (_,facts) =
    let rec close row =
      let next=List.fold_left (fun r ((_,x),(_,y))->
          if mem r x then add r y else r) row ctx.splits in
      if row==next then row else close next in
    close (List.fold_left (fun r (_,l)->add r l) Names.empty facts) in
  let rows=match ctx.facts with []->[Names.empty] | ps->List.map build ps in
  let holds s =
    let local row l=mem row l=l.positive in
    match s.claim with
    | Unit x -> local (List.hd rows) x
    | Pair (x,y) when x.positive ->
        List.exists (fun r->local r x && local r y) rows
    | Pair (x,y) -> List.for_all (fun r->local r x || local r y) rows in
  if List.for_all holds a.premises && not (holds a.goal) then
    Some (List.map (fun row ->
        pay b (16*Names.cardinal row); List.map fst (Names.bindings row)) rows)
  else None

let run max_work premises goal f =
  if max_work<1 then Error (Safe.resource_failure "No relevance work available")
  else
    let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
    let* a=prepare b ~premises ~goal in
    Safe.guard (fun () -> f b a (compile b a))

let search b argument ctx max_proofs =
  let validity,alternatives,coverage,usage,relevance =
    match model b argument ctx with
    | Some rows -> Countermodel rows,[],Complete,[],Non_sequitur
    | None ->
        let proofs,coverage=enumerate b ctx max_proofs in
        let unseen=if coverage=Complete then Unused else Unknown in
        let uses=Array.make (List.length ctx.required) unseen in
        let index=function Premise i->i | Conclusion->0 in
        let first=ref None in
        List.iteri (fun i p ->
            if not (replay b ctx p) then failwith "Relevance proof failed replay";
            List.iter (fun f ->
                let n=index f in
                if uses.(n)=unseen then uses.(n)<-Used_in (i+1)) p.flags;
            if p.defects=[] && !first=None then first:=Some (i+1)) proofs;
        let relevance=match !first,coverage with
          | Some i,_ -> Relevant i
          | None,Complete -> Irrelevant
          | None,Partial -> Unresolved in
        let usage=List.map (fun f->f,uses.(index f)) ctx.required in
        match proofs with
        | p::ps -> Valid p,ps,coverage,usage,relevance
        | [] -> failwith "No model or focused refutation" in
  {argument;validity;alternatives;coverage;usage;relevance;max_proofs;
   work=b.Derive.limit-b.remaining}

let allowed n=n>=1 && n<=Limits.relevance_proofs

let analyze ?(max_work=Derive.default_max_work) ?(max_proofs=256)
    ~premises ~goal () =
  if not (allowed max_proofs) then
    Error (Safe.resource_failure "Expected a proof limit between 1 and 1024")
  else run max_work premises goal (fun b a ctx->search b a ctx max_proofs)

let verify_proof ?(max_work=Derive.default_max_work) ~premises ~goal argument proof =
  run max_work premises goal (fun b a ctx->a=argument && replay b ctx proof)

let verify ?(max_work=Derive.default_max_work) ~premises ~goal report =
  run max_work premises goal (fun b a ctx->
      allowed report.max_proofs && a=report.argument &&
      search b a ctx report.max_proofs=report)
