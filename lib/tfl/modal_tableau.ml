(* The source tests describe the argument. Only a fully closed indexed
   tree establishes it. An open branch must yield a checked countermodel. *)
open Modal
type source_case =
  | Ax1 | Ax2 | Ax3 | Ax4 | Strength_comparison
  | Table5 of int | Table6 of int | Both_tables of int * int
  | Footnote7 | Diagram of int | Barbara_comparison

type fifth = {
  possible_premises:int; possible_conclusion:int;
  englebretsen_1988:bool; castro_manzano_2020:bool;
}
type family = Strength of source_case
            | Barbara of {major:int; minor:int; reference:source_case; fifth:fifth}
            | Assertoric of {major:int; minor:int; diagram:int}

type entry =
  | Dyad of Modal.claim
  | Property of {individual:int; name:string; positive:bool; power:Modal.power option}
type line = {number:int; world:int; entry:entry}
type rule = Universal of int | Particular of int | Box of int | Diamond of int
type step = {parent:int; rule:rule; conclusions:line list}
type proof =
  | Close of int * int
  | Extend of step * proof
  | Split of step * proof * proof
type outcome = Derived of proof | Countermodel of Modal_model.t
type certificate = {
  calculus:string; argument:Modal.argument; family:family;
  roots:line list; outcome:outcome;
}
type report = {certificate:certificate; work:int}

let calculus="castro-manzano-2020-indexed-0.1"
let ( let* )=Result.bind
let pay=Derive.consume_work

let strength = function
  | De_dicto Necessary -> 1 | De_re Necessary -> 2 | Plain -> 3
  | De_re Possible -> 4 | De_dicto Possible -> 5

let comparison x y =
  match x,y with
  | De_dicto Necessary,Plain -> Ax1
  | Plain,De_dicto Possible -> Ax2
  | De_re Necessary,Plain -> Ax3
  | Plain,De_re Possible -> Ax4
  | _ -> Strength_comparison

let fifth major minor goal =
  let count s=Bool.to_int (s=De_dicto Possible) in
  let possible_premises=count major+count minor and possible_conclusion=count goal in
  {possible_premises;possible_conclusion;
   englebretsen_1988=possible_premises+possible_conclusion<=1;
   castro_manzano_2020=possible_premises<=possible_conclusion}

let outside () =
  Infer.engine_error "Expected a strength comparison or a supported first-figure syllogism"

(* Table numbers are citations, never proof rules. Only Diagram 13
   combines statement and predicate modalities in a syllogism. *)
let reference major minor goal =
  match major,minor,goal with
  | De_re Necessary,De_re Necessary,De_re Necessary -> Some (Table5 1)
  | De_re Necessary,De_re Necessary,Plain -> Some (Table5 2)
  | De_re Necessary,De_re Necessary,De_re Possible -> Some (Table5 3)
  | De_re Necessary,Plain,De_re Necessary -> Some (Table5 4)
  | De_re Necessary,Plain,Plain -> Some (Table5 5)
  | De_re Necessary,Plain,De_re Possible -> Some (Table5 6)
  | De_re Possible,De_re Necessary,De_re Possible -> Some (Table5 7)
  | Plain,De_re Necessary,Plain -> Some (Table5 8)
  | Plain,De_re Necessary,De_re Possible -> Some (Table5 9)
  | Plain,Plain,Plain -> Some (Both_tables (10,8))
  | Plain,Plain,De_re Possible -> Some (Table5 11)
  | De_re Possible,Plain,De_re Possible -> Some (Table5 12)
  | De_dicto Necessary,De_dicto Necessary,De_dicto Necessary -> Some (Table6 1)
  | De_dicto Necessary,De_dicto Necessary,Plain -> Some (Table6 2)
  | De_dicto Necessary,De_dicto Necessary,De_dicto Possible -> Some (Table6 3)
  | De_dicto Necessary,Plain,Plain -> Some (Table6 4)
  | De_dicto Necessary,Plain,De_dicto Possible -> Some (Table6 5)
  | Plain,De_dicto Necessary,Plain -> Some (Table6 6)
  | Plain,De_dicto Necessary,De_dicto Possible -> Some (Table6 7)
  | Plain,Plain,De_dicto Possible -> Some (Table6 9)
  | De_dicto Necessary,De_dicto Possible,De_dicto Possible
  | De_dicto Possible,De_dicto Necessary,De_dicto Possible -> Some Footnote7
  | De_dicto Necessary,Plain,De_re Possible -> Some (Diagram 13)
  | De_dicto Necessary,Plain,De_dicto Necessary -> Some (Diagram 14)
  | Plain,De_re Necessary,De_re Necessary -> Some (Diagram 16)
  | Plain,De_dicto Necessary,De_dicto Necessary
  | Plain,De_dicto Possible,De_dicto Possible
  | De_dicto Possible,Plain,De_dicto Possible
  | De_re _,De_re _,De_re _
  | De_dicto _,De_dicto _,De_dicto _ -> Some Barbara_comparison
  | _ -> None

