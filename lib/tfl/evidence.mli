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

(** Full JSON contains all source text, including private modules. *)
val export : t -> (string,error) result

(** Decode and recheck the entire saved record. Supply [expected] to
    require an exact match to an independently held request. Otherwise
    this establishes only what follows from the embedded inputs. *)
val replay : ?max_work:int -> ?expected:Evidence_data.request -> string ->
  (t,error) result
