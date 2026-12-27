# Term Logibra · Delegated authority on small graphs

Step 45.10 · [Predictions](graph-protocol.md) · [Inputs](graph-inputs.jsonl)
· [Attempts](graph_run/attempts.jsonl) · [Summary](graph_run/summary.json)
· [Environment](graph_run/environment.json)

**Keep indexed Python for this task.** It answered all 35 graphs.
Logibra answered 27 and reached the work limit on eight. Both methods
agreed with the separate finite calculation on every answer they gave.
Logibra supplied a more detailed record of the derivation. That detail
did not expose an additional error on this workload.

## Where the limit mattered

The entries below give work units for one successful native selection.
A refusal means the selection exceeded its allowance of 8,000,000 units
before producing an answer. No exact spent work was returned. Each
successful selection also ran during checking and replay, with the same
work count per call. These units belong to the Logibra implementation.

| Series | 2 | 4 | 8 | 16 | 32 | Python complete |
|---|---:|---:|---:|---:|---:|---:|
| Depth | 74,474 | 308,142 | 1,824,638 | Refused | Refused | 5/5 |
| Branching | 214,774 | 723,806 | 2,672,748 | Refused | Refused | 5/5 |
| Shared paths | 214,776 | 723,812 | 2,665,412 | Refused | Refused | 5/5 |
| Duplicate reports | 78,988 | 88,016 | 106,072 | 142,184 | 214,408 | 5/5 |
| Irrelevant rules | 80,622 | 86,770 | 99,066 | 123,886 | 173,678 | 5/5 |
| Ring with one start | 41,878 | 216,526 | 1,511,350 | Refused | Refused | 5/5 |
| Ring with no start | 28,903 | 86,835 | 298,075 | 1,111,203 | 4,300,547 | 5/5 |

Three comparisons help explain the result.

* **Remove the only starting fact.** The eight-name ring went from
  eight supported pairs and eight applications, including the return
  edge, to zero of each. All five empty rings gave neither sign on
  every pair in both methods. On the started rings of 16 and 32 names
  only Python completed. We have no native verdict for those two.
* **Make the paths converge.** At width eight, 17 names and 16 edges
  gave 17 positively supported pairs on the fork and ten after merging
  the leaves, counting disputes. Both graphs still required 33 immediate
  applications. Native work differed by less than 0.3%. Fewer distinct
  answers did little to reduce the work here.
* **Add evidence without extending the chain.** In the duplicate series
  the written reports grew from five to 65. Both signs kept their
  original coverage. Each graph still had five delegation applications.
  In the unrelated series the same five applications survived each
  addition, alongside two through 32 separate context rules.

The [translator](graph_methods.py) creates two rules per directed edge,
each with a variable issuer and a fixed edge premise. The
[native evaluator](../../lib/tfl/support.ml) visits assignments in
successive rounds. New facts on the ring keep those rounds going.
[Selection](../../lib/tfl/support_query.ml) also materializes every
pair and group, including all the empty ones. These are plausible
contributors to the cost. The trial did not time them in isolation.
Depth also changes catalog size. The paired forks control for catalog
size at a fixed width. The observed thresholds apply to this translation,
query and limit. They are no general size bound for the logic.

## What was checked

Each source has numbered names, ordered edges, signed report occurrences
and unrelated flag rules. A sourced objection travels along a delegation
just as a positive report does. Neither cancels the other. The pair
matrix has one row per issuer and one column per holder. Digits 0, 1,
2 and 3 denote neither, support alone, opposition alone and both.

| Checked population | Ordered pairs | Support alone | Opposition alone | Both | Neither | Delegation applications |
|---|---:|---:|---:|---:|---:|---:|
| Python, 35 graphs | 15,729 | 258 | 298 | 102 | 15,071 | 799 |
| Both methods, same 27 graphs | 2,443 | 66 | 98 | 46 | 2,233 | 221 |

