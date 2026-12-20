(* Higher-arity application of the named tuple procedure. A fixed
   predicate base has one arity throughout a request. *)
module G = Ground_terms
module Names = Map.Make (String)
let profile = "polyadic-ground-0.1"
type source = { text:string; span:Source.span; claim:G.claim }
type report = {
  profile:string; premises:source list; goal:source;
  atoms:Atomic.atom list; answer:G.answer;
}
type row = { bindings:(string * Atomic.atom) list; report:report }
type search = { query:Relation_query.t; rows:row list; base:G.check; sources:source list }
let ( let* ) = Result.bind
let parse ~where text =
  let* {Source.range;value}=Safe.parse_located ~where text in
  Safe.guard ~where (fun () ->
      {text;span=Source.span_of_range text range;claim=G.classify_many value})
  |> Result.map_error (Safe.locate text range)

let resolution where s message =
  Error {(Safe.resource_failure ~where message) with
         kind=Name_resolution;span=Some s.span;source_line=Some s.text}

let prepare ?(limit=Derive.default_max_work) premises query read =
  let* ps,q=Statements.inputs_with parse read premises query in
  let rec arities i seen = function
    | [] -> Ok ()
    | {claim=G.Unary _;_}::xs -> arities (i+1) seen xs
    | ({claim=G.Tuple {relation=(base,n);_};_} as s)::xs ->
        match Names.find_opt base seen with
        | Some k when k<>n ->
            resolution ("premise "^string_of_int i) s "Relation already has another arity"
        | _ -> arities (i+1) (Names.add base n seen) xs in
  let* ()=arities 1 Names.empty ps in
  if limit<=0 then Error (Safe.resource_failure "No tuple work available")
  else Safe.guard (fun () ->
      let b=Derive.create_work_budget ~limit:(min Derive.default_max_work limit) () in
      let k=G.compile b (List.map (fun s -> s.claim) ps) in
      b,k,ps,q)

let decide b k premises goal =
  let answer=G.ask b k goal.claim in
  if not (G.replay b k goal.claim answer) then failwith "Tuple replay failed";
  {profile;premises;goal;atoms=(G.vocabulary k).atoms;answer}

let ask ?limit ~premises ~goal () =
  let* b,k,ps,q=prepare ?limit premises goal parse in
  if G.known k q.claim then Safe.guard (fun () -> decide b k ps q)
  else resolution "query" q "Unknown participant, term or relation arity"

let verify ?limit ~premises ~goal report =
  let* b,k,ps,q=prepare ?limit premises goal parse in
  Safe.guard (fun () ->
      report.profile=profile && report.premises=ps && report.goal=q &&
      report.atoms=(G.vocabulary k).atoms && G.replay b k q.claim report.answer)

let find ?limit ~premises ~query () =
  let* b,k,sources,()=prepare ?limit premises query (fun ~where:_ _ -> Ok ()) in
  let vocab=G.vocabulary k in
  let* pattern=Relation_query.parse_in ~max_arity:Polyadic.max_arity
      ~has_relation:(fun r -> G.Relations.mem r (G.relations k))
      ~has_name:(fun key -> Atomic.Atoms.mem key vocab.indices) query in
  let remaining=List.fold_left (fun n s -> n - String.length s.text)
      Safe.max_argument_bytes sources |> min Safe.max_source_bytes in
  Safe.guard (fun () ->
      let base=G.consistency b k in
      if not (G.verify_consistency b k base) then failwith "Tuple consistency failed replay";
      let names=List.filter Binary_form.fixed vocab.atoms in
      let rec enumerate acc rev = function
        | v::vs ->
            List.fold_left (fun acc key ->
                Derive.consume_work b 64;
                enumerate acc ((v,key)::rev) vs) acc names
        | [] ->
            let bindings=List.rev rev in
            let text=Relation_query.substitute b pattern (fun v -> List.assoc v bindings) in
            if String.length text>remaining then Binary_form.limit b;
            let goal=Result.get_ok (parse ~where:"query" text) in
            {bindings;report=decide b k sources goal}::acc
      in
      let rows=match base with
        | Closed _ -> []
        | Model _ -> List.rev (enumerate [] [] pattern.variables) in
      {query=pattern;rows;base;sources})
