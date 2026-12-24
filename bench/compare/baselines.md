# Term Logibra expanded baselines

[Raw observations](results/baselines.json) include setup and all nine
samples per column on four revisions. Each of 20 tool and snapshot
combinations matched the original targets on every measured invocation.
Times below are ranges of per-revision medians, in ms. Cold includes
Python, script imports, sandbox setup, computation and JSON output.
Rebuilt includes construction and query inside a loaded process. Warm
retains prepared state. The first Z3 setup includes library loading.
These are separate local runs on the original host.

| Baseline | Cold | Rebuilt | Warm |
|---|---:|---:|---:|
| Specialized Python classes | 110.58–126.17 | 0.0011–0.0014 | 0.0008–0.0010 |
| Z3 classes | 370.03–381.95 | 2.82–4.46 | 0.403–0.520 |
| Python graph traversal | 120.98–126.70 | 0.012–0.018 | 0.009–0.014 |
| SQLite recursive query | 118.51–123.19 | 0.261–0.350 | 0.020–0.034 |
| Z3 integer min and max | 348.96–371.04 | 1.62–6.15 | 0.665–5.793 |

Python classes directly specialize the four revisions into set membership.
Editing them requires reinterpreting the hierarchy in code. Z3 encodes
four people as independent Boolean assignments, checks global satisfiability
and tests both polarities as needed. The original independence argument
is essential. Z3's two optimizations return independently checked extrema,
a stronger numerical result than deciding one threshold. Python and SQLite
produce all sixteen route states including absences and the denial.
The [recursive CTE](https://www.sqlite.org/lang_with.html) uses UNION for
cycle termination and an indexed link table. Both outpaced the original
warm Logibra **rebuild** (0.575–1.070 ms) even with rebuilding. Neither
produces Logibra's derivation graph. Timings measure whole implementations
with different outputs and host runtimes. No credit for interpreter startup.

## Selection and native facilities

- [Programming Z3](https://theory.stanford.edu/~nikolaj/programmingz3.html)
  documents assumptions, models, unsat cores and proof production. A
  sufficient subset of premises still needs a validity check. No claim
  that this trial exercises every proof format.
- [SQLite query plans](https://www.sqlite.org/eqp.html) explain access
  paths. A path through business data needs additional work. SQLite is
  already in Python. PostgreSQL would add server setup to the same family.
- [Soufflé provenance](https://souffle-lang.github.io/provenance)
  includes minimal-height proof trees. [SWI-Prolog tabling](https://www.swi-prolog.org/pldoc/man?section=tabling)
  addresses repeated recursive calls. Neither was present. With working
  Racket Datalog, SQL and traversal implementations, adding more engines
  would not settle the distinct policy question. Neither is ranked.
- The [ZEN Python binding](https://github.com/gorules/zen/blob/master/bindings/python/README.md)
  executes real decision tables and exposes traces. The next comparison
  uses it as the source engine, including as the oracle for row identities.

Benchmark-only CPython 3.12 wheels on this host contain 92,889,262 bytes
for Z3, 25,992,694 for ZEN and 4,961,120 for Hypothesis plus 132,351 for
its ordered collection dependency. The former two supply native solvers
and the third supplies property generation. No other required Python
dependencies here. Advisory status unverified. No change to opam or CI
installation requirements.

## Separate preparation check

The original runs timed setup in isolation only once per case. The
[review addendum](review_protocol.md) retains that observation and adds
[nine setup samples after warm-up and four query plans](results/preparation.json).
Ranges of medians in ms were 0.00043–0.00113 for Python classes (creating
a callable), 1.926–2.261 for Z3 classes, 0.0031–0.0039 for Python routes,
0.160–0.181 for SQLite and 0.949–1.105 for Z3 counts. Query execution and
checking followed each sample outside the timer. Do not add these numbers
to the earlier warm observations to reconstruct a cold run.

On SQLite 3.45.1, `EXPLAIN QUERY PLAN` for all four versions showed
`SCAN link` for the initial links and `SEARCH l USING PRIMARY KEY (a=?)`
for the recursive join. This establishes an indexed access path on this
host. It supplies no derivation of an individual reachability result.