let family (a:argument) =
  let q=a.goal.claim in
  let first_figure major minor =
    let m=major.claim and s=minor.claim in
    if m.subject<>s.predicate || m.predicate<>q.predicate || s.subject<>q.subject ||
       not m.every || not s.positive || s.every<>q.every || m.positive<>q.positive
    then None
    else if q.every && q.positive then
      Option.map (fun reference ->
          Barbara {major=major.id;minor=minor.id;reference;
                   fifth=fifth m.scope s.scope q.scope})
        (reference m.scope s.scope q.scope)
    else if m.scope=Plain && s.scope=Plain && q.scope=Plain then
      let diagram=if q.every then 6 else if q.positive then 7 else 8 in
      Some (Assertoric {major=major.id;minor=minor.id;diagram})
    else None in
  match a.premises with
  | [p] when {p.claim with scope=q.scope}=q ->
      Strength (comparison p.claim.scope q.scope)
  | [x;y] ->
      (match first_figure x y with Some f -> f | None ->
        match first_figure y x with Some f -> f | None -> outside ())
  | _ -> outside ()

(* The root world is available from the start. Each particular creates a
   new individual label. Labels can be interpreted by the same object. *)
type branch = {
  lines:line list;
  used:(int * rule) list;
  next:int;
  people:int;
  worlds:int;
}

let start a =
  let add i c={number=i+1;world=0;entry=Dyad c} in
  let roots=List.mapi add (List.map (fun s->s.claim) a.premises @ [deny a.goal.claim]) in
  roots,{lines=List.rev roots;used=[];next=List.length roots+1;people=0;worlds=1}

let charge b l =
  let bytes=match l.entry with
    | Dyad c -> String.length c.subject + String.length c.predicate
    | Property p -> String.length p.name in
  pay b (24+bytes)

let clash b l r =
  match l.entry,r.entry with
  | Property x,Property y when x.power=None && y.power=None &&
      l.world=r.world && x.individual=y.individual && x.positive<>y.positive ->
      pay b (1+String.length x.name); x.name=y.name
  | _ -> false

let closed b path =
  let rec pairs = function
    | [] -> None
    | l::ls ->
        match List.find_opt (fun r->pay b 2;clash b l r) ls with
        | Some r -> Some (Close (l.number,r.number))
        | None -> pairs ls in
  pairs path.lines

(* A box and a universal are reusable, once per label. A diamond or
   particular is used once and its own fresh label is fixed from then on. *)
let available b path line =
  let taken pred=List.exists (fun (n,r)->pay b 1;n=line.number && pred r) path.used in
  let fresh rule = if taken (fun _->true) then None else Some rule in
  let each n make =
    let rec first i =
      if i=n then None else
      let r=make i in if taken ((=) r) then first (i+1) else Some r in
    first 0 in
  let modal = function
    | Necessary -> each path.worlds (fun w->Box w)
    | Possible -> fresh (Diamond path.worlds) in
  pay b 4;
  match line.entry with
  | Dyad {scope=De_dicto power;_} | Property {power=Some power;_} -> modal power
  | Dyad c ->
      if c.every then each path.people (fun i->Universal i)
      else fresh (Particular path.people)
  | Property _ -> None

type expansion = One of step * branch | Two of step * branch * branch

(* Given a live parent, rederive its conclusions, including all indices.
   The only choices supplied by a proof are which parent to use and
   which two earlier lines to close against. *)
