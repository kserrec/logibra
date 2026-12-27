# Term Logibra · Northstar Python baseline

Step 45.7 · [Registration](python-protocol.md) · [Study protocol](protocol.md)
· [Results](python_run/summary.json) · [Attempts](python_run/attempts.jsonl)
· [Environment](python_run/environment.json)

**Exhaustive Python found all eight changes that violated their
contracts.** The registered fixed examples found one. The seeded
Hypothesis tests found six. On these small domains the main advantage
was knowing which orders remained unchecked. A full search was practical.
No Logibra contender has run in this step.

## Discovery

Each method received the same [16 pairs](challenge_run/discovery/inputs.jsonl)
of complete policies and contracts. Eight had violations and eight
met their obligations on the registered grid. One pair counts once,
regardless of how many witnesses a method found.

| Method | Order evaluations per pair | Violations found | Missed | Compliant pairs established | Inconclusive across 16 |
|---|---:|---:|---:|---:|---:|
| Fixed examples in ZEN | 8 | 1/8 | 7 | 0/8 | 15 |
| Hypothesis in ZEN | 64 | 6/8 | 2 | 0/8 | 10 |
| Indexed Python | 576 | 8/8 | 0 | 8/8 | 0 |

Every miss was an inconclusive result. There were no false alarms
or false claims of preservation. All 15 reported violations across
methods reproduced in both original graphs. The fixed examples caught
the checklist rewrite. Hypothesis also caught the expansion, freight
threshold, bond prerequisite, changed objection and director approval
faults. Its 1,024 draws included 850 distinct pair and order combinations.
This single seeded run cannot estimate general detection probabilities.

**Two misses illustrate why the order matters.**

* The [credit sample](python_run/discovery-property-ns-9bc47e8ceaaf3d63.json)
  found an approval lost by a manager. The restriction allowed that
  loss. [Full search](python_run/discovery-python-ns-9bc47e8ceaaf3d63.json)
  also found a new director approval on June 30 at 6,501 cents, mask 1.
  The gains and losses canceled in aggregate. Six orders out of 576
  violated the contract.
* The [campaign sample](python_run/discovery-property-ns-2523055f0a792319.json)
  saw added support. [Full search](python_run/discovery-python-ns-2523055f0a792319.json)
  found SA19 allowing a 4,499-cent order outside the authorized subset.
  Mask 26 has a case pack, signed terms and campaign approval, without
  a framework call. The quote remained supported. The discount went
  from neither sign to support alone.

The methods retained the first examples of permission gains and losses,
changes to either sign, changed reasons alone, changes outside scope
and contract violations. Several categories can cite one order.
There were 90 distinct confirmations within the discovery attempts
after merging categories on the same order within a run. Every
confirmation has a fresh native trace from each version.

## Public controls

**Shipping.** The original policy permitted 20,004 of 80,008 orders.
The restriction permitted 15,003, all previously permitted. The faulty
edit allowed 10,000 new orders and lost 5,001. With all flags present,
the hold hides the effect of the promotion on permission. With all
absent, there is no promotion. The fixed examples therefore abstained
on both pairs. Hypothesis found the bypass and abstained on the correct
restriction. Python established inclusion for the restriction and
[reproduced the bypass](python_run/shipping-python-shipping-1.json)
with just the promotion at zero cents.

Each shipping graph has one collect table. All monetary guards test
the same 5,000-cent lower bound. With flags fixed, every row has
constant truth over 0–4,999 and 5,000–10,000. Python tried both lower
endpoints for all eight masks, 16 orders per pair. The grader checked
the partition against every source guard, [120 native reference calls](python_run/shipping-source.jsonl)
and independent predicates evaluated at all 80,008 orders per version.
The [attempt results](python_run/summary.json) also include five
shipping witness confirmations per method across the two pairs.

## Review and history checks

| Workload | Direct Python | ZEN with Python review |
|---|---:|---:|
| Development reviews | 192/192 | 192/192 |
| Additional activation controls | 128/128 | 128/128 |
| Public dispatch comparisons | 1,024/1,024 | 1,024/1,024 |
| Paired history orders | 176/176 | Separate [source check](history.md) |

Review counts require agreement with the saved native rows, states,
permissions, minimal reasons for both signs, withdrawals, additions
and all minimal action reversals. The [additional controls](challenge-controls.md)
stay outside the development denominator. Dispatch shares the original
512 orders across two comparisons. History checks the assigned question
and row lists on each side. Its sample cannot certify preservation.
The broader external evidence tests and final comparisons remain open.

## How to read the evidence

* The [worker](python_worker.py) receives a single assignment on standard
  input. It has no reference labels or variant index. The [reader](python_model.py)
  reconstructs the registered collect grammar and checks the resulting
  graph against the whole source. Each newly established fact updates
  the rows waiting for it. Every matching producer is retained. Reasons
  combine all ways to supply each required sign, removing supersets.
  The ZEN path uses native collect results with the same explanation
  and edit code. Review edits vary only the first five of six reports,
  or all nine on public dispatch.
