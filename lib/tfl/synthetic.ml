type profile = Alpha | Nu | Rho | Nu_rho | Mu | Mu_rho | Nu_mu
type claim = {
  every:bool; count:int; subject:string;
  scope:Modal.scope; positive:bool; predicate:string;
}
type source = {
  flag:Relevance.flag; written:string; span:Source.span;
  claim:claim; canonical:string; operators:Source.span list;
}
type argument = {
  profile:profile; premises:source list; goal:source; denial:claim;
}
type position = Subject | Predicate
type origin = Relevance.flag * position
type world = Actual | Common of Relevance.flag | For_member of Relevance.flag
type strength = Ordered | Table_3
type indices = {
  subject_world:world; middle_world:world; predicate_world:world;
  strength:strength; possible_premises:int; possible_conclusion:int;
}
type tip = {
  name:string; individual:Relevance.flag; world:world; left:origin; right:origin;
}
type charge = {origin:origin; value:int}
type participation =
  | Untracked
  | Relevant
  | Irrelevant of {unused:int list; repeated:int list}
type proof = {
  major:int; minor:int; indices:indices option; tips:tip list; vector:charge list;
  flags:Relevance.flag list; participation:participation;
}
type outcome = Derived of proof | Not_derived
type report = {argument:argument; outcome:outcome; work:int}

let name = function
  | Alpha -> "tfl-alpha" | Nu -> "tfl-alpha-nu"
  | Rho -> "tfl-alpha-rho" | Nu_rho -> "tfl-alpha-nu-rho"
  | Mu -> "tfl-alpha-mu" | Mu_rho -> "tfl-alpha-mu-rho"
  | Nu_mu -> "tfl-alpha-nu-mu"

let numerical = function Nu | Nu_rho | Nu_mu -> true | _ -> false
let modal = function Mu | Mu_rho | Nu_mu -> true | _ -> false
let relevant = function Rho | Nu_rho | Mu_rho -> true | _ -> false
let ( let* ) = Result.bind
let pay = Derive.consume_work

let atom name = Notation.print_term (Ast.Atom {name;singular=false})
let sign positive = if positive then "+" else "−"
let symbol = function Modal.Necessary -> "□" | Possible -> "◇"
let dual = function Modal.Necessary -> Modal.Possible | Possible -> Necessary

let print profile c =
  let s=sign (not c.every) ^ (if numerical profile then string_of_int c.count else "") ^
        atom c.subject and p=atom c.predicate in
  let plain ()=s ^ sign c.positive ^ p in
  match c.scope with
  | Plain -> plain ()
  | De_dicto m -> symbol m ^ "(" ^ plain () ^ ")"
  | De_re m -> s ^ "+" ^ symbol m ^ (if c.positive then "" else "−") ^ p

let deny c =
  let scope=match c.scope with
    | Plain -> Modal.Plain
    | De_re m -> De_re (dual m)
    | De_dicto m -> De_dicto (dual m) in
  {c with scope; every=not c.every; positive=not c.positive;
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
  let operators=ref [] in
  let marker () =
    skip ();
    let take k m =
      if not (modal profile) then Infer.engine_error "A modal operator requires a modal profile";
      operators:=Source.range ~start_offset:!at ~end_offset:(!at+k):: !operators;
      at:= !at+k; Some m in
    if !at=length then None else
      match cps.(!at) with
      | 0x25a1 -> take 1 Modal.Necessary
      | 0x25c7 | 0x25ca -> take 1 Modal.Possible
      | 0x5b when !at+1<length && cps.(!at+1)=0x5d -> take 2 Modal.Necessary
      | 0x3c when !at+1<length && cps.(!at+1)=0x3e -> take 2 Modal.Possible
      | _ -> None in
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
  let outer=marker () in
  if outer<>None && next ()<>Tok_lparen then outside ();
  let plus=polarity () in
  let count=count plus in
  let subject=general () in
  let copula=polarity () in
  let scope,positive=match outer,marker () with
    | None,None -> Modal.Plain,copula
    | Some m,None -> De_dicto m,copula
    | Some _,Some _ -> outside ()
    | None,Some m ->
        skip ();
        let inner=if !at<length && List.mem cps.(!at) [43;45;0x2212]
          then polarity () else true in
        De_re (if copula then m else dual m),copula=inner in
  let predicate=general () in
  if outer<>None && next ()<>Tok_rparen then outside ();
  let end_offset= !at in
  if next ()<>Tok_eof then outside ();
  {every=not plus;count;subject;scope;positive;predicate},
  Source.range ~start_offset ~end_offset,List.rev !operators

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
          | claim,range,operators ->
              bounds:=Some range;
              let canonical=print profile claim in
              if String.length canonical>Safe.max_source_bytes then
                Safe.refuse_limit "Canonical synthetic source exceeds the limit";
              let span=Source.span_of_range written in
              Ok {flag=Relevance.Conclusion;written;span=span range;
                  claim;canonical;operators=List.map span operators})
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

