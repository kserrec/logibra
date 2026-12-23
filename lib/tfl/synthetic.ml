type profile = Alpha | Nu | Rho | Nu_rho
type claim = {
  every:bool; count:int; subject:string;
  positive:bool; predicate:string;
}
type source = {
  flag:Relevance.flag; written:string; span:Source.span;
  claim:claim; canonical:string;
}
type argument = {
  profile:profile; premises:source list; goal:source; denial:claim;
}
type position = Subject | Predicate
type origin = Relevance.flag * position
type tip = {
  name:string; individual:Relevance.flag; left:origin; right:origin;
}
type charge = {origin:origin; value:int}
type participation =
  | Untracked
  | Relevant
  | Irrelevant of {unused:int list; repeated:int list}
type proof = {
  major:int; minor:int; tips:tip list; vector:charge list;
  flags:Relevance.flag list; participation:participation;
}
type outcome = Derived of proof | Not_derived
type report = {argument:argument; outcome:outcome; work:int}

let name = function
  | Alpha -> "tfl-alpha" | Nu -> "tfl-alpha-nu"
  | Rho -> "tfl-alpha-rho" | Nu_rho -> "tfl-alpha-nu-rho"

let numerical = function Nu | Nu_rho -> true | _ -> false
let relevant = function Rho | Nu_rho -> true | _ -> false
let ( let* ) = Result.bind
let pay = Derive.consume_work

let atom name = Notation.print_term (Ast.Atom {name;singular=false})
let sign positive = if positive then "+" else "−"

let print profile c =
  sign (not c.every) ^ (if numerical profile then string_of_int c.count else "") ^
  atom c.subject ^ sign c.positive ^ atom c.predicate

let deny c =
  {c with every=not c.every; positive=not c.positive;
          count=(if c.every then c.count+1 else c.count-1)}

(* The ordinary lexer owns names, primes, quotation and both minus
   spellings. Only a binder can consume adjacent ASCII digits. *)
let read profile written =
  let open Notation in
  let cps=decode written in
  let length=Array.length cps and at=ref 0 in
  let skip () =
    while !at<length && is_whitespace cps.(!at) do incr at done in
  let next () =
    let t=first_token ~start:!at cps in at:=t.end_pos; t.kind in
  let outside ()=Infer.engine_error "Expected a signed synthetic dyad" in
  let polarity ()=match next () with
    | Tok_plus -> true | Tok_minus -> false | _ -> outside () in
  let general ()=match next () with
    | Tok_name {text;singular=false} when not (Infer.is_proterm_name text) -> text
    | _ -> outside () in
  let count positive =
    let digit ()= !at<length && is_ascii_digit cps.(!at) in
    if not (digit ()) then Bool.to_int positive
    else (
      if not (numerical profile) then
        Infer.engine_error "Explicit counts require a numerical profile";
      let value=ref 0 in
      while digit () do
        value:= !value*10+cps.(!at)-48;
        Counts.check_value !value;
        incr at
      done;
      if positive && !value=0 then Infer.engine_error "A minimum must be positive";
      !value) in
  skip ();
  let start_offset= !at in
  let plus=polarity () in
  let count=count plus in
  let subject=general () in
  let positive=polarity () in
  let predicate=general () in
  let end_offset= !at in
  if next ()<>Tok_eof then outside ();
  {every=not plus;count;subject;positive;predicate},
  Source.range ~start_offset ~end_offset

let parse b profile ~where written =
  match Safe.source_too_large ~where written with
  | Some failure -> Error failure
  | None ->
      pay b (128+16*String.length written);
      let bounds=ref None in
      Safe.guard ~where (fun () ->
          match read profile written with
          | exception Notation.Parse_error {message;pos;end_pos} ->
              let range=Source.range ~start_offset:pos ~end_offset:end_pos in
              Error (Safe.locate written range
                       {(Safe.resource_failure ~where message) with
                        kind=Lexical;pos=Some pos;end_pos=Some end_pos})
          | claim,range ->
              bounds:=Some range;
              let canonical=print profile claim in
              if String.length canonical>Safe.max_source_bytes then
                Safe.refuse_limit "Canonical synthetic source exceeds the limit";
              Ok {flag=Relevance.Conclusion;written;span=Source.span_of_range written range;
                  claim;canonical})
      |> Result.join
      |> Result.map_error (fun e ->
          match !bounds with None -> e | Some r -> Safe.locate written r e)

