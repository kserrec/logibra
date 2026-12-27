(** Mediate rewrite rules, in traversal order. *)
open Ast

val replace_at : prop -> Infer.side -> Infer.occ_step list -> term -> sign -> prop

type donor_reading = { m : term; m_key : string; d : term }
val donor_readings : prop -> donor_reading list

type prepared = {
  source : prop;
  subject_key : string Lazy.t;
  donations : donor_reading list Lazy.t;
  targets : (Infer.occurrence * string) list Lazy.t option;
}
val prepare : cache_targets:bool -> prop -> prepared
val donate : prepared -> prepared -> prop list
val direct : prop -> prepared
val apply_don : prop -> prop -> prop list
val apply_simp : prop -> prop list
val add : prepared -> prepared -> prop list
val apply_add : prop -> prop -> prop list
