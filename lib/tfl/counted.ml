(* Numerical signs in participant positions only. The core tokenizer
   still owns names, quotation, primes, role suffixes and sign aliases. *)
open Ast
let profile="counted-relations-0.1"
type quantity = At_least of int | All_but of int | Exactly of int
type slot = { role:int; quantity:quantity; restriction:term }
type predicate = Class of term | Relation of string * slot list
type claim = { subject:slot; positive:bool; predicate:predicate }
type source = {
  id:int; written:string; span:Source.span;
  binders:Source.span list; claim:claim;
}
type argument = { profile:string; premises:source list; goal:source }
let ( let* )=Result.bind
let pay=Derive.consume_work

let print c =
  let slot s =
    (match s.quantity with
     | At_least n -> "+"^string_of_int n
     | All_but n -> "−"^string_of_int n
     | Exactly n -> "+="^string_of_int n) ^ Notation.print_term s.restriction in
  let tail=match c.predicate with
    | Class t -> Notation.print_term t
    | Relation (base,objects) ->
        let name=Infer.make_head_name base (List.map (fun s -> s.role) (c.subject::objects)) in
        "(" ^ Notation.print_term (Atom {name;singular=false}) ^
        String.concat "" (List.map slot objects) ^ ")" in
  slot c.subject ^ (if c.positive then "+" else "−") ^ tail

(* Keep the original code point offsets. Store annotations by token
   index so parentheses cannot move a number from a part to a binder. *)
let tokens text =
  let open Notation in
  let cps=decode text in
  let n=Array.length cps in
  let digit i=i<n && is_ascii_digit cps.(i) in
  let rec scan start ts qs =
    let t=first_token ~start cps in
    if t.kind=Tok_eof then
      Array.of_list (List.rev (t::ts)),Array.of_list (List.rev (None::qs))
    else
      let i=t.end_pos in
      let exact=t.kind=Tok_plus && i<n && cps.(i)=0x3d in
      let j=if exact then i+1 else i in
      if exact && not (digit j) then parse_error "Expected a decimal count after +=" i;
      if (t.kind=Tok_plus || t.kind=Tok_minus) && digit j then (
        let k=ref j and value=ref 0 in
        while digit !k do
          value:=min (Numerical.max_value+1) (10 * !value + cps.(!k)-48);
          incr k
        done;
        let q=if exact then Exactly !value else if t.kind=Tok_minus then All_but !value
              else At_least !value in
        scan !k (t::ts) (Some (q,!k)::qs))
      else scan i (t::ts) (None::qs) in
  scan 0 [] []

let analyze text ts qs (p:prop) =
  let open Notation in
  let st=state_of_tokens ts in
  let spans=ref [] in
  let participant role =
    let index=st.i and t=peek st in
    let s=parse_signed st in
    let q,stop=match qs.(index) with
      | Some x -> qs.(index)<-None;x
      | None -> (if s.sign=Minus then All_but 0 else At_least 1),t.end_pos in
    (match q with
     | At_least 0 -> Infer.engine_error "Use a positive minimum or +=0 for exact zero"
     | At_least n | Exactly n | All_but n -> Counts.check_value n);
    let range=Source.range ~start_offset:t.pos ~end_offset:stop in
    spans:=Source.span_of_range text range:: !spans;
    {role;quantity=q;restriction=s.term} in
  let subject,predicate=match p.predicate.term with
    | Rel _ ->
        let block=Polyadic.analyze p in
        let first=List.hd block.slots in
        let subject=participant first.role in
        ignore (advance st);
        (* Require the direct (head ...objects...) spelling. The core
           parser can also erase redundant wrapping parentheses. *)
        if (advance st).kind<>Tok_lparen then Infer.engine_error "Expected a relation";
        (match (advance st).kind with
         | Tok_name _ -> ()
         | _ -> Infer.engine_error "Write the relation head directly after (");
        let objects=List.map (fun (s:Polyadic.slot) -> participant s.role)
            (List.tl block.slots) in
        subject,Relation (block.base,objects)
    | t -> Signed_terms.validate p;participant 1,Class t in
  if Array.exists Option.is_some qs then
    Infer.engine_error "Counts belong only to a subject or a direct object";
  if Array.exists (fun t->match t.kind with Tok_level _->true | _->false) ts then
    Infer.engine_error "Quantity levels are not counts";
  {subject;positive=p.predicate.sign=Plus;predicate},List.rev !spans

let read ?where b written =
  match Safe.source_too_large ?where written with
  | Some e -> Error e
  | None ->
      pay b (128 + 8*String.length written);
      let kind=ref Safe.Lexical in
      try
        let ts,qs=tokens written in
        kind:=Safe.Syntactic;
        (match Safe.too_deep ts with
         | Some r -> Error (Safe.locate written r
             {(Safe.depth_failure r.start_offset r.end_offset) with where})
         | None ->
             let {Source.value;range}=Notation.parse_proposition_located_tokens ts in
             Safe.guard ?where (fun () ->
                 let claim,binders=analyze written ts qs value in
                 {id=0;written;span=Source.span_of_range written range;binders;claim})
             |> Result.map_error (Safe.locate written range))
      with Notation.Parse_error {message;pos;end_pos} ->
        let range=Source.range ~start_offset:pos ~end_offset:end_pos in
        Error (Safe.locate written range
            {(Safe.resource_failure ?where message) with kind= !kind;
                                                         pos=Some pos;end_pos=Some end_pos})

let checked ?where b text =
  let* s=read ?where b text in
  let canonical=print s.claim in
  if canonical=text then Ok s
  else match read ?where b canonical with
    | Ok t when s.claim=t.claim -> Ok s
    | Error {kind=Resource_limit;_} ->
        Error {(Safe.resource_failure ?where "Canonical counted source exceeds the byte limit")
               with span=Some s.span}
    | _ -> Error (Safe.unexpected ?where (Failure "Counted source changed on printing"))

module Bases=Map.Make(String)
let prepare b ~premises ~goal =
  Safe.guard (fun () ->
      let bases=ref Bases.empty in
      let parse ~where text =
        let* s=checked ~where b text in
        match s.claim.predicate with
        | Class _ -> Ok s
        | Relation (base,objects) ->
            let arity=1+List.length objects in
            match Bases.find_opt base !bases with
            | Some n when n<>arity ->
                Error {(Safe.resource_failure ~where "One relation base has two arities")
                       with kind=Outside_fragment;span=Some s.span}
            | _ -> bases:=Bases.add base arity !bases;Ok s in
      let* premises,goal=Statements.read_inputs ~bytes:String.length
          ~overflow:"Counted argument exceeds one MiB" parse parse premises goal in
      Ok {profile;premises=List.mapi (fun i s->{s with id=i+1}) premises;goal})
  |> Result.join

let compile ?(max_work=Derive.default_max_work) ~premises ~goal () =
  let* b=Finite_structure.budget max_work 0 in prepare b ~premises ~goal

let parse ?max_work text =
  Result.map (fun a->a.goal) (compile ?max_work ~premises:[] ~goal:text ())
