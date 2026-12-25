(* Private module inside Support. Only close can select this evaluator.
   Observers run the original visit callback for every assignment. *)
type edge = symbol * bool * bool
type domain = { roots: Atomic.atom array; positions: int Atomic.Atoms.t }
type prepared = {
  first: edge;
  second: (edge * bool) option;
  at: int -> (string * Object_catalog.entry) list;
  reserve: int;
  mutable due: int;
}

let short s = String.length s <= 128 && String.is_valid_utf_8 s

let domain db catalog =
  let positions = ref Atomic.Atoms.empty in
  let roots = Array.of_list (List.mapi (fun i (entry:Object_catalog.entry) ->
      let root = (Atomic.Atoms.find entry.key db.links).root in
      if not (short (fst entry.key) && short (fst root)) then raise Exit;
      let old = Option.value ~default:0 (Atomic.Atoms.find_opt root !positions) in
      positions := Atomic.Atoms.add root (old lor (1 lsl i)) !positions;
      root) catalog) in
  {roots;positions= !positions}

(* A signed row is keyed by the bound argument's canonical name. Bits
   refer to original catalog positions, even when names are aliases. *)
let snapshot db d =
  let rows = Hashtbl.create 32 and seen = ref 0 in
  let insert p reverse x y =
    match Atomic.Atoms.find_opt y d.positions with
    | None -> ()
    | Some bits ->
        let row = p.symbol,p.positive,reverse,x in
        let prior = Option.value ~default:0 (Hashtbl.find_opt rows row) in
        Hashtbl.replace rows row (prior lor bits) in
  Keys.iter (fun key ids ->
      incr seen;
      if !seen > 1024 then raise Exit;
      match key.symbol,key.names,ids with
      | Edge _,[x;y],_::_ ->
          insert key false x y;
          insert key true y x
      | _ -> ()) db.by_key;
  rows

let edge p =
  match p.predicate,p.slots with
  | Edge _,[{value=Relation_query.Variable a;_};{value=Relation_query.Variable b;_}] ->
      a,b,(p.predicate,p.sign,p.reverse)
  | _ -> raise Exit

let shape (r:rule) =
  match r.conditions,r.variables with
  | [p],[_;_] -> let _,_,first = edge p in first,None
  | [p;q],[x;y;z] ->
      let _,_,first = edge p in
      let a,b,(symbol,sign,rev) = edge q in
      let shared,reverse =
        if b=z then a,rev else if a=z then b,not rev else raise Exit in
      if shared<>x && shared<>y then raise Exit;
      first,Some ((symbol,sign,reverse),shared=y)
  | _ -> raise Exit

(* Each code-point string contributes its byte length independently at
   each occurrence. The diagonal therefore gives the exact full sum
   after multiplication by width^(arity-1), including canonical names.
   This branch has at most 60^3 assignments, three fields and 128-byte
   names. All intermediate sums fit a 63-bit int. *)
let prepare db catalog (r:rule) =
  let first,second = shape r in
  if not (List.for_all (fun p -> short p.text) (r.output::r.conditions)) then raise Exit;
  let total,at = get (Binding_space.product ~where:r.output.where catalog r.variables) in
  let price = 128 + 32 * List.length r.variables in
  let fields = ref 0 and bindings = ref 0 in
  List.iter (fun (entry:Object_catalog.entry) ->
      let values = List.map (fun v ->
          bindings := !bindings + 64 + 4*(String.length v + String.length (fst entry.key));
          v,entry) r.variables in
      List.iter (fun p ->
          let k = ground p values in
          fields := !fields + 5*weight k + weight (Support_identity.canonical db.links k))
        r.conditions;
      fields := !fields + 4*weight (ground r.output values)) catalog;
  let copies = total / List.length catalog in
  let due = price*total + copies * !fields in
  {first;second;at;due;reserve=due + copies * !bindings}

(* Skip empty subtrees. Visit low bits first, irrespective of map order. *)
let iter mask f =
  let rec walk bits start width =
    if bits<>0 then
      if width=1 then f start
      else (
        let half = width/2 in
        walk (bits land ((1 lsl half)-1)) start half;
        walk (bits lsr half) (start+half) half)
  in walk mask 0 64

let indexed budget db d rows fired round (r:rule) t =
  let width = Array.length d.roots in
  let probe (symbol,sign,reverse) i =
    Option.value ~default:0 (Hashtbl.find_opt rows (symbol,sign,reverse,d.roots.(i))) in
  let batch = ref [] in
  let visit assignment =
    if not (Hashtbl.mem fired (r.id,assignment)) then (
      let values = t.at assignment in
      let before = budget.Derive.remaining in
      let parents = List.map (fun p ->
          let k = instantiate budget p values in
          match lookup budget db k with
          | id::_ -> k,id
          | [] -> failwith "unsupported indexed candidate") r.conditions in
      let conclusion = instantiate budget r.output values in
      (* These fields have just been paid. Subsequent passes pay only
         the visit for this instance. Commit still pays for each step. *)
      t.due <- t.due - (before - budget.remaining);
      let binding = binding budget values in
      let proof = {round;rule_id=r.id;assignment;binding;parents} in
      batch := (conclusion,proof)::!batch)
  in
  for i=0 to width-1 do
    iter (probe t.first i) (fun j ->
        let prefix = i*width+j in
        match t.second with
        | None -> visit prefix
        | Some (edge,use_j) ->
            iter (probe edge (if use_j then j else i)) (fun k -> visit (prefix*width+k)))
  done;
  pay budget t.due;
  List.rev !batch

let dispatch budget db plan =
  let scan run = run (fun _ _ -> ()) in
  let catalog = plan.context.catalog in
  if Sys.int_size<>63 || plan.instances<16 || List.compare_length_with catalog 4 < 0 ||
     List.compare_length_with catalog 60 > 0 || List.compare_length_with plan.rules 16 > 0
  then fun _ _ _ run -> scan run
  else
    let domain = lazy (domain db catalog) in
    let plans = Array.of_list (List.map (fun rule ->
        lazy (try Some (prepare db catalog rule) with Exit | Not_found -> None)) plan.rules) in
    let cache = ref None in
    let rows d round =
      match !cache with
      | Some (previous,index) when previous=round -> index
      | _ ->
          let index = snapshot db d in
          cache := Some (round,index);
          index in
    fun round fired (rule:rule) run ->
      (* All funding and size guards are monotone across rounds. Once
         fallback fires, no later indexed pass can use a stale due. *)
      let choice =
        if budget.Derive.remaining<2048 || db.count>1024 ||
           db.count > budget.remaining/128 then None
        else
          try match Lazy.force plans.(rule.id-1) with
            | Some t when t.reserve <= budget.remaining ->
                let d = Lazy.force domain in
                Some (d,rows d round,t)
            | _ -> None
          with Exit | Not_found -> None in
      match choice with
      | None -> scan run
      | Some (d,index,t) -> indexed budget db d index fired round rule t
