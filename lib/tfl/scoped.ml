(* A binding is a field of a single explicit source form. Its uses are
   checked in the original tree and eliminated before any search. *)
open Ast
open Binary_form
let profile = "scoped-0.1"
type shared = { binder:string; target:string; body:string }
type effect = Test of string
type t =
  | Plain of string
  | Shared of shared
  | Self of {binder:string;body:string}
  | Each of {binder:string;guard:string;effect:effect}
type source = { written:t; spans:(string * Source.span) list; claim:claim }
type report = {
  profile:string; premises:source list; goal:source;
  answer:(model,Binary_tableau.proof) Answer_policy.answer;
}

let outside message = Infer.engine_error message
let variable key =
  let letter = function 'a'..'z' | 'A'..'Z' -> true | _ -> false in
  if key="" || String.length key>32 || not (letter key.[0]) ||
     not (String.for_all (fun c -> letter c || ('0'<=c && c<='9')) key) then
    outside "Use an ASCII binder of 1 to 32 letters and digits, beginning with a letter";
  key ^ "'"

let closed t =
  Ast.iter_term_atoms (fun _ name _ ->
      if Infer.is_proterm_name name then outside "Free or captured reference in scope") t;
  t

let local name = function
  | {sign=Wild;level=0;term=Atom {name=n;singular=false}} when name=n -> ()
  | _ -> outside "Expected the marked local reference in this role"

let object_ name = function
  | {sign=Plus;level=0;term=Rel {head;objects=[obj]}} ->
      local name obj;verb head
  | _ -> outside "Each shared conjunct must name an atomic binary verb"

let restriction s =
  ignore (closed s.term);
  let c=compile {subject=s;predicate=Infer.st Plus s.term} in
  c.every,c.subject

let sign s =
  if s.level<>0 || s.sign=Wild then outside "Expected a signed level-zero predicate";
  negative s.sign

let shared name (every,target) (p:Ast.prop) =
  let _,subject=restriction p.subject in
  let verbs=match p.predicate.term with
    | Compound (_::_::_ as terms) -> List.map (object_ name) terms
    | _ -> outside "A shared object needs at least two conjuncts" in
  {subject; every=quantity p.subject;predicate=sign p.predicate (Related (verbs,every,target))}

let fields = function
  | Plain text -> ["body",text]
  | Each {binder;guard;effect=Test body} ->
      ["binder",binder;"guard",guard;"body",body]
  | Self s -> ["binder",s.binder;"body",s.body]
  | Shared s -> ["binder",s.binder;"target",s.target;"body",s.body]

let parse ~where written =
  let exception Invalid of Safe.failure in
  let get = function Ok value -> value | Error e -> raise (Invalid e) in
  let spans=ref [] in
  let field label text parser finish =
    let where=where ^ " " ^ label in
    let {Source.range;value}=get (Safe.parse_with ~where parser text) in
    spans:=(label,Source.span_of_range text range):: !spans;
    get (Safe.guard ~where (fun () -> finish value) |> Result.map_error (Safe.locate text range)) in
  let binder key =
    field "binder" key (fun tokens ->
        let t=Notation.parse_term_located_tokens tokens in
        {t with Source.value=key}) variable in
  let dyad text f = field "body" text Notation.parse_proposition_located_tokens f in
  try
    let claim=match written with
      | Plain s -> dyad s compile
      | Each {binder=key;guard;effect=Test body} ->
          let name=binder key in
          let antecedent=field "guard" guard Notation.parse_proposition_located_tokens (fun p ->
              if p.subject.sign<>Plus then outside "Expected a particular subject description";
              ignore (closed p.subject.term);ignore (closed p.predicate.term);
              compile p) in
          let predicate=dyad body (fun p ->
              local name p.subject;
              ignore (closed p.predicate.term);
              (compile p).predicate) in
          {every=true;subject=All [antecedent.subject;antecedent.predicate];predicate}
      | Self {binder=key;body} ->
          let name=binder key in
          dyad body (fun p ->
              let every,subject=restriction p.subject in
              let v=object_ name {p.predicate with sign=Plus} in
              {every;subject;predicate=sign p.predicate (Diagonal v)})
      | Shared {binder=key;target;body} ->
          let name=binder key in
          let target=field "target" target Statement.tokens (function
              | One s -> restriction s | Pair _ -> outside "Expected one signed restriction") in
          dyad body (shared name target)
    in Ok {written;spans=List.rev !spans;claim}
  with Invalid e -> Error e

let ( let* ) = Result.bind
let inputs premises goal =
  let rec loop i left acc = function
    | _ when left<0 -> Error (Safe.resource_failure "Scoped argument too large")
    | [] -> let* q=parse ~where:"query" goal in Ok (List.rev acc,q)
    | _ when i>Safe.max_argument_premises -> Error (Safe.resource_failure "Too many premises")
    | s::ss ->
        let* p=parse ~where:("premise " ^ string_of_int i) s in
        loop (i+1) (left-bytes s) (p::acc) ss
  and bytes s=List.fold_left (fun n (_,text) -> n+String.length text) 0 (fields s) in
  loop 1 (Safe.max_argument_bytes-bytes goal) [] premises

let run ?(limit=Derive.default_max_work) ~premises ~goal f =
  let* ps,q=inputs premises goal in
  if limit<=0 then Error (Safe.resource_failure "No scoped work available")
  else Safe.guard (fun () ->
      let b=Derive.create_work_budget ~limit:(min limit Derive.default_max_work) () in
      let vocab,facts=Binary.obligations b (List.map (fun p -> p.claim) ps) q.claim in
      f b ps q vocab facts)

let ask ?limit ~premises ~goal () =
  run ?limit ~premises ~goal (fun b premises goal vocab facts ->
      {profile;premises;goal;answer=Binary.checked b vocab facts})

let verify ?limit ~premises ~goal report =
  run ?limit ~premises ~goal (fun b ps q vocab facts ->
      report.profile=profile && report.premises=ps && report.goal=q &&
      Binary.replay b vocab facts report.answer)
