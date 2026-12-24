# Saving TFL evidence

An [Evidence_data.request](../lib/tfl/evidence_data.ml) names the operation
and its exact inputs. A separate `evidence` value holds the proposed result.
Use [Evidence.check](../lib/tfl/evidence.mli) to bind them. Only a checked
value can be exported. The source for a session is `Session.source` at the
time of the question. For linked programs use `Modules.sources` to capture
the entry and every reachable source in dependency order. The checker
relinks those texts in memory. File names are labels, never instructions
to open files. A project manifest and unrelated data are outside a proof
of a linked rule query.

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
independent request when provenance matters.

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
