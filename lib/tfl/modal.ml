(* The core lexer owns quoted and bare names and signs. Only the
   position and spelling of a modal marker are specific to this reader. *)
type power = Necessary | Possible
type scope = Plain | De_dicto of power | De_re of power
type claim = {
  every : bool;
  subject : string;
  scope : scope;
  positive : bool;
  predicate : string;
}
type source = {
  id : int;
  written : string;
  span : Source.span;
  operator : Source.span option;
  claim : claim;
  canonical : string;
  reading : string;
}
type argument = {profile:string; premises:source list; goal:source}

let profile = "modal-indexed-0.1"
let ( let* ) = Result.bind
let dual = function Necessary -> Possible | Possible -> Necessary
let deny c =
  let scope = match c.scope with
    | Plain -> Plain
    | De_dicto m -> De_dicto (dual m)
    | De_re m -> De_re (dual m) in
  {c with scope; every=not c.every; positive=not c.positive}

let atom name = Notation.print_term (Ast.Atom {name;singular=false})
let symbol = function Necessary -> "□" | Possible -> "◇"
let print c =
  let subject = (if c.every then "−" else "+") ^ atom c.subject in
  let p = atom c.predicate in
  let plain () = subject ^ (if c.positive then "+" else "−") ^ p in
  match c.scope with
  | Plain -> plain ()
  | De_dicto m -> symbol m ^ "(" ^ plain () ^ ")"
  | De_re m -> subject ^ "+" ^ symbol m ^ (if c.positive then "" else "−") ^ p

let read c =
  let subject = (if c.every then "every " else "some ") ^ atom c.subject in
  let predicate = (if c.positive then "" else "outside ") ^ atom c.predicate in
  let verb = match c.scope with
    | Plain | De_dicto _ -> " is "
    | De_re Necessary -> " is necessarily "
    | De_re Possible -> " is possibly " in
  let prefix = match c.scope with
    | De_dicto Necessary -> "necessarily, "
    | De_dicto Possible -> "possibly, "
    | Plain | De_re _ -> "" in
  prefix ^ subject ^ verb ^ predicate

type item = Core of Notation.token | Marker of power * Source.range

let scan written =
  let open Notation in
  let cps=decode written in
  let n=Array.length cps in
  let rec loop i rev =
    let marker m len =
      let stop=i+len in
      let range=Source.range ~start_offset:i ~end_offset:stop in
      loop stop (Marker (m,range)::rev) in
    if i=n then List.rev rev
    else match cps.(i) with
      | c when is_whitespace c -> loop (i+1) rev
      | 0x25a1 -> marker Necessary 1
      | 0x25c7 | 0x25ca -> marker Possible 1
      | 0x5b when i+1<n && cps.(i+1)=0x5d -> marker Necessary 2
      | 0x3c when i+1<n && cps.(i+1)=0x3e -> marker Possible 2
      | _ ->
          let t=first_token ~start:i cps in
          loop t.end_pos (Core t::rev) in
  loop 0 []

let range = function
  | Marker (_,r) -> r
  | Core t -> Source.range ~start_offset:t.pos ~end_offset:t.end_pos

let analyze items =
  let open Notation in
  let outside ()=Infer.engine_error "Expected one signed dyad with ordinary atomic classes" in
  let name = function
    | Ast.Atom {name;singular=false} when not (Infer.is_proterm_name name) -> name
    | _ -> outside () in
  let dyad first s copula p =
    let sign t = t.kind=Tok_plus || t.kind=Tok_minus in
    let atomic t = match t.kind with Tok_name _ -> true | _ -> false in
    if not (sign first && sign copula && atomic s && atomic p) then outside ();
    let eof={kind=Tok_eof;pos=p.end_pos;end_pos=p.end_pos} in
    let prop=parse_proposition_tokens [|first;s;copula;p;eof|] in
    {every=prop.subject.sign=Minus;subject=name prop.subject.term;scope=Plain;
     positive=prop.predicate.sign=Plus;predicate=name prop.predicate.term} in
  match items with
  | [Core q;Core s;Core sign;Core p] -> dyad q s sign p,None
  | [Marker (m,r); Core {kind=Tok_lparen;_}; Core q; Core s; Core sign;
     Core p; Core {kind=Tok_rparen;_}] ->
      let c=dyad q s sign p in {c with scope=De_dicto m},Some r
  | Core q::Core s::Core sign::Marker (m,r)::tail ->
      let inner,p=match tail with
        | [Core p] -> true,p
        | [Core {kind=Tok_minus;_};Core p] -> false,p
        | [Core {kind=Tok_plus;_};Core p] -> true,p
        | _ -> outside () in
      let c=dyad q s sign p in
      let power=if c.positive then m else dual m in
      {c with scope=De_re power;positive=(inner=c.positive)},Some r
  | _ -> outside ()

let parse_in b ~where written =
  match Safe.source_too_large ~where written with
  | Some e -> Error e
  | None ->
      Derive.consume_work b (128+12*String.length written);
      match scan written with
      | exception Notation.Parse_error {message;pos;end_pos} ->
          let range=Source.range ~start_offset:pos ~end_offset:end_pos in
          Error (Safe.locate written range
                   {(Safe.resource_failure ~where message) with
                    kind=Lexical;pos=Some pos;end_pos=Some end_pos})
      | items ->
          let bounds=match items with
            | [] -> Source.range ~start_offset:0 ~end_offset:0
            | first::_ ->
                let last=List.fold_left (fun _ x->x) first items in
                Source.range ~start_offset:(range first).start_offset
                  ~end_offset:(range last).end_offset in
          Safe.guard ~where (fun () ->
              let claim,op=analyze items in
              let canonical=print claim in
              if String.length canonical>Safe.max_source_bytes ||
                 String.length (print (deny claim))>Safe.max_source_bytes then
                Safe.refuse_limit "Modal spelling or its denial exceeds the source limit";
              let span=Source.span_of_range written in
              {id=0;written;span=span bounds;operator=Option.map span op;
               claim;canonical;reading=read claim})
          |> Result.map_error (Safe.locate written bounds)

let budget limit =
  if limit<=0 then Error (Safe.resource_failure "No modal work available")
  else Ok (Derive.create_work_budget ~limit:(min limit Derive.default_max_work) ())

let prepare b ~premises ~goal =
  Safe.guard (fun () ->
      let parse=parse_in b in
      let* premises,goal=Statements.read_inputs ~bytes:String.length
          ~overflow:"Modal argument exceeds one MiB" parse parse premises goal in
      Ok {profile;premises=List.mapi (fun i s->{s with id=i+1}) premises;goal})
  |> Result.join

let compile ?(max_work=Derive.default_max_work) ~premises ~goal () =
  let* b=budget max_work in
  prepare b ~premises ~goal

let parse ?max_work text =
  Result.map (fun a->a.goal) (compile ?max_work ~premises:[] ~goal:text ())