let run max_work profile premises goal f =
  if max_work<1 then Error (Safe.resource_failure "No synthetic work available")
  else
    let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
    Safe.guard (fun () ->
        if List.compare_length_with premises 64>0 then
          Safe.refuse_limit "Synthetic TFL accepts at most 64 premises";
        let* ps,goal=Statements.inputs (parse b profile) premises goal in
        let premises=List.mapi (fun i s->{s with flag=Relevance.Premise (i+1)}) ps in
        let a={profile;premises;goal;denial=deny goal.claim} in
        Ok (f b a))
    |> Result.join

let compile ?(max_work=Derive.default_max_work) ~profile ~premises ~goal () =
  run max_work profile premises goal (fun _ a->a)

let number s=match s.flag with Relevance.Premise i->i | Conclusion->assert false
let weight s=64+String.length s.canonical

(* A root pays once in the vector, even if both of its positions
   close a branch. Semantic denial has already shifted the bound. *)
let charge s =
  let c=s.claim in
  let negate=c.every<>(s.flag=Relevance.Conclusion) in
  {origin=(s.flag,Subject);value=if negate then -c.count else c.count}

let participation b a tips =
  let used f=List.exists (fun t -> fst t.left=f || fst t.right=f) tips in
  let flags=List.filter_map (fun s->if used s.flag then Some s.flag else None)
      (a.premises @ [a.goal]) in
  let status =
    if not (relevant a.profile) then Untracked
    else
      let indices test=List.filter_map (fun s ->
          pay b (weight s); if test s then Some (number s) else None) a.premises in
      let unused=indices (fun s->not (used s.flag)) in
      let repeated=indices (fun s->s.claim=a.goal.claim) in
      if unused=[] && repeated=[] then Relevant else Irrelevant {unused;repeated} in
  flags,status

(* Instantiate the two forms in Table 6 at the cited occurrences.
   Each pair below cancels opposite signs at the same witness. *)
let instantiate b a major minor =
  let m=major.claim and s=minor.claim and q=a.goal.claim in
  pay b (weight major+weight minor+weight a.goal);
  if major.flag=minor.flag || not m.every || not s.positive ||
     s.every<>q.every || m.positive<>q.positive ||
     s.subject<>q.subject || s.predicate<>m.subject || m.predicate<>q.predicate ||
     s.subject=m.subject || s.subject=m.predicate || m.subject=m.predicate ||
     q.count<>(if s.every then s.count+m.count else s.count-m.count)
  then None
  else
    let individual=if s.every then a.goal.flag else minor.flag in
    let close name left right={name;individual;left;right} in
    let tips=[
      close s.subject (minor.flag,Subject) (a.goal.flag,Subject);
      close m.subject (minor.flag,Predicate) (major.flag,Subject);
      close m.predicate (major.flag,Predicate) (a.goal.flag,Predicate)] in
    let vector=if numerical a.profile then List.map charge [minor;major;a.goal] else [] in
    let flags,participation=participation b a tips in
    Some {major=number major;minor=number minor;tips;vector;flags;participation}

let find b a =
  List.find_map (fun major ->
      List.find_map (instantiate b a major) a.premises) a.premises

let replay b a p =
  let get id=List.find_opt (fun s->pay b 2;number s=id) a.premises in
  match get p.major,get p.minor with
  | Some major,Some minor -> instantiate b a major minor=Some p
  | _ -> false

let search b a =
  let outcome=match find b a with
    | None -> Not_derived
    | Some p ->
        if not (replay b a p) then failwith "Synthetic proof failed replay";
        Derived p in
  {argument=a;outcome;work=b.Derive.limit-b.remaining}

let derive ?(max_work=Derive.default_max_work) ~profile ~premises ~goal () =
  run max_work profile premises goal search

let verify_proof ?(max_work=Derive.default_max_work) ~profile ~premises ~goal argument proof =
  run max_work profile premises goal (fun b a->a=argument && replay b a proof)

let verify ?(max_work=Derive.default_max_work) ~profile ~premises ~goal report =
  run max_work profile premises goal (fun b a->a=report.argument && search b a=report)
