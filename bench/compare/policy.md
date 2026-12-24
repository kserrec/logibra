# Term Logibra policy experiment

[Protocol](policy_protocol.md) · [Generator](fixtures.py) · [Full results and witnesses](results/policies.json)

The 38 revisions covered 3,040,304 assignment pairs by direct
enumeration. The 17 violations and 21 permitted changes agreed with
the declared intentions. All 1,864 additional point comparisons checked
the original ZEN documents at and near the cuts against independently
written predicates and the translations. ZEN, Python and Logibra also
agreed on matching row IDs. Three deliberately wrong translations were
caught. Eleven unsupported document or input probes were rejected.

| Search | Detected / 17 | Missed faults | Conclusive preservation | Inconclusive | Reexecuted witnesses | Median ms/pair |
|---|---:|---:|---:|---:|---:|---:|
| Eight fixed ZEN examples | 7 | 10 | 0 | 31 | 46 | 8.96 |
| 64 Hypothesis examples on ZEN | 12 | 5 | 0 | 26 | 67 | 121.33 |
| Python interval cover | 17 | 0 | 21 | 0 | 85 | 0.26 |
| ZEN interval cover | 17 | 0 | 21 | 0 | 85 | 18.23 |
| Z3 | 17 | 0 | 21 | 0 | 85 | 5.90 |
| Logibra interval cover | 17 | 0 | 21 | 0 | 85 | 9.23 |

No false positives, false claims of preservation, invalid witnesses,
timeouts or unknown solver results. Treating a clean sample as a pass
would have yielded 10 and 5 false negatives respectively. Hypothesis
missed all five one-cent shifts on this seed. A boundary-aware generator
could do better. This is a comparison of these strategies, not a limit
on testing. The four complete arms answered all four searches per pair.
The 453 witness entries include repeats across questions. All executed
as claimed on both original documents.

## What was proved

Shipping's intended restriction on a $50 threshold allows members or
promo holders who meet the minimum. Dropping the minimum on the promo
branch allowed **20,000 new assignments** and removed 10,002 old ones.
Logibra found zero cents and a promo. All six methods detected the
violation. Replacing approval by membership instead produced 8,002
gains and 8,002 losses. In the scoped shipping exception 40,004 states
changed, all inside promo. Applying denial unconditionally changed
another 40,004 outside that scope. A count of grants alone misses a
change from no decision to an explicit denial.

The host forms a partition using the union of every lower and exclusive
upper cut from both versions. No admitted comparison can change truth
inside a cell. One representative per flag assignment and cell therefore
covers this grammar. That argument relies on the validated translation
and the specified semantics of collect, exact cents and pure Boolean
guards. Z3 directly searches the restricted integer domain. The other
complete arms used 648 representatives each across all pairs. Logibra
supplies signed rule closure on facts already reduced by the host.
It does not discover amount boundaries. Native ZEN is evaluated over a
host-generated cover. No native ZEN equivalence feature is assumed.
Checking source witnesses proves their behavior there. Testing selected
translation points cannot prove an arbitrary engine implements the
grammar everywhere. No claim extends to other JDM expressions, first-hit
ordering, unbounded inputs, floating prices or external services.

The searches are for behavioral changes, gains, losses and violations
of declared intent. A valid restriction may still be a business mistake.
The implementation of intent itself needs review. Fixed rows and seven
mutation types across five families are correlated, not a sample of
production defects. One timing per pair includes search and witness
extraction (Logibra starts one process per pair, Z3 builds constraints,
Hypothesis generates points). Median loading of two ZEN graphs took
0.183 ms and translation 0.089 ms. The independent full enumeration
took 138.59 ms median. Reexecution and differential tests are separate.
For these inputs exhaustive interval checking in Python is the simplest
successful method. Logibra had no detection advantage.

## Fresh cases after review

The main author knew the original mutations and expected outcomes. The
searches received no known failing input or oracle result. To reduce
selection effects, the [review protocol](review_protocol.md) froze a
second generator before drawing 24 new pairs, using the same unchanged
six searches. Each old table had four signed rows. A separate array
calculation scored 1,920,192 assignment pairs using the guards before
translation. Only the four rotations preserved the full state. All
20 other edits changed behavior. The one-cent edits affected only 2–4
assignments each. See [all outcomes](results/holdout.json).

| Search | Detected / 20 | Missed faults | Conclusive preservation | Inconclusive | Reexecuted witnesses | Median ms/pair |
|---|---:|---:|---:|---:|---:|---:|
| Fixed examples | 11 | 9 | 0 | 13 | 30 | 8.94 |
| Hypothesis | 16 | 4 | 0 | 8 | 46 | 126.42 |
| Python cover | 20 | 0 | 4 | 0 | 58 | 0.84 |
| ZEN cover | 20 | 0 | 4 | 0 | 58 | 46.92 |
| Z3 | 20 | 0 | 4 | 0 | 58 | 7.22 |
| Logibra cover | 20 | 0 | 4 | 0 | 58 | 24.63 |

All 308 witness entries were valid in both source documents. No false
alarms or false declarations of preservation. Both sampled methods missed
all four cent changes. These cases exercise preservation only. The author
knew the distribution and the test uses one seed. The original and new
populations should be interpreted separately. Only the [implementation
exercise](effort.md) withheld the case design from the programmers.
