# Term Logibra Phase 43 follow-up protocol

Review Steps 43.1–11 through `1f13e2b1a921927698be2642c4085782d1a62ee9`.
Keep all prior protocols, decisions and raw observations. No retiming
or release changes. Use the [compatibility rules](README.md). Reuse
the 43.11 long checks only if the tested sources still match. Repeat
the Phase 43 offline tests and run the wider performance suite.

## Private builds on the same inputs

Build separate locked exports for 39.1, 43.11 and each of the eight
uninstrumented prototypes on its own historical parent. Use the
original public limits. Exclude observers, forced collisions and the
higher private capacity. Require original project fingerprints,
approval handling, process controls and 53 frozen records on each.
Apply the same 600 s per build invocation, 12 s and 768 MiB per
probe. Allow 900 s per pass. Retain any failure and stop on drift.

Run three passes of both [43.11 sets](phase43.md) plus a third
72-question set. Use the same generator and independent checks
with seed 8341583716092608585, the first eight bytes of SHA-256
of ASCII `logibra-review-43` and the full review commit above,
big endian. The ordered input and prediction tuples have SHA-256
`8ef73b0db94a034e760079a8c8425eacfaa2f5ec8db58735e296f93933f6b0a0`.
No filtering. Expect 216 distinct requests, the same outcome
counts per set, and exact response bytes across all ten builds.
Compare against the earlier outputs when available. Check each
reference result against its prediction, then replay its evidence
against the requested input in each other build. Require rejection
of a different request. Include the numerical work boundaries
and damaged proof controls. Record input, result and executable
hashes, environment, pass duration and raw results for the new
questions. This finite comparison cannot prove general equivalence.

## Measurement and test review

Independently regroup original pairs by build, workload, series
and index. Recompute available per-stage decisions in both orders
for all eight comparisons including repeats. Separate wider
capacity. Expect original decisions and adverse cases to stand.
Check the two profiling studies against raw observations. Exercise
stopped, mismatched and inconsistent records and run isolated test
mutations. Compare pre- and post-review reports, repeat from a clean
export and obtain fresh independent review. Keep any corrections
separate from the historical measurement code.
