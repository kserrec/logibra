# What would actually change a disputed decision?

[Protocol](dispute_protocol.md) · [Reviewer exercise](payment_review.md) ·
[Raw observations](results/dispute.json) · [Counts](results/dispute_summary.json)

**A valid proof tells us one way an approval was reached. To know what
would undo it, we needed every sufficient reason.** Logibra retained
the information to recover them all. ZEN and a small Python implementation
did too. On this two-stage policy the experiment supplies no technical
reason to switch to Logibra for that task.

## A decision that looks unchanged

For payment 239 the invoice both matched and carried a waiver. Finance
approved. One clearance report was positive and the other negative.
There was also a hold. Both revisions have evidence for release and
evidence against it.

In revision 1 the final approval step in the Logibra record cites the
waiver route. Withdrawing the waiver still leaves the match. Revision 2
requires a director for waivers. Now withdrawing the match would remove
support, although the original payment still has the same disputed status.
The [exercise](payment_review.md) tests this distinction without disclosing
the results to the reviewer.

## Findings

Both revisions were executed over all 256 sets of observations by all
three implementations. Each sign was checked separately against hand
predicates. The oracle tried every subset to find the minimal sufficient
reasons and the minimal withdrawals that would eliminate that sign.
The same withdrawal cases were in the actual engine runs. No refusals,
unexpected answers, missing rule hits or timeouts occurred.

| Measured result | Revision 1 | Revision 2 |
|---|---:|---:|
| Support alone | 18 | 15 |
| Opposition alone | 58 | 59 |
| Both | 6 | 5 |
| Neither | 174 | 177 |
| Minimal sufficient reasons, counting both signs | 96 | 88 |
| Minimal withdrawals, counting both signs | 224 | 216 |
| Missed reasons when following only cited parents | 8 | 4 |
| Missed minimal withdrawals using only cited parents | 8 | 8 |
| Proposed withdrawals that left the sign intact | 8 | 8 |

Four cases lost support. Three went from support alone to neither. The
fourth went from both to opposition alone. **Another 12 kept their state
and changed their minimal reasons.** Four of those lost a redundant waiver
route. Eight still had a valid waiver but now also required Director for
that route. A comparison of decisions alone misses those changes.

Following the actual IDs in Logibra's final proof recovered 172 of 184
minimal reasons. Every one was valid. The [support engine](../../lib/tfl/support.ml)
uses one available parent per condition when recording an application.
An earlier alternative for that same condition can still be in the full
step list. A reviewer inferring necessity from that one witness would
propose 16 ineffective withdrawals. This is a limitation of **that reading**
of the record. The engine makes no claim to list all minimal withdrawals.

All three complete records let the host recover 184/184 reasons and
440/440 minimal withdrawals with zero extras. This used the same
[postprocessing](dispute.py) on each list of fired rules. It combines
all ways to establish each requirement, then looks for the smallest
sets by inclusion that intersect every path. This is an acyclic, single
subject problem. More paths can make enumerating explanations expensive.
The experiment does not generalize to arbitrary recursion or unseen
policy formats.

## What each reviewer can check

The five [source rows](payment.py) and the version and observation set
are supplied separately. The [external checker](payment_check.py) uses
independently written predicates for the expected applications. It shares
the fixed encoding, row definitions and Python runtime with the adapters.
It needs neither OCaml nor the ZEN package to inspect a saved example.

- **Logibra** retains the translated request, typed proof steps, bindings
  and parent IDs. The checker verifies the selection request, source
  occurrences, written signed facts, applications, parent references,
  conclusions, both result lists and grouped state for this grammar. It
  accepts a valid supporting parent. It does not independently certify
  the general codec, identifier, text offsets, work count or engine's
  tie-breaking order. Native external replay is also required for the
  six saved wires and still trusts the original OCaml implementation.
- **GoRules ZEN** runs two native collect tables in one graph. The first
  passes its matching rows to the second. The checker inspects stage
  inputs, outputs, matching guards, reference values and ordered IDs.
  Reconstructing alternatives needs the source table. A saved trace does
  not establish the identity of every nonmatching row in a deployed graph.
- **Python** evaluates the five conjunctions in dependency order and
  retains version, case mask, question and fired row numbers. The checker
  recomputes all applicable rows. This small receipt depends on access
  to the exact policy. It is insufficient for general proof replay.

