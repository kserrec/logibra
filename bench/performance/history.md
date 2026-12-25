# Term Logibra Step 42.1 · Replaying application histories

[Protocol](history-protocol.md) · [Generator and independent checks](history_cases.py)
· [Native client](history_probe.ml) · [Offline report](history_report.py)
· [Work log](../../LOG.md#step-421)

## What changes when a decision stays the same

For payment 239, both revisions support **and** oppose release.
Invoice, Match, Finance and Cleared suffice for release. In revision 1
Waiver can replace Match. Revision 2 requires Director on that route,
and this payment lacks Director. Hold and Refuted together oppose
release in both revisions. Withdrawing Match leaves both signs in
revision 1 and only opposition in revision 2.

The two requests use the very same source. Their embedding snapshot
identifier is the same because rules are supplied at query time.
The prior proof fails against the changed rules. Integrity work changes
from 36,918 to 40,432 units. The positive support record shrinks from
11,721 to 11,407 UTF-8 bytes. Comparing only the verdict or the snapshot
would miss the amendment.

The [Phase 37 predicates](../compare/payment_check.py) independently
predict each producer. The complete ordered graph, including the newest
parent used by each application, must agree before the
[reason and withdrawal checks](../compare/dispute.py). The latter
combine **all** fired producers of a condition and test minimality
by exhaustive subsets of the eight observations. A single chosen
parent does not establish that other reasons are absent.

| Revision | Support only | Opposition only | Both | Neither |
|---|---:|---:|---:|---:|
| 1 | 18 | 58 | 6 | 174 |
| 2 | 15 | 59 | 5 | 177 |

Only masks 77, 109, 205 and 237 lost support. The 512 starting
requests led to 2,048 single withdrawals and 16 additional minimal
multi-observation cuts. We checked intermediate states, undo steps
and changes of rule revision in two interleaved sessions per mask.

## What the cache actually did

An integrity check can reuse the initial fact index and the previous
rule history. A rule pass is one rule in one synchronous round.
The final round with no new key counts. Each cached pass still pays
its original work. The [embedding support API](../../lib/tfl/embedding.ml)
calls `Support.ask` on the compiled program. Its support queries
and proof exports get no credit for integrity cache hits.

The table counts the first scan after each operation, including
opening a client. It excludes the deliberately repeated query, budget
checks and the separate heap trial. The initial index hit 1,576 times
in 6,528 scans. Of 60,637 rule passes, 30,129 hit (49.69%).
The immediate repeat always hit the index and every pass.

| Event | Scans | Index hits | Rule hits / passes |
|---|---:|---:|---:|
| Open | 552 | 0 | 0 / 5,145 |
| Change rules | 512 | 512 | 3,578 / 4,665 |
| Restore rules | 512 | 512 | 3,578 / 4,665 |
| Rejected edit | 552 | 552 | 5,145 / 5,145 |
| Complete a payment withdrawal | 2,064 | 0 | 8,310 / 16,860 |
| Intermediate withdrawal | 16 | 0 | 52 / 240 |
| Undo a payment or graph edit | 2,160 | 0 | 8,842 / 22,020 |
| Remove first graph fact | 40 | 0 | 0 / 457 |
| Append duplicate | 40 | 0 | 72 / 480 |
| Retract duplicate | 40 | 0 | 72 / 480 |
| Move graph locations | 40 | 0 | 480 / 480 |

The [observer](history_trial.py) records the index decision (`+` or
`-`) followed by one character per rule pass, in evaluation order.
The reader predicts the sequence from the independent rule model,
actual input layout and previous requests, including missing reads.
The 40.3 cases cover eight seeds each for diamonds, aliases, repeated
variables, skew and irrelevant rules.

| Code | Decision | Passes |
|---|---|---:|
| H | Reuse | 30,129 |
| C | First evaluation | 5,145 |
| D | Changed identity representatives | 100 |
| Q | Rule source changed | 1,866 |
| R | First changed read in this rule | 10,858 |
| S | Later pass executed after that change | 10,181 |
| N | Additional round with no preceding mismatch for this rule | 2,358 |

Of the 10,181 later passes, **8,432** had a saved entry for the same
round. Another 1,749 ran in new rounds. Counting discarded entries
from the previous version separately yields 10,181 too, because
1,749 old entries were never revisited when other edits shortened
the evaluation. For example, after payment 3 loses Invoice only one
round remains. Restoring it needs a second round. Both passes marked
`S` in that new round have no saved counterpart.

Step 42.2 can test how many of those 8,432 reevaluations can safely
be avoided once earlier firings and changed proof IDs are taken
into account. The count alone does not measure their CPU cost. On all 40
relocations the index rebuilt to update locations while every rule
pass hit. The full explanation still had to change.

## Cost of the same request

These are local observations on the reviewed build. The first three
rows target the same source and rules. Fresh includes runtime compilation
and integrity checking. Compiled reuses the program and rebuilds the fact
index. Cached repeats integrity on an already queried session. The
failed edit measures an invalid replacement and its diagnostics.
Support, evidence generation and external replay use the embedding API.
Evidence generation includes the support query and verification.

Each cell gives median elapsed milliseconds per call, the observed
range, and calls per second from that median. Nine fresh processes
per build per target, with 16 calls per payment batch and four per
graph batch. Operations run in fixed order within a process.

| Operation | Payment 239, revision 1 | Diamond 40031 |
|---|---:|---:|
| Fresh | 0.383 (0.287–0.533), 2,611/s | 2.446 (1.985–2.845), 409/s |
| Compiled | 0.116 (0.093–0.180), 8,616/s | 2.119 (1.820–2.422), 472/s |
| Cached | 0.051 (0.048–0.088), 19,638/s | 0.736 (0.627–1.157), 1,359/s |
| Failed edit | 0.087 (0.082–0.194), 11,511/s | 0.097 (0.078–0.162), 10,356/s |
| Ask for support | 0.110 (0.079–0.196), 9,070/s | 2.049 (1.745–4.233), 488/s |
| Generate evidence | 0.675 (0.534–1.057), 1,482/s | 4.895 (4.043–5.733), 204/s |
| Replay evidence | 0.708 (0.487–0.997), 1,412/s | 2.424 (2.109–3.769), 413/s |

The two targets charged 36,918 and 879,850 integrity units on all
three paths. Compiled and cached calls allocated 113,456 and 65,216
bytes per payment, 1,664,448 and 243,312 per graph. The graph proof
was 12,442 bytes. These cases support studying exact repeats. They
say little about how well caching works across a real application's
edits.

## Changed requests

The [primary measurements](history/costs.jsonl) time a single edit
from the warmed original and then check integrity. The
[additional control](history-reverse.md) starts with the changed
source, times a fresh evaluation there and runs the edit in reverse.
This lets us line up costs by **destination**, since even withdrawing
a fact can raise the charge. The edit operation includes creating
an embedding snapshot. Fresh uses runtime compilation directly.
They match on the checked integrity report, with different setup.

| Destination | Charged work | Edit and check, ms | Fresh, ms | Allocated bytes, edit / fresh |
|---|---:|---:|---:|---:|
| Remove Invoice | 41,440 | 0.269 | 0.255 | 241,304 / 231,744 |
| Restore Invoice | 36,918 | 0.243 | 0.383 | 242,336 / 233,216 |
| Remove the diamond's first edge | 683,376 | 2.114 | 1.570 | 1,434,920 / 1,387,648 |
| Restore that edge | 879,850 | 2.387 | 2.446 | 1,828,592 / 1,768,672 |

All four edits allocated more than fresh evaluation. The elapsed
medians favor different paths depending on edit direction. The
separate runs and overlapping ranges do not establish a speed
advantage. Both release trees use identical library sources.
The [offline reader](history_report.py) returns both builds' full
distributions, including CPU time and allocation.

Across six 1,024-edit runs (three per build) with two interleaved
clients, live words started at 19,065, reached a sampled maximum of
21,372 and ended at 19,125. At eight bytes per word the net difference
is 480 bytes. Each sample includes the driver after a full collection.
Process high-water readings reached 9,944 KiB. Only the two current
versions were kept. This finite reversal experiment cannot establish
a memory bound for longer histories or callers retaining snapshots.

## Checks and limits

The [first](history/first.jsonl) and [second](history/second.jsonl)
passes agreed on every input, output and observed branch sequence.
Each included 63,068,935 bytes of positive-query evidence, 476,435,138
units of work across the first integrity scans, and 552 rejected edits.
The positive query returns both sides. We also asked the opposite
question. We required fresh and cached equality down to the last
completed assignment one unit short, a resource refusal at one unit
and normal recovery. Both unmodified builds cancelled a supervised
candidate after creation and used the original session again before
successfully publishing a later edit.

Fresh, cached and embedded calls share implementation code. Only the
predicates, ordered model and source arithmetic provide separate
expectations. A further [occurrence check](history_occurrences.py)
regenerated the parent outputs against the saved hashes. It checked
all [33,392 written references](history/occurrences.jsonl) by occurrence
ID, spelling and span. The original step projection retained only the
spelling. Substituting one identically spelled duplicate for another
escaped that projection. The additional check rejects it.
The native verifier remains trusted for the complete evidence schema
and work accounting. Hashes bind known bytes and cannot authenticate
the authorship of a new recording.

Two [preflight failures](history/preflight.jsonl) preceded collection.
The first graph generator omitted the edit from its message and the
client rejected the unexpected source. The first location prediction
counted relation declarations as premises. The corrected check
separates their spans from numbered input occurrences. We kept
both observations and reran the full comparison.

## Reproduce

In a checkout with history, Python 3.12 and the locked OCaml 4.14.5
switch, choose unused output paths. The first two commands are offline
and need no OCaml installation. The third runs the primary series and
the reverse control in separate recordings using the same builds.
The fourth independently checks the parent against the saved hashes.

```sh
python3 -IB bench/performance/test_history.py
python3 -IB bench/performance/history_report.py bench/performance/history
opam exec -- python3 -IB bench/performance/history_reverse.py /tmp/logibra-421
opam exec -- python3 -IB bench/performance/history_occurrences.py /tmp/logibra-421-occurrences.jsonl
```
