# Term Logibra performance comparisons

[Roadmap](../../PLAN.md#milestone-xi--post-v1-performance-at-unchanged-results)
· [Phase 32 controls](../../docs/database-planning.md)
· [Phase 37 scale protocol](../compare/cost_protocol.md)

## Compatibility matrix

Apply these controls before and after changing the affected code. The
last column schedules coverage. Compare exact bytes before parsing.
Never sort, round, strip or rewrite differences to make a test pass.

| Surface | Invariant and adversarial control | Step |
|---|---|---|
| Native API and package | Same locked install, exposed types and signatures, unmodified public consumer, commands, link boundaries, dependencies and defaults | 40.1 builds, 44.4 install |
| Source and procedures | Same syntax, positions, profiles, admission, exactness and completeness. Compare conformance, oracle and differential results, rejected mixtures and legacy bounded misses | 40.1 suite, 43.4 |
| Signed catalogs | Preserve base cost, reservation, alias order, both obligations, exact model, occurrences and unchecked suffix. Try alternating and conflict scans around cutoffs | 40.1, 41.1 |
| Support and rules | Compare ordered bindings, both signs, rounds, IDs, newest parent, alternate reasons, substitutions, identity paths and costs. Check cycles, missing reads and edited diamonds independently | 40.1, 40.3 |
| Numerical and other profiles | Same domain, arithmetic, completeness, witness choice and certificates. Include overflow, exhaustion, partial search and countermodels | 43.1–4 |
| Evidence | Same canonical bytes and IDs, original and 52 frozen records, generated records both ways, wrong requests, changed proofs, snapshots, replay limits and error precedence. Never trust a producer cache | 40.1, 41.4 |
| Sessions and projects | Compare edit versions and atomic publication with fresh builds. Include failed edits, interleaved clients, imports, spans, data, normalized paths and saved fingerprints | 40.1 project, 42.1–3 |
| Processes | Compare stdout, stderr, exit, JSON order, diagnostics and recovery. Exercise runtime, embedding, REPL, editor and human output | 40.1 smoke, 42.1, 44.1–2 |
| Resources | Same charges, first failure, checked arithmetic, default and explicit ceilings, exact and adjacent limits, recovery, cancellation and timeout semantics. Test tiny budgets before expanding any new structures | 40.1–6, 44.3 |

A catalog is not a finite universe. Absence proves neither denial nor
invalidity. Keep conflicts, unknowns, incomplete search, unsupported
input, partial answers, resource refusals and operational stops separate.
Only elapsed time, CPU and physical memory costs should change. A race
may finish on either side of a deadline. Require a complete valid
result or classified stop, no partial publication and a successful
next request. Isolate suspected reference bugs in separate minimized cases.

The [compiler identity](../../docs/projects.md#fingerprint-encoding)
covers kernel source bytes, including `support.ml`. A real compiler
edit can change the build fingerprint even if every logical byte agrees.
Compare the full response and a reference-pinned request. Report any
difference as a strict blocker. Never forge a stamp or ship such a
prototype. The minimum decision would be to permit accurate compiler-
specific IDs while preserving the encoding, all logical IDs, proof
bytes and rejection of a different build.

## Step 40.1 protocol

Freeze before timing. Use the original [generator](../compare/scale.py)
unchanged. No random inputs here. Reserve seeds 40031–40038 for rule
development. At each boundary derive a holdout seed from the first eight
bytes of SHA-256 of ASCII `logibra-holdout-` followed by the decimal
phase number and full pre-review commit, big endian. Use the separate
prefix `logibra-final-` only after integration. Never tune on a holdout.
Register a fresh seed for reconfirmation after a change.

| Case | Prediction at 8,000,000 units |
|---|---|
| Paths 2, 4, 8 | All n² pairs in order. Exactly i < j supported, others neither |
| Path 16 | Work refusal during solve, no rows or record |
| Cycle 8, dense 8 | All 64 pairs supported, including self |
| People 32, 64 | Odd labels yes, even open. All 32 then the first 22 of 64, work stop and 42 unchecked |

Require the original recorded work and complete record lengths, including
6,166,650 units and 38,704 bytes for path 8. Also check and replay the
partial proof, omitted by the historical timer. Compare graph completion
at one below, at and one above reported cost. Require every successful
wire to replay on the other build with its expected request and fail
against a different one. Replay and re-export all frozen records in
both builds. Compare human and JSON commands and a persistent engine
stream including failure and recovery. Any unexpected result invalidates
the comparison. These probes sample the matrix.

**Hypothesis.** On path 8, support traversal repeats across rounds
and during checking. Instantiation renders a string for size validation.
If this dominates allocation or takes a material share of solve CPU,
try a proved size bound next. Otherwise prioritize assignment visits.
Distinguish this path from the Phase 32 classical rule evaluator.

**Measurement.** Compare separate native release builds of the fixed
reference and committed candidate on one Linux host with identical
compiler, lock and flags. Calibrate with the same commit twice.
Alternate launch order across nine fresh pairs per case, with a full
warm-up per child before timed batches. Batch 32 calls at size 2, four
at size 4 and one at larger sizes. Report medians, ranges, paired ratios
and raw observations. No tail claim from nine pairs. Count visits and
time saturation and discarded renders in a separate instrumented copy
of the reference. Measure blank probe overhead. Collect three profiles
per complete graph and compare results to uninstrumented builds.

Cap measured children at 12 seconds elapsed and 768 MiB of virtual memory,
builds at 600 seconds per copy and the comparison at 15 minutes. Preserve
errors and timeouts. An incomplete pair cannot support a timing decision.
Keep rejected experiments and profiles separate. No timing assertion in CI.

**Decision rule for subsequent changes.** For each workload and metric
use the larger of 5% and the eighth smallest of nine absolute paired
relative differences from same-build calibration. Five percent is the
minimum worth extra complexity on a repeated call. Prefer simpler code
inside this margin. Flag any paired median slowdown or memory increase
beyond the margin. Confirm on another independent series with reversed
initial order before accepting a gain or dismissing an adverse result.
If noise obscures a decision, increase batching or repeats under a new
recorded protocol first. Require a reduction beyond the margin on a
target metric, at least eight of nine pairs improving, identical work
and no material regressions elsewhere. Recalibrate on new machines or
workloads. Compare refusals and partial answers only within their own
outcome. Compute no ratio with a zero denominator.
