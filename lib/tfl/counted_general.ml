(* The joint truths possible at one prefix depend on the sizes of
   the remaining classes. Keep alternatives for different sizes
   separate, even when only some of their truth masks differ. *)
open Counted
open Answer_policy
let profile="counted-aligned-0.1"
type model = Edge of bool | Members of model list
type proof = { layers:int list list list }
type certificate = {
  profile:string; argument:argument;
  answer:(model,proof) Answer_policy.answer;
}
type report = { certificate:certificate; work:int }

let pay=Derive.consume_work
let ( let* )=Result.bind
let bit j=1 lsl j
let set mask j=mask land bit j<>0
type problem = {
  arity:int; width:int; quantities:quantity array array;
  negative:int; premises_mask:int; all:int
}

let problem b a =
  let outside ()=Infer.engine_error
      "General counting requires one verb and the same ordered roles with distinct atomic class names" in
  let shape source =
    pay b (16+String.length source.written);
    match source.claim.predicate with
    | Class _ -> outside ()
    | Relation (base,objects) ->
        let slots=source.claim.subject::objects in
        let keys=List.map (fun s->match s.restriction with
            | Ast.Atom {name;singular=false} when not (Infer.is_proterm_name name) -> s.role,name
            | _ -> outside ()) slots in
        (base,keys),List.map (fun s->s.quantity) slots in
  let ((_,keys) as signature),_=shape a.goal in
  let arity=List.length keys and width=List.length a.premises+1 in
  if List.length (List.sort_uniq String.compare (List.map snd keys))<>arity then outside ();
  let sources=a.premises @ [a.goal] in
  let qs=List.map (fun source ->
      let key,row=shape source in
      if key<>signature then outside ();
      Array.of_list row) sources |> Array.of_list in
  if width>=Sys.int_size-1 then Safe.refuse_limit "Too many simultaneous truth bits";
  pay b (arity*width*8);
  let quantities=Array.init arity (fun i->Array.map (fun row->row.(i)) qs) in
  let _,negative=List.fold_left (fun (j,mask) s->
      j+1,if s.claim.positive then mask else mask lor bit j) (0,0) sources in
  {arity;width;quantities;negative;premises_mask=bit (width-1)-1;all=bit width-1}

let satisfies p side mask =
  mask land p.premises_mask=p.premises_mask &&
  match side with
  | Base -> true | With_query -> mask=p.all | With_denial -> mask<>p.all

module Masks=Map.Make(Int)

(* A row maps each possible truth mask to one witness tree. Every
   tree in the row uses the same number of members at each depth. *)
let expand b p =
  let module Counts=Map.Make(struct
      type t=int array
      let compare a c=pay b p.width;compare a c
    end) in
  let module Families=Map.Make(struct
      type t=int list
      let compare=List.compare (fun a c->pay b 1;Int.compare a c)
    end) in
  let leaves=Masks.(empty |> add 0 (Edge false) |> add p.all (Edge true)) in
  let rows=ref (Families.singleton [0;p.all] leaves) and layers=ref [] in
  for i=p.arity-1 downto 0 do
    let qs=p.quantities.(i) and families=ref Families.empty in
    let extend children =
      let emit counters =
        let truth=ref 0 in
        Array.iteri (fun j count->
            if (match qs.(j) with
                | At_least n -> count>=n | All_but n -> count<=n | Exactly n -> count=n)
            then truth:= !truth lor bit j) counters;
        !truth in
      let add_child counters child =
        let mask=if i=0 then child lxor p.negative else child in
        Array.mapi (fun j count->
            let yes=set mask j in
            match qs.(j) with
            | At_least n -> min n (count+Bool.to_int yes)
            | All_but n -> min (n+1) (count+Bool.to_int (not yes))
            | Exactly n -> min (n+1) (count+Bool.to_int yes)) counters in
      let rec sizes states =
        let row=Counts.fold (fun counts trees row->
            pay b (16+2*p.width);
            Masks.add (emit counts) (Members trees) row) states Masks.empty in
        let key=Masks.fold (fun mask _ acc->pay b 2;mask::acc) row [] |> List.rev in
        if not (Families.mem key !families) then families:=Families.add key row !families;
        (* Only equality of full counter sets licenses stopping.
           Equal truth masks can still hide progress toward a bound. *)
        let next=Counts.fold (fun counts trees next->
            Masks.fold (fun child tree acc->
                pay b (16+4*p.width);
                Counts.add (add_child counts child) (tree::trees) acc) children next)
            states Counts.empty in
        if not (Counts.equal (fun _ _->true) states next) then sizes next in
      sizes (Counts.singleton (Array.make p.width 0) []) in
    Families.iter (fun _ row->extend row) !rows;
    rows:= !families;
    let layer=Families.fold (fun key _ acc->pay b 4;key::acc) !rows [] |> List.rev in
    layers:=layer:: !layers
  done;
  let roots=Families.fold (fun _ row acc->
      Masks.fold (fun mask tree acc->pay b 16;Masks.add mask tree acc) row acc)
      !rows Masks.empty in
  roots,{layers=List.rev !layers}

