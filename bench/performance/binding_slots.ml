(* Private local module inside Support.saturate. The driver supplies
   instantiate_key from the chosen build's original instantiate body. *)
type operand = Constant of Atomic.atom | Position of int
type field = Unary of pattern * operand | Binary of pattern * operand * operand

type t = {
  catalog : Object_catalog.entry array;
  variables : string array;
  total : int;
  conditions : field list;
  output : field;
}

let prepare catalog (rule:rule) =
  let width = Array.length catalog in
  let rec count total = function
    | [] -> total
    | _::rest ->
        if width=0 || total > Limits.assignments / width then raise Exit;
        count (total * width) rest in
  let total = count 1 rule.variables in
  let variables = Array.of_list rule.variables in
  let operand slot = match slot.value with
    | Relation_query.Fixed atom -> Constant atom
    | Variable v ->
        let rec find i =
          if i=Array.length variables then raise Exit
          else if variables.(i)=v then Position i else find (i+1) in
        find 0 in
  let field p = match p.slots with
    | [a] -> Unary (p,operand a)
    | [a;b] ->
        let left,right = if p.reverse then b,a else a,b in
        Binary (p,operand left,operand right)
    | _ -> raise Exit in
  {catalog;variables;total;conditions=List.map field rule.conditions;output=field rule.output}

let scan budget db fired round (rule:rule) t observe =
  let width = Array.length t.catalog and n = Array.length t.variables in
  let price = 128 + 32*n in
  let values = Array.make n t.catalog.(0) in
  let atom = function
    | Constant a -> a
    | Position i -> values.(i).key in
  let key p names = {symbol=p.predicate;positive=p.sign;names} in
  let instantiate = function
    | Unary (p,a) -> instantiate_key budget p (fun () -> key p [atom a])
    | Binary (p,a,b) -> instantiate_key budget p (fun () -> key p [atom a;atom b]) in
  let read field =
    let k = instantiate field in
    let parent = match lookup budget db k with [] -> None | id::_ -> Some id in
    observe k parent;
    Option.map (fun id -> k,id) parent in
  let materialize () =
    let pairs = ref [] in
    for i=n-1 downto 0 do pairs := (t.variables.(i),values.(i)) :: !pairs done;
    binding budget !pairs in
  let batch = ref [] in
  for assignment=0 to t.total-1 do
    pay budget price;
    if not (Hashtbl.mem fired (rule.id,assignment)) then (
      let index = ref assignment in
      for i=n-1 downto 0 do
        values.(i) <- t.catalog.(!index mod width);
        index := !index / width
      done;
      let parents = List.map read t.conditions in
      let conclusion = instantiate t.output in
      if List.for_all Option.is_some parents then (
        let binding = materialize () in
        let proof = {round;rule_id=rule.id;assignment;binding;
                     parents=List.map Option.get parents} in
        batch := (conclusion,proof) :: !batch))
  done;
  List.rev !batch

(* Reused passes need no array. A repeated call from a custom evaluator
   gets fresh scratch even if the observer re-enters its own callback. *)
let dispatch budget db plan fired =
  let catalog = lazy (Array.of_list plan.context.catalog) in
  let cache = lazy (Hashtbl.create 8) in
  let choose (rule:rule) =
    if rule.variables=[] || List.compare_length_with rule.variables 8 > 0
       || List.compare_length_with rule.conditions 32 > 0 then None
    else
      try
        let t = prepare (Lazy.force catalog) rule in
        if t.total < 16 then None else Some t
      with Exit -> None in
  fun round (rule:rule) observe ->
    let table = Lazy.force cache in
    let prepared = match Hashtbl.find_opt table rule.id with
      | Some (original,p) when original == rule -> p
      | _ ->
          let p = choose rule in
          Hashtbl.replace table rule.id (rule,p);
          p in
    match prepared with
    | Some t -> scan budget db fired round rule t observe
    | None -> fire budget db plan fired round rule observe
