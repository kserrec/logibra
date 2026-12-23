(* Only the last successful closure is retained. A pass records one rule
   in one synchronous round, never the mutable database it ran against. *)
open Rule_syntax

type pass = {
  reads : (key * int option) list;
  outputs : (key * Support.application) list;
  cost : int;
}

type t = {
  domain : (Atomic.atom * Atomic.atom) list;
  history : (source * pass list) array;
}

let domain (db:Support.index) =
  List.map (fun (entry:Object_catalog.entry) ->
      entry.key, (Atomic.Atoms.find entry.key db.links).root) db.ctx.catalog

let unchanged (db:Support.index) (key,expected) =
  let canonical = Support_identity.canonical db.links key in
  match Support.ids db canonical, expected with
  | [], None -> true
  | id :: _, Some previous -> id = previous
  | _ -> false

let close previous budget (db:Support.index) sources =
  (* Resolve every field in the current vocabulary before considering
     reuse. Order fixes assignment IDs and representatives fix lookup
     keys and their prices, including those of absent facts. *)
  let plan = prepare budget db.ctx sources in
  let domain = domain db in
  let old = match previous with
    | Some t when t.domain = domain -> t.history
    | _ -> [||] in
  let history = Array.of_list (List.map (fun source -> source,[]) sources) in
  let pending = Array.mapi (fun i (source,_) ->
      if i < Array.length old && fst old.(i) = source then snd old.(i) else []) history in
  let evaluate (rule:rule) run =
    let i = rule.id - 1 in
    let pass = match pending.(i) with
      | pass :: rest when pass.cost <= budget.remaining &&
                          List.for_all (unchanged db) pass.reads ->
          pending.(i) <- rest;
          if pass.cost > 0 then pay budget pass.cost;
          pass
      | _ ->
          (* A mismatch may change which instances have already fired.
             Discard this rule's entire suffix. A short allowance also
             runs normally to reproduce the exact stopping field. *)
          pending.(i) <- [];
          let before = budget.remaining and reads = ref [] in
          let outputs = run (fun key parent -> reads := (key,parent) :: !reads) in
          {reads = !reads; outputs; cost=before-budget.remaining}
    in
    let source,passes = history.(i) in
    history.(i) <- source,pass::passes;
    pass.outputs
  in
  Support.saturate budget db plan evaluate;
  Array.iteri (fun i (source,passes) -> history.(i) <- source,List.rev passes) history;
  {domain;history}
