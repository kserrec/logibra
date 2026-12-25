(* Term Logibra private Step 41.5. Embedded in the reconstruction of
   one Signed_find. The caller binds a key only after issue has checked
   the first result successfully. No fields come from the offered proof. *)
type log = { mutable amounts:int array; mutable size:int }
let capacity = 16_384
let create () = {amounts=Array.make 32 0; size=0}

let record (log,budget) amount =
  Derive.consume_work budget amount;
  if log.size < capacity then (
    if log.size=Array.length log.amounts then
      log.amounts <- Array.append log.amounts log.amounts;
    log.amounts.(log.size) <- amount;
    log.size <- log.size+1)
  else log.size <- capacity+1

module Logged = struct
(* SOURCE CHECK *)
end

type entry = {
  premises:Ast.prop list;
  vocabulary:Atomic.vocabulary;
  result:Signed_terms.check;
  payments:log;
}

let matches e v premises assumption proof =
  e.payments.size<=capacity && assumption=None &&
  e.premises==premises && e.vocabulary=v && e.result=proof

let verify e b v premises assumption proof =
  if matches e v premises assumption proof then (
    (* HIT *)
    for i=0 to e.payments.size-1 do
      Derive.consume_work b e.payments.amounts.(i)
    done;
    true)
  else Signed_replay.check b v premises assumption proof

(* Restore the source interpreter's scope here. Runtime.Inconsistent
   is a status, while Answer_policy.Inconsistent carries the proof. *)
open Answer_policy
(* ANSWER CHECK *)
