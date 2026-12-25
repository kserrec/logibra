# Term Logibra Step 41.1 · Where signed catalog scans spend their time

[Protocol](signed-protocol.md) · [Recording](signed.jsonl) ·
[Reader](signed_report.py) · [Checks](../../LOG.md#step-411)

**Use the conflicting catalog to test shared preparation in 41.2.**
With 64 names, compiling signed premises and making reservations
accounted for 73.33% of scan CPU on a globally inconsistent program.
The same operations took 1.32% on the alternating, consistent program.
There, checking the same base and its evidence repeatedly accounted
for 39.02%. Keep assumption-dependent search and verification separate.
These are measured shares in a diagnostic build. No optimization or
speedup was tested.

## What a scan does

[Signed.find](../../lib/tfl/runtime.ml) prepares the premises and
reserves output for the whole ordered catalog, including any unchecked
suffix. A base consistency search and its replay must finish before
any report is available. For each attempted name, the runtime constructs
the ground claim and calls the same `Signed.ask` available to a caller,
with the remaining allowance. This prepares the premises again.

On a consistent base the [decision procedure](../../lib/tfl/answer_policy.ml)
checks the base, searches under the denial of the claim (the positive
test), then under the claim (the negative test). It [checks the
evidence](../../lib/tfl/signed_replay.ml) in the same order. A closed
base ends the decision with conflict before either polarity search.
An incomplete final candidate earns no row.

A full round trip solves once, checks the proposed result, exports
the record and replays it against the expected request. The
[enumeration verifier](../../lib/tfl/evidence_check.ml) performs
another complete scan at both check and replay. The instrumented client
compared the order, charges, counts and measured structures across
all three scans on every case. Export entered none of these operations.
This is deterministic re-execution by Logibra. The fresh ground checks
test the enumeration independently of its loop but share its solver.

### Counts per scan

Entries include the final attempted operation if the budget runs out.
Preparation counts calls to `Signed_terms.compile`. Source counts
reservations for occurrences and vocabulary. Each scan also made one
catalog reservation. Replay columns count source-level checks of the
base, positive and negative evidence respectively.

| Case | Finished | Prepare | Source | Ground | Base | Positive | Negative | Replay B / + / − | Work stopped in |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| People 32 | 32 | 33 | 33 | 32 | 33 | 32 | 32 | 33 / 32 / 32 | Complete |
| People 64 | 22 | 24 | 24 | 23 | 24 | 23 | 23 | 24 / 23 / 23 | Negative replay |
| People 128 | 6 | 8 | 8 | 7 | 8 | 7 | 6 | 7 / 6 / 6 | Positive search |
| Conflict 64 | 64 | 65 | 65 | 64 | 65 | 0 | 0 | 65 / 0 / 0 | Complete |
| Conflict 128 | 99 | 101 | 101 | 100 | 100 | 0 | 0 | 100 / 0 / 0 | Source reservation |
| Conflict 256 | 50 | 52 | 51 | 51 | 51 | 0 | 0 | 51 / 0 / 0 | Signed compilation |

On people 64, the first 22 rows fit at 7,623,084 units. The next
ground check alone cost 382,375, more than the 376,916 left even
before constructing the claim. Both builds retained the 42 unverified
names in source order. The total work was exactly 8,000,000.

The output reports shared their input occurrence list with the base
by physical identity. Every completed row had a different vocabulary
list from the base. On people 32 the scan constructed 1,122 vocabulary
list cells, 3,104 owner records, 3,395 fixed-name array slots and
3,298 requirement slots. The same counts were 1,584, 4,480, 4,690
and 4,620 on people 64. The alias case also rebuilt five list cells
while joining owners. These are selected structures counted at their
construction sites. The counters do not count deep copies of the
terms, measure all allocations or establish that the objects survived.

## Measured CPU and logical charges

Median shares over three separately instrumented processes per case.
Preparation covers signed compilation and the two kinds of reservation.
The base and polarity columns each include their associated source
replay. The last column counts preparation's share of **charged work**.
Ground claim construction, fixed fee calls and uninstrumented runtime
work lie outside the three CPU columns. Medians are taken separately.

| Case | Preparation CPU | Base CPU | Both polarities CPU | Preparation work |
|---|---:|---:|---:|---:|
| People 32 | 2.39% | 36.55% | 59.04% | 17.22% |
| People 64 | 1.32% | 39.02% | 59.19% | 11.33% |
| People 128 | 0.82% | 42.19% | 56.78% | 8.10% |
| Conflict 64 | 73.33% | 18.43% | 0% | 88.99% |
| Conflict 128 | 79.86% | 15.88% | 0% | 92.82% |
| Conflict 256 | 81.95% | 15.78% | 0% | 94.96% |

All three predictions held. Searches plus source replay took 95.64%
and 98.21% of scan CPU on people 32 and 64. Replay alone accounted
for 52.11% and 55.70%, respectively. On conflict 64, signed premise
compilation alone took 70.18% of CPU. Preparation accounted for
66.58% of measured allocation there and 2.55% on people 64.

These measurements include timer and counter overhead. The
[measurement sites](signed_scan.py) are disjoint. The
[meter](signed_meter.ml) uses the process CPU clock, a monotonic
elapsed clock, allocated bytes and the actual budget balance at
each site. Residuals include parsing, validation, assembling reports,
control flow and measurement overhead. Small cases are correctness
controls. The elapsed time of an instrumented stage cannot predict
the gain from removing it. In particular a shared preparation would
still have to pay the same charges in the same order.

## Uninstrumented results

The table shows release-build medians at the immediate parent.
Times are milliseconds per warmed call. Full includes compilation,
solve, checking, export and expected-request replay. Allocation is
in decimal MB for that full call. The [offline report](signed_report.py)
also gives both builds' ranges and medians by stage. The four partial
results include checked proofs for the completed prefix.

| Case | Rows | Work | Proof bytes | Solve ms | Full ms | Full CPU ms | Full MB |
|---|---:|---:|---:|---:|---:|---:|---:|
| People 32 | 32 | 3,649,376 | 226,160 | 109.75 | 324.45 | 324.40 | 132.02 |
| People 64 | 22 | 8,000,000 | 303,522 | 406.29 | 1,361.35 | 1,359.93 | 326.58 |
| People 128 | 6 | 8,000,000 | 199,349 | 374.96 | 1,079.33 | 1,075.98 | 350.81 |
| Conflict 64 | 64 | 2,742,801 | 783,616 | 12.41 | 73.91 | 73.91 | 58.39 |
| Conflict 128 | 99 | 8,000,000 | 2,325,540 | 43.70 | 230.37 | 230.38 | 177.51 |
| Conflict 256 | 50 | 8,000,000 | 2,380,581 | 48.41 | 251.34 | 251.25 | 186.61 |

There were four pairs per case, eight on people 64. Full elapsed
there ranged from 832.89 to 1,822.58 ms on the parent. The same
release sources were compiled twice. These variable local timings
are descriptive only. No median peak or allocation difference between
the two builds exceeded 5% on a case.

### Balanced launch locations

The [earlier alert](phase40-review.md#relocating-the-same-executable)
compared two different private joins. This control uses the same
shipping sources on both sides. At each root length the probes ran
in both orders with unchanged bytes per build. Peaks below are the
two observations in KiB. Live words were read after collection.

| Root bytes | 39.1 peaks | Parent peaks | Live words on both | Major / minor collections during full |
|---:|---|---|---:|---|
| 24 | 13,652 / 13,652 | 13,652 / 13,820 | 103,426 | 4 / 157 |
| 33 | 14,400 / 14,008 | 14,336 / 14,392 | 103,432 | 3 / 156 |
| 128 | 14,336 / 14,324 | 14,332 / 14,176 | 103,443 | 4 / 157 |
| 256 | 13,688 / 13,628 | 13,696 / 13,640 | 103,455 | 4 / 157 |

Each full call allocated 326,575,920 bytes. Overall peak medians
were 13,848 and 13,998 KiB. The live count changed with location
even within one executable. The process peak covers more than a
single stage. These observations support balancing locations and
keeping the prior alert open. They cannot identify the source of
the earlier difference.

## Coverage and reproduction

The [boundary client](signed_probe.ml) used the verified standalone
consistency and ground reports, the independent reservation formula
and each name's grounding cost. At 399 thresholds across 23 cases
it checked the whole returned value at adjacent allowances. With
zero, one and the ceiling controls there were 1,312 distinct
case/allowance pairs per build. All agreed, including the base
refusal, exact limit, spent work, first mentions, proof choice,
unchecked suffix and recovery. A missing predicate was rejected
before enumeration. No model treats the catalog as a closed universe.

All 17 original scale cases matched the historical counts, work,
status and complete record lengths. The six additional controls
covered yes, no, open, aliases, global conflict and empty catalogs.
The reference and parent agreed byte for byte on the records.
All 69 instrumented observations and 192 ordinary samples agreed on
results and evidence. The builds replayed the records with an
external expected request and rejected changed requests and a work
limit of one. Offline summaries bind records to digests and recheck
the observations and thresholds. They cannot authenticate a producer
or replace fresh execution.

The strict reference `c409677` and parent `7f69ab0` retained the
project fingerprint beginning `ba3643c9`. Only the disposable
instrumented build changed that ID, to `b2c77d1b…`, and correctly
rejected the reference pin. No diagnostic hook enters the package.
The next experiment should isolate the immutable part of signed
compilation on the conflict grid. Keep the alternating cases to
detect added overhead. Measure the full check as well as the scan
and require unchanged budgets, phase ordering and proofs.

Use Python 3.12 to replay offline from the repository root.

```sh
python3 -IB bench/performance/test_signed_scan.py
python3 -IB bench/performance/signed_report.py bench/performance/signed.jsonl
```

For a new run use Linux with procfs, local Git history and the
locked OCaml 4.14.5 switch. The [driver](signed_scan.py) creates
three temporary build trees. Use a fresh path and avoid concurrent
builds. The original host was an Intel i5-8350U with Python 3.12.3
and Linux 6.17. The output file and its SHA-256 sidecar go together.
Keep any partial file if the driver stops.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/signed_scan.py "$work/catalog.jsonl"
python3 -IB bench/performance/signed_report.py "$work/catalog.jsonl"
```