* Each [attempt](python_run/attempts.jsonl) identifies a result file.
  Its assignment digest binds the method, domain and complete sources.
  A point lists order ID, day, cents and report mask. The assignment
  gives the fixed reports and bit order. State 0 is neither, 1 support
  alone, 2 opposition alone and 3 both. Only state 1 permits the action.
  Two lists give support then opposition. Reason and edit masks refer
  to report occurrences. A zero reason means the fixed context suffices.
* The [receipt checker](check_python.py) runs as a second process
  against the separately supplied assignment. It scans the tables,
  checks the requested order and compares the complete matching rows
  and decision. It checks both native replay traces using the earlier
  [trace checks](check_zen.py). The [grader](grade_python.py) separately
  checks search claims and reason and edit sets against saved evidence
  and finite reference answers. The checker shares request conversion
  and trace utilities. Neither a digest nor rechecking establishes
  authorship.
* Negative tests prompted additional checks after recording.
  The timed receipt scan accepted a changed overall contract verdict
  even though the separate grader rejected it. The scan now recomputes
  the verdict and first violating position. The grader originally
  ignored a third entry appended to a two-sign explanation list. It
  now compares the complete arrays. Both checks pass on the original
  records. Independent review also found that the checker allowed a
  shortened property sample. It now checks the seed, count and exact
  ordered draws, including repetitions. No candidate was rerun after
  scoring.

## Replaying the property samples

The registered strategy mixes the full range with cutoffs, neighbors
and endpoints. The source reader gives rows without an explicit floor
an implicit floor of zero. In shipping this also put one cent in the
boundary set. This detail of the measured strategy is retained.

The [first draw-only replay](property-replay-initial.json) used a single
process and explicit cutoffs. It matched 13 of 18 sequences. Restoring
separate processes and the zero floor [matched 14](property-replay-isolated.json).
The pinned Hypothesis provider can draw integers from constants in
loaded modules. In an isolated probe its local integer pool gained
1,000, 2,500, 4,500, 5,500 and 7,500 when the original search code
was loaded. Even with the same seed and strategy parameters, that
changed the draws.

The [replay script](replay_samples.py) now exposes the same search
constants and independently reads guard bounds from the input graphs.
It reproduced [all 1,152 draws](property-draws.json) in order across
18 pairs without reading candidate results or evaluating a policy.
These checks share the generator library and module constants. Preserve
the actual samples and check for drift before using a different version
or module set. The digest checks identity against the retained schedule,
without authenticating either file.

## Costs and limits

All 77 batches completed under the original 12-second deadline and
768 MiB address-space limit. Peak child resident memory was 44,472 KiB.
The common supported population was the full assignment. Invalid
inputs, unsupported constructs, unknown outcomes, incomplete executions,
work refusals, timeouts, memory limits, process failures and unattempted
jobs each numbered zero. The sample abstentions above remain explicit.

| Development discovery across 16 pairs | Elapsed including initial check | Assigned bytes | Result bytes |
|---|---:|---:|---:|
| Fixed examples | 4.04 s | 3,780,890 | 1,233,033 |
| Hypothesis | 17.17 s | 3,780,890 | 1,953,137 |
| Indexed Python | 6.69 s | 3,780,858 | 4,912,935 |

These totals include separate process startup, search, confirmation,
export and the original receipt scan. Result bytes include telemetry
and confirmation traces. The Hypothesis selection phase took 8.90 s
including imports. Each pair started fresh. Offline grading and the
subsequent strengthened checks are outside these times. These are
single-run batch measurements across different search strategies and
engines. They cannot isolate an engine speed advantage. The author had
seen the development cases. The withheld study remains separate.

## Reproduce

From the repository root, verify the stored results with the Python
standard library and Dune. This includes the [negative tests](test_python.py).

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

To collect fresh results on Linux x86-64 with the existing [optional pins](../compare/requirements.txt),
install wheels in a temporary directory. Execution is local. Compare
summaries since durations and trace timing fields vary. The current
checker includes the post-recording changes. The timed version is
preserved in `86c1687`.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8 hypothesis==6.178.0 sortedcontainers==2.4.0
cd bench/northstar
timeout -k 1s 240s prlimit --as=805306368 -- "$py" -EB replay_samples.py > "$trial_dir/draws.json"
diff -u property-draws.json "$trial_dir/draws.json"
timeout -k 1s 1800s prlimit --as=805306368 -- "$py" -EB collect_python.py "$trial_dir/run"
timeout -k 1s 1800s prlimit --as=805306368 -- python3 -ESB grade_python.py "$trial_dir/run" > "$trial_dir/summary.json"
diff -u python_run/summary.json "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
