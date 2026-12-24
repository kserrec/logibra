# Phase 29 evidence review

The review covers [saved evidence](evidence.md) at `33c971c` and the
follow-up changes on `next`. It follows the [project test rules](../CLAUDE.md#engineering-principles).
“Tests protect concrete threats” and “Public operations are total and
bounded.” Here the threats include accepting a different argument,
accepting a false proof, reporting partial coverage as complete and
treating an input error as an internal failure.

## Scope and findings

I read the record reader and writer, generator, public API, all 52
dispatch cases, summaries, command paths, module restoration and related
tests. I checked the changed existence and module logic and sampled
the native verifiers each path calls. I compared the generated files
by bytes. This review did not rederive every native calculus or review
unrelated legacy engine internals.

- **Input errors.** Reading standard input from a directory raised
  `Sys_error`. The top-level handler reported an internal error with
  status 4 and system text. Independent review found a second case.
  An empty nonblocking pipe with a writer still open raises
  `Sys_blocked_io`. The replay command now catches both exceptions
  at the read and reports a fixed file diagnostic with status 2.
  The [process test](../test/test_tfl_command.ml) checks a write-only
  descriptor and the nonblocking pipe in both human and JSON modes.
- **Rejection order.** A changed comment with the old source identifier
  and one work unit gave a work refusal. Replay re-encoded the record
  and checked the proof before comparing identifiers. The typed reader
  already enforces canonical bytes and traversal limits. Replay now
  hashes the request directly from those bytes before decoding the
  proof. The edited example returns `Invalid`. The original still
  returns `Limit` with the same allowance. In-memory checking continues
  to traverse both values before calling a verifier, including on cycles.
- **Compatibility and test gaps.** Positive round trips alone let a
  verifier that accepted every report pass most operation tests.
  The [new cases](../test/evidence_fixtures.ml) pin the display, byte
  count and exact re-export of [52 complete records](../test/evidence-v1.records)
  captured from the original build. The original single-record fixture
  stays separate. Keep both across future compiler changes. The reader
  and writer generator now share field prefixes and record patterns.
  Generated OCaml and version 1 declarations matched the original bytes.

## Deliberate faults

All experiments used isolated copies. An operation selector activated
one change at a time in `Evidence_check.check`, returning `Ok true` for
the selected request before matching its proof. Each run was followed
by a run with the fault disabled. The unmodified source was restored,
rebuilt and tested after the sweep.

| Evidence suite | Faults detected | Missed |
| --- | ---: | ---: |
| Original | 9 | 43 |
| Expanded | 52 | 0 |
| Frozen records with only the proof edits enabled | 52 | 0 |

The nine original detections were Ask, Existence, Modal, Modules, Rules,
Scoped, Signed_ask, Signed_derivation and Signed_find. Each new case
edits a request and recomputes its identifier independently. The pinned
request must disagree, and the embedded request must fail with the old
evidence. A second edit changes the proof alone. The last experiment
above isolates that second assertion.

Nine separate changes tested specific protections, restoring each
source and running a clean control before proceeding. Allowing one
extra byte and ignoring the identifier, external request or schema
were all detected. Doubling the depth or node ceiling and displaying
partial ground scans as complete were missed. New tests caught all
three on repetition. The faulty proofs cross from invalid to over
budget at 4,092 nested splits and 999,959 integers in one model row.
The enclosing types and other fields account for the rest of the
4,096 active types and 1,000,000 visits. The scan stops one unit
before completion. Existing tests also cover substituted rule
assignments, derivation cycles, forged worlds and escaped witnesses.

Independent review suggested two more faults. Moving the identifier
check after proof decoding still passed until the depth test paired an
over-limit proof with a stale request. Removing the canonical quoting
check passed until the tests escaped a constructor letter and computed
the identifier over those changed bytes. Both faults then failed the
suite. The cases also reject the same edit inside the evidence.

## Independent checks

A separate local Python calculation used the standard JSON and SHA-256
libraries to reproduce all 52 records and identifiers. Six small examples
were checked directly without calling Logibra.

| Example | Independent calculation |
| --- | --- |
| Statements | Of four assignments for implication and its antecedent, only both true satisfies the premises. The stored mask is 3. |
| Finite | On one point, A alone refutes inclusion in B. Empty membership satisfies it. Both model ranks agree. |
| Counted_finite | None of eight assignments to T, B and the single edge can give two distinct B successors. |
| Moss | A single B outside A refutes the converse of inclusion. The empty domain satisfies both directions. |
| Signed_derivation | The conjunction forces Reader true and Staff false. The two recorded lines select negative Staff then cite that line. |
| Modal_evaluate | The supplied empty two-world interpretation satisfies both premises and the goal. Across 64 assignments no premise-satisfying case falsifies the goal. |

These examples check particular claims and witnesses. They supply no
general proof of soundness. The 52 records exercise one case per
operation on OCaml 4.14.5. Future compiler compatibility still requires
running the tests on that compiler.

## Input and resource checks

- With seed 29, each frozen record received five truncations, five byte
  replacements, five insertions and five deletions. Of 1,040 inputs,
  1,032 were invalid and seven had incompatible schemas. One deletion
  changed the signed equivalence work count from 3,838 to 338.
  [Signed replay](../lib/tfl/runtime.ml) range-checks that telemetry
  and charges its own work. No claim, input or proof changed in the
  accepted case.
- A Linux file system call trace of module replay showed no lookup of
  either embedded source. Full records contain private text. A matching
  identifier alone does not authenticate who supplied it.
- The opam manifests passed lint and 74 locked versions matched the
  installed switch. The [security review](../SECURITY.md#audit-history)
  records the advisory revision. CI remains read-only with pinned actions.
  A scoped scan of the phase diff found no common private-key headers or
  GitHub, AWS or OpenAI token signatures. Pattern checks cannot rule out
  every secret.

## Replay measurements

A local native client linked each build separately. Three trials per
build ran in alternating order. The table gives median process CPU
seconds and cumulative OCaml allocation per trial. The large source
uses 16 comment segments of 65,520 characters, keeping each line under
the parser limit. The changed identifier differs by one hex digit.

| Work per trial | Original CPU | Reviewed CPU | Original MiB | Reviewed MiB |
| --- | ---: | ---: | ---: | ---: |
| 50 passes over 52 records | 0.709 | 0.556 | 390.67 | 341.56 |
| Five valid records near 1 MiB | 0.935 | 0.830 | 144.39 | 129.68 |
| Five mismatched identifiers near 1 MiB | 0.985 | 0.163 | 144.39 | 39.40 |

Peak resident memory across the combined workloads ranged from
34,964 to 35,052 KiB before and 30,680 to 30,768 KiB after. Weak
references confirmed that all 52 checked values survived collection
while held and were released after the client dropped them. These are
measurements on one machine. The byte and traversal limits do not
guarantee peak memory or a wall-clock deadline.

## Legacy argument timing

After the first green full run, another forced run failed the existing
one-second CPU check in [Safe.check](../test/test_safe.ml) at seed
263888517. This is also the checker for saved legacy arguments.
Three isolated replays of that seed passed before any timing changes.
The generated input and the smaller example from the failed run are
now fixed regression cases. They must both reach the same 8,000,000
unit work refusal within the original time limit.

The smaller example took 0.809–0.933 CPU seconds and allocated 785.58
MiB cumulatively on the original build in four direct calls, measured
per call. Sampling attributed repeated term printing to the compound
sort comparator. Relation heads without subscripts also went through
role decoding and reconstruction. [Canonicalization](../lib/tfl/infer.ml)
now prints each element once per sort. This first change brought the
smaller example to 0.542–0.571 CPU seconds, but a concurrent test run
still crossed the limit at 1.011 seconds. An unchanged run then passed.
A second profile attributed 451 of 1,021 search samples to the call
that checks whether a printed name needs quotes.

The [name scanner](../lib/tfl/notation.ml) now handles ASCII bytes
directly and still validates the entire UTF-8 string. A relation head
requires full role decoding for normalization only if an identity
suffix is possible. Its final subscript must be the arity. Malformed
names keep the original diagnostic path. Tests cover all 128 ASCII
values, mixed Unicode, malformed names and arities from two to ten.

Three direct calls per example used 0.325–0.395 CPU seconds and 540.29
MiB of cumulative allocation each. Four concurrent clients made 24
calls in 0.390–0.533 CPU seconds per call. Three more runs of the
original seed passed. Sorting a large compound now retains the printed
keys during that sort. For five normalizations of a parsed compound with
20,000 alternating A and B conjuncts, peak resident memory went from
13,192 to 14,792 KiB and CPU time from 0.38 to 0.17 seconds. The replay
measurements above predate this separate timing change.

The original and revised builds agreed byte for byte on 150,000
generated propositions split equally across the ordinary, relational
and statement generators. A second comparison used nine sets of
inputs, five rule selections and four work limits. All 2,327,192 bytes
of search lines, parent references, early hits and remaining work
matched, including partial searches. Reversing either sort comparison
and skipping validation on the ASCII path each failed the inference
tests. Independent review found no further issue. These timings are
local observations. They cannot establish a universal one-second bound.