(* Direct model check. Count actual successes, without clamping.
   Each child index denotes the same individual at all peer nodes. *)
exception Invalid
let model_holds b p side tree =
  let sizes=Array.make p.arity (-1) in
  let rec visit i tree =
    pay b (8+p.width);
    match tree with
    | Edge present when i=p.arity -> if present then p.all else 0
    | Members children when i<p.arity ->
        let successes=Array.make p.width 0 in
        let size=List.fold_left (fun n child ->
            pay b (2+p.width);
            let mask=visit (i+1) child in
            for j=0 to p.width-1 do
              if set mask j then successes.(j)<-successes.(j)+1
            done;
            n+1) 0 children in
        if sizes.(i)<0 then sizes.(i)<-size else if sizes.(i)<>size then raise Invalid;
        let mask=ref 0 in
        Array.iteri (fun j n->
            let n=if i=0 && set p.negative j then size-n else n in
            if (match p.quantities.(i).(j) with
                | At_least k -> n>=k | All_but k -> size-n<=k | Exactly k -> n=k)
            then mask:= !mask lor bit j) successes;
        !mask
    | _ -> raise Invalid in
  try satisfies p side (visit 0 tree) with Invalid -> false

let verify_in b a p c =
  let rebuilt=lazy (expand b p) in
  let check side = function
    | Model tree -> model_holds b p side tree
    | Closed proof ->
        let roots,expected=Lazy.force rebuilt in
        expected=proof && not (Masks.exists (fun mask _->satisfies p side mask) roots) in
  c.profile=profile && c.argument=a &&
  match c.answer with
  | Inconsistent proof -> check Base (Closed proof)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let run max_work premises goal f =
  let* b=Finite_structure.budget max_work 0 in
  let* a=prepare b ~premises ~goal in
  Safe.guard (fun () -> f b a (problem b a))

let ask ?(max_work=Derive.default_max_work) ~premises ~goal () =
  run max_work premises goal (fun b argument p->
      let roots,proof=expand b p in
      let branch side =
        (* Only two masks satisfy every premise, regardless of the
           numeric order of masks that omit some premises. *)
        let witness=match side with
          | With_query -> Masks.find_opt p.all roots
          | With_denial -> Masks.find_opt p.premises_mask roots
          | Base ->
              match Masks.find_opt p.premises_mask roots with
              | Some _ as found -> found
              | None -> Masks.find_opt p.all roots in
        match witness with Some tree -> Ok (Model tree) | None -> Ok (Closed proof) in
      let answer=Result.get_ok (decide branch) in
      let certificate={profile;argument;answer} in
      if not (verify_in b argument p certificate) then failwith "Counted decision failed replay";
      {certificate;work=b.limit-b.remaining})

let verify ?(max_work=Derive.default_max_work) ~premises ~goal c =
  run max_work premises goal (fun b a p->verify_in b a p c)
