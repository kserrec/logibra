(* Direct truth in the supplied interpretation, independent of proof search. *)
open Modal
type t = {worlds:int; size:int; members:(string * int * int) list}
type evaluation = {
  profile:string; argument:Modal.argument; model:t;
  premises_hold:bool list; goal_holds:bool; work:int;
}

module Classes = Set.Make(String)
module Facts = Set.Make(struct type t=string * int * int let compare=compare end)
let ( let* ) = Result.bind
let pay = Derive.consume_work
exception Invalid

let truths b a m =
  if m.worlds<1 || m.size<1 then raise Invalid;
  let add names s =
    let c=s.claim in
    pay b (16+String.length c.subject+String.length c.predicate);
    Classes.add c.subject (Classes.add c.predicate names) in
  let names=List.fold_left add Classes.empty (a.goal::a.premises) in
  let facts=List.fold_left (fun facts ((name,w,i) as f) ->
      pay b (32+String.length name);
      if w<0 || w>=m.worlds || i<0 || i>=m.size ||
         not (Classes.mem name names) || Facts.mem f facts then raise Invalid;
      Facts.add f facts) Facts.empty m.members in
  let member name w i =
    pay b (8+String.length name);
    Facts.mem (name,w,i) facts in
  let quantify n every test =
    let rec loop i =
      pay b 2;
      if i=n then every
      else if test i=every then loop (i+1)
      else not every in
    loop 0 in
  let across power = quantify m.worlds (power=Necessary) in
  let holds s =
    let c=s.claim in
    let dyad w =
      quantify m.size c.every (fun i ->
          if not (member c.subject w i) then c.every
          else
            let signed v = member c.predicate v i=c.positive in
            match c.scope with
            | De_re power -> across power signed
            | Plain | De_dicto _ -> signed w) in
    match c.scope with
    | De_dicto power -> across power dyad
    | Plain | De_re _ -> dyad 0 in
  List.map holds a.premises,holds a.goal

let refutes_in b argument model =
  try
    let premises,goal=truths b argument model in
    List.for_all Fun.id premises && not goal
  with Invalid -> false

let evaluate ?(max_work=Derive.default_max_work) ~model ~premises ~goal () =
  let* b=budget max_work in
  let* argument=prepare b ~premises ~goal in
  Safe.guard (fun () ->
      let premises_hold,goal_holds =
        try truths b argument model with Invalid ->
          Infer.engine_error "Expected a nonempty modal model with distinct, in-range facts from the vocabulary" in
      {profile;argument;model;premises_hold;goal_holds;work=b.limit-b.remaining})
