# Step 42.2 · Selective reuse after changed reads

Frozen before collection. Follow the [measurement rules](README.md).
Use 39.1 and parent 2201bc0acb6feb04df990a67fdd97d3fdd0cb031, which must
have identical release inputs. Build the two variants only in temporary
parent exports. Require changed project IDs and rejection of old pins,
the 53 frozen proofs, CLI and engine checks. No change to shipped code,
work accounting, storage layout, solver, interface or historical data.

**Prediction.** Rechecking later rounds will recover some passes on
changed requests, especially when a different newest parent enables
the same conclusion. We expect limited savings for payments. Their
later passes are cheap. Extra comparisons may cost more than they save.

Keep the source, position, ordered domain and identity checks. After
an unaffordable pass drop the suffix. After changed reads recompute
and replace this pass. Offer the next saved pass for checking only if
the same ordered assignment IDs fired. Repeat validation against the
current database, including absence. Compare exact values. Never keep
old revisions beyond the existing one-closure policy.

**Correctness.** Repeat the [42.1 histories](history-protocol.md)
once on all four builds, with full output equality to each other and
the frozen bytes. Recheck original records with explicit requests on
the prototype. Require fresh reports, both signs, work boundaries,
partial coverage, refusal, recovery, conflicts, independent clients,
invalid edits, rule changes, first support, duplicate newest support,
identity changes, movement and cancellation. Run the existing session
history and integrity suites on both variants. In the second variant
map all fired keys to one hash bucket and trace hits. Predict every
pass from the independent rule models, by client. Require every old
hit, allow additional hits only in formerly discarded suffixes, and
require every immediate repeat to hit. Include a two-name swap where
a different assignment fires despite equal counts. A deliberately
weakened guard must fail against fresh evaluation on this control.
Any discrepancy in either real variant rejects the change.

**Changed workloads.** Use 42.1 transitions in both directions, with
a freshly warmed predecessor per transition. Freeze three batches.

- Sample 16 nonempty masks without replacement from 1 through 255
  with Python Random(42002), then draw one present bit per sampled mask
  in ascending bit order. Withdraw and undo on both revisions (64 edits).
- Remove the first fact and undo across all five graph families for
  seeds 40031, 40033, 40035 and 40037 (40 edits).
- Append a duplicate final fact and retract for those same graphs
  (40 edits).

Measure warm embedding edit plus session integrity, including the
new closure, and separately an exact repeat of predecessor integrity.
Check full results outside timing. Two sweeps per payment measurement,
one per graph measurement, after one warm-up each. Keep process peak
RSS, post-collection live words, per-sweep wall, CPU, allocation and GC,
and bind charges, outcome and proof sizes to the history rows.
Repeat the two-client seed 42001 heap run (1,024 edits, 17 checkpoints)
three times per parent and candidate. Require no new retention chain.

**Decision.** Each cohort gets two series with opposite starting order,
nine alternating fresh pairs each for calibration (39.1 vs parent)
and comparison (parent vs uninstrumented variant). Use
`ground_report.decision` per metric, including its 5% floor, noise
veto, 8/9 direction and two-series rule. Primary target is edit wall
time. Do not infer speed from hits or repeats. Require a confirmed
edit gain and no material regression for further consideration.
Separate correctness and cost recordings, each capped at 900 seconds,
12 seconds and 768 MiB per measured child, 600 seconds per build
invocation. Keep failures. A private result cannot authorize integration.
