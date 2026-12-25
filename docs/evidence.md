# Saving TFL evidence

An [Evidence_data.request](../lib/tfl/evidence_data.ml) names the operation
and its exact inputs. A separate `evidence` value holds the proposed result.
Use [Evidence.check](../lib/tfl/evidence.mli) to bind them. Only a checked
value can be exported. The source for a session is `Session.source` at the
time of the question. For linked programs use `Modules.sources` to capture
the entry and every reachable source in dependency order. The checker
relinks those texts in memory. File names are labels, never instructions
to open files. A project manifest and unrelated data are outside a proof
of a linked rule query. The development CLI can separately
[require an expected build](projects.md#checking-a-saved-fingerprint)
during export and supplied replay. That check leaves the record unchanged.

**Treat the full record like the original source.** It contains private
module text, comments, declarations, questions, bindings and model values.

## Version 1

`logibra-evidence-1` identifies a canonical UTF-8 JSON object. Its members
in order are `schema`, `source_id`, `request` and `evidence`. The source
identifier is `sha256:` followed by the lowercase SHA-256 of the schema
string, one zero byte and the canonical request bytes. The request includes
the method and any profile selection, assumptions, domain and coverage
parameters. Changing even a comment changes this identity. It provides
no authentication. An independent copy of the request identifies which
argument a reader intends to check.

The wire types are the concrete declarations reached from the two roots
in Evidence_data. Records have named members in declaration order.
Variants are arrays beginning with the constructor name, followed by
its arguments. An inline record is one argument. Lists and tuples use
arrays, options use `[]` or `[value]`, and relation sets are sorted in
name and arity order. Integers are exact decimal OCaml integers. Some
counting bounds exceed the exact range of JavaScript numbers. Strings use
the UTF-8 JSON quoting of Yojson.Basic. No whitespace between tokens.
Version 1 fixes the field and constructor names, their meanings and the
reference conventions of each native checker. Incompatible changes require
a new version.

The [dispatch table](../lib/tfl/evidence_check.ml) checks the whole
report. Atomic and signed answers retain the vocabulary, source
occurrences, query and both obligations. Every split must close all
required children. A model must satisfy the corresponding assumptions,
including the denied goal for a counterexample. Signed derivations cite
premises or earlier lines. Rule applications retain simultaneous rounds,
ordered parents, assignments and substitutions. Modal proofs carry world
and branch indices. Scope, fixed names and local witnesses remain distinct.
Numerical evidence distinguishes finite and unrestricted interpretations.

Some operations already replay by deterministic reconstruction. This
includes enumeration and coverage, support closure, evaluations in
supplied structures and legacy traces. Such records only attest to
the documented operation. In particular a legacy bounded miss, partial
enumeration or exhausted local rule set supplies no negative proof.
The cost recorded in a report is telemetry where a native verifier
checks only its range. The verifier uses its own work allowance.

## Replay

`Evidence.replay ~expected:request bytes` requires the original operation
and inputs, reads the saved result as typed data and rechecks it from
scratch. Without `expected` the record is self-contained. That mode
checks only the embedded argument. Someone who controls the entire file
can substitute a different valid argument and its identifier. Keep an
independent request when provenance matters. Replay compares that request
first, then checks the identifier against the canonical request bytes
before reading the proof or spending the semantic work allowance.

The [version 1 declarations](evidence-v1.txt) describe the 52 request
and evidence alternatives, including the five legacy operations. Refer
to `Evidence_data.request` and `Evidence_data.evidence` as the roots.
The build derives typed readers and writers using the OCaml compiler
libraries. The test suite compares all reachable declarations with the
frozen file. A wire change requires reviewing compatibility and versioning.
A changed implementation with the same types still needs semantic tests.

The reader expects exactly one canonical record. It rejects duplicate
or unknown fields, trailing data, invalid UTF-8, noncanonical numbers,
malformed strings and incompatible versions. There is no general OCaml
object loader. The returned value is available only after verification.
Unknown schemas return `Incompatible`, an unexpected input returns
`Different_request`, malformed records or rejected evidence return
`Invalid`, and an operation diagnostic is retained in `Failure`.
`Limit` means checking did not finish. It decides nothing about the claim.

## Saving and displaying a record

The [commands](command-line.md#saving-and-replaying-evidence) export
`ask`, `signed-ask` and [project questions](command-line.md#project-ask).
They replay saved records for every operation.
For example, this starts two separate processes and checks the result
against an independent copy of the question.

```sh
tfl evidence signed-ask examples/readers.tfl '±Ada*+Reader' | tfl replay signed-ask examples/readers.tfl '±Ada*+Reader'
```

For an OCaml application that already has an atomic answer, use the
same source text the program was compiled from.

```ocaml
open Tfl

let save ~source ~query answer =
  let request = Evidence_data.Ask {source; query} in
  let proof = Evidence_data.Atomic_answer answer in
  Result.bind (Evidence.check request proof) (Evidence.export ~max_bytes:65536)

let inspect ~source ~query bytes =
  let expected = Evidence_data.Ask {source; query} in
  Result.map Evidence.summary (Evidence.replay ~expected bytes)
```

`Evidence.request` and `Evidence.evidence` recover the typed values.
`Evidence.summary` gives the operation, outcome, source identifier and
exact full byte count. It omits all source strings and has no proof
payload. It cannot be supplied to replay. A partial scan reports partial
coverage even if its prefix contains a match. A local miss reports
“not derived”. A model evaluation reports a countermodel only if every
premise holds and the goal fails.

The hard limit is 16,777,216 bytes, with at most 1,000,000 visits to
typed values and collection elements and 4,096 active named types.
These are bounds on the representation, separate from the operation's
own model, source and work limits. A sufficiently large valid answer
can exceed them. Both export and replay accept a lower `max_bytes`.
A byte limit below the exact length refuses the entire export before
allocating the output buffer. There is no truncated proof format.
These limits do not specify peak process memory or elapsed time.

Replay allows up to 8,000,000 semantic work units. The five legacy
operations have a fixed allowance and require the full ceiling. For
scans with a recorded limit, supply at least that much work. Reducing
the replay budget cannot turn a complete report into a shorter one.
The [test suite](../test/test_evidence.ml) exercises both sides of the
byte and traversal limits. Keep the [original example](../test/evidence-v1.record)
and the [52 frozen records](../test/evidence-v1.records) from version 1.
Each line of the latter file holds one record, excluding the line break.
The [compatibility tests](../test/evidence_fixtures.ml) require byte-for-byte
re-export and reject a changed proof and a changed request with a newly
computed identifier for each operation. See the [review](test-audit-evidence.md)
for the scope of these checks.
