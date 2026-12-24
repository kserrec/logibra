# Term Logibra comparative trial review

## Scope

Read all 12 files in [the trial directory](../bench/trials/README.md) at
`30bddb6`, including the raw inputs and answers. Checked the samples by
calculation. Read the changed CI step, report links, plan and log entries.
Skimmed the surrounding workflow, earlier reviews and build guidance.
The generated graph, unrelated suites and inference implementation were
outside the review. The trials use the actual Logibra library and command.

The project asks that “Tests protect concrete threats” and “Contradictory
support cannot be hidden behind whichever proof the runtime found first”
in [CLAUDE.md](../CLAUDE.md). The [protocol](../bench/trials/protocol.md)
and [targets](../bench/trials/expected.json) still match `dd943fd`.

## Independent answers

Checked the live results against a second calculation for each task.

- **Eligibility.** Partition the four names all 15 ways, merge each
  block's stated facts, close the inclusions and try eligibility on and
  off for each block. Discard any choice that excludes a reader or admits
  a suspended person. The four snapshots give 9, 5, 9 and 0 combinations
  of partitions and eligibility choices. These are projections of models.
  Other memberships can vary, and unnamed people need never be added.
  The first three reproduce every yes, no and open answer. Ben being
  both suspended and a reader rules out every partition in the last one.
- **Routes.** Read the four adjacency matrices from the rendered Datalog
  facts and compute transitive closure using each team as an intermediate
  vertex in turn. Start without an identity matrix so a self-route needs
  a nonempty cycle. The 5, 9, 6 and 3 supported pairs and the separate
  lead-to-ops denial reproduce all 64 states, including three disputes.
- **Credentials.** Assign two exception sets independently over seven
  labeled slots. The first two unions contain at most five applicants.
  In the third, five badge exceptions and three diploma exceptions must
  overlap by at least one. Seven slots therefore suffice for every
  observable possibility. The final constraints are contradictory.
  There were 1,856, 952, 1,260 and 0 pairs of sets. The attainable union
  sizes were 0–5, 1–4, 5–7 and none. Several labeled assignments give the
  same three counts used by the trial checker.

## Fairness and reproduction

All edits have matching logical effects. The Datalog translation covers
these queries under the stated identity assumptions. It does not implement
general TFL contraposition. Both explicit signs are necessary. The extra
host interpretation of tuples and optima is outside timing. Logibra
computes the verdict or group state inside its driver. Fresh timings
include different runtimes, output formats and, for optimization, two
processes versus one. The warm database batches rebuild the theory each
time. They measure neither incremental edits nor end-to-end client work.

To check sensitivity to the JSON transport, count the bytes in the fields
alone, joining lines with newlines. For routes take source, body terms,
heads, conditions and columns. For counts join each operator, value and
body with spaces. These flattened strings omit structure and are **not
runnable replacements**. The [published tables](../bench/trials/README.md)
use the exact runnable requests.

| Task | Logibra field bytes, in order | Alternative bytes, in order |
|---|---|---|
| Eligibility | 150, 168, 152, 166 | 186, 211, 188, 201 with ordinary unquoted predicates |
| Routes | 237, 260, 237, 212 | 184, 202, 184, 164 with ordinary unquoted predicates |
| Credentials | 93, 133, 135, 162 | 106, 122, 120, 144 across both solves |

Datalog's smaller route inputs survive this comparison. The first
credential comparison flips, and eligibility depends on spelling and
framing. Input size here cannot settle how easy these programs are to read.

Rebuilt from a clean export of `30bddb6` and repeated with the revised
harness in a second export. Used the same local toolchain. Each of
the fifteen live runs checked all 12 snapshots and printed byte-identical
results, including work and evidence sizes. The three baseline runs
took 13.44, 13.50 and 13.70 seconds. The three revised runs took 12.00,
12.95 and 12.57 seconds. After the first independent review the next
three took 14.46, 14.34 and 14.73 seconds. The stream checks ran in
13.69, 14.48 and 14.25 seconds. The final three runs took 14.04, 14.40
and 13.09 seconds. The baseline sandbox checks took 8.23 seconds
with a build and 1.06 and 1.07 seconds with built tools. The final
sandbox checks each passed all 12 cases and ten regression tests in
2.04, 1.88 and 1.93 seconds with built tools.