The [reference](graph_reference.py) computes a reachability matrix by
Warshall elimination, then transports reports of each sign along paths
of length zero or more. All 35 references matched the registered counts.
The [grader](grade_graphs.py) compares individual entries and exact lists
of enabled (edge, issuer, sign) triples. On the shared 27 graphs the
records also retained all 174 written reports and 62 unrelated outputs.
Both methods attempted the full population. All inputs were in scope.
There were no incorrect completed results, timeouts, other stops or
unresolved references. Each refusal remains in its family denominator.
Neither sign is scored on a refusal.

The [Python receipt](graph_run/python-shared-4.json) gives a discovery
order, the pair matrix, report IDs and immediate applications. Its
[checker](graph_receipts.py) requires each fact to be a start or follow
from an earlier fact, then requires all starts and enabled consequences.
The first condition rules out a self-supporting cycle. The second
prevents omission. The checker also examines the record of every enabled
edge, even when two routes yield the same fact. The fixed context always
enables the unrelated flags, so Python can copy their names directly.

The [native record](graph_run/logibra-shared-4.json) additionally includes
the translated program, location spans, substitutions, parent IDs, rounds,
row proofs and projection groups. A fresh process replays it against an
expected request rebuilt from the supplied graph. This uses the same
translator, compiler and selection implementation. The host also checks
the normalized result and applications. The independent matrix calculation
checks the source relation outside the timer. It does not independently
certify every native proof step. Neither method here enumerates all
minimal sets of reports or verifies a ZEN policy.

## Costs

| Method and population | Cold elapsed, total | Median per graph | Evidence bytes | Separate source bytes |
|---|---:|---:|---:|---:|
| Python, all 35 | 6.319 s | 178.8 ms | 38,608 | 8,608 |
| Logibra, all 35 including eight stops | 6.431 s | 190.3 ms | 1,418,699 | 8,608 |
| Python, matched 27 | 4.893 s | 180.0 ms | 13,658 | 5,794 |
| Logibra, matched 27 | 5.555 s | 198.4 ms | 1,418,699 | 5,794 |

On the matched 27, Python spent 2.412 s in the producer processes and
2.476 s in the fresh checkers. Logibra took 2.753 s and 2.797 s.
The outer timer also includes coordination. Each Python assignment
starts two interpreters. Logibra adds a native process in each stage
it reaches. The 70 Python and 124 Logibra child processes reported
peak resident sizes up to 19,052 and 23,652 KiB respectively within
the workers. The collector also records the overall child high-water
mark at exit. Peaks across processes are not summed.

Startup and orchestration dominate these cold times. Across the matched
graphs Python's internal elapsed timers recorded 0.36 ms for indexing,
1.37 ms for propagation with its receipt, 3.04 ms for export and
7.07 ms for certificate verification. In the native processes CPU time
totaled 11.19 ms for compilation, 66.89 ms for selection with evidence,
81.75 ms for checking, 16.64 ms for export and 127.06 ms for replay.
The host spent another 6.31 ms elapsed translating twice and 81.10 ms
reading the native proof structure after replay. CPU and elapsed
timers measure different things. Use the outer times for a cold workflow
comparison. One execution per graph cannot establish a steady-state
speed ratio. The clearest differences are coverage and record size.

## Reproduction

The design is in `71b1fc9`, adapters in `c793597` and raw observations
in `52a70a8`. The graph checks regenerate the requests, test altered
evidence, replay the saved answers, rebuild the reference and compare
the summary byte for byte. Run from the repository root.

```bash
opam exec -- dune build @bench/northstar/graphs --sandbox=copy --force
```

For a separate observation use a new directory. Keep the original
recording. Each method has one deadline across both processes and all
their children. Use the same [budgets and order](graph-protocol.md#collection).
A new recording will have its own timing data and checkout revision.

```bash
timeout 600 opam exec -- dune build bench/northstar/graph_driver.exe
out=$(mktemp -d)
driver=_build/default/bench/northstar/graph_driver.exe
opam exec -- python3 -ESB bench/northstar/collect_graphs.py "$out/run" "$driver"
python3 -ESB bench/northstar/grade_graphs.py "$out/run" "$driver" > "$out/summary.json"
```
