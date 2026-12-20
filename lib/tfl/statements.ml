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

type model = { mask : int }
type proof = { covered : int }
type report = {
  profile : string;
  sources : t list;
  query : t;
  components : component list;
  answer : (model,proof) answer;
}

let ( let* ) = Result.bind
let pay = Derive.consume_work

let inputs parse premises goal =
  let rec loop i left acc = function
    | _ when left < 0 -> Error (Safe.resource_failure "Argument exceeds the byte limit")
    | [] ->
        let* q = parse ~where:"query" goal in
        Ok (List.rev acc,q)
    | _ when i > Safe.max_argument_premises ->
        Error (Safe.resource_failure "Too many premises")
    | s::ss ->
        let* p = parse ~where:("premise " ^ string_of_int i) s in
        loop (i+1) (left - String.length s) (p::acc) ss
  in loop 1 (Safe.max_argument_bytes - String.length goal) [] premises

let build b sources query =
  let alphabet = ref [] and bytes = ref 0 and cost = ref 0 in
  let limit () = raise (Derive.Work_limit_exceeded b.Derive.limit) in
  let index c =
    let rec lookup i = function
      | x::_ when c=x -> i
      | _::xs -> lookup (i+1) xs
      | [] ->
          if i >= Program.statement_atom_limit then limit ();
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
    | Leaf c -> Leaf (index c)
    | Not x -> Not (number x)
    | And (x,y) -> two (fun (x,y) -> And (x,y)) x y
    | If (x,y) -> two (fun (x,y) -> If (x,y)) x y
    | Or (x,y) -> two (fun (x,y) -> Or (x,y)) x y
  in
  let compile t = pay b (String.length t.source); number t.formula in
  let premises = List.map compile sources in
  let goal = compile query in
  let rows = 1 lsl List.length !alphabet in
  if !bytes > Program.max_dnf_bytes / rows ||
     !cost > Program.max_truth_table_node_visits / rows then limit ();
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

let solve b table side =
  let rec loop mask =
    if mask = table.rows then Closed {covered=mask}
    else if eligible b table side mask then Model {mask}
    else loop (mask+1)
  in loop 0

let replay b table answer =
  let check side = function
    | Model {mask} -> mask >= 0 && mask < table.rows && eligible b table side mask
    | Closed {covered} ->
        let rec all mask =
          mask = covered || (not (eligible b table side mask) && all (mask+1))
        in covered = table.rows && all 0
  in
  match answer with
  | Inconsistent proof -> check Base (Closed proof)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let pure ~where s =
  let* t = Statement.parse ~where s in
  let rec labels = function
    | Leaf (Label _) -> true | Leaf (Claim _) -> false
    | Not x -> labels x
    | And (x,y) | If (x,y) | Or (x,y) -> labels x && labels y
  in
  if labels t.formula then Ok t
  else Error { (Safe.resource_failure ~where "Only statement labels are admitted") with
               kind=Outside_fragment;span=Some t.span;source_line=Some s }

let with_table ?(limit=Derive.default_max_work) ~premises ~goal f =
  let* sources,query = inputs pure premises goal in
  if limit <= 0 then Error (Safe.resource_failure "No statement work available")
  else Safe.guard (fun () ->
      let b = Derive.create_work_budget ~limit:(min limit Derive.default_max_work) () in
      let table = build b sources query in
      f b sources query table)

let ask ?limit ~premises ~goal () =
  with_table ?limit ~premises ~goal (fun b sources query table ->
      let answer = decide (fun side -> Ok (solve b table side)) |> Result.get_ok in
      if not (replay b table answer) then failwith "Statement replay failed";
      {profile;sources;query;components=table.alphabet;answer})

let verify ?limit ~premises ~goal report =
  with_table ?limit ~premises ~goal (fun b sources query table ->
      report.profile = profile && report.sources = sources && report.query = query &&
      report.components = table.alphabet && replay b table report.answer)
