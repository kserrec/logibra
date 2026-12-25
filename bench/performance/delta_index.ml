(* Private replacement for the 40.5 snapshot and traversal. Only store
   directions read by a potential join. Each slot represents a catalog
   position. Alias expansion preserves the original assignment IDs. *)
type rows = {
  all: int array;
  added: int array;
  mutable changed: int;
  mutable epoch: int;
}

let insert d index round key =
  let add reverse x y =
    match Hashtbl.find_opt index (key.symbol,key.positive,reverse) with
    | None -> ()
    | Some r ->
        if r.epoch <> round then (r.epoch <- round; r.changed <- 0);
        let left = Atomic.Atoms.find x d.positions in
        let right = Atomic.Atoms.find y d.positions in
        iter left (fun i ->
            let bit = 1 lsl i in
            let prior = if r.changed land bit = 0 then 0 else r.added.(i) in
            r.added.(i) <- prior lor right;
            r.all.(i) <- r.all.(i) lor right;
            r.changed <- r.changed lor bit)
  in
  match key.symbol,key.names with
  | Edge _,[x;y] -> add false x y; add true y x
  | _ -> ()

let snapshot db d rules =
  let index = Hashtbl.create 16 in
  let width = Array.length d.roots in
  let watch edge =
    if not (Hashtbl.mem index edge) then
      Hashtbl.add index edge {all=Array.make width 0; added=Array.make width 0;
                              changed=0;epoch=0} in
  List.iter (fun rule ->
      try
        let first,second = shape rule in
        watch first;
        Option.iter (fun (edge,_) -> watch edge) second
      with Exit -> ()) rules;
  let seen = ref 0 in
  Keys.iter (fun key ids ->
      incr seen;
      if !seen > 1024 then raise Exit;
      if ids <> [] then insert d index 1 key) db.by_key;
  index

(* Every condition of a first-time match is present, and at least one
   arrived in this round. Partition by whether the first edge arrived.
   For an old first edge, restrict the shared endpoint before probing
   the second row. A new first edge can use every second neighbor. *)
let matches width index round t visit =
  let changed r = if r.epoch = round then r.changed else 0 in
  let fresh r mask i = if mask land (1 lsl i) = 0 then 0 else r.added.(i) in
  let a = Hashtbl.find index t.first in
  let left = changed a in
  match t.second with
  | None ->
      iter left (fun i -> iter a.added.(i) (fun j -> visit (i*width+j)))
  | Some (edge,use_j) ->
      let b = Hashtbl.find index edge in
      let right = changed b in
      if left lor right <> 0 then
        for i=0 to width-1 do
          let new_first = fresh a left i in
          let relevant =
            if use_j then right else if right land (1 lsl i) = 0 then 0 else -1 in
          iter (new_first lor (a.all.(i) land relevant)) (fun j ->
              let shared = if use_j then j else i in
              let seconds = if new_first land (1 lsl j) <> 0 then b.all.(shared)
                            else fresh b right shared in
              let base = (i*width+j)*width in
              iter seconds (fun k -> visit (base+k)))
        done

(* The original loop finishes every evaluation before committing.
   During commit only a first canonical key updates next round's rows.
   A later explanation still enters the database for ordinary lookup. *)
let dispatch budget db plan =
  let scan run = run (fun _ _ -> ()) in
  let catalog = plan.context.catalog in
  if Sys.int_size<>63 || plan.instances<16 || List.compare_length_with catalog 4 < 0 ||
     List.compare_length_with catalog 60 > 0 || List.compare_length_with plan.rules 16 > 0
  then (fun _ _ _ run -> scan run), (fun _ _ -> ())
  else
    let state = lazy (
      let d = domain db catalog in
      d,snapshot db d plan.rules) in
    let plans = Array.of_list (List.map (fun rule ->
        lazy (try Some (prepare db catalog rule) with Exit | Not_found -> None)) plan.rules) in
    let evaluate round fired (rule:rule) run =
      let choice =
        if budget.Derive.remaining<2048 || db.count>1024 ||
           db.count > budget.remaining/128 then None
        else
          try match Lazy.force plans.(rule.id-1) with
            | Some t when t.reserve <= budget.remaining -> Some (Lazy.force state,t)
            | _ -> None
          with Exit | Not_found -> None in
      match choice with
      | None -> scan run
      | Some ((d,index),t) -> indexed budget db d index fired round rule t in
    let notify round key =
      if db.count<1024 && Lazy.is_val state then (
        let d,index = Lazy.force state in
        insert d index (round+1) (Support_identity.canonical db.links key)) in
    evaluate,notify
