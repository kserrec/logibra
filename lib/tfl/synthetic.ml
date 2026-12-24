type profile = Alpha | Nu | Rho | Nu_rho | Mu | Mu_rho | Nu_mu | Nu_mu_rho
type relation = {
  head:string; minimum:int; first:string; second:string; possible_second:bool;
}
type predicate = Class of string | Relation of relation
type claim = {
  every:bool; count:int; subject:string;
  scope:Modal.scope; positive:bool; predicate:predicate;
}
type source = {
  flag:Relevance.flag; written:string; span:Source.span;
  claim:claim; canonical:string; operators:Source.span list;
}
type argument = {
  profile:profile; premises:source list; goal:source; denial:claim;
}
type position = Subject | Predicate | First_object | Second_object
type origin = Relevance.flag * position
type world = Actual | Common of Relevance.flag | For_member of Relevance.flag
type strength = Ordered | Table_3
type indices = {
  subject_world:world; middle_world:world; predicate_world:world;
  strength:strength; possible_premises:int; possible_conclusion:int;
}
type individual =
  | Member of Relevance.flag
  | Object_at of Relevance.flag * int
  | Tuple of Relevance.flag * Relevance.flag
type tip = {
  name:string; individual:individual; world:world; left:origin; right:origin;
}
type charge = {origin:origin; value:int}
type participation =
  | Untracked
  | Relevant
  | Irrelevant of {unused:int list; repeated:int list}
type proof = {
  major:int; minor:int; substitution:int option;
  indices:indices option; tips:tip list; vector:charge list;
  flags:Relevance.flag list; participation:participation;
}
type outcome = Derived of proof | Not_derived
type report = {argument:argument; outcome:outcome; work:int}

let name = function
  | Alpha -> "tfl-alpha" | Nu -> "tfl-alpha-nu"
  | Rho -> "tfl-alpha-rho" | Nu_rho -> "tfl-alpha-nu-rho"
  | Mu -> "tfl-alpha-mu" | Mu_rho -> "tfl-alpha-mu-rho"
  | Nu_mu -> "tfl-alpha-nu-mu"
  | Nu_mu_rho -> "tfl-alpha-nu-mu-rho"

let profiles=[Alpha;Nu;Mu;Rho;Nu_mu;Nu_rho;Mu_rho;Nu_mu_rho]
let numerical = function Nu | Nu_rho | Nu_mu | Nu_mu_rho -> true | _ -> false
let modal = function Mu | Mu_rho | Nu_mu | Nu_mu_rho -> true | _ -> false
let relevant = function Rho | Nu_rho | Mu_rho | Nu_mu_rho -> true | _ -> false
let combine op a b =
  let choose f=op (f a) (f b) in
  List.find (fun p -> numerical p=choose numerical && modal p=choose modal &&
                      relevant p=choose relevant) profiles
let join=combine ( || )
let meet=combine ( && )
let ( let* ) = Result.bind
let pay = Derive.consume_work

let atom name = Notation.print_term (Ast.Atom {name;singular=false})
let sign positive = if positive then "+" else "−"
let symbol = function Modal.Necessary -> "□" | Possible -> "◇"
let dual = function Modal.Necessary -> Modal.Possible | Possible -> Necessary

let print profile c =
  let value n=if numerical profile then string_of_int n else "" in
  let s=sign (not c.every) ^ value c.count ^ atom c.subject in
  let p=match c.predicate with
    | Class p -> atom p
    | Relation r ->
        "(" ^ atom r.head ^ "+" ^ value r.minimum ^ atom r.first ^
        (if r.possible_second then "+◇" else "+") ^ atom r.second ^ ")" in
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

exception Malformed of string

(* The ordinary lexer owns names, primes, quotation and both minus
   spellings. Keep the current token's range for syntax and fragment
   errors, including the zero-width end token on incomplete input. *)
