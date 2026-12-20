(* One world. The alphabet includes every source, even the query when
   checking consistency. Indices are determined by first occurrence. *)
open Statement
open Answer_policy

type table = {
  alphabet : component list;
  premises : int formula list;
  goal : int formula;
  rows : int;
  cost : int;
}

type 'a model = { mask : int; domain : 'a }
type 'a proof = { covered : int; excluded : (int * 'a) list }
type ('a,'p) report = {
  profile : string;
  sources : t list;
  query : t;
  components : component list;
  answer : ('a model,'p proof) answer;
}

let ( let* ) = Result.bind
let pay = Derive.consume_work

(* The query reserves its bytes up front but is read last. Preserve the
   occurrence order for both string inputs and multi-field scopes. *)
let read_inputs ~bytes ~overflow parse parse_goal premises goal =
  let rec loop i left acc = function
    | _ when left < 0 -> Error (Safe.resource_failure overflow)
    | [] ->
        let* q = parse_goal ~where:"query" goal in
        Ok (List.rev acc,q)
    | _ when i > Safe.max_argument_premises ->
        Error (Safe.resource_failure "Too many premises")
    | s::ss ->
        let* p = parse ~where:("premise " ^ string_of_int i) s in
        loop (i+1) (left - bytes s) (p::acc) ss
  in loop 1 (Safe.max_argument_bytes - bytes goal) [] premises

let inputs_with parse parse_goal =
  read_inputs ~bytes:String.length ~overflow:"Argument exceeds the byte limit" parse parse_goal

let inputs parse = inputs_with parse parse

let build b sources query =
  let alphabet = ref [] and bytes = ref 0 and cost = ref 0 in
  let limit fmt n = Safe.refuse_limit (Printf.sprintf fmt n) in
  let index c =
    let rec lookup i = function
      | x::_ when c=x -> i
      | _::xs -> lookup (i+1) xs
      | [] ->
          if i >= Program.statement_atom_limit then
            limit "Statement table exceeds %d components" Program.statement_atom_limit;
          let name = match c with Label s -> s | Claim p -> Notation.print_proposition p in
          bytes := !bytes + String.length "−" + String.length name;
          alphabet := !alphabet @ [c];
          i
    in lookup 0 !alphabet
  in
  let rec number f =
    incr cost;
    let two make x y = let x = number x in make (x,number y) in
    match f with
    | Leaf c ->
        let n = index c in
        (match c with
         | Label _ -> ()
         | Claim p ->
             ignore (lift (fun f ->
                 ignore (number f); false) p));
        Leaf n
    | Not x -> Not (number x)
    | And (x,y) -> two (fun (x,y) -> And (x,y)) x y
    | If (x,y) -> two (fun (x,y) -> If (x,y)) x y
    | Or (x,y) -> two (fun (x,y) -> Or (x,y)) x y
  in
  let compile t = pay b (String.length t.source); number t.formula in
  let premises = List.map compile sources in
  let goal = compile query in
  let rows = 1 lsl List.length !alphabet in
  if !bytes > Program.max_dnf_bytes / rows then
    limit "Statement rows exceed %d bytes" Program.max_dnf_bytes;
  if !cost > Program.max_truth_table_node_visits / rows then
    limit "Statement table exceeds %d node visits" Program.max_truth_table_node_visits;
  {alphabet= !alphabet;premises;goal;rows;cost= !cost}

let bit mask i = mask land (1 lsl i) <> 0
let rec eval value = function
  | Leaf c -> value c
  | Not x -> not (eval value x)
  | And (x,y) -> eval value x && eval value y
  | If (x,y) -> not (eval value x) || eval value y
  | Or (x,y) -> eval value x || eval value y

let eligible b table side mask =
  pay b table.cost;
  let truth = eval (bit mask) in
  List.for_all truth table.premises &&
  match side with Base -> true | With_query -> truth table.goal | With_denial -> not (truth table.goal)

let solve theory b table side =
  let rec loop excluded mask =
    if mask = table.rows then Closed {covered=mask;excluded=List.rev excluded}
    else if not (eligible b table side mask) then loop excluded (mask+1)
    else match theory b table mask with
      | Model domain -> Model {mask;domain}
      | Closed p -> pay b 8; loop ((mask,p)::excluded) (mask+1)
  in loop [] 0

let replay verify b table answer =
  let check side = function
    | Model {mask;domain} ->
        mask >= 0 && mask < table.rows && eligible b table side mask &&
        verify b table mask (Model domain)
    | Closed {covered;excluded} ->
        let rec all mask rest =
          if mask = covered then rest=[]
          else if not (eligible b table side mask) then all (mask+1) rest
          else match rest with
            | (i,p)::tail -> mask=i && verify b table i (Closed p) && all (mask+1) tail
            | [] -> false
        in covered = table.rows && all 0 excluded
  in
  match answer with
  | Inconsistent proof -> check Base (Closed proof)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let with_table parse ?(limit=Derive.default_max_work) ~premises ~goal f =
  let* sources,query = inputs parse premises goal in
  if limit <= 0 then Error (Safe.resource_failure "No statement work available")
  else Safe.guard (fun () ->
      let b = Derive.create_work_budget ~limit:(min limit Derive.default_max_work) () in
      let table = build b sources query in
      f b sources query table)

let decide_with profile theory verify b sources query table =
  let answer = decide (fun side -> Ok (solve theory b table side)) |> Result.get_ok in
  if not (replay verify b table answer) then failwith "Statement replay failed";
  {profile;sources;query;components=table.alphabet;answer}

let verify_with profile verify report b sources query table =
  report.profile = profile && report.sources = sources && report.query = query &&
  report.components = table.alphabet && replay verify b table report.answer

let claims b table mask =
  let valuation = List.mapi (fun i c -> c,bit mask i) table.alphabet in
  let select = eval (fun c -> List.assoc c valuation) in
  List.mapi (fun i -> function
      | Label _ -> None
      | Claim p ->
          pay b (1 + Infer.prop_nodes p);
          let c = Ground_terms.classify (lift select p) in
          Some (if bit mask i then c else Ground_terms.deny c)) table.alphabet
  |> List.filter_map Fun.id

type domain = { atoms : Atomic.atom list; rows : Atomic.model }
let problem b table mask =
  let facts = List.map (function
      | Ground_terms.Unary p -> p
      | Ground_terms.Tuple _ -> assert false) (claims b table mask) in
  let program = Result.get_ok (Signed_terms.compile b facts) in
  facts,program,Signed_terms.vocabulary program

let classes b table mask =
  let _,program,vocabulary = problem b table mask in
  match Signed_terms.consistency b program with
  | Model rows -> Model {rows;atoms=vocabulary.atoms}
  | Closed p -> Closed p

let recheck b table mask evidence =
  let facts,_,vocabulary = problem b table mask in
  let check = Signed_replay.check b vocabulary facts None in
  match evidence with
  | Model {atoms;rows} -> atoms=vocabulary.atoms && check (Model rows)
  | Closed p -> check (Closed p)

let parse ~where s = Statement.parse ~where s
let ask ?limit ~premises ~goal () =
  with_table parse ?limit ~premises ~goal (decide_with profile classes recheck)

let verify ?limit ~premises ~goal report =
  with_table parse ?limit ~premises ~goal (verify_with profile recheck report)
