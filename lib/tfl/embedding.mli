(** Versioned, in-memory embedding. See docs/embedding.md. *)
type version = V1
type error =
  | Incompatible
  | Stale_snapshot
  | Diagnostics of Source_file.diagnostic list
  | Import of Data_import.error
  | Query of Safe.failure
  | Proof of Evidence.error

val negotiate : string list -> (version,error) result

module V1 : sig
  val version : string
  type t
  type format = Csv | Json
  type dataset = {
    format:format; label:string; mapping:Data_import.mapping; contents:string
  }
  type proof = { snapshot:string; record:string }

  val compile : string -> (t,error) result

  (** Replace the batch, resolving against the original base. *)
  val load : t -> dataset -> (t,error) result

  (** Edit a base line and revalidate any current batch atomically. *)
  val edit : t -> Session.edit -> (t,error) result
  val snapshot : t -> string
  val session : t -> Session.t
  val records : t -> int
  val origins : t -> Data_import.origin list

  (** Named support preserves both polarities. Follow a written step's
      occurrence ID to its origin in the same snapshot. *)
  val ask : ?max_work:int -> ?rules:Rule_syntax.source list ->
    t -> string -> (Support.report,error) result

  (** Generate and recheck the full record under a shared allowance.
      This exports the whole expanded program and rules. *)
  val evidence : ?max_work:int -> ?rules:Rule_syntax.source list ->
    t -> string -> (proof,error) result

  (** Recheck against this snapshot and the independently supplied
      question and rules. Never trust provenance supplied by a peer. *)
  val replay : ?max_work:int -> ?rules:Rule_syntax.source list ->
    t -> string -> proof -> (Support.report,error) result
end
