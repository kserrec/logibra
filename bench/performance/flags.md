# Step 43.9 · Occurrence tracking in relevance proofs

[Protocol](flags-protocol.md) · [Prototype](flags_compact.ml)
· [Builds](flags_builds.py) · [Collector](flags_trial.py)
· [Reader](flags_report.py) · [Log](../../LOG.md#step-439)

**Keep the release solver.** The candidate saved 100,096 bytes per
analysis at four copies and 164,736 at eight. The same absolute
savings apply to verification and serialized replay, but the share
during replay falls to 2.13% and 1.63%. Every paired analysis on
these targets ran faster. Calibration noise exceeded the registered
ceiling even after increasing the batch size. The compiler identity
also changed, independently blocking integration.

## What changes inside one proof?

A [focused proof](../../docs/relevance.md#which-proofs-count) records
the two literal occurrences that close each branch. A repeated premise
occupies its own position. One proof has to use all the required
occurrences to establish relevance. Combining uses from different
proofs would change that question.

[Relevance.classify](../../lib/tfl/relevance.ml) collects used flags
both when generating a proof and when checking it. The prototype
allocates a fresh byte array the length of the required list, at
most 65 bytes of payload. Slot zero is the conclusion. Slots 1 to
64 belong to the corresponding premises when present. Mark both
ends of every tip and track whether any premise participated.
Walk the original list to produce missing indices and used flags
in their original order. Preserve the original construction order
of all defects and all charges.

The checker reconstructs the active path from the original facts and
splits before marking any slots. Only validated origins reach the
array. The candidate never indexes a supplied list of claimed flags
and never reuses the generator's marks. Proof generation and checking
share the classification code. Serialized verification repeats the
full search to check coverage and usage. Independent path enumeration
in this trial supplies an additional check on the fixed inputs.

## Correctness and limits

The [31 named requests](flags_cases.py) include all six relevance
controls from [43.4](profiles.md). The [archive](flags/check.jsonl)
preserves results and per-proof costs. Five builds agreed on each
response, compiled against the same public interface and passed the
process and 53 frozen-record checks. Parent and candidate each passed
the 18 [relevance tests](../../test/test_relevance.ml) and 79 evidence
tests.

* The Python enumerator builds a graph on signed literals, retaining
  parallel edges for separate premise positions. It visits each seed
  at its own witness or at the common statement valuation, with
  earlier path clashes taking precedence over further steps. It
  computes missing indices, defects, first uses and judgments directly.
  All 1,475 returned proofs across requests agreed in order, including
  which side of each split closed. The oracle covers the fixed flat
  spellings in this trial. It is neither a general parser nor a proof
  of completeness outside this proof family.
* The three premises in `first` include two interchangeable
  occurrences in a two-step argument. Premise three is unknown
  after one proof and first used in proof two. With limits 3, 4 and 5
  the report is partial, complete and complete, respectively. The
  separate unused premise remains unused on exhaustion. A different
  partial report already establishes relevance at proof two.
* Eight copies of the three-premise chain give 1,024 paths. The default
  prefix of 256 leaves relevance unresolved. A limit of 1,024 gives
  complete coverage and an irrelevant judgment at 1,566,909 work
  units. The 64-premise chain has 65 flags and two valid proofs.
  Limits 0 and 1,025 and a 65th premise give resource refusals.
  The branching search stops at 8,000,000 work units. Mixed labels
  stay outside the fragment. Two separate witnesses supply a
  countermodel to the attempted combination of particulars.
* The [native controls](flags_checks.ml) on both observer builds
  test every returned proof alone. Binary search finds its first
  successful work allowance.
  That equals preparation plus the proof's own path and classification
  charges. The controls try one unit, one below, at and one above
  that threshold, plus the corresponding full-report boundaries. Six valid
  alternatives outside partial prefixes passed standalone verification.
  The checker rejected 593 altered proofs across cases, including
  changed arms, omitted flags, forged origins and reordered defects.
* All 26 records survived cross-replay and byte-exact re-export.
  Changed external proof limits and goals and 215 serialized mutations
  were rejected. The clients recovered after refusals. The
  [observers](flags_trace.ml) compared the entire ordered sequence
  of stages, opposition tests, debits and remaining work across the
  two variants, and across analysis, checking and replay where
  applicable. The archive keeps stream lengths, digests and counters.
  Direct comparison of those events requires recollection.

## Where the saving occurs

Each of the three steps can use any of the *n* copies of its premise.
That gives 2*n*³ paths, including the reverse direction.
Path units cover validation of the
returned paths. Classify units count one fresh classification per
checked proof. Analysis also pays for classification during generation.

| Case | Returned | Available | Oppositions | Path units | Classify units | Ask units | Record B |
|---|---:|---:|---:|---:|---:|---:|---:|
| copies-1 | 2 | 2 | 20 | 280 | 384 | 3,025 | 2,334 |
| copies-2 | 16 | 16 | 160 | 2,528 | 3,840 | 16,521 | 8,608 |
| copies-4 | 128 | 128 | 1,280 | 24,832 | 43,008 | 142,741 | 55,037 |
| copies-8 | 256 | 1,024 | 2,560 | 61,696 | 135,168 | 391,219 | 118,903 |

### Coarse measurements inside the checker

The [24 diagnostic runs](flags/split.jsonl) use [one clock span](flags_split.ml)
over 16,384 proofs for each stage, with the context and proof list
already available. The figures are medians of three runs per observer,
normalized per traversal of the full returned list. Each pair of
columns shows the parent then the compact version. Blank traverses
the list with a new work budget. Path validates the closures.
Classify recomputes flags and defects and compares the result.
Replay here combines those two operations on the existing proofs.

Allocated bytes include the blank traversal and measurement overhead.

| Case | Blank | Compact | Path | Compact | Classify | Compact | Replay | Compact |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| copies-1 | 80.0 | 80.0 | 2,800.0 | 2,800.0 | 2,208.0 | 1,360.0 | 4,928.0 | 4,080.0 |
| copies-2 | 80.1 | 80.1 | 21,840.1 | 21,840.1 | 20,240.1 | 13,776.1 | 42,000.1 | 35,536.1 |
| copies-4 | 80.8 | 80.8 | 174,160.8 | 174,160.8 | 209,872.8 | 159,824.8 | 383,952.8 | 333,904.8 |
| copies-8 | 81.5 | 81.5 | 348,241.5 | 348,241.5 | 602,641.5 | 520,273.5 | 950,801.5 | 868,433.5 |

CPU milliseconds use the same denominators. These diagnostics use a
fixed stage order and have no paired timing decision.

| Case | Blank | Compact | Path | Compact | Classify | Compact | Replay | Compact |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| copies-1 | 0.00006 | 0.00007 | 0.00446 | 0.00491 | 0.00340 | 0.00195 | 0.00722 | 0.00662 |
| copies-2 | 0.00013 | 0.00013 | 0.04737 | 0.04853 | 0.03796 | 0.02163 | 0.07749 | 0.07955 |
| copies-4 | 0.00091 | 0.00084 | 0.57053 | 0.52685 | 0.50422 | 0.23671 | 0.97881 | 0.82224 |
| copies-8 | 0.00153 | 0.00244 | 1.40198 | 1.34664 | 1.49084 | 0.51078 | 2.68892 | 1.86895 |

At four and eight copies, the blank cost less than 0.8% of CPU
and 0.06% of allocation for each nonempty stage. At one copy the
compact classification blank reached 5.88% of allocation. Treat that
small span cautiously. Path allocation matched in every row.
Classification saved 50,048 and 82,368 bytes on the two primary
lists. The full analysis saved twice those amounts, consistent with
one classification during generation and another during checking.

## Whole operations

The [uninstrumented client](profiles_probe.ml) measures analysis,
checking, export and request-bound serialized replay separately.
Checking a complete report includes rerunning search, even for a
partial proof prefix. Export starts from checked evidence. Replay
also decodes the supplied record. These costs differ from the
internal proof-list measurements above.

The [first 648 launches](flags/cost.jsonl) covered nine cases.
Each stage warms up once. Both starting orders contain nine
alternating fresh-process pairs each. The tables show median wall
milliseconds per operation. Noise is the larger eighth-smallest
absolute relative paired deviation for 39.1 against the parent.
Above 10% the decision is inconclusive. A gain needs a paired median
reduction above both noise and 5%, and at least eight improvements
in each order.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| copies-4 | ask | 1.9357 | 1.3487 | 1.7116 | 1.3268 | 40.70% | inconclusive |
| copies-4 | check | 2.1972 | 1.8915 | 2.0807 | 1.7618 | 39.14% | inconclusive |
| copies-4 | replay | 5.4927 | 4.7603 | 5.1104 | 4.2616 | 32.46% | inconclusive |
| copies-8 | ask | 4.8374 | 3.3300 | 4.5125 | 3.3822 | 25.31% | inconclusive |
| copies-8 | check | 6.1750 | 4.5904 | 5.7206 | 4.6224 | 32.94% | inconclusive |
| copies-8 | replay | 11.9096 | 10.9628 | 12.0032 | 10.0119 | 24.97% | inconclusive |

All six primary wall comparisons exceeded the noise ceiling.
The [144-launch repeat](flags/repeat.jsonl) used the same builds
with 32 calls per stage at four copies and 16 at eight.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| copies-4 | ask | 1.7224 | 1.3807 | 1.7625 | 1.3145 | 17.11% | inconclusive |
| copies-4 | check | 2.1530 | 1.8451 | 2.1161 | 1.6532 | 13.68% | inconclusive |
| copies-4 | replay | 4.9709 | 4.5214 | 4.6645 | 4.3753 | 13.83% | inconclusive |
| copies-8 | ask | 4.9573 | 3.6986 | 4.8129 | 3.3876 | 25.95% | inconclusive |
| copies-8 | check | 6.0285 | 5.0940 | 5.7432 | 4.5894 | 18.11% | inconclusive |
| copies-8 | replay | 11.0418 | 10.5656 | 11.4626 | 10.6871 | 12.45% | inconclusive |

All six remained inconclusive. Neither run had a calibrated
regression alert. The first order of the repeat gave these CPU
and allocation medians per operation.

| Case | Operation | Parent CPU ms | Candidate CPU ms | Parent allocated B | Candidate allocated B |
|---|---:|---:|---:|---:|---:|
| copies-4 | ask | 1.7180 | 1.3711 | 715,636 | 615,540 |
| copies-4 | check | 2.1193 | 1.8324 | 811,524 | 711,428 |
| copies-4 | export | 0.6976 | 0.7227 | 199,444 | 199,444 |
| copies-4 | replay | 4.9304 | 4.4808 | 4,695,988 | 4,595,892 |
| copies-8 | ask | 4.9076 | 3.6969 | 1,772,448 | 1,607,712 |
| copies-8 | check | 6.0014 | 5.0934 | 2,007,184 | 1,842,448 |
| copies-8 | export | 1.8439 | 1.9788 | 461,608 | 461,608 |
| copies-8 | replay | 10.9268 | 10.5642 | 10,099,512 | 9,934,776 |

The next table gives paired median changes from the first series.
The allocation columns agreed across the two starting orders.
Positive means higher cost. The mixed-language refusal provides
no evidence stages.

| Case | Result | Ask wall 1 | Ask wall 2 | Ask B | Check B | Export B | Replay B |
|---|---:|---:|---:|---:|---:|---:|---:|
| copies-1 | relevant, complete | -0.35% | -6.19% | -6.66% | -4.32% | +0.00% | -1.22% |
| copies-2 | irrelevant, complete | -23.04% | -16.07% | -13.01% | -10.28% | +0.00% | -1.96% |
| copies-4 | irrelevant, complete | -29.69% | -22.70% | -13.99% | -12.33% | +0.00% | -2.13% |
| copies-8 | unresolved, partial | -31.99% | -24.93% | -9.29% | -8.21% | +0.00% | -1.63% |
| first | unresolved, partial | +15.08% | -4.36% | -3.00% | -1.74% | +0.00% | -0.55% |
| labels | outside_fragment | +2.53% | -2.59% | +0.00% | — | — | — |
| unused | irrelevant, complete | +7.32% | -5.01% | -4.21% | -2.64% | +0.00% | -0.76% |
| separate | countermodel, complete | -12.70% | +9.07% | +0.00% | +0.00% | +0.00% | +0.00% |
| long | relevant, complete | -2.28% | +9.15% | -19.52% | -14.11% | +0.00% | -4.25% |

Some adverse times were substantial. The one-proof prefix took
15.08% longer for analysis in one order. Export at two copies rose
about 29% in one order. Both comparisons were inconclusive.
The ordinary client's pre-collection heap snapshot at four copies
rose 5.31% in both orders. In the [81 warmed heap probes](flags/live.jsonl)
the three builds held identical additional words on each case after
full collection. The deltas were 9,778 words at four copies and
28,522 at eight. All released deltas returned to zero. Median
resident peaks at eight on the repeat rose from 16,304 KiB to
16,360 and 16,392 KiB in the two orders. There is no demonstrated
retention improvement.

The example project fingerprint changed from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:b990f5543a07043ccba0fa0dcb1ac20005b693b0e83e63385688e391eee6616b`.
The builds rejected one another's approval with `different_build`.
Accepting accurate compiler-specific identities while preserving
the encoding and stale-approval rejection would address only the
identity requirement. Timing and replay still fall short of the
registered criteria.

## Reproduction

From the repository root, validate the archive and print the
machine-readable summary with the Python standard library.

```sh
python3 -IB bench/performance/test_flags.py
python3 -IB bench/performance/flags_report.py bench/performance/flags
```

For a fresh recording use the [locked Linux setup](README.md)
with full Git history including 39.1 and
`b4f5e9c685c956a0843bb8eeb79e212c447cd21f`. Choose a new directory.
The collector rebuilds five exports and applies the registered
repeat condition. Timings and load will vary.

```sh
opam exec -- python3 -IB bench/performance/flags_trial.py /tmp/logibra-43-flags
```

The [offline checks](test_flags.py) cover classification, charges,
cutoffs and altered records. The reader pins the deterministic
results and archived recordings, and checks source, schedule,
request, answer and executable roles. The digests assume a trusted
checkout.
