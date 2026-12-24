type fragment = A | S | S_dagger | R | R_dagger | RC | RC_dagger | RC_tr | RC_tr_dagger
  | RC_tr_opp | RC_tr_opp_dagger
type domain = Allow_empty | Nonempty
type source = { written:string; span:Source.span; tfl:string }
type argument = {
  fragment:fragment; domain:domain; transitive:string list;
  premises:source list; goal:source;
}
type report = {
  argument:argument;
  answer:(Binary_form.model,Binary_tableau.proof) Answer_policy.answer;
}

open Answer_policy
let ( let* ) = Result.bind
let pay = Derive.consume_work
type verb = { base:string; negated:bool; reverse:bool }
type term = Noun of string * bool | Clause of bool * term * verb
type formula = { every:bool; left:term; right:term }
type parsed = { source:source; original:formula; claim:Binary_form.claim }
exception Malformed of string

let positive = function Noun (_,negative) -> not negative | Clause (_,_,v) -> not v.negated
let noun = function Noun _ -> true | Clause _ -> false
let shallow = function Noun _ -> true | Clause (_,t,_) -> noun t
let rec positive_object = function
  | Noun _ -> true
  | Clause (_,t,_) -> positive t && positive_object t
let admit fragment f =
  match fragment with
  | A | S -> (fragment=S || f.every) && noun f.left && noun f.right &&
             positive f.left && positive f.right
  | S_dagger -> noun f.left && noun f.right
  | R ->
      shallow f.left && shallow f.right && positive_object f.left && positive_object f.right &&
      ((noun f.left && positive f.left) ||
       (noun f.right && positive f.right<>f.every))
  | R_dagger -> shallow f.left && shallow f.right && (noun f.left || noun f.right)
  | RC | RC_tr | RC_tr_opp -> positive_object f.left && positive_object f.right &&
          (positive f.left || positive f.right)
  | RC_dagger | RC_tr_dagger | RC_tr_opp_dagger -> true

let opposition = function RC_tr_opp | RC_tr_opp_dagger -> true | _ -> false

(* The TFL lexer owns names, so quoted names never introduce operators.
   A legal token in the wrong position is a syntax error, including
   punctuation specific to the Moss reader. *)
let read fragment transitive focus written =
  let open Notation in
  let cps=decode written and at=ref 0 in
  let n=Array.length cps in
  let next () =
    while !at<n && is_whitespace cps.(!at) do incr at done;
    focus:=Source.range ~start_offset:!at ~end_offset:(min n (!at+1));
    if !at=n then -1 else cps.(!at) in
  let take c =
    if next ()=c then (incr at; true) else false in
  let token () =
    (match next () with
     | 0x2c | 0x7e | 0xac | 0x2200 | 0x2203 | 0x207b ->
         raise (Malformed "Misplaced Moss punctuation or operator")
     | _ -> ());
    let t=first_token ~start:!at cps in
    focus:=Source.range ~start_offset:t.pos ~end_offset:t.end_pos;
    t in
  let misplaced message = ignore (token ()); raise (Malformed message) in
  let expect c message = if not (take c) then misplaced message in
  let close ()=expect (Char.code ')') "Expected ')'" in
  let comma ()=expect (Char.code ',') "Expected ','" in
  let name () =
    let quoted=next ()=Char.code '"' in
    let t=token () in
    at:=t.end_pos;
    match t.kind with
    | Tok_name {text;singular=false} when not (Infer.is_proterm_name text) ->
        if String.length text>Limits.moss_name_bytes then Safe.refuse_limit "Moss name exceeds 128 bytes";
        text,quoted
    | Tok_name _ -> Infer.engine_error "Expected a general name"
    | _ -> raise (Malformed "Expected a name") in
  let quantity () =
    if take 0x2200 then true else if take 0x2203 then false
    else match name () with
      | "all",false -> true | "some",false -> false
      | _ -> raise (Malformed "Expected all or some") in
  let negative ()=take (Char.code '~') || take 0xac in
  let verb () =
    let negated=negative () in
    let first,quoted=name () in
    let start_offset= !focus.start_offset in
    let base,reverse=
      if first="inv" && not quoted && take (Char.code '(') then (
        let base=fst (name ()) in close ();
        base,true)
      else if take 0x207b then (
        expect 0xb9 "Expected the inverse suffix ⁻¹";
        first,true)
      else first,false in
    focus:=Source.range ~start_offset ~end_offset:!at;
    if not (Ground_terms.plain_base base) then
      Infer.engine_error "A verb cannot end in a role subscript";
    if reverse && not (opposition fragment && List.mem base transitive) then
      Infer.engine_error "An inverse needs a declared comparison and an opposition profile";
    {base;negated;reverse} in
  let rec term depth =
    if depth>Limits.moss_depth then Safe.refuse_limit "Moss clauses exceed depth 24";
    let clause every =
      expect (Char.code '(') "Expected '('";
      let obj=term (depth+1) in comma ();
      let v=verb () in close ();
      Clause (every,obj,v) in
    if next ()=0x2200 || next ()=0x2203 then clause (quantity ())
    else
      let neg=negative () in
      let s,quoted=name () in
      if not quoted && not neg && (s="all" || s="some") && next ()=Char.code '('
      then clause (s="all")
      else Noun (s,neg) in
  ignore (next ());
  let start_offset= !at in
  let every=quantity () in
  expect (Char.code '(') "Expected '('";
  let left=term 0 in comma ();
  let right=term 0 in close ();
  let range=Source.range ~start_offset ~end_offset:!at in
  if next ()<>(-1) then misplaced "Unexpected trailing input";
  focus:=range;
  let f={every;left;right} in
  if not (admit fragment f) then
    Infer.engine_error "Formula outside the selected Moss fragment";
  f,range

