(* Public rules use ordinary canonicalization. Derive uses the same
   binary steps with a printer local to the saturation board. *)
open Ast
include Mediate

let replace_at = Mediate.replace_at Infer.canon_prop
let donate = Mediate.donate Infer.canon_prop
let apply_don donor host = donate (direct donor) (direct host)

(* ── Simp ───────────────────────────────────────────────────────────────── *)

(* Simp: at a net-+ occurrence of a compound, drop one conjunct; and from a
   particular, the subject (and a + predicate) yields its +T+T. *)
let apply_simp (p : prop) : prop list =
  let drops =
    List.concat_map
      (fun (occ : Infer.occurrence) ->
        match occ.occ_term with
        | Compound elements when Infer.can_be_plus occ ->
            List.mapi
              (fun i _ ->
                let rest = List.filteri (fun j _ -> j <> i) elements in
                let t =
                  match rest with
                  | [ { sign = Minus; term; _ } ] -> Neg term
                  | [ { term; _ } ] -> term
                  | rest -> Compound rest
                in
                replace_at p occ.side occ.steps t Plus)
              elements
        | _ -> [])
      (Infer.occurrences p)
  in
  if p.subject.sign = Plus || p.subject.sign = Wild then
    drops
    @ [
        Infer.canon_prop
          {
            subject = Infer.st Plus p.subject.term;
            predicate = Infer.st Plus p.subject.term;
          };
      ]
    @
    if p.predicate.sign = Plus then
      [
        Infer.canon_prop
          {
            subject = Infer.st Plus p.predicate.term;
            predicate = Infer.st Plus p.predicate.term;
          };
      ]
    else []
  else drops

let add = Mediate.add Infer.canon_prop
let apply_add a b = add (direct a) (direct b)