The [tests](test_dispute.py) include a valid record for the wrong revision
even when exactly the same rows fire, a different query, removal of an
uncited alternative with consistent renumbering, broken dependencies,
incorrect binding and sign reversal. None of these records establishes
who supplied a report, that an engine actually ran on a specific date,
or that a policy version was authorized.

## Cost of a saved decision

Ranges of six per-case medians in milliseconds, nine warm samples
per operation. Bytes are compact UTF-8, excluding separately held sources.
Results are from one shared Linux host. Full distributions and environment
are in the raw file.

| Tool | Answer | Generate record | Serialize | External check | Bytes |
|---|---:|---:|---:|---:|---:|
| Python | 0.0015–0.0019 | 0.0021–0.0029 | 0.0035–0.0045 | 0.018–0.025 | 59–65 |
| ZEN | 0.416–0.647 | 0.553–0.740 | 0.028–0.079 | 0.203–0.299 | 1,833–3,060 |
| Logibra | with proof | 0.062–0.080 | 0.063–0.084 | 0.727–0.963 | 10,391–11,890 |

The Logibra column for generation covers the query and derivation.
Native checking before export added 0.208–0.257 ms. Its separate
external-request replay took 0.323–0.677 ms. External check in the
table measures the Python domain checker on serialized input, including
decoding. ZEN trace generation includes answering. Python generation
includes evaluating the rules. Prepared inputs exclude translation,
loading, process startup, and later enumeration of reasons and withdrawals.
The receipts carry different information. No timing ranks general engines.

For a sense of implementation cost, the Python evaluation and receipt
functions take 10 nonblank lines, the ZEN graph and loading functions
27 and the Logibra request 11 plus the existing OCaml driver. The shared
explanation and withdrawal functions take 19 plus a six-line subset
filter. The external checker needs substantially more code for proof
edges than for a list of rows. These counts omit common setup, tests and
measurement machinery. They say little about development time.

## Scoring key

For the [exercise](payment_review.md), award each item only for a complete
answer. Record time and the precise missed paths separately.

1. Both signs in both revisions. Revision 1 has R1 → R4 and R2 → R4.
   Revision 2 has only R1 → R4 because Director is absent. Both have R3 → R5.
2. The note is incorrect. In both revisions withdrawing Invoice, Finance
   or Cleared alone removes support. The remaining minimal withdrawal is
   the pair Match and Waiver in revision 1 and Match alone in revision 2.
   Either Hold or Refuted alone removes opposition in both versions.
3. Without Match, revision 1 still has both signs via the waiver and the
   block. Revision 2 has opposition alone.
4. Without Finance and Hold, Validated survives. R4 lacks Finance, R3
   lacks Hold and R5 lacks Blocked. Neither sign follows in either version.
   Director is still missing for the revised waiver.
5. Keep the original observations, exact source, version, question,
   mapping and artifact. Match the request externally. A record for
   another version cannot substitute even if the answers are identical.

## Implications

High confidence for these finite outcomes. Moderate confidence about
the local costs. No evidence yet that a human reviewer finds a particular
format easier, or that a team would pay for it. The next useful comparison
would give reviewers comparable real, redacted disputes and vary which
format they see first. Score missed alternative reasons and ineffective
withdrawals, reproduction by a second reviewer and elapsed time. Stop
pursuing richer records if simpler traces work as well. No such user trial
has taken place.

## Reproduce

From the repository root with the locked OCaml toolchain, verify the
saved results and rerun the 512 native decisions without optional engines.

```sh
opam exec -- dune build @bench/compare/dispute --sandbox=copy --force
```

For a new live run use the [optional environment](README.md#reproduction)
with the pinned packages and the same `py` variable. The existing
results remain intact.

```sh
opam exec -- dune build bench/compare/native.exe
output=$(mktemp -d)
timeout 180s "$py" -EB bench/compare/dispute.py "$output"
cat "$output/dispute_summary.json"
```

Population entries are indexed by revision and mask. Bit 0 is Invoice
and bit 7 is Refuted. Each engine list records fired source rows. The
`linked` pair gives the observed positive and negative parent paths as
masks. Detailed records use the same indexing for the three named cases.
The offline target reruns the Python evaluator, verifies all three sets
of recorded hits and checks the six saved traces. Live ZEN execution and
new timings require the optional environment.