(* A whole-statement diamond chooses one world. A predicate diamond
   can choose a different one for each individual. Give each diamond
   its own label, including those introduced by denial. *)
let fresh flag = function
  | Modal.De_dicto Possible -> Some (Common flag)
  | De_re Possible -> Some (For_member flag)
  | _ -> None

let accepts flag scope x y =
  match scope with
  | Modal.Plain -> x=Actual && y=Actual
  | De_dicto Necessary -> x=y
  | De_dicto Possible -> x=y && x=Common flag
  | De_re Necessary -> x=Actual
  | De_re Possible -> x=Actual && y=For_member flag

let actual={subject_world=Actual;middle_world=Actual;predicate_world=Actual;
            strength=Ordered;possible_premises=0;possible_conclusion=0}

(* Each statement counts at one world. A universal without
   exceptions can instead be instantiated per individual. With
   exceptions, different worlds could spend the allowance afresh. *)
let uniform c = function
  | Actual | Common _ -> true
  | For_member _ -> c.every && c.count=0

let align b a major minor =
  let m=major.claim and s=minor.claim and q=a.goal.claim in
  let diamond c=Bool.to_int (c.scope=Modal.De_dicto Possible) in
  let possible_premises=diamond m+diamond s and possible_conclusion=diamond q in
  let rank c=Modal_tableau.strength c.scope in
  let strength =
    if rank m<=rank q && rank s<=rank q then Some Ordered
    else if m.scope=De_re Necessary && s.scope=Plain && q.scope=m.scope &&
            q.every && q.positive && m.count=0 && s.count=0 then Some Table_3
    else None in
  if possible_premises>possible_conclusion then None
  else Option.bind strength (fun strength ->
      let worlds=Actual::List.filter_map Fun.id [
          fresh major.flag m.scope;fresh minor.flag s.scope;fresh a.goal.flag a.denial.scope] in
      List.find_map (fun subject_world ->
          List.find_map (fun middle_world ->
              List.find_map (fun predicate_world ->
                  pay b 24;
                  if uniform s subject_world && uniform a.denial subject_world &&
                     uniform m middle_world &&
                     accepts minor.flag s.scope subject_world middle_world &&
                     accepts major.flag m.scope middle_world predicate_world &&
                     accepts a.goal.flag a.denial.scope subject_world predicate_world
                  then Some {subject_world;middle_world;predicate_world;
                             strength;possible_premises;possible_conclusion}
                  else None) worlds) worlds) worlds)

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
  else Option.map (fun i ->
    let individual=if s.every then a.goal.flag else minor.flag in
    let close world name left right={name;individual;world;left;right} in
    let tips=[
      close i.subject_world s.subject (minor.flag,Subject) (a.goal.flag,Subject);
      close i.middle_world m.subject (minor.flag,Predicate) (major.flag,Subject);
      close i.predicate_world m.predicate (major.flag,Predicate) (a.goal.flag,Predicate)] in
    let vector=if numerical a.profile then List.map charge [minor;major;a.goal] else [] in
    let flags,participation=participation b a tips in
    let indices=if modal a.profile then Some i else None in
    {major=number major;minor=number minor;indices;tips;vector;flags;participation})
    (if modal a.profile then align b a major minor else Some actual)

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