let expand b path line rule =
  charge b line;
  let w=line.world in
  let make number world entry={number;world;entry} in
  let step conclusions={parent=line.number;rule;conclusions} in
  let push ?(worlds=path.worlds) ?(people=path.people) new_lines =
    {lines=List.rev_append new_lines path.lines; next=path.next+List.length new_lines;
     used=(line.number,rule)::path.used;people;worlds} in
  match rule,line.entry with
  | (Universal i | Particular i),Dyad c ->
      let power=match c.scope with De_re m->Some m | _->None in
      let x=make path.next w (Property {individual=i;name=c.subject;
                                       positive=not c.every;power=None}) in
      let y=make (path.next+1) w (Property {individual=i;name=c.predicate;
                                            positive=c.positive;power}) in
      if c.every then
        (* Reserve both line numbers in each branch. *)
        let child l={ (push [l]) with next=path.next+2 } in
        Two (step [x;y],child x,child y)
      else One (step [x;y],push ~people:(i+1) [x;y])
  | (Box k | Diamond k),entry ->
      let body=match entry with
        | Dyad c -> Dyad {c with scope=Plain}
        | Property p -> Property {p with power=None} in
      let output=[make path.next k body] in
      One (step output,push ~worlds:(max path.worlds (k+1)) output)
  | _ -> assert false

let limit path =
  if path.next-1>Limits.modal_lines then Safe.refuse_limit "Modal branch exceeds 128 line positions"

let model b path =
  let members=List.filter_map (fun line->
      charge b line;
      match line.entry with
      | Property {power=None;positive=true;name;individual} -> Some (name,line.world,individual)
      | _ -> None) path.lines |> List.sort_uniq compare in
  Modal_model.{size=max 1 path.people;worlds=path.worlds;members}

(* Stop at an open leaf. Its positive facts are just a candidate until
   direct evaluation on the original premises and goal succeeds. *)
let rec search b path =
  limit path;
  match closed b path with
  | Some proof -> Derived proof
  | None ->
      let next l=Option.map (fun r->l,r) (available b path l) in
      match List.find_map next path.lines with
      | None -> Countermodel (model b path)
      | Some (line,rule) ->
          match expand b path line rule with
          | One (step,child) ->
              (match search b child with
               | Derived p -> Derived (Extend (step,p))
               | Countermodel _ as c -> c)
          | Two (step,left,right) ->
              match search b left with
              | Countermodel _ as c -> c
              | Derived l ->
                  match search b right with
                  | Countermodel _ as c -> c
                  | Derived r -> Derived (Split (step,l,r))

let rec check b path proof =
  limit path;
  let lookup n=List.find_opt (fun l->pay b 2;l.number=n) path.lines in
  match proof with
  | Close (x,y) ->
      (match lookup x,lookup y with
       | Some l,Some r -> clash b l r
       | _ -> false)
  | Extend (step,_) | Split (step,_,_) ->
      match lookup step.parent with
      | None -> false
      | Some line ->
          match available b path line with
          | Some rule when rule=step.rule ->
              (match expand b path line rule,proof with
               | One (expected,child),Extend (_,rest) ->
                   expected=step && check b child rest
               | Two (expected,left,right),Split (_,l,r) ->
                   expected=step && check b left l && check b right r
               | _ -> false)
          | _ -> false

let run max_work premises goal f =
  let* b=budget max_work in
  let* argument=prepare b ~premises ~goal in
  Safe.guard (fun () ->
      let family=family argument in
      let roots,path=start argument in
      let verify c =
        c.calculus=calculus && c.argument=argument && c.family=family && c.roots=roots &&
        match c.outcome with
        | Derived proof -> check b path proof
        | Countermodel m -> Modal_model.refutes_in b argument m in
      f b argument family roots path verify)

let derive ?(max_work=Derive.default_max_work) ~premises ~goal () =
  run max_work premises goal (fun b argument family roots path verify->
      let outcome=search b path in
      let certificate={calculus;argument;family;roots;outcome} in
      if not (verify certificate) then failwith "Modal evidence failed replay";
      {certificate;work=b.limit-b.remaining})

let verify ?(max_work=Derive.default_max_work) ~premises ~goal c =
  run max_work premises goal (fun _ _ _ _ _ replay->replay c)
