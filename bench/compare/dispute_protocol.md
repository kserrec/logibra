# Step 37.12 · A contested payment release

Freeze this protocol separately from the [completed comparisons](README.md).
Synthetic technical test only. No performance target, optimization,
human preference measurement, outreach or production adapter.

## Question

Can a second reviewer reconstruct **every minimal reason** for and against
release, identify which withdrawals would remove either sign and tell when
an amendment changed the explanation without changing the answer? Test
the hypothesis that Logibra's native proof links alone suffice. A single
valid reason does not establish completeness. If an ordinary program or
a native competitor trace can answer the same review questions with a
small checker, record that result.

## Fixed domain and oracle

One payment. Eight independently present or absent observations in this bit
order, least significant first. Invoice, Match, Waiver, Finance, Director,
Hold, Cleared, Refuted. The last two report positive and negative clearance.
They can coexist. Withdrawing a report does not assert its opposite.

| Row | All required | Produces |
|---|---|---|
| R1 | Invoice, Match | Validated |
| R2 | Invoice, Waiver, plus Director only in revision 2 | Validated |
| R3 | Hold, Refuted | Blocked |
| R4 | Validated, Finance, Cleared | support for Release |
| R5 | Blocked | opposition to Release |

No priority, defaults or automatic tie breaking. Four distinct answers.
Test both revisions on all 256 sets each. Compute expected results with
hand predicates independent of row execution. Support requires invoice,
finance and clearance plus either a match or a valid waiver. Opposition
requires hold and refutation. Expect respectively 18/15 supported-only,
58/59 opposed-only, 6/5 both and 174/177 neither. Only four payments lose
support. Expect 8/4 cases with two distinct sufficient support paths.
Enumerate every subset of every input. A reason is an inclusion-minimal
sufficient set of observations for one sign. A cut is a minimal nonempty
set of withdrawals that removes a present sign. Score signs separately.
Check proposed reasons and cuts against this exhaustive oracle.

Keep detailed serialized records for both revisions of these payments.
- **Dispute** has all observations except Director. Both signs remain.
  Revision 1 has two positive paths. Withdrawing Match alone leaves one.
  In revision 2 only the Match path remains and that withdrawal removes it.
- **Exception** also lacks Match. Expect both, then opposition alone.
- **Pending** lacks only Finance and Hold. Neither sign in either version.
  Report the missing requirements and retain intermediates as appropriate.

## Registered procedures

- Use the existing OCaml driver at default work limits. Evaluate named
  support on one subject. Compare following the recorded parent IDs with
  collecting all applications of each signed condition. Predict a single
  parent traversal can omit a sufficient alternative. Also run a single
  native GoRules ZEN graph with two collect tables, passing the first
  output into the second. Use Python with ordered conjunctions as a
  minimal equivalent alternative. The original source is the fixed
  five-row table. The engine encodings are experimental translations.
- Check both intermediate and final hits against independent expectations.
  For each approach reconstruct reasons from the available rows and source
  dependencies, derive cuts by intersecting each sufficient reason and
  verify both against the finite oracle. Count missing and spurious
  explanations, including any cut proposed by parent traversal that does
  not work. Confirm disputed withdrawals by actual engine results in the
  same exhaustive population. Keep incomplete runs separate from neither.
- Compare the three serialized artifacts against separately held version,
  case, inputs and question. Check signed conclusions, bindings, all
  relevant parent edges and rule completeness independently of Logibra
  for these two layers. Also run native external replay. Reject stale but
  valid versions, changed request, missing alternative even with unchanged
  final answer, wrong sign and broken dependencies. State precisely which
  fields are checked and which require the original implementation.
- One exhaustive pass. For the six detailed cases retain artifacts and
  nine warm observations after one warm-up. Measure native query, check,
  export and replay separately, ZEN answer and trace, Python answer and
  compact fired-row receipt, serialization and external checking in ms.
  Record byte counts, environment and raw outcomes. No speed assertions.
  Run on Linux with the extension's pinned optional packages, a 768 MiB
  process address-space limit, 12 seconds per native invocation and
  180 seconds total live run. Record any mismatch or failure. Do not pool
  with earlier timings. Offline CI needs no new packages.
- Provide a short reviewer exercise and scoring key. Distinguish measured
  technical facts from hypotheses requiring real reviewers.
