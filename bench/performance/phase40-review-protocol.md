# Phase 40 follow-up review protocol

Register before new native trials at `16eb8197393318798deb27d5ad2d3385d3e40f9b`.
[Phase controls](README.md) apply. Keep every original source of
measurements and timing decision intact. Use the 40.6 setup to rebuild
39.1, 40.5 twice and 40.6. Locked Linux release profile, no raised
work ceiling. Allow 600 s per build, 12 s and 768 MiB per child,
900 s per series after setup. Run timed work separately. Record
failures and incomplete series. No tuning, replacement samples or
integration. The new cases are review inputs, separate from validation
and final holdouts.

## Correctness

- In the native library construct an actual initial database with
  repeated written reasons. Exercise 1,023, 1,024 and 1,025 steps
  initially and immediately after adding the first new fact. Verify
  the index path and fallback with separate counters. Check a later
  match, a competing reason and a terminal pass. Inject proof losses
  at the thresholds in disposable copies. Compare with the original
  exhaustive loop on full state, newest parent, first failure and
  remaining work. Sweep ±1 around pass and commit boundaries including
  partial commits and successful recovery. Expect zero discrepancies.
- Use 64 generated signed four-name cases with seed 400801, shuffled
  rules and facts, aliases and opposition, duplicate and late reasons
  and both join orientations. Compare the independent 40.3 model,
  exhaustive reference and both variants including trace, exact work
  after indexing, ordered evidence and expected-request cross replay.
  Exercise the existing alias merge, split and withdrawal tests on
  both variants. Mutation failures must go away after restoration.

## Choosing between 40.5 and 40.6

Use three new synthetic business graphs with different dependencies.
A responsibility hierarchy has multiple supervisors and a branch
that converges. A permissions graph has conflicting positive and
negative routes with aliases. A one-hop routing table has substantial
fan-out and little recursion. Use six to eight named entries. Predict
the largest benefit on repeated joins and little or negative benefit
for the shallow case. Require agreement with the independent model
and reference including proof bytes and partial results.

For each case reuse the 40.2 schedule of two launch orders, nine
four-pair blocks per order and six calls per warmed child. Alternate
same-source control and candidate blocks. Compare 40.6 with 40.5,
including an independent 40.5 copy, with the existing 5% floor,
eighth absolute control deviation, 10% noise ceiling, and at least
eight of nine improving blocks in both orders. Apply separately to
solve and full elapsed, CPU and allocation. Report per case. Retain
a preference for 40.5 unless 40.6 demonstrates material full-call
gains on two of three cases without a confirmed slowdown or unresolved
memory regression. Investigate median allocation, peak or live memory
increases above 5%. Keep strict project identity incompatibility visible.

## People 64 memory

Use the existing partial workload and probe without changing its heap
or code. Measure each build in six alternating groups with reversed
and rotated launch order. Sample each process externally through
Linux procfs during the run, compare peak anonymous and file-backed
resident memory, read the executable section sizes, and retain the
probe's own peak, live words and collections. Use the original
profile and an independent 40.5 copy to check layout variation.
In a separate diagnostic build capture the OCaml heap high-water
mark and final heap size. Compare the same proof and every disposition.
Expect equal application allocation and small live differences.
Look for a component large enough to explain the earlier 620–720 KiB
difference. Diagnostic sampling and builds can disturb residency.
No causal conclusion from correlation, timing decisions, threshold
reset or dismissal of earlier alerts.

## Benchmark integrity

Challenge run identity and completion, sample order, thresholds,
memory, work and proof inputs in copies. Pin the original series.
Independently recalculate the principal decisions. Preserve original
data and record any reader repair. Cold review the changes and
adversarial tests before committing locally.
