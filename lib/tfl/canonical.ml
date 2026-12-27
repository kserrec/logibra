(* Canonical ordering depends on the exact notation of each signed element.
   The ordinary and search printers must agree, including ties. *)
open Ast

(* ── Fixed reference ────────────────────────────────────────────────────── *)

(* A proterm: an atom whose name ends in a prime. Its reference is fixed by an
   antecedent, so it earns the same wild-quantity treatment as a singular —
   the all/some distinction collapses on fixed reference. *)
let is_proterm_name name =
  String.length name > 0 && name.[String.length name - 1] = '\''

let is_fixed_ref = function
  | Atom { name; singular } -> singular || is_proterm_name name
  | _ -> false

(* ── Pairing subscripts on relation heads (spec §9) ─────────────────────── *)

(* A trailing run of subscript digits of length exactly [arity] that is a
   permutation of 1..arity splits off as roles; otherwise the run is part of
   the name and roles default to the identity. The base keeps at least one
   character (the JS regex's lazy nonempty prefix). *)
let head_roles (name : string) (arity : int) : string * int list =
  let cps = Notation.decode name in
  let n = Array.length cps in
  let s = ref n in
  while !s > 0 && Notation.is_subscript_digit cps.(!s - 1) do
    decr s
  done;
  let s = max !s 1 in
  let identity = List.init arity (fun i -> i + 1) in
  if arity > 0 && n - s = arity then
    let roles = List.init arity (fun i -> cps.(s + i) - 0x2080) in
    if List.sort compare roles = identity then (
      let b = Buffer.create n in
      for k = 0 to s - 1 do
        Buffer.add_utf_8_uchar b (Uchar.of_int cps.(k))
      done;
      (Buffer.contents b, roles))
    else (name, identity)
  else (name, identity)

let make_head_name (base : string) (roles : int list) : string =
  if List.mapi (fun i _ -> i + 1) roles = roles then base
  else
    let b = Buffer.create (String.length base + 8) in
    Buffer.add_string b base;
    List.iter
      (fun r -> Buffer.add_utf_8_uchar b (Uchar.of_int (0x2080 + r)))
      roles;
    Buffer.contents b

(* ── Canonical form (spec §6) ───────────────────────────────────────────── *)

let st sign term = { sign; term; level = 0 }

let rec canon_term signed (t : term) : term =
  match t with
  | Atom _ -> t
  | Neg inner -> (
      match canon_term signed inner with Neg t' -> t' (* DN *) | c -> Neg c)
  | Compound elements -> (
      (* Assoc: a +-signed element that is itself a compound splices in. *)
      let els =
        List.concat_map
          (fun el ->
            match (el.sign, canon_term signed el.term) with
            | Plus, Compound inner -> inner
            | sign, c -> [ st sign c ])
          elements
      in
      match els with
      | [ { sign = Minus; term; _ } ] -> canon_term signed (Neg term)
      | [ { term; _ } ] -> term
      | [ a; b ] ->
          if signed a > signed b
          then Compound [ b; a ] else Compound els
      | els ->
          (* A comparison can print an entire nested relation. Compute
             each spelling once per sort and preserve the order of ties. *)
          let keyed = List.map (fun el -> signed el, el) els in
          let sorted = List.stable_sort (fun (a, _) (b, _) -> String.compare a b) keyed in
          Compound (List.map snd sorted))
  | Rel { head; objects } ->
      let objects =
        List.map
          (fun o ->
            let c = canon_term signed o.term in
            st (if is_fixed_ref c then Wild else o.sign) c)
          objects
      in
      let head = canon_term signed head in
      let head =
        match head with
        | Atom { name; singular } ->
            (* Only an identity pairing can change the spelling. It must
               end in the arity's subscript digit (three UTF-8 bytes).
               Keep malformed names on the original diagnostic path. *)
            let arity = List.length objects + 1 and n = String.length name in
            let possible =
              arity <= 9 && n > 3 * arity &&
              let last = String.get_utf_8_uchar name (n - 3) in
              Uchar.to_int (Uchar.utf_decode_uchar last) = 0x2080 + arity in
            if not possible && String.is_valid_utf_8 name then head
            else
              let base, roles = head_roles name arity in
              let name' = make_head_name base roles in
              if name' <> name then Atom { name = name'; singular } else head
        | _ -> head
      in
      Rel { head; objects }
  | PropTerm (Inner_prop p) -> PropTerm (Inner_prop (canon_prop signed p))
  | PropTerm (Inner_term _) -> t

and canon_prop signed (p : prop) : prop =
  let s_term = canon_term signed p.subject.term in
  let q_term = canon_term signed p.predicate.term in
  let s_sign = if is_fixed_ref s_term then Wild else p.subject.sign in
  let q_sign = p.predicate.sign in
  (* Conversion (Com): I-forms (+,+) and E-forms (−,−) commute; a wild
     fixed-reference subject joins in via whichever reading matches. *)
  let i_like = (s_sign = Plus || s_sign = Wild) && q_sign = Plus in
  let e_like = (s_sign = Minus || s_sign = Wild) && q_sign = Minus in
  if i_like || e_like then
    let base = if i_like then Plus else Minus in
    if Notation.print_term q_term < Notation.print_term s_term then
      {
        subject = st (if is_fixed_ref q_term then Wild else base) q_term;
        predicate = st base s_term;
      }
    else
      {
        subject = st (if is_fixed_ref s_term then Wild else base) s_term;
        predicate = st q_sign q_term;
      }
  else { subject = st s_sign s_term; predicate = st q_sign q_term }
