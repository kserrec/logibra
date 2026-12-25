# Term Logibra Step 41.2 · Timing follow-up

Register separately after [the first recording](shared.jsonl), before
any grouped measurements. At conflict 64 the eighth paired control
deviation reached 55.47% on solve CPU and 29.72% on full CPU. Keep
both inconclusive. Do not pool or replace the data. The first series
supports a reduction in allocated bytes. It cannot confirm faster
execution under the [decision rule](README.md).

Use the [40.2 schedule](ground.py) unmodified except for the case.
Keep the same release binaries and commands, the unchanged conflict 64
input, 64 conflicts, 2,742,801 units, 783,616 proof bytes and the exact
41.1 record digest. Compare against 39.1. Recheck the parent calibration,
the changed compiler IDs, rejected pins and request-bound replay.
No random cases, changes to prototype or compiler, or timing exclusion.

Use [two orders](study.py) with nine blocks each. Each block includes
a calibration and trial, alternating which goes first. Per comparison
run four pairs of fresh children in ABBA BAAB order or its reverse
with the labels exchanged. Each child warms each stage and times six
calls. Recheck the proof in the opposite build after each child.
For each side use the mean of the four per-call values in each block.
Keep the two sets of nine block ratios separate. Use [40.2's
decision](ground_report.py) for solve and full wall time, CPU and
allocation. Predict lower values in both stages. Require eight of
nine and both medians beyond the calibrated margin for each metric,
5% floor, inconclusive above 10% control noise. Flag any material
slowdown. No pooling subpairs or selecting a preferred direction.
Report peak and post-collection live words separately. No decision
on other stages or adoption. Stop after this one follow-up, even
if still inconclusive. Apply the same [limits](shared-protocol.md)
of 12 seconds and 768 MiB per child, 600 seconds per build and 900
seconds to collect. Keep any partial output. No concurrent builds.