let read profile ~is_goal ~focus written =
  let open Notation in
  let cps=decode written in
  let length=Array.length cps and at=ref 0 in
  let skip () =
    while !at<length && is_whitespace cps.(!at) do incr at done in
  let consume start_offset end_offset =
    focus:=Source.range ~start_offset ~end_offset;
    at:=end_offset in
  let outside ()=Infer.engine_error "Expected a signed synthetic dyad" in
  let operators=ref [] in
  let marker () =
    skip ();
    let take k m =
      consume !at (!at+k);
      if not (modal profile) then Infer.engine_error "A modal operator requires a modal profile";
      operators:= !focus:: !operators;
      Some m in
    if !at=length then None else
      match cps.(!at) with
      | 0x25a1 -> take 1 Modal.Necessary
      | 0x25c7 | 0x25ca -> take 1 Modal.Possible
      | 0x5b when !at+1<length && cps.(!at+1)=0x5d -> take 2 Modal.Necessary
      | 0x3c when !at+1<length && cps.(!at+1)=0x3e -> take 2 Modal.Possible
      | _ -> None in
  (* Even a misplaced operator is one token. The core lexer alone
     would split [] into brackets and reject the Unicode spelling. *)
  let next ?(term=false) ()=match marker () with
    | Some _ when term -> outside ()
    | Some _ -> raise (Malformed "Unexpected modal operator")
    | None ->
        let t=first_token ~start:!at cps in consume t.pos t.end_pos; t.kind in
  let polarity ?(object_slot=false) ()=match next () with
    | Tok_plus -> true | Tok_minus -> false
    | Tok_wild | Tok_level _ -> outside ()
    | Tok_rparen when object_slot -> outside () (* fewer objects *)
    | _ -> raise (Malformed "Expected a sign") in
  let general ?(head=false) ()=match next ~term:true () with
    | Tok_name {text;singular=false} when not (Infer.is_proterm_name text) -> text
    | Tok_name _ | Tok_lparen | Tok_lbracket | Tok_level _ -> outside ()
    | Tok_plus | Tok_minus | Tok_wild when head -> outside () (* compound *)
    | _ -> raise (Malformed "Expected a term") in
  let count positive =
    let digit ()= !at<length && is_ascii_digit cps.(!at) in
    if not (digit ()) then Bool.to_int positive
    else (
      let start_offset= !at in
      let value=ref 0 in
      while digit () do
        value:=min (Counts.max_value+1) (!value*10+cps.(!at)-48);
        incr at
      done;
      focus:=Source.range ~start_offset ~end_offset:!at;
      if not (numerical profile) then
        Infer.engine_error "Explicit counts require a numerical profile";
      Counts.check_value !value;
      if positive && !value=0 then Infer.engine_error "A minimum must be positive";
      !value) in
  let close ?(relation=false) () =
    (* A dangling sign is a syntax error. For a complete longer
       relation, point to the first unsupported object. *)
    let rec finish extra=match next () with
      | Tok_rparen ->
          Option.iter (fun r->focus:=r;outside ()) extra
      | (Tok_plus | Tok_minus) as sign when relation ->
          let first=match extra with None -> Some !focus | _ -> extra in
          ignore (count (sign=Tok_plus));
          ignore (general ());
          finish first
      | Tok_wild when relation -> outside ()
      | Tok_level _ -> outside ()
      | _ -> raise (Malformed "Expected ')'") in
    finish None in
  skip ();
  let start_offset= !at in
  let outer=marker () in
  if outer<>None && next ()<>Tok_lparen then
    raise (Malformed "Expected '(' after the modal operator");
  let plus=polarity () in
  let bound=count plus in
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
  skip ();
  let predicate =
    if !at=length || cps.(!at)<>40 then Class (general ())
    else (
      (* Table 5 has two positive object positions in written order.
         Its final diamond qualifies the recipient in the goal. *)
      consume !at (!at+1);
      if not positive || (match scope with De_re _->true | _->false) then outside ();
      let head=general ~head:true () in
      if not (Ground_terms.plain_base head) then
        Infer.engine_error "A synthetic relation head cannot end in a role subscript";
      if not (polarity ~object_slot:true ()) then outside ();
      let minimum=count true in
      let first=general () in
      if not (polarity ~object_slot:true ()) || count true<>1 then outside ();
      let possible_second=match marker () with
        | None -> false
        | Some Possible when is_goal -> true
        | _ -> outside () in
      let second=general () in
      close ~relation:true ();
      Relation {head;minimum;first;second;possible_second}) in
  if outer<>None then close ();
  let end_offset= !at in
  (match next () with
   | Tok_eof -> ()
   | Tok_level _ -> outside ()
   | _ -> raise (Malformed "Unexpected token after the statement"));
  {every=not plus;count=bound;subject;scope;positive;predicate},
  Source.range ~start_offset ~end_offset,List.rev !operators

let parse b profile ~is_goal ~where written =
  match Safe.source_too_large ~where written with
  | Some failure -> Error failure
  | None ->
      pay b (128+16*String.length written);
      let focus=ref (Source.range ~start_offset:0 ~end_offset:0) in
      let failure kind message =
        let pos=Some !focus.start_offset and end_pos=Some !focus.end_offset in
        Error {(Safe.resource_failure ~where message) with kind;pos;end_pos} in
      Safe.guard ~where (fun () ->
          match read profile ~is_goal ~focus written with
          | exception Notation.Parse_error {message;pos;end_pos} ->
              focus:=Source.range ~start_offset:pos ~end_offset:end_pos;
              failure Lexical message
          | exception Malformed message -> failure Syntactic message
          | claim,range,operators ->
              focus:=range;
              let canonical=print profile claim in
              if String.length canonical>Safe.max_source_bytes then
                Safe.refuse_limit "Canonical synthetic source exceeds the limit";
              let span=Source.span_of_range written in
              Ok {flag=Relevance.Conclusion;written;span=span range;
                  claim;canonical;operators=List.map span operators})
      |> Result.join
      |> Result.map_error (fun e -> Safe.locate written !focus e)

