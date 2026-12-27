# Term Logibra · The cost of checking one order

Step 45.17 · [Registration](timing-protocol.md) · [Rule](protocol.md#timing-and-decision-rule)
· [Machine-readable results](timing_run/summary.json)

**Keep the indexed Python reviewer alongside GoRules ZEN for these
policies.** Both reviewers had already checked every assigned order in
[the two reserved sets](reserved.md). Substituting Logibra supplied
an additional explicit proof. It recovered no extra complete reviews,
and every paired round took longer. A separate requirement for that
proof could change the decision. This study did not measure demand for it.

## Paired results

The sample contains 48 orders. For each version pair the selection
uses the lowest mask for neither sign, support alone, opposition alone
and both signs on the original. There are eight orders per family per
set, repeated over nine rounds. The first method alternates. Each method
also runs against itself. All 5,184 measured calls and 2,592 excluded
warm-ups completed and checked, with zero discrepancies or timeouts.
There were no incomplete pairs. Both workflows had already achieved
128/128 correct complete reviews per family on each set and passed
the [evidence controls](hybrid.md).

Each time below is the median of nine **eight-order totals** in seconds.
P denotes ZEN with Python and L denotes ZEN with Logibra. Calculate
extra time as `(L − P) / P` within each round, then take the median of
the nine percentages. It can differ from a ratio of column medians.
Each margin is the largest of 5% and the eighth smallest absolute
relative difference for each method paired with itself.

| Set | Family | Cold P | Cold L | Extra | Cold margin | Warm P | Warm L | Extra | Warm margin |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Held-out | Dispatch | 4.768 | 5.596 | 15.7% | 5% | 0.691 | 1.366 | 102.1% | 12.0% |
| Held-out | Replenishment | 4.837 | 5.640 | 19.5% | 5% | 0.767 | 1.458 | 90.2% | 11.4% |
| Held-out | Discount | 4.673 | 5.316 | 15.9% | 5% | 0.565 | 1.183 | 113.3% | 11.4% |
| Confirmation | Dispatch | 4.849 | 5.791 | 17.7% | 5% | 0.713 | 1.411 | 99.7% | 8.4% |
| Confirmation | Replenishment | 4.931 | 5.823 | 18.5% | 5% | 0.768 | 1.547 | 96.0% | 9.0% |
| Confirmation | Discount | 4.754 | 5.552 | 16.3% | 5% | 0.603 | 1.269 | 106.8% | 9.0% |

Logibra won **0/9 cold and 0/9 warm rounds in each row**. The rule
requires at least eight cold wins and a reduction above the margin.
The warm penalty also exceeded the calibrated margin in every row.
That explicitly withholds the registered timing verdict for all three
families. There is no qualifying case for switching. These are results
for the tested workflows on one busy machine. Neither the percentage
nor the absolute latency is a forecast for a deployed service.

## Where the time went

Ranges below span the six family-by-set medians in milliseconds for
**one order with both versions**. Each median uses 72 calls per method
in the cross-method lane. The [summary](timing_run/summary.json) includes
per-round totals, control differences and nearest-rank minimum, median,
95th percentile and maximum for each phase. Warm 95th percentiles
ranged from 105 to 125 ms for Python and 188 to 263 ms for Logibra.

| Wall time in milliseconds | Cold P | Cold L | Warm P | Warm L |
|---|---:|---:|---:|---:|
| Whole checked review | 579–612 | 663–726 | 69–94 | 148–183 |
| Python processes to ready | 392–404 | 392–407 | reused | reused |
| Prepare source versions | 70–75 | 75–84 | reused | reused |
| Execute ZEN and restore row IDs | 11–15 | 11–19 | 8–13 | 9–13 |
| Pack and round-trip trace | 7–11 | 7–11 | 7–11 | 7–11 |
| Translate prepared request | — | 0.79–0.85 | — | 0.76–0.81 |
| Derive and project rows | 0.29–0.42 | 33–39 | 0.26–0.37 | 30–36 |
| Reconstruct minimal reasons | 0.19–0.41 | 0.22–0.46 | 0.14–0.38 | 0.18–0.42 |
| Evaluate and minimize edits | 11–14 | 7–11 | 7–11 | 7–11 |
| Serialize completed review | 1.5–2.6 | 3.3–4.8 | 1.4–2.7 | 3.3–4.7 |
| Restore serialized records | 1.3–2.2 | 5.8–7.7 | 1.2–2.2 | 3.4–4.5 |
| Rebuild source grid in checker | 30–32 | 32–33 | 30–32 | 29–30 |
| Check trace | 13–19 | 14–18 | 10–14 | 10–14 |
| Check claims and indexed manifest where applicable | 1.7–1.8 | 0.8 | 1.7–1.8 | 0.7–0.8 |
| Check translation and proof | — | 19–24 | — | 19–24 |
| Replay against expected request | — | 23–26 | — | 21–25 |

The median warm gap per order, computed from paired totals, ranged
from **78 to 94 ms** just to reach parity. The native driver always
compiles, asks, checks and exports. Its warm CPU medians for these
operations were 3.3–4.4, 6.6–9.8, 12.8–15.5 and 2.6–3.1 ms respectively.
Eliminating ask time alone would leave substantial costs. Before any
speed work, establish whether a reviewer actually needs the additional
proof. If they do, measure translation, proof verification and replay
together. Dropping a check would change the obligation.

Cold median exported bytes ranged from 37,588 to 83,588 for Python
and 185,859 to 246,475 for Logibra, including a median 126,526 to
138,948 native bytes before JSON escaping. The source pair alone
occupied 235,331 to 244,816 canonical bytes, held separately. Maximum
observed resident memory for any one process, including calibration
and warm-up, was 30,084 KiB for Python and 30,552 KiB for Logibra.
The latter starts two additional native processes. Each successful
native call used at most 794,489 of 8,000,000 work units on these sets.
Work is specific to Logibra.

## A long dependency chain reaches a different limit

The order has a Start report and lacks Director and Hold.
Adding Director as a requirement on the final positive rule changes
support alone to neither. The original action can be reversed by
withdrawing Start or adding Hold. The revision needs Director to
restore permission. The source executions agreed at every size.
All completed reviews recovered the expected rows, reasons and edits.

Each cell below is one cold request in milliseconds, including both
versions. Direct methods exclude ZEN tracing. The two minimal columns
return rows, signs and action without explanations or external checks.
Compare only like obligations. There are no repeated-round verdicts
for these diagnostic sizes.

| Growth | Rules | Minimal Python | Minimal ZEN | Direct Python | Direct Logibra | ZEN + Python | ZEN + Logibra |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chain | 25 | 188 | 254 | 430 | 451 | 502 | 493 |
| Chain | 50 | 205 | 227 | 436 | 544 | 553 | 706 |
| Chain | 100 | 212 | 256 | 458 | 734 | 827 | 1,150 |
| Chain | 200 | 270 | 300 | 637 | work refusal | 1,730 | work refusal |
| Chain | 400 | 273 | 401 | 725 | work refusal | 5,185 | work refusal |
| Unrelated | 25 | 171 | 212 | 391 | 518 | 442 | 435 |
| Unrelated | 50 | 174 | 256 | 424 | 507 | 434 | 470 |
| Unrelated | 100 | 186 | 227 | 460 | 560 | 481 | 500 |
| Unrelated | 200 | 201 | 239 | 419 | 674 | 496 | 723 |
| Unrelated | 400 | 210 | 240 | 528 | 788 | 529 | 889 |

* **Work.** Each Logibra path completed 8/10 cold requests. Both
  reached the work cap during the first ask at 200 and 400 chain
  rules. Each other method completed 10/10. All four stops and eight
  dependent unattempted calls remain recorded. No timeouts. Original
  chain calls used 376,747, 1,371,297 and 5,235,397 units at 25, 50 and
  100 rules. The edited 100-rule call used 5,258,298. The limit is
  per version. Even at 400 unrelated-series rules the original used
  1,991,683. These points establish sensitivity to shape. They do
  not identify an exact cutoff or an asymptotic bound.
* **Tracing.** At 400 chain rules ZEN with Python spent 2.293 s
  packing and round-tripping the trace and 1.887 s checking it, out
  of 5.185 s cold. ZEN execution and row restoration
  together took 0.195 s. Warm total was 5.383 s. The frozen
  trace code expands earlier handoffs at each later table. Its packed
  size alone hides the work of checking these copies. At 400 rules with
  a short chain the hybrid took 0.529 s cold and 0.060 s warm.
* **Single-rule change.** The revised source gets a fresh build in
  each cold pair. At 100 chain rules the revised side took 123.4 ms
  to prepare and produce and 81.3 ms to check with ZEN and Python.
  ZEN with Logibra took 154.4 and 134.5 ms. These component clocks
  exclude shared process startup and pair-wide serialization. Both
  sides are retained for warm repeats. This measures full rebuild
  cost and gives no estimate for an incremental update API.

The diagnostic predictions held for the completed measurements.
For instance, cold preparation for ZEN with Python grew from 14 to
157 ms in the chain series and 6 to 52 ms with unrelated rows. At
400 rules its exported review was 298,385 bytes for the chain
and 34,725 bytes for the short chain. The corresponding Logibra
comparison at that size remains incomplete.

The [earlier batch costs](reserved.md#what-changed-underneath-a-correct-decision)
remain separate. Across 384 held-out reviews ZEN with Python took
13.679 s, substitution 27.716 s and adding both reviewers 32.147 s.
For [discovery](reserved.md#discovery-without-a-supplied-failing-order)
Python and Z3 settled all 64 bounded contracts. Logibra timed out in
checking on every contract. No failed run supplies a faster comparable
answer here.

## What was timed

Each order has two versions. Each fresh hybrid producer receives the
source pair, domain, method and mask. It executes ZEN on both originals
and checks the signed rows against its derivation. The indexed path
serializes eligible rule bodies. The Logibra path serializes the mapping
and proof. Both include trace, fired rows, both signs, action, minimal
reasons and edits. A second process receives the assignment independently.
It reconstructs the policy from its cells, evaluates all 64 masks per
version, checks the trace, translation and complete receipt, and checks
native proof dependencies and expected-request replay where required.

The original [45.16 implementation](reserved_run/freeze.txt) amortized
the edit search over an already requested 64-order batch. A single order
has no such table. Here both workflows build a Python index and freshly
evaluate the other 31 permitted destinations per version. Logibra
replaces only derivation on the requested order. This measures a
reviewer that still depends on Python. It cannot establish the cost of
an all-native implementation. Source and proof checks use separate
Python logic. Expected-request replay uses the Logibra engine again.
See [trust boundaries](hybrid.md#who-checks-what).

Each cold call starts the clocks with the input serialized, before
creating processes. Each warm call follows one excluded warm-up in
those processes. Compiled decisions and source indexes may persist.
The checker rebuilds the reference states every time. No final answers
are reused. The controller stops at the returned result, before teardown,
factoring for storage and grading. Native CPU times occur inside wall
times. Phase medians need not sum to the median total. Process startup
includes interpreter and module loading up to the ready signal.
Later setup includes reading the request and loading ZEN. A cold process
can use warm operating-system file caches. Memory is a per-process
high-water mark at response time, including earlier calls for repeats.

## Records and limits

The [timer](collect_timing.py) at `5eaf434` ran the
[registered schedule](timing-protocol.md) in one pass with
[recorded versions, limits, load and file digests](timing_run/environment.json).
The longest method charge was 688.3 s of 1,800 s on confirmation.
The longest individual final review took 1.138 s of 12 s. Raw inputs,
measurements and artifacts were committed at `f967a26` before grading.
The [held-out](timing_run/heldout/attempts.jsonl),
[confirmation](timing_run/confirmation/attempts.jsonl) and
[scale](timing_run/public/attempts.jsonl) directories each include
the original inputs. Every line of attempts records one member in
actual running order, with calls in order cold, warm-up, warm.
Each request fingerprint covers the serialized triple of input, method
and mask. Each result fingerprint covers the returned JSON bytes without
the line delimiter. Repeated [artifacts](timing_run/artifacts.jsonl)
share storage by digest. Each call supplies elapsed ZEN times and
performance strings in sorted node-key order.

The [offline grader](grade_timing.py) regenerates all assignments and
orders, restores the timing fields, checks the bytes for each response,
rechecks each distinct semantic artifact against its assigned request
and reruns native replay. It compares both claims and canonical proof
bytes to the original batch records and hits to the original ZEN row
IDs. The diagnostic cases use a separate closed-form expectation.
There were 139 distinct stored payloads across 152 distinct successful
assignment and payload combinations. A minimal response can be identical
across methods or different amounts of irrelevant context.
Hashes detect changed bytes given a trusted reference. The recorded
times rely on the collector and host. They cannot be proved by replay.
These are repeated measurements on related synthetic inputs, with known
earlier outcomes. They add no independent accuracy cases. No inference
about customer demand follows.

## Reproducing the timing study

For the saved run use the repository root, Python 3.12, Dune 3.25 and
OCaml 4.14.5. The first command runs the timing tests, restores every
serialized result and compares a newly built summary byte for byte.
The second includes the earlier reviews, controls and reference checks.
Neither needs ZEN or network access.

```sh
opam exec -- dune build @bench/northstar/timing --sandbox=copy
opam exec -- dune build @bench/northstar/verify --sandbox=copy
```

A fresh collection takes much longer. Use a separate empty destination,
the same Linux x86-64 host profile and ZEN 2.1.8. Use the frozen timer
and implementations. The following commands check tracked code against
the timer commit, build both native programs and collect every row.
Installing the optional wheel requires a local cache or network access.
Stop after collection to preserve the raw run before grading.

```sh
set -e
trial=$(mktemp -d)
bin="$PWD/_build/default/bench/northstar"
ns="$PWD/bench/northstar"
revision=$(git rev-parse HEAD)
git diff --quiet 5eaf434 -- lib ':(glob)bench/northstar/*.ml' ':(glob)bench/northstar/*.py' ':(exclude)bench/northstar/grade_timing.py' ':(exclude)bench/northstar/test_timing_records.py' ':(exclude,glob)**/.env' ':(exclude,glob)**/*.env' ':(exclude,glob)**/.env.*' ':(exclude,glob)**/*.env.*'
uv venv --python 3.12 "$trial/venv"
py="$trial/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
timeout 600 opam exec -- dune build bench/northstar/support_driver.exe bench/northstar/review_replay.exe
opam exec -- "$py" -EB "$ns/collect_timing.py" "$trial/run" "$bin/support_driver.exe" "$bin/review_replay.exe"
```

Grade that new recording in the same shell. Keep the new checkout ID
and results separate. Times, load, process stops and decisions may vary.

```sh
python3 -ESB "$ns/grade_timing.py" "$trial/run" "$bin/review_replay.exe" "$revision" > "$trial/summary.json"
```
