# Term Logibra · Phase 46 decision

**Use direct traversal for the retained call graph. Close this investigation
without building a Logibra adapter.** The recipient already has the complete
input and a single rule. It can start at the entry, follow calls and compare
the set it obtains with the set it received. That handles fabricated answers,
omissions and cycles. Check the request separately, even if the answer
matches. An interrupted check leaves the answer undecided.

## Why stop here

The [protocol](protocol.md) required at least one ordinary method to meet
every obligation for this case. [Both passed](comparison.md#results),
including every set on every directed graph of three labeled vertices
and the separate five-vertex controls. This satisfies the stop rule.
No broader Datalog comparison is needed to decide this particular case.

| Finding | Evidence and confidence |
|---|---|
| A recipient can check the complete set with ordinary traversal. | High for this rule. Each discovered vertex has a path from the entry. Once the search finishes, every outgoing edge from a reached vertex has been followed. Induction on path length covers every reachable vertex. Both directions were tested on 12,288 proposed sets. |
| Supplying links can work when the recipient also wants a derivation. | High within the [finite format](README.md#what-the-recipient-should-accept). Of 29,568 records for correct sets, 26,112 carried unacceptable links or ranks. A correct answer alone cannot validate a supplied derivation. Whether anyone needs that extra check here remains unknown. |
| Direct traversal is the simpler default for this request. | High for the measured formats. It needs no parent fields or rank checks and saved 32,256 bytes over 1,536 records. The [timing ranges](comparison.md#work-and-time) overlap. Confidence in a general speed ordering is low. |
| A valid record can answer the wrong request. | High for the tested substitutions. Dropping A→C preserved the answer. Both ordinary methods and [Logibra's ground replay](README.md#what-logibra-checks-today) detected the changed request when given the original. Ground support replay calls the same reasoning code again. No Logibra whole-set comparison was run. |

All three approaches depend on the recipient keeping the intended inputs.
The Python methods share a parser and a graph convention. Checking the
answer against a frozen graph cannot establish that the graph captures
every call in a program. The trial supplies no evidence about adoption,
willingness to pay, general rule engines or production scale.

## Review of the evidence

The project asks that [tests protect concrete threats](../../CLAUDE.md#engineering-principles)
and that [evidence remain specific](../../PLAN.md#rules-for-every-phase).
The review kept the protocol, candidate generator, historical counts,
timing samples and both recipients unchanged.

- Recomputed the reference totals separately from the benchmark code.
  For each graph and entry, intersect all sets that contain the entry
  and contain the destination of every edge out of the set. A closed
  set must include every reachable vertex, and the reachable set is
  itself closed. Generate possible depth-one children of the entry,
  then give each remaining vertex a real edge from depth zero or one.
  This recovers 3,456 valid ranked records and the saved size histograms.
  Rechecked work totals and timing summaries against the saved files.
- The original missing-parent control also lacked the claimed edge.
  Removing the membership check in an isolated copy left all original
  parent trial results intact. With a real edge from an unlisted vertex,
  the altered checker instead tried to read a nonexistent rank.
  The [new test](test_compare.py) gives X or Y an edge into B or C
  and varies only the named parent within each pair of proofs. The
  existing checker accepted all four valid links and rejected all four
  unlisted parents. The altered copy failed all four pairs. This is a
  test coverage finding. The original implementation behaved correctly.
- Other isolated changes were caught by the existing checks. They
  included accepting a superset, omitting closure, permitting tied ranks,
  ignoring an edge, skipping request comparison, overspending by a unit,
  accepting a Boolean version, shortening the path reference and dropping
  a rank from enumeration. The saved totals and ground probe were checked
  by reconstruction or replay. They were outside that mutation sample.
  See the [run record](../../LOG.md#step-463) and [reproduction commands](comparison.md#reproduce).

## What would reopen the question

A concrete recipient would need a requirement the ordinary methods miss.
For example, a reviewer might have to check how conflicting rules from
several sources produced a decision and whether all competing reasons were
disclosed. First obtain an example, the exact review obligation and a
failure of the best ordinary workflow on that example. Faster traversal
alone would leave those questions open. No new implementation or further
phase is proposed on the present evidence.
