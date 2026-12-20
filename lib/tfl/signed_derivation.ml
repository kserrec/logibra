open Ast

type parent = Premise of int | Line of int
type position = Infer.side * Infer.occ_step list
type rule =
  | Add of parent * parent
  | Simp of parent * position * int
  | IN of parent
  | Identity of parent * parent * position

exception Invalid

let require condition = if not condition then raise Invalid

(* Follow exactly one address in the written input. An exclusion or
   complement reverses polarity. A universal subject starts negative. *)
let replace p (side, path) change =
  let polarity positive sign = if sign = Minus then not positive else positive in
  let rec walk positive term path =
    match term, path with
    | _, [] -> change positive term
    | Neg inner, Infer.Occ_neg :: rest -> Neg (walk (not positive) inner rest)
    | Compound parts, Infer.Occ_at index :: rest ->
        require (index >= 0 && index < List.length parts);
        Compound (List.mapi (fun i part ->
            if i <> index then part
            else { part with term = walk (polarity positive part.sign) part.term rest })
          parts)
    | _ -> raise Invalid
  in
  let update part =
    { part with term = walk (polarity true part.sign) part.term path }
  in
  match side with
  | Infer.On_subject -> { p with subject = update p.subject }
  | Infer.On_predicate -> { p with predicate = update p.predicate }

let project index positive = function
  | Compound parts ->
      require (positive && index >= 0 && index < List.length parts);
      (match List.filteri (fun i _ -> i <> index) parts with
       | [ { sign = Minus; term; _ } ] -> Neg term
       | [ part ] -> part.term
       | remaining -> Compound remaining)
  | _ -> raise Invalid

let add a b =
  require (a.predicate.sign = Plus && b.predicate.sign = Plus);
  require (b.subject.sign = Minus || Infer.is_fixed_ref b.subject.term);
  require (term_eq (Infer.canon_term a.subject.term) (Infer.canon_term b.subject.term));
  { a with predicate = Infer.st Plus (Compound [ a.predicate; b.predicate ]) }

let exchange equality =
  let a = equality.subject.term and b = equality.predicate.term in
  require (equality.predicate.sign = Plus && Infer.is_fixed_ref a &&
           Infer.is_fixed_ref b && not (term_eq a b));
  fun _ current ->
    if term_eq current a then b
    else if term_eq current b then a
    else raise Invalid

(* Charge again for each use of a large parent, before copying, sorting
   or comparing it. A small line can refer to a wide earlier premise. *)
let charge budget prop =
  let rec bytes = function
    | Atom { name; _ } -> String.length name
    | Neg t -> bytes t
    | Compound parts -> List.fold_left (fun n s -> n + bytes s.term) 0 parts
    | Rel _ | PropTerm _ -> raise Invalid
  in
  Derive.consume_work budget
    (32 + Derive.prop_work prop + bytes prop.subject.term + bytes prop.predicate.term)

let verify budget premises goal steps =
  let inputs = Array.of_list premises and lines = Array.of_list steps in
  let count = Array.length lines in
  let used = Array.make count false in
  let same a b = prop_eq (Infer.canon_prop a) (Infer.canon_prop b) in
  let check i (rule, claim) =
    let read parent =
      let p =
        match parent with
        | Premise n when n > 0 && n <= Array.length inputs -> inputs.(n - 1)
        | Line n when n > 0 && n <= i ->
            used.(n - 1) <- true;
            snd lines.(n - 1)
        | _ -> raise Invalid
      in
      charge budget p;
      p
    in
    charge budget claim;
    let conclusion =
      match rule with
      | Add (a, b) -> add (read a) (read b)
      | Simp (p, path, index) -> replace (read p) path (project index)
      | IN p ->
          let host = read p in
          let sign = if host.predicate.sign = Plus then Minus else Plus in
          { host with predicate = Infer.st sign (Neg host.predicate.term) }
      | Identity (eq, host, path) -> replace (read host) path (exchange (read eq))
    in
    charge budget conclusion;
    require (same conclusion claim)
  in
  try
    require (count > 0);
    Array.iteri check lines;
    (* Every parent precedes its child, so only the last line may
       have no child. This excludes unrelated proof fragments. *)
    used.(count - 1) <- true;
    charge budget goal;
    Array.for_all Fun.id used && same (snd lines.(count - 1)) goal
  with Invalid -> false
