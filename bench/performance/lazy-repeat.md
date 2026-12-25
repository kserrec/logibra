# Step 43.2 · One further series with larger batches

Registered after the [original costs](lazy/cost.jsonl) and before any
additional measurements. Original SHA-256
`03c820420450358bf0380c51dd20deb404152a0f87b8d5b1db3a54a0d93db97b`.

The original decision stands. Width 12 had 14.67% calibration noise
on checked ask wall time. At width 14, one order flagged higher CPU
and process duration. Tight width six flagged process duration in one
order. At tight width eight, both wall medians rose under noisy
calibration. Recheck both primary targets and those three controls.

Use the same builds, inputs, warm-up, timers, memory measurements,
limits, calibration, order reversal, decision rule and full stage
checks as the [protocol](lazy-protocol.md). Raise batch sizes only.
Target about a quarter second of parent ask time per launch on the
width series. Allow for the separate verification stages at tight
width six. No other cases, changes to affinity, capacity studies or
further attempts. Keep both recordings separate even if they disagree.

| Case | New batch | Prediction |
|---|---:|---|
| width-12 | 24 | Faster and less allocation |
| width-13 | 12 | Faster and less allocation |
| width-14 | 8 | Same refusal, extra allocation, possible slowdown |
| tight-width-6 | 6 | No prefix, same allocation, no expected benefit |
| tight-width-8 | 8 | Miss, extra allocation, same refusal |

Use the same 10% noise veto on each metric including process time.
A flag in either larger-batch order stays open. Report earlier flags
even without repetition. This follow-up can provide supporting
evidence on the tested cases only. It cannot turn an inconclusive
original series into a pass or override the project identity check.