let translate f =
  let open Ast in
  let atom name=Atom {name;singular=false} in
  let rec term = function
    | Noun (s,neg) -> if neg then Neg (atom s) else atom s
    | Clause (every,obj,v) ->
        (* Missing at least one edge is failure to have every edge. *)
        let sign=if every<>v.negated then Minus else Plus in
        let head=atom (if v.reverse then v.base^"₂₁" else v.base) in
        let rel=Rel {head;objects=[Infer.st sign (term obj)]} in
        if v.negated then Neg rel else rel in
  let predicate=match term f.right with
    | Neg t -> Infer.st Minus t
    | t -> Infer.st Plus t in
  {subject=Infer.st (if f.every then Minus else Plus) (term f.left);
   predicate}

let parse b fragment transitive ~where written =
  match Safe.source_too_large ~where written with
  | Some failure -> Error failure
  | None ->
      let focus=ref (Source.range ~start_offset:0 ~end_offset:0) in
      let failure kind message =
        let pos=Some !focus.start_offset and end_pos=Some !focus.end_offset in
        Error {(Safe.resource_failure ~where message) with kind;pos;end_pos} in
      Safe.guard ~where (fun () ->
          pay b (128+16*String.length written);
          match read fragment transitive focus written with
          | exception Notation.Parse_error {message;pos;end_pos} ->
              focus:=Source.range ~start_offset:pos ~end_offset:end_pos;
              failure Lexical message
          | exception Malformed message -> failure Syntactic message
          | original,range ->
              let prop=translate original in
              let tfl=Notation.print_proposition prop in
              let* target=Binary.parse ~where tfl in
              if target.prop<>prop then failwith "Moss translation failed to round-trip";
              let source={written;span=Source.span_of_range written range;tfl} in
              Ok {source;original;claim=target.claim})
      |> Result.join |> Result.map_error (fun e -> Safe.locate written !focus e)

(* A second reading, directly on the original formula. Unlisted facts
   in a checked model are false. No signed TFL terms are involved. *)
