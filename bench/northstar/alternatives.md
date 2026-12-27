# Term Logibra · Recursive SQLite and SWI-Prolog

Step 45.11 · [Design](alternatives-protocol.md) · [35 inputs](graph-inputs.jsonl)
· [Raw attempts](alternatives_run/attempts.jsonl) · [Trace control](alternatives_run/trace.json)
· [Scores](alternatives_run/summary.json) · [Environment](alternatives_run/environment.json)

**Keep indexed Python as the simplest solution for these graphs.**
SQLite and SWI-Prolog also answered every graph correctly. Each
recovered the same immediate grounds as Python. If the data already
lives in SQLite, a recursive query is a credible alternative. We tested
an in-memory database loaded from scratch. We did not measure the
integration cost of an existing database.

## Agreement first

For each issuer and holder the methods had to return support and
opposition independently. Both can be present at once. Neither sign
follows from silence. The [independent calculation](graph_reference.py)
uses a reachability matrix and transports signed starts along paths.
The [grader](grade_alternatives.py) also checks the engine rows against
the saved certificate. For both new methods the results were identical.

| Population per method | Graphs | Pairs | Support only | Opposition only | Both | Neither | Delegation applications |
|---|---:|---:|---:|---:|---:|---:|---:|
| All assigned | 35 | 15,729 | 258 | 298 | 102 | 15,071 | 799 |
| Completed by all four methods | 27 | 2,443 | 66 | 98 | 46 | 2,233 | 221 |

