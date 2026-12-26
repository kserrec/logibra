# Step 44.3 · Integration and stress

[Protocol](integration-protocol.md) · [Plan and SQLite follow-up](integration-repeat.md)
· [Memory limits](integration-limits.md) · [Report](integration/report.json)
· [Checks](../../LOG.md#step-443)

**No new optimization qualified for the release build.** The
[40.1 baseline](baseline.md) at `c409677` and the immediate parent
`f4440d1` have identical release inputs. Changes since the reference
are performance studies, two test files, documentation and generated
graph data. There are zero retained changes to isolate. In particular
the private [compiler experiments](phase43.md), [position index](traversal.md)
and [writer](boundary.md) are absent from both exports. This is a
test of repeatability, coverage and the existing cost of doing the work.
It cannot show a speedup since Phase 40.

## Results on the two releases

Both [locked builds](integration/builds.json) passed the original
compiler fingerprint, project evidence, CLI exits, engine stream and
53 frozen replay controls. The separate [recorded check](integration/recorded.json)
ran both historical Dune aliases and five suites per export. The
planner had 192 completed pairs and 288 paired refusals. The model
suite made 1,017 comparisons. Operation, engine and command tests
passed with the same totals. These checks use saved answers and
tests. The [live studies](integration/live.jsonl) ran separately.

### Database and scale

The [native recording](integration/native.jsonl) starts with the 29
distinct 40.1 and 41.1 checks, including the path refusal. All matched
the historical digests or refusal. Both Phase 32 modes returned the
same 354,635 bytes of records on both builds. Eight cases produced
proofs, one compiled and one reached the work limit. The two plans
have identical schedules with different replay labels. The
[first attempt](integration/initial.jsonl) wrongly compared the entire
plan between modes. After checking all four streams and plans, the
[collector](integration_native.py) required the complete documented
text for each mode and restarted the comparison.

Seven alternating pairs per build retained the original timer. Values
are medians of seven launch medians in ms. The last column counts
pairs with lower indexed times on the reviewed export. Only the rule
workloads use different replay algorithms. Other rows measure noise.

| Case | Reference indexed / direct | Reviewed indexed / direct | Lower |
|---|---:|---:|---:|
| Chain | 14.72 / 24.07 | 15.74 / 22.92 | 7 |
| Diamond | 12.85 / 23.39 | 12.67 / 22.43 | 7 |
| Cycle | 27.15 / 43.57 | 27.36 / 41.63 | 6 |
| Pairs | 6.76 / 7.00 | 7.29 / 6.98 | 2 |
| Chain at one unit | 0.0038 / 0.0041 | 0.0088 / 0.0050 | 2 |

These observations support retaining the existing Phase 32 default.
The seven-pair historical protocol cannot qualify a new candidate
under the [nine-pair rule](README.md). In particular a ratio on a
microsecond refusal is a poor basis for a decision.

The [reference](integration/original/scale.json) and
[reviewed](integration/reviewed/scale.json) live grids each repeated
74 Logibra sizes three times. All 60 complete, four partial and ten
refused cells matched the original outcome, charges where available
and complete evidence lengths. The supplementary client compared
exact answer and proof bytes, checked and re-exported the results
and replayed records on the opposite build with the expected request.
A checked prefix has a real record. Its suffix remains unchecked.

| Series | Checked | Unchecked | Record bytes |
|---|---:|---:|---:|
| People 64 | 22 | 42 | 303,522 |
| People 128 | 6 | 122 | 199,349 |
| Conflict 128 | 99 | 29 | 2,325,540 |
| Conflict 256 | 50 | 206 | 2,380,581 |

All four used 8,000,000 units. The separate [client](integration_probe.ml)
also completed 30 mixed and 30 new holdout cases. The following are
single observations on the reviewed side, including request construction,
compilation where applicable, solving, checking, export and replay.
A refusal stops earlier. Input JSON decoding, final collection and
process launch are outside these CPU and wall intervals. Live words
include the held result after a major collection. Cumulative allocated
bytes can greatly exceed peak resident memory.

| Case | Wall ms | CPU ms | Allocated bytes | Live words | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Path 8 | 137.62 | 114.01 | 38,569,152 | 19,966 | 9,668 |
| Path 16, refused | 78.67 | 47.18 | 15,081,584 | 14,404 | 8,932 |
| People 64, partial | 2,601.15 | 1,732.28 | 328,880,272 | 52,942 | 11,680 |
| Conflict 256, partial | 1,270.68 | 664.62 | 203,055,536 | 314,194 | 25,176 |
| Bound 256 | 0.58 | 0.62 | 150,840 | 14,598 | 7,172 |

### Approval and graph histories

All 296 historical sequences and 6,528 observations reproduced the
[42.1](history.md) request digests, response digests, states, charges
and evidence lengths. The 80 new histories added 640 observations.
Requests were distinct by digest across the three sets. Before hashing,
the client compared the two complete output streams, checked proofs,
source locations and independently predicted steps, then sent the
reference records and requests to a fresh process on the reviewed
side. Both clients also passed cancellation and recovery. The replay
uses the same library implementation. The Python model covers the
generated cases and does not replace the library checker.

[History costs](integration/histories.jsonl) include nine samples per
operation and build. On the reviewed side the dispute medians were
0.628 ms fresh, 0.118 cached, 1.408 for evidence and 1.420 for
replay. The diamond medians were 7.837, 1.627, 10.037 and 5.750 ms.
Caching an answer leaves substantial work for a verified record.
The six 1,024-step heap runs started at 19,066 live words, ended
at 19,126 and sampled a maximum of 21,373. This bounds only the
observations at those checkpoints.

### Persistent processes

The [first run](integration/short.jsonl) restarted the interrupt
schedule at every rate change. Its 249 interrupts per client, 501
rejections and 7,749 exchanges per build failed the declared totals.
The [corrected run](integration/stress.jsonl) counts continuously,
checks the totals independently of the scheduler and records each
signal target. Both exports completed 4,000 engine and 3,750 REPL
exchanges, excluding REPL setup and shutdown. Each client took 125
parent and 125 process-group interrupts. The engine also took 750
timeouts and the REPL rejected 500 edits. Every stop was followed by
a byte-identical successful control. Both builds had the same reply
transcripts. No worker remained after a response and all 48 descriptor
samples showed only standard input, output and error.

| Build and client | 100/s | 400/s | Unpaced | CPU seconds | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Reference engine | 100.1 | 207.6 | 155.7 | 8.03 | 9,252 |
| Reviewed engine | 99.8 | 211.7 | 224.6 | 8.42 | 9,312 |
| Reference REPL | 100.0 | 155.6 | 121.7 | 11.93 | 20,700 |
| Reviewed REPL | 99.5 | 145.1 | 143.1 | 12.23 | 20,656 |

Rates are successful controls per elapsed second with stops interleaved,
one outstanding request and the first control due immediately. CPU
uses Linux clock ticks for the parent and waited children at control
3,000. Peak is the parent high-water reading. The unpaced rate can
fall under contention. Neither client sustained 400/s here. All six
blocked replay checks reached EOF, with SIGKILL observed for each
worker after supervisor TERM, HUP or KILL. The collector used a private
Linux child subreaper to wait for those workers.

### Live alternatives and limitations

Both builds matched all twelve original input sets, charges, proof
sizes and normalized alternatives. With Racket 8.10 and lp_solve
5.5.2.5, classification, routes and counts kept the original protocols.
The reviewed export also passed 20 stronger answer comparisons, six
before/after explanation cases, both 256-mask payment populations and
all policy checks. The [raw files](integration/reviewed) include the
[policy witnesses](integration/reviewed/policies.json), [trace and
proof examples](integration/reviewed/trust.json) and [payment
receipts](integration/reviewed/dispute.json). The three trials report
nine measured calls after warm-up. The [machine-readable report](integration/report.json)
lists the native and alternative medians in that order, per stage.
The historical query-plan supplement only supplies order and identity
to the existing reader.

| Policy subset | Pairs | Violations | Python ms | Z3 ms | Logibra ms | ZEN ms |
|---|---:|---:|---:|---:|---:|---:|
| Original | 38 | 17 | 0.34 | 14.81 | 25.97 | 79.72 |
| Historical holdout | 24 | 20 | 1.36 | 18.90 | 71.17 | 207.88 |

Each of those four approaches found every violation under the
[restricted semantics](../compare/protocol.md). These are medians
across different edits for the original search stage, including native
batch launch for Logibra. They exclude separate oracle, translation,
engine load and witness validation costs. Each complete method checks
the supported partition or uses a symbolic encoding. Timings cannot
establish equivalent execution guarantees. Hypothesis found 12 and
16 violations respectively. Examples found 7 and 11. Remaining
bounded attempts were inconclusive. The historical holdout is now a
known regression set. The new Step 44.3 holdout uses separate seeds.

On payments, four masks changed state. Twelve retained the same state
with different reasons. The [diagnostic comparison](integration/reviewed/dispute_summary.json)
again shows that replaying a selected derivation cannot identify every
alternative reason or sufficient edit. Existing libraries remain
credible choices for detection alone. Evidence is a separate cost and
a narrower use case. No commercial inference follows.

The initial comparisons kept the legacy timeouts. On inspection the
address-space cap applied to scaling children, baseline subprocesses
and disputed approvals, with some other drivers relying on timeouts
alone. The [supplement](integration-limits.md) repeats the original
trials, baselines, policy, explanation and holdout with the 768 MiB
limit inherited by every subprocess. Both series are retained
separately.

The scale grid includes 15 Z3 projections and 24 SQLite sizes in
addition to the 74 Logibra cells. Two pairs of tiny historical cells
use identical native requests (chain and fan at one, cycle and dense
at two). Counting by request gives 72 distinct native inputs and
60 fresh ones. Every Z3 projection completed. SQLite timed out in
all six dense 256-node observations. For the dense 128-node graph
the first export took 10.10–10.35 s and the second timed out three
times at the 12 s wall limit. This is a separate SQLite process.
The historical Python script, SQL and interpreter did not change.
The second grid overlapped other measurement work. Each completion
checks all three query results. A timeout gives no logical answer.

All six [follow-up observations](integration/repeat.jsonl) completed
in 10.49–11.12 s with three queries per child. The driver recorded
10.66–10.78 CPU seconds per launch including its Python wrapper.
The stop occurs close to an operational limit even without concurrent
study drivers. The experiment does not isolate host scheduling from
other sources of variation. Keep the three additional timeouts as
observed and make no cross-system speed claim from this comparison.

## Priorities before final confirmation

1. Recheck the position index. [44.1](traversal.md) measured substantial
   savings on actual long-document queries in both orders. A 31.77%
   deviation in the *reference* edit memory control and noisy tiny
   operations prevented acceptance. Repeating those controls with
   longer sequences could change the decision without a compiler edit.
2. Separate skipping the UTF-8 normalization copy on valid strings
   from direct buffer output. [44.2](boundary.md) combined them.
   The current writer copies every valid key and value. Skipping
   only that copy is a narrower hypothesis. Savings and peak behavior
   for that isolated change are unknown. The combined writer's peak
   regressions disqualify it even with lower allocations.
3. Repeat this comparison using fresh inputs before the independent
   final confirmation. The [short-compound CPU question](phase41-review.md)
   remains open before any kernel change. Neither a faster serializer
   nor editor positions would raise the eight-million-unit limit,
   make a refused path problem complete or resolve the compiler
   fingerprint constraint. No new kernel experiment is justified here.

## Reproduction

Offline verification needs Python 3.12 and the repository evidence.
It checks the archive digest, recomputes deterministic expectations,
validates the stored observations and reconstructs the report. It
does not independently attest execution. Cross-replay happens in the
collector. Most large records are represented by hashes and sizes.

```sh
python3 -IB bench/performance/test_integration.py
python3 -IB bench/performance/integration_report.py | cmp - bench/performance/integration/report.json
```

For fresh data use Linux with procfs, both commits, the locked 4.14.5
opam switch, project test dependencies, Racket with Datalog, lp_solve,
uv and Python 3.12. The four pinned Python packages are the existing
optional comparison environment. The command below installs them
in a temporary environment and runs the studies serially. Package
installation may require network access. These experiments include
signals to isolated child processes owned by the stress driver.
Use a fresh directory per run. A fresh run omits both rejected
attempts and never overwrites the archive.

```sh
set -e
dir=$(mktemp -d)
uv venv --no-config --no-cache --python 3.12 "$dir/venv"
uv pip install --no-config --no-cache --python "$dir/venv/bin/python" --only-binary :all: -r bench/compare/requirements.txt
opam exec -- python3 -IB bench/performance/integration_builds.py build "$dir/work" "$dir/results"
opam exec -- python3 -IB bench/performance/integration_builds.py recorded "$dir/work" "$dir/results"
opam exec -- python3 -IB bench/performance/integration_live.py "$dir/venv/bin/python" "$dir/work" "$dir/results"
opam exec -- python3 -IB bench/performance/integration_native.py native "$dir/work" "$dir/results"
opam exec -- python3 -IB bench/performance/integration_native.py histories "$dir/work" "$dir/results"
opam exec -- python3 -IB bench/performance/integration_stress.py "$dir/work" "$dir/results"
for group in original reviewed extended
do
  opam exec -- python3 -IB bench/performance/integration_limits.py "$group" "$dir/venv/bin/python" "$dir/work" "$dir/results"
done
opam exec -- python3 -IB bench/performance/integration_repeat.py "$dir/venv/bin/python" "$dir/work" "$dir/results"
python3 -IB bench/performance/integration_report.py --fresh "$dir/results" > "$dir/report.json"
```

The archived run used the Linux i5-8350U host, Python 3.12.3 and
SQLite 3.45.1. It overlapped parts of the live, history, native and
stress studies. The three memory-limit series also overlapped. The
follow-up SQLite pairs ran after all these drivers finished. The
host remained shared. Elapsed times are local observations under load.
No timing threshold is asserted in tests.
