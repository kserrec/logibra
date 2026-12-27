# Two more ways to check delegation

Term Logibra · Step 45.11 · Registered before observations

Complete the [graph row](tasks.csv) with SQLite and SWI-Prolog.
Use the [same 35 graphs](graph-inputs.jsonl), [signed definitions and
predictions](graph-protocol.md#meaning-and-predictions) and independent
[matrix reference](graph_reference.py). Freeze the adapters and tests,
collect once and seal all records before grading. Do not rerun or
replace [the first two methods](graphs.md).

## Questions and predictions

1. Can each method return the exact signed relation? Expect both to
   finish all 35 graphs and match both signs on all 15,729 pairs,
   including the diagonal, isolated names, disputes and every empty
   ring. Removing the only start leaves a ring with no signed claims.
2. Can each recover all immediate grounds, including applications
   adding no new fact? Expect 799 delegation applications, 194 distinct
   report occurrences and 62 unrelated outputs across the 35 units
   per method. Compare individual tuples and occurrences before totals.
   A missing application with the correct relation still fails.
3. What evidence is available from the engines, and what must the host
   add? Expect native plans and traces to be useful for diagnosis.
   Test whether these outputs alone identify all immediate grounds
   and survive checking against a separately supplied graph. Keep
   minimal reasons, edits and the nonrecursive ZEN trials separate.
4. Compare cold costs only after agreement on the corresponding
   obligations. Expect the extra process to cost time on small
   Prolog jobs. No steady-state, causal or general speed claim.

## Implementations

* `sqlite` uses Python's SQLite binding in memory, with an index on
  the sending holder. Materialize the recursive common table expression
  once. Use `UNION` to deduplicate signed facts and terminate on cycles.
  Join the resulting relation back to the edges for immediate grounds.
* `logic` uses SWI-Prolog as [registered](protocol.md#methods-and-costs-to-attribute).
  A tabled predicate with arguments issuer, holder and sign collects
  the finite answers. Join the same table to edge occurrences separately.
  SWI-Prolog 9.0.4 runs locally, so the Soufflé fallback is unnecessary.
* Both load ordered report and edge occurrences, carry both signs
  independently and query the enabled context outputs. Keep the sparse
  answers and immediate grounds returned by each engine in the attempt
  log. Use common host code to map occurrence positions to source IDs,
  expand the dense matrix, and order the returned facts for finite
  checking. The host may reorder facts. It may neither supply missing
  answers nor discard extra claims. Save the same compact certificate
  format as Python and use the same [fresh checker](graph_receipts.py).
  Charge all host work and report evidence bytes separately from
  diagnostic logging. Reference grading stays outside method timing.

## Trace control and measurement

Inspect the SQLite query plan and executed statements and the SWI-Prolog
predicate trace on one extra, untimed, unscored control. Use issuer 3,
two positive reports at 0 and one objection at 2. Use edges 0→1,
1→2, 2→1 and 0→2. Expect issuer row `1330`, all others `0000`,
five signed facts, six immediate delegations and three source reports.
Keep the traces separate so tracing cannot affect scored times.

Use the [original seeded order](graph-protocol.md#collection), alternating
the first method starting with SQLite. Preserve the [study budgets](protocol.md#budgets-and-stopping-rules).
One cold attempt per graph and method, 12 s including startup, loading,
answer, explanation, export and checking, 768 MiB per process and
1,800 s per method and separately for reference. No retries. Separate
stops, errors and missing tools from verdicts. Keep all assignments and
measure costs over the full population and the intersection of completed
graphs across the four methods. The two collection periods are separate.
Record process counts, peak resident memory and internal timings where
available. Record Prolog inferences separately. SQLite exposes no
comparable work budget in this binding. Do not equate engine counters.

Reuse the installed SQLite library. For SWI-Prolog, use only Ubuntu
`swi-prolog-core` version `9.0.4+dfsg-3.1ubuntu4` unpacked locally.
The package provides tabled execution and tracing. It costs 1,471,024
download bytes and 5,436 KiB installed size per package metadata. Its
four required libraries (libc, GMP, libtinfo and zlib) are present.
Advisory status unverified. No runtime package, privileged install,
network access during benchmarking or Prolog requirement for offline
record verification.
