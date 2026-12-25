# Term Logibra Step 41.1 · Signed catalog protocol

Freeze before collection at `7f69ab06f429f9921f5b28d0856c226e15fb25c9`.
Apply the [compatibility matrix](README.md). This is attribution
only. No optimization, new semantics, limit increase or speedup claim.

## Inputs and predictions

Use the unmodified [Phase 37 generator](../compare/scale.py) for
every recorded alternating people size (1 through 128 by doubling)
and inconsistent conflict size (1 through 256 by doubling).
Keep the original work, status, completed counts and complete record
lengths. In written order odd labels are yes and even labels open.
The two contradictory facts make *every* checked conflict label a
conflict, including labels with no contradictory facts of their own.
Expect partial work at people 64 and 128 (22 and 6 rows), conflict
128 and 256 (99 and 50). The remaining entries are unchecked.
Require the exact [40.1 records](baseline.jsonl) on people 32 and 64.

Add the following small controls with the same Reader question.

- Alias equals Ada, with two written Reader facts for Ada, one quoted.
  Two distinct yes rows, in that order.
- Ada is a Reader but not Staff, Ben is a nonreader, Cal is Staff,
  and an unnamed Reader is Staff. Expect yes, no, open. Add a Reader
  denial for Ada and expect three conflicts.
- One unnamed Reader and no named objects. Complete, consistent and
  empty. Contradict the witness and expect an empty inconsistent base.
- A declared Reader with a named object but no membership. Expect open.
  An undeclared predicate is a name resolution error before enumeration.
- Include the existing [binding controls](../../test/test_bindings.ml)
  for oversized claims, unknown atoms, admissibility and small models.

Predict one template reservation, one initial preparation, source
reservation, base consistency search and source replay per scan.
For every completed row add one grounding, preparation, source
reservation, consistency search and source replay. On a consistent
base add a positive check under denial then a negative check under
the query, each with its own replay. On a conflict expect neither.
On partial work include the attempted next row and every operation
actually entered up to exhaustion. Each saved enumeration check
and replay should induce one further scan. Expect shared input lists
and fresh vocabulary lists across rows. Count materialized structures
separately from charged work and measured bytes.

Hypothesis on people 32 and 64: the combined searches and source
replay take more than half the measured scan CPU, with repeated base
search and replay alone taking more than preparation. On conflict 64
expect a larger share in preparation than on people 64. Use the
median of three separate instrumented scans for each share. If the
largest cost is assumption-dependent, do not extrapolate it to a
safe reuse opportunity.

## Checks and allowances

Compare unmodified release builds of 39.1 and the immediate parent,
with identical release inputs, compiler IDs and process checks. Use
a private third copy with measurement hooks in the signed operations.
Report its own real compiler ID and require rejection of the original
pin. Compare the exact output, evidence, work and unchecked suffix.
Cross-replay with the externally held request, including a wrong
request and too little verification work. Preserve failed observations.
If a record reaches a separate evidence ceiling, classify the stop
and retain the scan without claiming a checked round trip.

Independently compute the template and catalog reservation, then
the base threshold from a fresh consistency report. Construct the
canonical ground claims from the ordered catalog, charge their byte
costs and use fresh ground reports to predict every reachable
completed prefix and the first unreachable row. Around the base
and each completed prefix test one below, exact and one above.
Also check zero, one and 8,000,000 ±1, clipping only the effective
limit. Require the first error before the base, otherwise exactly the
completed rows with complete evidence, candidate mentions and ordered
unchecked suffix, precise work and recovery. Compare both ordinary
builds. No guesses about unvisited rows or extra work beyond the cap.

## Measurement

Use [40.1's native client](probe.ml), release profile, locked compiler,
Linux procfs, no new dependencies. Use the same warm-up and one
timed call per stage. Alternate launch order for four paired runs
per case in equal-length build directories. On people 64 instead
use eight pairs at root lengths 24, 33, 128 and 256 bytes, once
in each order per length with unchanged probe bytes. Record elapsed
time, CPU, allocation, collection counts, live words after collection
and process peak. Keep the [earlier alert](phase40-review.md) visible.
Use medians and ranges as descriptions. Flag differences in median
peak or allocation above 5% for examination. No gain or regression
decision from these small samples.

In the instrumented copy measure the scan separately from serialized
verification. Count calls, failures, charged units and actual CPU,
elapsed time and allocation at disjoint sites. Record any residual.
Timers include instrumentation overhead. Never use logical charges
as an estimate of duration. Use no random cases. Limit each measured
child to 12 seconds and 768 MiB virtual memory, each build to 600 s,
and each collection series to 900 s after setup. Partition boundary
checks in advance so no large grid must run in a single child.
Retain partial files and errors. Do not retry timed observations.
