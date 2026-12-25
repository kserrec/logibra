# Term Logibra Step 41.4 · Where evidence replay spends its time

[Protocol](replay-protocol.md) · [Raw samples](replay.jsonl) ·
[Checksum](replay.sha256) · [Checks](../../LOG.md#step-414)

**Prioritize repeated semantic work in signed enumeration.** On
people 64, verifying the decoded proof took 96.59% of replay CPU.
This included just 0.22% of replay CPU comparing the reconstructed
report with the supplied report. Faster equality offers little here.
In contrast, on conflict 128 the proof reader took 52.62% of CPU
and allocated 43,755,400 bytes per replay. The two workloads point
to different engineering tasks.

This is a cost breakdown of the existing implementation. No change
to the installed checker, format, work prices or public limits.
Both ordinary builds used identical release sources. Differences
in their three-sample timings give a sense of variability.

## What replay verifies

[Evidence.replay](../../lib/tfl/evidence.ml) first decodes the request.
When the caller supplies an expected request, the checker traverses
that value under its own limits and checks equality. Then it hashes
the canonical embedded request, compares its identifier, decodes the
proof and checks the claim. The identifier covers the request alone.
A changed proof can keep the same identifier.

The [dispatcher](../../lib/tfl/evidence_check.ml) and five delegated
checkers reconstructed the full result for 25 of the 52 frozen
operations and all ten generated proofs. Each did one final comparison
during replay and another on a separate typed check. This includes
enumerations, supplied-model evaluation, legacy traces, support,
selection, integrity, relevance and synthetic reasoning. Existence
evaluation checks its argument separately before comparing the remaining
fields. The [reader](replay_report.py) lists the precise operations.
Other verifiers can still repeat subproblems. The original signed answer
used three signed source checks without a full-result reconstruction.

All 63 records survived re-export and expected-request replay in both
directions between Step 39.1 and the immediate parent. The parent and
reference independently emitted the generated records. For frozen data
the input on each side was re-exported from the same historical fixture.
The client obtained the expected request separately from that trusted
fixture or the generator input. Both directions also passed these checks.

| Submitted evidence | With no external request | With the intended request |
|---|---|---|
| A different valid record | Accepted | Different request |
| Edited request and matching new ID with old proof | Invalid | Different request |
| Edited proof for the original request | Not separately measured | Invalid |

There were 126 substitution checks with a held request, including 24
within the same operation. The [client](replay_probe.ml) reused all
52 maintained edits, changed a premise and a proof reference on the
original, and swapped rows or claimed complete coverage on generated
records. Every negative series ended in a successful replay. The
[driver](replay_trial.py) checked canonical encoding and request IDs
independently in Python. Both sides still use the same OCaml semantics.
This demonstrates request binding and compatibility on these inputs.
It does not establish independent logical soundness.

## Where time goes

Median shares of **expected-request replay CPU**, in percent, across
three fresh diagnostic processes per record. Equality is included in
verification. Other time includes request reading, external traversal
and comparison, hashing, envelope handling and measurement overhead.
Medians are calculated separately.

| Case | Record bytes | Read proof | Verify | Of which result equality | Proof reader share of allocation |
|---|---:|---:|---:|---:|---:|
| Original | 1,573 | 28.05 | 53.29 | — | 37.41 |
| Frozen finite find | 22,218 | 69.93 | 27.07 | 8.39 | 76.00 |
| Path 2 | 3,619 | 31.58 | 54.39 | 5.12 | 47.13 |
| Path 4 | 10,864 | 17.76 | 79.48 | 6.18 | 33.52 |
| Path 8 | 38,704 | 5.35 | 94.35 | 0.50 | 13.32 |
| Cycle 8 | 58,021 | 7.85 | 91.91 | 0.78 | 17.90 |
| Dense 8 | 255,531 | 50.17 | 49.27 | 5.20 | 71.67 |
| People 32 | 226,160 | 6.22 | 93.72 | 0.47 | 10.99 |
| People 64 | 303,522 | 3.38 | 96.59 | 0.22 | 5.96 |
| Conflict 64 | 783,616 | 56.45 | 43.31 | 2.88 | 57.10 |
| Conflict 128 | 2,325,540 | 52.62 | 47.23 | 2.19 | 55.34 |
| Conflict 256 | 2,380,581 | 47.69 | 52.01 | 2.26 | 53.37 |

All directional predictions held. Verification ranged from 94.33
to 94.43% on path 8, 92.91 to 93.78% on people 32 and 96.50 to
96.72% on people 64. Proof reading ranged from 52.20 to 54.16%
on conflict 128 against 3.26 to 3.46% on people 64. Dense 8
crossed 50% between samples. Tiny records are particularly sensitive
to instrumentation. The median residual reached 25.86% of replay CPU
on legacy equivalence. No pooled speed estimate across these cases.

### Ordinary measurements

The two replay columns show **wall milliseconds**, median with minimum
and maximum in parentheses. Check and export are median CPU milliseconds
on the parent. Check starts with a typed proof from a prior decode and
includes sizing, hashing and verification. Export takes an already
checked value. Neither column is subtracted from replay.

| Case | Check | Export | 39.1 replay | Parent replay |
|---|---:|---:|---:|---:|
| Original | 0.115 | 0.018 | 0.139 (0.128–0.166) | 0.132 (0.130–0.243) |
| Path 2 | 0.328 | 0.040 | 0.204 (0.203–0.269) | 0.229 (0.223–0.493) |
| Path 4 | 1.122 | 0.100 | 1.639 (1.292–2.330) | 1.286 (1.267–1.407) |
| Path 8 | 16.442 | 0.333 | 19.423 (18.393–20.000) | 17.260 (17.053–21.087) |
| Cycle 8 | 17.792 | 0.470 | 18.837 (18.002–18.924) | 19.262 (18.852–20.936) |
| Dense 8 | 10.980 | 3.012 | 19.231 (16.030–19.487) | 18.354 (14.927–18.451) |
| People 32 | 102.637 | 2.384 | 96.243 (95.710–99.929) | 100.216 (94.289–104.388) |
| People 64 | 257.173 | 4.270 | 255.775 (237.877–282.398) | 283.880 (276.292–286.114) |
| Conflict 64 | 21.973 | 7.465 | 30.183 (29.381–31.453) | 35.731 (34.976–44.186) |
| Conflict 128 | 63.981 | 25.509 | 122.806 (99.149–126.256) | 105.462 (94.307–122.044) |
| Conflict 256 | 71.693 | 21.734 | 103.180 (99.822–116.325) | 110.192 (95.833–119.705) |

The reader reports every operation in minimum, median, maximum order.
Across the 52 operations the median of parent replay CPU medians was
0.088 ms. Median allocated bytes matched exactly between ordinary
builds for each stage and case. No median process peak increase
exceeded 5%. On people 64 the parent replay allocated 111,989,336
bytes per call with 53 minor and one major collection at the median.
Median process peak was 12,868 KiB and live heap was 249,391 words.
On conflict 256 those values were 82,073,960 bytes, 39 minor and
one major collection, 25,316 KiB and 1,397,802 words. Peak covers
the whole client including startup and warm-up. Live words include
the process with a checked value, request and wire held across a full
collection. Neither measure isolates proof storage.

## What to try next

- **41.5.** The [counting build](replay_meter.ml) observed 97 signed
  consistency calls and 97 source checks on people 32, then 70 of
  each on partial people 64. These agree with [41.1](signed.md),
  including work spent on the first unfinished row. The counts
  include distinct obligations. Test sharing only within a new
  verification, starting with repeated base obligations. Keep the
  state outside caller-held objects given [41.3](base.md). Require
  the same charge order, context, proof and independent source
  checks. Each generated support selection reran saturation once.
- **41.6.** Proof reading allocated 43,807,152 bytes on conflict 256,
  the largest observed codec stage. Replay made 122,182 token
  substrings totaling 538,311 bytes, reversed lists totaling 26,625
  elements and traversed 94,934 proof nodes plus two request nodes
  and two more visits for the external request. The substring bytes
  alone explain little of the allocation. Profile string decoding,
  canonical re-encoding and typed reconstruction before choosing a
  change. Export copied 2,380,581 bytes from its buffer once. Writing
  the proof allocated 11,657,344 bytes. A faster final copy could
  only affect export. These counters measure selected sites, without
  counting every allocation, comparison or byte copied inside OCaml.

## Limits and reproducibility

The original proof reports 9,600 producer units. Typed checking and
replay first succeeded at 5,984 under the monotone-budget search.
The frozen signed scan needed its saved 18,144 units. People 32 used
3,649,376 units to produce a result and required the saved 8 million
allowance to verify. The eight-million cap left 22 of 64, 99 of 128
and 50 of 256 rows complete on people 64, conflict 128 and conflict
256 respectively. Path 16 exhausted work without a proof. It has
no replay measurement.

For both builds each first accepted work value and each byte length
gave refusal, success and success at minus one, exact and plus one.
The large cases use the saved allowance or selection cost and adjacent
checks. The frozen search assumes monotone acceptance and does not
enumerate every smaller budget. The separate hard-limit probes used
incorrect traversable proofs and malformed byte padding. Just above
1,000,000 visits, depth 4,096 or 16 MiB they changed from invalid to
the corresponding resource refusal. Zero work, different request and
stale identifier took precedence over reading an over-depth proof.

The generated codec, schema and evidence interface source matched
across four builds. The ordinary compiled interfaces matched. Extra
instrumentation changed private compiler and project IDs and compiled
interface digests. Project fingerprints start with `ba3643c9` on both
ordinary builds, `874209ba` for stage timing and `a0902b2e` for counts.
All foreign pins tested were refused. Measurements used Linux 6.17,
Intel i5-8350U, Python 3.12.3 and locked OCaml 4.14.5. Each ordinary
and timing sample warmed each operation, then measured 16 calls for
frozen cases or one for generated cases. A separate counting process
ran per case. Only the timing build contributes stage shares.

From the root, verify the archive and print the machine-readable report.

```sh
python3 -IB bench/performance/test_replay.py
python3 -IB bench/performance/replay_report.py bench/performance/replay.jsonl
```

For fresh measurements use Linux procfs, Git history and the locked
switch. The driver builds disposable exports, records one series
and keeps failures. Use a new path each time.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/replay_trial.py "$work/replay.jsonl"
```

The archived run used the same preparation, linking, metadata and
collection functions in stages. The [tests](test_replay.py) exercise
substitution, incomplete data, counter and cost consistency and
archive changes. A digest detects drift against a trusted reference.
An offline report cannot establish that a claimed execution occurred.