let models b domain ps q side (m:Binary_form.model) =
  let open Binary_form in
  let facts=List.fold_left (fun facts f -> pay b 8; Facts.add f true facts)
      Facts.empty m.facts in
  let quantify every guard body =
    let rec loop i =
      pay b 4;
      if i=m.size then every
      else if guard i && body i<>every then not every else loop (i+1) in
    loop 0 in
  let rec holds t i = match t with
    | Noun (name,neg) -> Facts.mem (Class ((name,false),i)) facts <> neg
    | Clause (every,obj,v) ->
        quantify every (holds obj) (fun j ->
            let i,j=if v.reverse then j,i else i,j in
            Facts.mem (Edge (v.base,i,j)) facts <> v.negated) in
  let true_of {original=f;_}=quantify f.every (holds f.left) (holds f.right) in
  (domain=Allow_empty || m.size>0) && List.for_all true_of ps &&
  match side with Base -> true | With_denial -> not (true_of q) | With_query -> true_of q

let comparative = function RC_tr | RC_tr_dagger -> true | f -> opposition f

let run max_work transitive fragment domain premises goal use =
  if max_work<=0 then Error (Safe.resource_failure "No Moss work available")
  else Safe.guard (fun () ->
      if List.compare_length_with premises Limits.moss_premises>0 then
        Safe.refuse_limit "Moss accepts up to 64 premises";
      let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
      if List.compare_length_with transitive Limits.moss_comparatives>0 then
        Safe.refuse_limit "Moss accepts at most 16 comparative names";
      if List.exists (fun r -> String.length r>Limits.moss_name_bytes) transitive then
        Safe.refuse_limit "Moss comparative name exceeds 128 bytes";
      if transitive<>[] && not (comparative fragment) then
        Infer.engine_error "Transitivity requires a comparative profile";
      if List.length (List.sort_uniq compare transitive)<>List.length transitive then
        Infer.engine_error "Duplicate transitivity declaration";
      let* ps,q=Statements.inputs (parse b fragment transitive) premises goal in
      let argument={fragment;domain;transitive;premises=List.map (fun p -> p.source) ps;goal=q.source} in
      let claims=List.map (fun p -> p.claim) ps in
      (* An existential already supplies a point, including when it is
         the denied goal. Only all-universal obligations need an extra
         existential over the universe. Keep one shared vocabulary. *)
      let universe=Binary_form.{every=false;subject=All [];predicate=All []} in
      let require_point cs =
        domain=Nonempty && List.for_all (fun c -> c.Binary_form.every) cs in
      let with_point cs=if require_point cs then universe::cs else cs in
      let vocab=Binary_form.vocabulary b (q.claim::with_point claims) in
      let facts side=with_point (Binary.assertions claims q.claim side) in
      List.iter (fun r ->
          pay b (1+List.length vocab.verbs);
          if not (List.mem r vocab.verbs) then
            Infer.engine_error "Declared comparison is absent from the argument") transitive;
      let check_sources = function
        | Inconsistent _ -> true
        | Compared {base;positive;negative} ->
            let check side = function Closed _ -> true | Model m -> models b domain ps q side m in
            models b domain ps q Base base &&
            check With_denial positive && check With_query negative in
      Ok (use b argument vocab facts check_sources)) |> Result.join

let compile ?(max_work=Derive.default_max_work) ?(transitive=[])
    ~fragment ~domain ~premises ~goal () =
  run max_work transitive fragment domain premises goal (fun _ a _ _ _ -> a)

let policy transitive=Binary_tableau.{oldest_first=true;transitive}

let ask ?(max_work=Derive.default_max_work) ?(transitive=[])
    ~fragment ~domain ~premises ~goal () =
  run max_work transitive fragment domain premises goal (fun b argument vocab facts check ->
      let p=policy transitive in
      let answer=Binary.checked_with (Binary_tableau.solve_with p)
          (Binary_tableau.verify_with p) b vocab facts in
      if not (check answer) then failwith "Model fails Moss source evaluation";
      {argument;answer})

let verify ?(max_work=Derive.default_max_work) ?(transitive=[])
    ~fragment ~domain ~premises ~goal report =
  run max_work transitive fragment domain premises goal (fun b argument vocab facts check ->
      argument=report.argument &&
      Binary.replay_with (Binary_tableau.verify_with (policy transitive))
        b vocab facts report.answer &&
      check report.answer)