let run max_work profile premises goal f =
  if max_work<1 then Error (Safe.resource_failure "No synthetic work available")
  else
    let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
    Safe.guard (fun () ->
        if List.compare_length_with premises Limits.synthetic_premises>0 then
          Safe.refuse_limit "Synthetic TFL accepts at most 64 premises";
        let* ps,goal=Statements.inputs_with (parse b profile ~is_goal:false)
            (parse b profile ~is_goal:true) premises goal in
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

(* Table 6 composes the subject bounds. Figure 11 adds an
   independent, lossless inclusion in the first object position. *)
let instantiate b a major minor substitution =
  let m=major.claim and s=minor.claim and q=a.goal.claim in
  pay b (weight major+weight minor+weight a.goal);
  if major.flag=minor.flag || not m.every || not s.positive ||
     s.every<>q.every || m.positive<>q.positive ||
     s.subject<>q.subject || s.predicate<>Class m.subject || s.subject=m.subject ||
     q.count<>(if s.every then s.count+m.count else s.count-m.count)
  then None
  else Option.bind (if modal a.profile then align b a major minor else Some actual) (fun i ->
    let witness=if s.every then a.goal.flag else minor.flag in
    let close individual world name left right={name;individual;world;left;right} in
    let member=close (Member witness) in
    let subject=member i.subject_world s.subject (minor.flag,Subject) (a.goal.flag,Subject)
    and middle=member i.middle_world m.subject (minor.flag,Predicate) (major.flag,Subject) in
    let finish tips vector =
      let flags,participation=participation b a tips in
      let indices=if modal a.profile then Some i else None in
      let vector=if numerical a.profile then vector else [] in
      Some {major=number major;minor=number minor;substitution=Option.map number substitution;
            indices;tips;vector;flags;participation} in
    match m.predicate,q.predicate,substitution with
    | Class p,Class goal,None when p=goal && s.subject<>p && m.subject<>p ->
        let last=member i.predicate_world p (major.flag,Predicate) (a.goal.flag,Predicate) in
        finish [subject;middle;last] (List.map charge [minor;major;a.goal])
    | Relation x,Relation y,Some rule ->
        pay b (weight rule);
        let u=rule.claim and w=i.predicate_world in
        if rule.flag=major.flag || rule.flag=minor.flag ||
           x.head<>y.head || x.minimum<>y.minimum || x.second<>y.second ||
           x.first=y.first || u.subject<>x.first || u.predicate<>Class y.first ||
           not (u.every && u.count=0 && u.positive) ||
           not (u.scope=Plain || u.scope=De_dicto Necessary) ||
           not (accepts rule.flag u.scope w w) ||
           Modal_tableau.strength u.scope>Modal_tableau.strength q.scope
        then None
        else
          let tuple=close (Tuple (witness,major.flag)) w x.head
              (major.flag,Predicate) (a.goal.flag,Predicate) in
          let first=close (Object_at (major.flag,1)) w in
          let second=close (Object_at (major.flag,2)) w in
          (* Reuse the very same objects. For a possible second class
             in the goal, its denial is necessary absence, hence absence
             at w. This does not change the world of the tuple. *)
          finish [middle;subject;tuple;
                  first x.first (major.flag,First_object) (rule.flag,Subject);
                  first y.first (rule.flag,Predicate) (a.goal.flag,First_object);
                  second x.second (major.flag,Second_object) (a.goal.flag,Second_object)]
            [charge minor;charge major;
             {origin=major.flag,First_object;value=x.minimum};charge a.goal;
             {origin=a.goal.flag,First_object;value= -y.minimum}]
    | _ -> None)

(* The target fixes the number of premise roles. Thus every matching
   proof of a given goal uses the same number of distinct flags. With
   additional premises none can cover them all. *)
let find b a =
  let with_major major =
    let with_minor minor =
      match a.goal.claim.predicate with
      | Class _ -> instantiate b a major minor None
      | Relation _ ->
          List.find_map (fun rule -> instantiate b a major minor (Some rule)) a.premises in
    List.find_map with_minor a.premises in
  List.find_map with_major a.premises

let replay b a p =
  let get id=List.find_opt (fun s->pay b 2;number s=id) a.premises in
  let check major minor rule=instantiate b a major minor rule=Some p in
  match get p.major,get p.minor,p.substitution with
  | Some major,Some minor,None -> check major minor None
  | Some major,Some minor,Some id ->
      (match get id with None -> false | Some rule -> check major minor (Some rule))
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
