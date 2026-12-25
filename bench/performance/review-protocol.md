# Term Logibra Step 40.1 review protocol

[Original protocol](README.md) · [Recorded baseline](baseline.md)

Keep the original recordings and decisions at `f00d902` intact. This
review evaluates the instruments before Step 40.2. No change to the
installed programs or to the work allowed. Use the two separate locked
release builds at `c40967762ce6521812d541b01451adf4bebf254a`, the same
generator and independent expected states as before. Use the existing
12-second and 768 MiB child bounds. Stop timing after 15 minutes.
Retain incomplete observations. Do not rerun until a timing looks good.

## Recorded results and compatibility

Challenge the saved reader with missing build or process controls,
a relabeled refusal, wrong work, proof or partial coverage, malformed
numbers and missing, reordered or unexpected samples. Require rejection
and a useful location. Verify deterministic observations against the
fixed reference and retain raw comparison of live answers. Stored
timings can be checked for consistency, never certified as observations
by their format alone.

For the fixed family example independently compute the compiler stamp
and project ID. Expect both to change after a compiler comment and
neither to change across clean copies. Old approval must still fail
on the new compiler, the new approval must work, and all logical IDs,
proofs, other fields and bytes must agree. Do not accept such a build
as strictly identical. A private diagnostic comparison can measure it
while preserving the difference. Reject a change in any other field.
Make isolated changes to proof parents, row order, cost, diagnostics
and the unchecked suffix. Require the live oracle to detect each one,
and a clean restoration to pass after each. Test the actual path to
each decision, so an earlier failure cannot stand in for detection.

## Independent allocation check

Use OCaml 4.14.5 Gc.Memprof allocation call stacks on the original
library with no changes to Support. Count sampled words whose stack
passes through Rule_syntax.render, divided by all sampled words during
a compiled solve. Include headers and both heaps. Warm up first and
check the exact result afterwards. Use three fresh processes and ten
solves per process, sampling at 0.002 per word with up to 64 frames.
Test path 8, cycle 8 and dense 8. Expect the median within three
percentage points of the blank-adjusted estimates of 51.7%, 51.0%
and 36.9%. Require at least 5,000 sampled words per process.
Report sample counts, missing symbols and limitations. Ignore elapsed
time under profiling. Unusable symbols or an unexplained discrepancy
leave the estimate unconfirmed.

## Timing controls

Compare two release builds of the same sources in alternating order.
Keep the historical batches and compare to larger batches in adjacent
pairs on the same host. Use path 2 (32 versus 256), path 8 (1 versus 6)
and dense 8 (1 versus 6). These isolate setup, repeated traversal and
larger output. Use nine pairs per method per case and repeat once with
the opposite starting side. Alternate which batch size runs first.
Use the existing warmed stage and pipeline measurements. Retain wall
time, process CPU, allocation and collections. Record load and available
CPUs. No system tuning. Compare median and eighth of nine absolute
within-pair relative deviations. Check clock time alongside CPU time.
A change in timing without a measured cause does not identify one.

Use a larger batch for a given metric only if the worse of its two
series' eighth deviations decreases. If the selected deviation exceeds
10% (twice the original 5% minimum useful effect), mark that timing
inconclusive for a performance decision. Never widen an acceptance
margin to accommodate that noise. For a usable control retain the
5% floor, the worse of the two calibration deviations and the original
eight-of-nine direction rule in both independent series. Require a
matching method, environment, request, work, outcome and proof. Any
slowdown beyond the margin in either series requires investigation.
An unresolved regression cannot pass. Extend calibration to other
workloads before timing decisions. Do not promote a speedup or measure
capacity in this review.

## Path-8 follow-up after the batch comparison

Both batch sizes exceeded 10% for both wall times in the path-8
study. Before any candidate timing, run one additional calibration
of this first optimization target. Use the same six-call batches.
Group four neighboring pairs (AB BA BA AB, reversed on alternate
blocks) as a single observation to counter local drift. Repeat
nine blocks, then nine starting in the opposite order. The comparison
is between means of four per-side stage measurements within each
block. Record every child. Check the original answer, proof, budget
and refusal boundary. Compute the same median and eighth deviations
and apply the unchanged 10% ceiling to each stage in both series.
No independent effect may be attributed to this grouping based on a
different run. No further timing trials in this review.