Both new methods matched five of five in every family. They preserved
all 194 report occurrences and 62 unrelated outputs. All rings without
a start returned neither sign on every pair. Both methods finished the
eight graphs where [Logibra reached its work limit](graphs.md#where-the-limit-mattered).
All 70 new attempts completed within budget. No mismatches, unattempted
units, unresolved references or other stops. The eight historical
refusals still carry no verdict.

## What the engines explain

[SQLite 3.45.1](graph_alternatives.py) used an indexed edge table and
a [recursive common table expression](https://www.sqlite.org/lang_with.html).
`UNION` deduplicates signed triples, including a repeated start or a
return around a ring. We materialized the answer once. The
[query plan](https://www.sqlite.org/eqp.html) showed a scan of the report
table and an indexed search for outgoing edges. The statement callback
captured two SQL statements for producing and reading the answer.
Neither output identified the report occurrences and enabled edges
for a particular dispute. A separate join against the reached triples
and a read of the occurrence tables supplied them.

[SWI-Prolog 9.0.4](delegation.pl) used a [tabled predicate](https://www.swi-prolog.org/pldoc/man?section=tabling).
The answer table stored a signed fact once. We queried the same
predicate alongside the edge facts to enumerate every enabled
application. SWI-Prolog is the registered first choice. The local
core package ran successfully, so we did not exercise the Soufflé
fallback or assess its provenance features.

### A trace can reveal more than the answer

On the separate [four-name control](alternatives_run/trace.json),
issuer 3 had two positive reports at holder 0 and one objection at
holder 2. The answer row was `1330`. Holders 1 and 2 were disputed.
Both a direct transfer and a route through 1 supported holder 2.

* The [Prolog table](https://www.swi-prolog.org/pldoc/man?predicate=current_table/2)
  contained five values. It did not retain two copies of the same
  signed answer just because there were two source reports.
* The [predicate trace](https://www.swi-prolog.org/pldoc/man?predicate=trace/2)
  exposed three report exits, ten authority exits and six edge exits.
  An exit means a successful return from the predicate. Grouping each
  run of outgoing edge exits with its preceding authority recovered
  all six immediate applications, including the two outgoing edges
  at holder 0. Counting authority exits alone would double the answer
  count here. This reading relies on this trace's order and predicates.
  We have no general proof that this grouping works for other traces.
* Neither diagnostic is a self-contained certificate for an external
  graph. The trace control is separate from all measured queries.
  The scored workflow used explicit relational joins for grounds.

### What the host adds

The Python adapter maps numeric positions back to original IDs, builds
the complete pair matrix and puts the engine's facts in an order that
allows finite checking. It retains unsupported extras for rejection.
A [fresh checker](graph_receipts.py) checks the supplied request,
reports, flags, derivability from earlier facts, closure under every
edge, exact applications and both signs. It needs neither database
nor Prolog runtime. It trusts the graph semantics, host checker and
serialization. The independent matrix calculation is an additional
offline check. The certificate establishes the answer for the supplied
input. It cannot authenticate which program ran.

All 35 serialized receipts per new method were byte-identical to
[Python's](graphs.md#what-was-checked) after this shared conversion.
Compare [SQLite](alternatives_run/sqlite-shared-4.json),
[SWI-Prolog](alternatives_run/logic-shared-4.json) and
[Python](graph_run/python-shared-4.json) on the same merging paths.
The original engine rows remain in the attempt log. Logibra additionally
carries source spans, explicit parent IDs, rounds and projection groups.
These richer records yielded no extra signed answers here. Knowing all
immediate applications still leaves the separate problem of identifying
every minimal set of reports sufficient for an answer. No ZEN policy
or commercial demand was tested.

## Cold cost

| Method | Completed | All 35 elapsed | Median per attempt | Same 27 elapsed | Evidence bytes on 27 |
|---|---:|---:|---:|---:|---:|
| Indexed Python | 35 | 6.319 s | 178.8 ms | 4.893 s | 13,658 |
| SQLite | 35 | 7.436 s | 205.6 ms | 5.745 s | 13,658 |
| SWI-Prolog | 35 | 7.868 s | 224.2 ms | 6.066 s | 13,658 |
| Logibra | 27 | 6.431 s | 190.3 ms | 5.555 s | 1,418,699 |

The full Logibra column includes eight early stops. Only the 27
matched graphs yielded four checked answers each. There was one
cold execution per assignment. SQLite and Prolog alternated within
the same collection. SQLite finished sooner in 27 of 35 pairs.
[Python and Logibra](graphs.md#costs) ran in an earlier collection.
The times include interpreter startup, conversion, logging, export
and a fresh checker. They do not isolate solver speed.

Each new method read 8,608 bytes of graph input across all 35 cases
and exported 38,608 bytes of certificates. Each logged another 15,809
bytes of raw relations, excluding other telemetry. The maximum reported
worker resident size was 20,788 KiB in each workflow. SQLite used 70
children, two interpreters per graph. Prolog used 105 including a
separate engine process per graph.

| Timed operation over 35 graphs | SQLite | SWI-Prolog |
|---|---:|---:|
| Producer processes, elapsed | 3.880 s | 4.413 s |
| Fresh checker processes, elapsed | 3.549 s | 3.447 s |
| Host conversion of answer to certificate, elapsed | 8.92 ms | 7.18 ms |
| Certificate serialization, elapsed | 5.14 ms | 4.47 ms |
| Checking the decoded certificate, elapsed | 23.96 ms | 23.49 ms |

The short operations are included in the process times. SQLite took
17.17 ms elapsed for loading and indexing, 16.07 ms for materializing
and reading answers, and 4.36 ms for grounds. Prolog reported 1.81 ms
of CPU time loading, 4.11 ms for answers and 1.25 ms for grounds.
The surrounding Prolog call used 803.74 ms elapsed including preparation
of the input, startup, communication and exit. These inner timers
measure different costs. Process startup and the shared host work
limit what this experiment can say about a persistent service.

## Reproduction

Design `2f2ade8`, adapters `c406a12`, original recording `3cd95d9`.
From the repository root the offline check regenerates the inputs,
verifies the previous summary, runs SQLite controls, checks the saved
engine rows and certificates and compares the new summary byte for
byte. It does not require an installed Prolog interpreter.

```bash
opam exec -- dune build @bench/northstar/alternatives --sandbox=copy --force
```

For a new observation on Ubuntu 24.04 x86-64, the following downloads
the registered core package into temporary storage and verifies its
checksum before unpacking. The subshell limits the library settings to
this invocation. The benchmark itself runs offline. The new directory
retains its own attempts, environment, trace and summary.

```bash
(
set -e
out=$(mktemp -d)
curl -fLsS -o "$out/swi.deb" 'https://archive.ubuntu.com/ubuntu/pool/universe/s/swi-prolog/swi-prolog-core_9.0.4+dfsg-3.1ubuntu4_amd64.deb'
printf '%s  %s\n' c009da7275e82e72a6ab81c86e8250953ce856afc8585cfe23b5654499df1ff8 "$out/swi.deb" | sha256sum -c -
dpkg-deb -x "$out/swi.deb" "$out/core"
export SWI_HOME_DIR="$out/core/usr/lib/swi-prolog"
export LD_LIBRARY_PATH="$out/core/usr/lib/x86_64-linux-gnu"
swipl="$out/core/usr/bin/swipl"
cd bench/northstar
python3 -ESB test_alternatives.py "$swipl"
python3 -ESB collect_alternatives.py "$out/run" "$swipl"
python3 -ESB grade_alternatives.py "$out/run" graph_run/summary.json > "$out/summary.json"
printf '%s\n' "$out"
)
```
