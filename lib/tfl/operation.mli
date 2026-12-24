(** Opt-in supervision for single-threaded POSIX embedders. *)

type stop = Cancelled | Timed_out | Result_too_large | Invalid_limit | Worker_failed

val class_name : stop -> string
val message : stop -> string

(** [run ~timeout_ms compute] evaluates [compute ()] in a private child.
    The parent polls [cancelled] and checks a monotonic deadline through
    receipt and decoding. Only [Ok] publishes a result. A logical failure
    returned by [compute] stays inside [Ok]. For edits, return the new
    session and retain the old one on [Error].

    Use trusted code, plain serializable data and read-only inputs.
    Fork copies memory. External effects (including I/O, descriptor offsets
    and descendants) cannot be rolled back. Do not start threads or children,
    print, write files, or return closures, handles or exception values.
    The child reserves SIGALRM and ITIMER_REAL for deadline enforcement.
    The caller must own child reaping and supply a prompt, nonraising
    cancellation predicate. See docs/operational-safety.md for OS assumptions.

    Timeout is 1..[Limits.timeout_ms] milliseconds. [max_bytes] can lower
    [Limits.worker_bytes], including OCaml framing. A callback exception,
    invalid worker response or system failure yields [Worker_failed]. *)
val run : timeout_ms:int -> ?cancelled:(unit -> bool) -> ?max_bytes:int ->
  (unit -> 'a) -> ('a, stop) result
