(** Semantic evidence for the numerical profiles. See docs/exact-counting.md. *)
type domain = Unrestricted | Finite

type 'w source = {
  id:int; written:'w; span:Source.span;
  second_span:Source.span option;  (** The right dyad of a comparison. *)
}
type model = Class_terms.region list

(** Sorted residual bounds, one vector per state. A proof contains one
    refutation per alternative, in the order of the original claims. *)
type refutation = int list list
type proof = refutation list

type 'w certificate = {
  procedure:string;
  profile:string;
  domain:domain;
  many:(int * int) option;  (** Peterson's share as supplied, before reduction. *)
  premises:'w source list;
  goal:'w source;
  answer:(model,proof) Answer_policy.answer;
}

type 'w report = { certificate:'w certificate; work:int }

let verdict report = Answer_policy.verdict report.certificate.answer
