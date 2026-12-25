# Step 43.5 · Reading finite interpretations by rank

[Protocol](ranks-protocol.md) · [Larger batches](ranks-repeat.md)
· [Prototype](ranks_view.ml) · [Temporary builds](ranks_builds.py)
· [Collector](ranks_trial.py) · [Reader](ranks_report.py)
· [Work log](../../LOG.md#step-435)

**Keep the release solver.** The private candidate eliminated almost
all temporary structures on the two size-three questions. Checked
asks allocated 63.72% less on visits and 59.19% less on counted
relations. In both series every paired comparison of checked ask
times on those targets favored the candidate. Neither target passed
the timing calibration rule, even in the larger batches. A changed
compiler fingerprint independently
blocks adoption. The same interpretation limits and worst-case
number of visits still apply.

## How much it cost

The [original series](ranks/cost.jsonl) used one timed call per
size-three batch. The [confirmation](ranks/repeat.jsonl) increased
that to 32 calls on visits or eight on counted relations. Each row uses two
separate launch orders with nine fresh pairs each. Times are wall
milliseconds per checked ask including automatic verification.
Noise compares the 39.1 and parent builds of the same release code,
using the higher of the two eighth-smallest absolute relative
deviations. The [10% ceiling](ranks-protocol.md#cost) applies even
when all nine comparisons improve.

| Case | Batch | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise |
|---|---:|---:|---:|---:|---:|---:|
| Visits, 3 | 1 | 22.512 | 12.052 | 23.293 | 12.023 | 16.47% |
| Visits, 3 | 32 | 19.531 | 10.430 | 19.907 | 10.000 | 15.21% |
| Counted, 3 | 1 | 144.467 | 73.783 | 150.748 | 73.851 | 16.31% |
| Counted, 3 | 8 | 146.950 | 74.063 | 150.049 | 74.757 | 10.86% |

The following medians use the first launch order of the larger
batches. The public evidence check takes the answer, export writes
the checked record, and replay checks the serialized bytes against
the request. Calling every operation would repeat verification.
A saved record is 1,437 bytes for visits and 1,957 for counted
relations at size three.

| Case at size 3 | Operation | Parent CPU ms | Candidate CPU ms | Parent bytes allocated | Candidate bytes allocated |
|---|---|---:|---:|---:|---:|
| Visits | Ask | 19.4363 | 10.4179 | 27,449,092 | 9,958,860 |
| Visits | Check | 9.5997 | 5.0239 | 13,729,740 | 4,993,004 |
| Visits | Export | 0.0088 | 0.0097 | 13,612 | 13,612 |
| Visits | Replay | 9.6703 | 5.0955 | 13,770,652 | 5,033,916 |
| Counted | Ask | 146.4365 | 73.8486 | 223,982,136 | 91,415,208 |
| Counted | Check | 73.7741 | 37.2206 | 111,854,392 | 45,651,584 |
| Counted | Export | 0.0120 | 0.0125 | 13,416 | 13,416 |
| Counted | Replay | 73.2495 | 37.3720 | 111,894,112 | 45,691,304 |

The allocation result is strongest. Both orders of both runs
cleared the allocation rule on all seven successful asks. Allocation
on both capacity refusals matched. Median peak resident memory stayed
within 1% on the size-three targets in the larger batches. In the
[81 separate retention probes](ranks/live.jsonl) the deltas with the
answer held matched across all three builds. Visits held 218 words
and counted answers held 261. The converse held 248 and refusals 12.
Every probe returned to the warmed live heap after release. Each
process measured one additional call. This cannot establish long-term
memory stability.

Some adverse observations deserve attention. On the one-person
counted question the second order's paired median wall ratio reached
1.076 in the initial study and 1.010 in the repeat. The converse
check and replay each allocated an extra 160 bytes per call in the
initial study. Both release paths already reconstruct every supplied
model there. The new dispatch can add overhead without avoiding
any of that reconstruction. The two-person visits timing qualified
only in the larger batches and the two-person counted timing qualified
only in the first series. No metric crossed the calibrated regression
threshold where calibration was usable. High noise elsewhere leaves
regressions unresolved.

The larger size-three whole-process comparisons did qualify. Those
include launch, warm-up and several separate operations. They cannot
substitute for the declared primary ask metric. The reader returns
both series, ranges, paired ratios and calibration for each case.
Any integration would require a decision allowing truthful compiler-
specific project IDs and new reproducible evidence on timing under
the existing controls.

## Which work disappears

The [finite solver](../../lib/tfl/finite.ml) numbers every possible
interpretation. For two people and two names, the first four ranks
all have an empty relation. They differ only in the two owner digits.
At rank 4 both names designate person zero and the only edge is
zero to zero. That witnesses both directions of a visit. At rank 10
Ada is zero, Ben is one and the only edge goes from zero to one.
The converse is therefore open. The first counterexample must stay
at rank 10 even if another model would be cheaper to return.

The parent constructs owner, membership and tuple lists for every
rank and indexes them before testing the premises. The disposable
candidate precomputes digit divisors and offsets of contiguous class
and relation bits. To read a tuple, multiply the current offset by
the carrier size and add each coordinate in role order. The resulting
offset selects the bit within that relation. The implementation
uses the original space constructor, the interpreter's original
quantifiers and the counted procedure's original short circuits.
The [build script](ranks_builds.py) redirects coordinate reads only
in the generated evaluation path. The ordinary work for decoding and
for each active coordinate is still debited in the original order.

Search materializes a structure for each model it returns. A supplied
model still goes through original rank reconstruction, equality and
indexed evaluation. Each closed obligation gets a fresh layout and a
full scan. No search answer, index or partial result is passed to
that scan. The two paths share the rank evaluator, so this automatic
check can share a decoding error. The comparison also uses the old
implementation and a [separate Python enumerator](ranks_oracle.py).
The latter implements only the two example vocabularies.

## Correctness and work

The [checks](ranks/check.jsonl) retain stream digests and summaries.
Two observers wrote a binary stream with every charge and every
obligation and rank, including automatic checking, external evidence
checking and replay. The collector compared the actual ordered
streams before hashing them. Only the independently counted marker
for creating a full structure is removed from that comparison.
The instrumented copies supplied no timings. These counts are for
the primary ask, including its automatic check.

| Question | Search visits | Checking visits | Full structures before | Full structures after | Work |
|---|---:|---:|---:|---:|---:|
| Visits, 1 | 6 | 4 | 10 | 4 | 1,043 |
| Visits, 2 | 74 | 66 | 140 | 4 | 21,767 |
| Visits, 3 | 4,628 | 4,610 | 9,238 | 4 | 2,495,281 |
| Counted, 1 | 24 | 10 | 34 | 4 | 1,335 |
| Counted, 2 | 300 | 258 | 558 | 4 | 30,811 |
| Counted, 3 | 32,916 | 32,770 | 65,686 | 4 | 6,399,127 |
| Converse, 2 | 21 | 3 | 24 | 6 | 2,494 |

* The original visits question and counted relation each repeat
  their premise as the goal. Each succeeds with two returned models
  and two reconstructed models. The other side needs an exhaustive
  scan. The open converse needs three models in each pass.
* The five size-one and size-two requests covered 394 interpretations
  in total, including a second traversal of the same 64 structures
  for the converse. Both observers and Python agreed on the coordinates
  and the three obligations in all 1,182 comparisons. Independent
  enumeration through size three also matched first ranks and complete
  exhaustion. Size four requires 1,048,576 or 16,777,216 interpretations
  and both requests stopped at the 131,072 limit before any visit.
* The two strict builds, candidate and two observers matched the
  [43.4 records](profiles/check.jsonl), including diagnostics and
  the relations, finite and teachers tour sections. The original
  bytes replayed and re-exported on each build. For all seven
  successes the three uninstrumented builds tested short, exact
  and neighboring budgets, mid-search and mid-check stops, nine
  evidence alterations, a changed premise list and successful
  recovery. Damage included a rank-zero model with the correct
  structure for that rank which fails the premise. A forged closed
  side with the correct interpretation count still failed.
* The parent and candidate each passed 139 native checks across
  seven suites. These include aliases, permutations, projection,
  shared witnesses, invalid supplied structures, empty carriers
  and counted ternary interpretations. The release and all private
  variants passed the process controls and replayed 53 frozen
  records each. The project fingerprint is different on the
  candidate and each observer. They rejected the original approval.
* A separate interface comparison on the five fresh builds found
  identical `counted_finite.mli` files. The timed prototype preserved
  all 18 inferred value types in `Finite`, but placed `replay_with`
  before `search` because it defines search and replay together.
  The raw signature therefore differs. Tracing the obligation also
  specializes the side argument of `replay_with` in both observers
  and `search_with` in the parent observer. Keep these diagnostic
  builds private. Neither was used to measure performance.

## Reproduction

Use a Linux checkout with the full history and the locked OCaml
switch. The reader and tests also work on a source export with
Python 3.12. The last command creates a new directory and runs both
series. The original collector alone runs the initial series.

```sh
python3 -IB bench/performance/test_ranks.py
python3 -IB bench/performance/ranks_report.py bench/performance/ranks
opam exec -- python3 -IB bench/performance/ranks_repeat.py /tmp/logibra-43-ranks
```

For the separate signature check, run the following in each
temporary build root after `ranks_builds.prepare` and before cleanup.
Compare the complete output, including declaration order.

```sh
ocamlc -I _build/default/lib/tfl/.tfl.objs/byte -open Tfl -i lib/tfl/finite.ml
```

The four archives predate a stricter type check for malformed
budget replies in the Python oracle. The reader pins the original
files by digest, checks the revised oracle and validates those
same observations again. Fresh runs use the revised oracle.

The [retention client](profiles_supplement.py) deliberately keeps
its prepared closure live without calling it again. The compiler
reports warning 5 for ignoring this function value. Temporary build
paths may affect executable hashes. Use the recorded compiler stamps,
locked versions, role checks and deterministic responses when
comparing new runs. No network service or installed engine is needed.
