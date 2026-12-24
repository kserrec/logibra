(** Checked, immutable evidence. See docs/evidence.md for the wire contract. *)
type t
type error = Invalid | Limit | Incompatible | Different_request | Failure of Safe.failure

val schema : string
val max_bytes : int

(** Verify all prerequisites before making a record exportable. [max_work]
    caps the semantic checker. Wire size and traversal limits apply separately. *)
val check : ?max_work:int -> Evidence_data.request -> Evidence_data.evidence ->
  (t,error) result
val request : t -> Evidence_data.request
val evidence : t -> Evidence_data.evidence
val source_id : t -> string

(** A display summary never contains source text and is not a proof.
    [bytes] is the exact length of the complete record. *)
type summary = { operation:string; outcome:string; source_id:string; bytes:int }
val summary : t -> summary

(** Full JSON contains all source text, including private modules.
    [max_bytes] may lower the ceiling. A refusal emits no prefix. *)
val export : ?max_bytes:int -> t -> (string,error) result

(** Decode and recheck the entire saved record. Supply [expected] to
    require an exact match to an independently held request. Otherwise
    this establishes only what follows from the embedded inputs. *)
val replay : ?max_work:int -> ?max_bytes:int -> ?expected:Evidence_data.request -> string ->
  (t,error) result

(** These variants preserve the specific exhausted resource as
    [Failure {kind=Resource_limit; ...}] instead of reducing it to [Limit].
    The same byte, traversal and semantic checks apply. *)
val check_detailed : ?max_work:int -> Evidence_data.request -> Evidence_data.evidence ->
  (t,error) result
val export_detailed : ?max_bytes:int -> t -> (string,error) result
val replay_detailed : ?max_work:int -> ?max_bytes:int -> ?expected:Evidence_data.request ->
  string -> (t,error) result
