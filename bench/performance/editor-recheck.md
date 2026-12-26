# Step 44.3a · Editor position index recheck

[Protocol](editor-recheck-protocol.md) · [44.1 trial](traversal.md)
· [Builds and expectations](editor-recheck/builds.jsonl)
· [Call measurements](editor-recheck/calls.jsonl)
· [Server measurements](editor-recheck/sessions.jsonl)
· [Report](editor-recheck/report.json) · [Checks](../../LOG.md#step-443a)

**Keep the installed editor and end this experiment.** The private
index again reduced allocation substantially on long documents.
Longer batches still could not resolve the cost of small inspections.
In particular the four-byte hover had a 6.76% higher paired median in
one order and 3.70% in the other. The two unchanged builds differed
by 14.88% on the calibration measure, above the 10% noise ceiling. These samples
establish neither a slowdown nor the required absence of a regression.

## Inspection costs

The three locked exports were the fixed reference `c409677`, immediate
parent `4a5256b` and a disposable copy of the parent with exactly the
[44.1 index](traversal_sparse.ml). The two control trees agreed on
library and command sources. All three editor hashes matched the
previous trial. On successful inspections of at least 1,024 bytes,
the candidate records a position every 128 scalars during one walk.
It discards them at the end of that request. Shorter inputs take the
existing dense path through a slightly different call site.

The 19 original workloads and two new inputs each ran 72 times. Each
of the two launch orders includes nine fixed/parent calibration pairs
and nine parent/trial pairs. The following are paired median changes
from parent to trial. Noise is the larger eighth-smallest absolute
calibration difference across the two orders. Allocation changes
agreed across orders. Negative changes indicate lower cost.

| Call | Wall change by order | Wall noise | Allocated bytes | Peak RSS change by order |
|---|---:|---:|---:|---:|
| Four-byte hover | +6.76% / +3.70% | 14.88% | 0% | +0.18% / −0.06% |
| Unicode definition, 18 bytes | −1.01% / −2.77% | 15.18% | 0% | +0.24% / 0% |
| Hover at 1,023 bytes | +2.91% / −2.33% | 13.91% | 0% | −0.03% / −0.12% |
| Hover at 1,024 bytes | −67.85% / −65.54% | 15.82% | −86.09% | −50.75% / −50.70% |
| ASCII hover, 48 KiB | −69.01% / −70.70% | 30.50% | −97.38% | −60.58% / −60.69% |
| Emoji definition, 48 KiB | −57.25% / −58.55% | 19.29% | −88.54% | −64.91% / −64.94% |
| Hover at the 1 MiB limit | −72.09% / −69.45% | 25.62% | −97.64% | −30.92% / −30.83% |

All wall comparisons in the table are inconclusive, including both
long targets that passed in 44.1. Allocation on the two targets went
from approximately 394,579 to 10,347 and 100,993 to 11,569 bytes
per call. On the two smallest calls it stayed at 1,328 and 2,648
bytes respectively. The tiny batches included 524,288 and 131,072
calls per child, eight times their original lengths. Pinning each
study to one allowed CPU and increasing the batches did not eliminate
variation between identical source builds. That finding precludes
integration under the recorded rule. No selective retiming was done.

The new 463-byte hover allocated the same amount with either editor.
The new 7,635-byte definition used 89.37% less allocation. CPU time
fell 65.62% and 64.70% with 8.43% control noise on that case. Wall
time was unresolved on both new inputs. The complete report
separates per-call measurements, including diagnostic and refused
inputs, from whole-child peak memory.

## Why the repeated-edit decision changed

**The edit peak regression independently disqualifies the index.**
The 44.1 edit case compiled and inspected four full replacements,
including an invalid change and repair. The original batch ran eight
such sequences. The new batch ran 32, for 128 replacements per
child, with the same input and call order. No extra collection or
heap tuning was introduced. The reference peak-memory deviation
fell from 31.77% to 1.80%, below the 5% minimum decision margin.

| Metric on the longer batch | Parent median, orders 1 / 2 | Trial median, orders 1 / 2 | Paired change |
|---|---:|---:|---:|
| Peak resident memory, KiB | 18,304 / 18,304 | 20,020 / 20,012 | +9.22% / +9.20% |
| Bytes allocated per sequence | 1,730,540 / 1,730,540 | 1,256,884 / 1,256,884 | −27.37% / −27.37% |
| Live words after collection | 16,301 / 16,301 | 16,306 / 16,306 | +0.03% / +0.03% |

Over the 54 unchanged-build samples, 12 had 11 major collections
and 42 had 12. The trial had six on all 18 launches. In 44.1 the
unchanged builds had two or three and the trial had two. The longer
trial now peaked above every corresponding control sample. Fewer
collections coincide with the new high-water mark. The experiment
does not isolate causation. The five extra live words with the inputs
and a response retained are a separate observation. The peak alone
does not demonstrate a leak.

The 44.1 result stays inconclusive at its original batch length.
Longer sequences provide evidence about sustained edits that the
shorter measurement could not provide. Neither is an estimate of
the peak in a particular user's editor.

## Real language-server sessions

Each of 72 fresh server launches handled 32 cycles, producing 578
responses and notifications (103,960 bytes) on one connection.
The server workload uses smaller, changing Unicode documents, real
JSON-RPC transport and the one-document compilation cache. The
128-replacement benchmark uses the original 48 KiB inputs and
calls the editor directly. The workloads answer different questions.

The actual server's peak changed by +0.16% and +0.24%, within the
5% margin at 0.59% noise. Its two parent medians were 14,876 and
14,924 KiB. The trial medians were 14,896 and 14,956 KiB. GNU time
measured the server's peak and CPU, including startup. Wall time
also includes the driver launch, pipes and wait. Wall and CPU
controls reached 21.34% and 19.05% deviation, so neither timing
comparison supports a speed claim.

A separate observer on each launch forced a full collection between
messages at eight checkpoints per cycle. The 18,432 observations
include the live compilation, buffers and runtime. Each entry below
is the median over per-process maxima, identical across launch
orders, in OCaml words.

| Checkpoint | Parent | Trial |
|---|---:|---:|
| Open | 4,245 | 4,250 |
| Full replacement | 4,244 | 4,249 |
| Invalid incremental change | 3,059 | 3,064 |
| Syntactically invalid source | 3,068 | 3,073 |
| Successful repair | 3,243 | 3,248 |
| First close | 3,048 | 3,053 |
| Reopen | 4,244 | 4,249 |
| Second close | 3,048 | 3,053 |

The final closed sample matched the first closed sample in every
child. This covers the sampled sequences only. Forced collection
changes heap behavior, so these observations stayed separate from
the real server's high-water readings.

Of 116 decisions across calls and sessions, 20 cleared the gain
gate, 55 showed no confirmed gain, 40 were inconclusive and one
flagged the edit peak increase. The two long-document wall targets
and small controls remained unresolved. A successful timing result
would still leave the edit peak regression. No more tuning or
repeated trials of this index are scheduled.

## Correctness and limits

* Each export passed 12 source-file, 26 program, 71 notation, six
  formatter and 30 language-server tests plus the two notation
  properties. QCheck chose its own recorded seed per build. The
  deterministic workload seed is separate. CLI exits, the engine
  stream, the project fingerprint and record, and all 53 frozen
  replays agreed. Editor actions perform no inference or evidence
  generation.
* The original 124 framed outputs and the independent Python
  checks of 7,613 positions and 9,050 cursors reproduced the
  historical results. Eight new mixed-scalar strings added 3,902
  positions and 4,680 cursors. These include both sides of CRLF,
  lone CR, combining marks, interior surrogate offsets, overshoot
  and checkpoint edges. The two new measured inputs were 463 and
  7,635 bytes. No discrepancy appeared in the sampled answers.
* The [server driver](editor_sessions.py) validates the reference
  stream against the event sequence. For every measured server and
  observer it then compares the complete output bytes with that
  stream. Checks include Content-Length, version and request order,
  UTF-16 spans, stale edits, ordered errors, rejected partial changes,
  no result for invalid or closed text, repair and reopening version 1
  at the same URI. The full response stream is stored once. The
  independent expectations cover locations and state, with remaining
  fields checked by comparison with the fixed implementation.
* The [reader](editor_recheck_report.py) checks the archive digest,
  expected requests, responses, suites, editor identities, schedule,
  batches, deadlines and checkpoints. The [tests](test_editor_recheck.py)
  independently reconstruct every paired decision. This verifies
  recording consistency. It cannot independently attest execution
  or establish equivalence on arbitrary editor inputs.

## Reproduction

From a checkout containing both commits, run these offline checks.

```sh
python3 -IB bench/performance/test_editor_recheck.py
python3 -IB bench/performance/editor_recheck_report.py bench/performance/editor-recheck | cmp - bench/performance/editor-recheck/report.json
```

A fresh study uses Linux procfs, CPU affinity, GNU time at
`/usr/bin/time`, Python 3.12, the locked OCaml 4.14.5 switch and
the project test dependencies. Use a fresh temporary directory.
The commands build private Git exports and keep their recordings
in the new directory. Run serially. A study stops on failure.

```sh
set -e
dir=$(mktemp -d)
opam exec -- python3 -IB bench/performance/editor_recheck.py builds "$dir"
opam exec -- python3 -IB bench/performance/editor_recheck.py calls "$dir"
opam exec -- python3 -IB bench/performance/editor_sessions.py "$dir"
python3 -IB bench/performance/editor_recheck_report.py "$dir/raw" > "$dir/report.json"
```