Ran `--measure` on every task in each export. The original and both
repeats agreed on every rendered input, alternative result, byte count
and Logibra work count. Recomputing the original medians and ranges
from the nine samples per side matched the published figures. Below,
each entry counts the snapshots with a lower warm median for Logibra.

| Task | Original | First repeat | Second repeat |
|---|---:|---:|---:|
| Eligibility | 2 of 4 | 3 of 4 | 1 of 4 |
| Routes | 4 of 4 | 4 of 4 | 4 of 4 |

The first three eligibility snapshots each changed ordering across
runs. Fresh medians favored Logibra across the three tasks on this
machine. These were shared-host runs with other work in progress.
Small differences are sensitive to timing noise. No raw recording
was replaced, and there is no general speed claim.

## What the original checks missed

All failures below were reproduced on temporary copies or substituted
process replies. The original data passed the stronger checks.

| Observed false pass | Cause and correction |
|---|---|
| A contradictory classification appeared twice and the final value won. A correct answer could coexist with an error. | The JSON reader collapsed duplicate keys and the caller selected just the answer. Reject repeated names at every level and require the result fields for the requested driver mode. |
| A successful replay could report exit 2 or a string for success. A truncated record could report success alongside an invalid-input error. | The checker tested only selected fields. Require the command, boolean, status and reported exit to agree with the process and check the expected failure class. |
| Boolean bounds and times passed as numbers. Negative work passed live. A numerical record could claim a warm measurement. | Python equates booleans with integers. Check the types and ranges before comparison or rounding and require exactly the recorded fields for that task. |
| Removing the numerical program left a successful eight-row run. | The loop used the program registry as the list of required tasks. Check it against the protocol task list, target file and independent checks. |
| A second stale row or an extreme sample that left the median intact passed. | Individual rows could appear anywhere. Recompute each timing table in its section, check row multiplicity and include both ranges. |

The process runner now leaves the interpretation of exit 2 to the
optimizer and replay callers. An infeasible solve needs both the solver's
message and its matching exit code. The optimizer still needs to return
attainable **optimal** assignments, even when a weaker bound would produce
the same yes-or-no answer.

## Test strength

The [regressions](../bench/trials/test_trials.py) run in the existing
`@bench/trials/recorded` target. The live trials remain a separate check
against installed comparison tools. The offline check can verify the
published summaries against the samples. It cannot establish how a sample
was collected or detect every edit that leaves the summaries identical.

In disposable copies, removed or weakened one check at a time, restored
the original and reran the tests. The first pass caught 14 of 16 changes.
An extra row inside a table also broke table matching, masking a disabled
duplicate check. A bad optimizer answer changed the verdict, masking a
disabled optimality check. Added an extra row outside an intact table
and feasible suboptimal bounds that preserve the verdict. The rerun
caught all 16 changes. The other changes covered duplicate JSON names,
work and time types, replay flags and refusal class, recording fields
and sizes, workload coverage, headings, sample ranges, solver exits,
partial replies, boolean targets and repeated tuples.

Independent review found that a correct process status could still mask a
wrong method, result or input scope. A second error could follow the
expected one. A stale range could also appear in a second table. Checked
the actual output for all twelve operations. Now the command summary must
match the task, expected outcome, schema, byte count and embedded source.
A truncated record must produce exactly one invalid replay diagnostic.
The report must have one range row per task. Three more deliberate
changes exercised those checks.

A second review found that the replay test had replaced the command
runner above the point where bytes and streams are handled. It used
a two-field diagnostic. The [command contract](command-line.md#structured-output)
requires seven fields. The test now supplies complete process replies.
The checker requires one UTF-8 output line, empty standard error, a
nonempty message and no location on this particular rejection. Removing
the encoding, stream, line count, message and location checks one at a
time confirmed that each matters. Non-object replies and diagnostics
now fail validation before the checker tries to read their fields.
The final tests detected **all 24** sampled changes.

The OCaml and Racket evaluation loops were read and exercised live.
The deliberate code changes were confined to copies of the Python checks.
