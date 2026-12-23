# Phase 12 review of numerical relations

## Scope and result

The close read covered the four [counted operations](numerical-relations.md),
their interfaces and all four test files at `4450d1d`. It included the
changed parts of `binary_form.ml`, `finite_structure.ml` and `finite.ml`,
from compiling restrictions through checking an interpretation by rank.
I traced the calls into tokenization, role decoding, unary validation,
source limits, shared work accounting and answer selection. I skimmed
the surrounding plan, earlier audits, build and installation rules.
Unrelated calculi, the legacy translation client and generated graph
files were outside the logic review.

No wrong verdict or accepted false proof was reproduced in the original
implementation. The tests did miss real changes in behavior in isolated
copies. The [project rules](../CLAUDE.md) say “Tests protect concrete
threats” and “Do not add coverage filler.” The added cases protect
specific results, refusals or evidence. No production code changed.

## Independent checks

**Two premises and a three-place relation.** A separate enumerator
evaluated 48 statements about teachers giving books to students.
It used some or all teachers, either predicate sign, some or all
books, and six choices for the student count. Those choices were at
least one or two, at most zero or one exceptions, and exactly zero
or one. For example, a negative predicate tests the negation of the
whole assertion about books. Every unordered pair of premises with
repetition was combined with every question, for 56,448 decisions.

The enumerator used direct counts of recipients per teacher and
book. For each student population from zero through four, it listed
all multisets of zero through three book counts for one teacher, then
all multisets of zero through three such teachers with the same book
population. For each of the 11,887 populations it evaluated all 48
statements with ordinary existential and universal tests. Intersecting
the sets of populations for the premises and each question polarity
gave the expected verdicts. This does not use the solver's procedure
for closing sets of counter vectors.

These bounds cover the specified family, even for infinite models.
When there are more than four students, keep up to two recipients and
two nonrecipients per book and fill to four on a side already at two.
Each teacher and book can use different subsets of the same four
students. For each of the three statements, keep a witnessing teacher
for a true existential or a counterexample for a false universal when
one is needed. At most three teachers suffice. Apply the same argument
to books for each retained teacher. If the original book population
exceeds three, fill each teacher's selection to three using any other
original books. The three book indices can be reused across teachers
because the relation can be chosen independently for each teacher.
This proof uses the restricted outer quantifiers in this experiment.

| Verdict | Expected | Disagreements |
|---|---:|---:|
| Yes | 8,663 | 0 |
| No | 8,663 | 0 |
| Open | 36,434 | 0 |
| Conflict | 2,688 | 0 |

**Supplied structures.** A second driver used seed 12321 and 500
examples at each arity from two to nine. It assigned the points
directly to bits in a tuple index according to a shuffled permutation,
then counted successes on carriers of size zero, one and two. The
sample included repeated classes, both predicate signs, minima through
two, exact zero through two and zero or one exceptions. All 4,000
answers agreed. Higher arities here are sampled. The original
[finite census](../test/test_counted_finite.ml) still checks every
two-point interpretation of its chosen three-place vocabulary.

## Which faults could pass?

Each experiment changed one expression in a separate build, ran the
affected suite and tried its other affected Phase 12 suites if the first suite
passed. The driver restored the original bytes, checked all four module
files and reran the clean target before moving on. The first sample includes
changes to search alone, replay alone and code shared by both. A
compiler rejection does not count as a test failure.

| Suite | Faults tried | Caught before | Missed before |
|---|---:|---:|---:|
| [Syntax](../test/test_counted.ml) | 10 | 7 | 3 |
| [Finite](../test/test_counted_finite.ml) | 10 | 6 | 4 |
| [Rules](../test/test_counted_rules.ml) | 16 | 4 | 12 |
| [General](../test/test_counted_general.ml) | 24 | 17 | 7 |
| Total | 60 | 34 | 26 |

The original suites already caught misplaced counts, broken object
order, lost parent checks, reversed exception transfers, weakening
through equality, wrong counter caps, premature stopping by the
number of states, omitted proof layers and inconsistent witness widths.
The remaining faults below passed the original suites. They describe
deliberate changes to the test copy.

| Deliberate change | What the added checks protect |
|---|---|
| Allow `=` after minus. Skip the canonical read. Charge a constant 128 for reading. | Reject both minus spellings before `=`. Enforce the byte limit after printing. Even discarded leading zeros cost work. |
| Ignore unary predicate negation. Always store the subject at coordinate zero. | Count successes and exceptions on a supplied class. Rotate the subject across every coordinate at arities two through nine, checking an adjacent wrong tuple as well. |
| Accept any finite conflict. Give automatic finite verification a second budget. | A complete proof for one polarity cannot establish a conflict. Checking a supplied proof can fit when generating and checking it together cannot. |
| Allow first line zero. Ignore the line number, the source or the profile. Accept an unfinished chain. | Reject invalid premise indices, renumbered steps, a respelled goal, an unrelated profile and all tested proper prefixes of the teachers proof. |
| Take the smallest population or largest loss. Ignore an exact population. Remove the ceiling on addition. | The best premises in either order imply four and leave five underived. A transfer at 10¹² succeeds and a larger allowance cannot establish it. |
| Skip the verb comparison. Compare sorted roles. Give rule replay a fresh budget. | A direct proof remains affordable with 32 unrelated lines. Searching the long side premise on each unrelated line uses up the budget. Verification alone fits the smaller teachers allowance. |
| Admit a primed name. Reduce the width limit by one. | Check both prime spellings and the final permitted bit, including the question. |
| Skip the branch with the question. Accept an empty conflict. Compare only the lengths of proof layers. Move witness negation to the penultimate participant. | Check both sides separately. Change bits without changing layer lengths. Distinguish no books from a mixture of delivered and undelivered books. |
| Give general replay a new budget. | A two-book proof verifies separately at 3,500 units. Asking and verifying it together must stop at that allowance. |

The tests use deterministic local inputs. The review found useful
tests with incomplete assertions. It found no reason to delete a
test, no observed flakiness and no need to reorganize the modules.

### Independent review

A fresh reviewer checked the induction over the remaining participants,
the argument for common finite sizes even with infinite domains, and
the proof checker. The reviewer found no production counterexample.
The review exposed ten more failures that the first revision missed.
Each of these passed the first revision in a separate build.

| Deliberate change | What distinguishes it |
|---|---|
| Swap the first two object restrictions or reverse the object restrictions with three or more objects. Return false for every negative unary predicate. | Rotate distinct participants of arities two through nine and test every adjacent exchange. Both full and partial class overlap are needed to check negative predicates. |
| Check only the question bit on models for the affirmation or denial. Allow unequal student populations under different teachers. | Change premise truth while leaving the question bit correct on each side. Vary the row for the second teacher without changing the first teacher's gift. |
| Allow the wrong sign on a population or exception premise. Remove the upper bound on an index into the original premises. | A negative predicate on either side premise changes its meaning. References to line seven in a six-premise proof must fail cleanly for both rules. |
| Clamp an exact count above 10¹² to the maximum. | Try each quantity at the ceiling and one above in both subject and object positions. |

Two tests needed more work after trying the faults again.

* Giving just the rank checks a fresh budget still left the model
  checks on the original allowance. Both versions stopped at 25,000.
  Reconstructing 256 ranks and two witnesses used 2,322 units of
  31,121. At 30,000 the altered version could finish. The original
  correctly refused. The test allows standalone replay at that limit.
* A tuple initialized to zero could mask the missing subject assignment
  once the subject itself was zero. A second reviewer identified the
  same issue. Points one through the arity now identify the participants.
  Zero always denotes a nonmember.

The second review suggested two additional distinctions. A model
satisfying just one premise must fail even if it gives the right
answer to the question. The test uses both premise orders. And a
source can be too long even if trimming it would leave just five
bytes. The tests missed both deliberate faults before these revisions.

## Resource and packaging checks

Phase 12 adds typed OCaml calls. No new CLI, JSON, network, filesystem
or process entry point was found. The review checked malformed
coordinates and evidence, cyclic witness lists, work exhaustion,
source expansion, class sizes, count ceilings and recovery. A request
with a threshold of 10¹² stopped at the default work limit for both
an inner minimum and an outer exception allowance. The work limit
counts logical operations. It does not imply a wall-clock deadline.

Both opam manifests passed lint. All 299 staged installation entries
were present. The Phase 12 history scan found no match for the sampled
credential patterns. The workflow still grants read-only contents
access and pins actions by commit. GitHub reported that Dependabot
alerts are disabled. The [OCaml advisory snapshot](https://github.com/ocaml/security-advisories/tree/70c753ab9a58d30003c3edf6cf15c2e7d2846d48/advisories)
and the project lock matched the [prior package review](../SECURITY.md#audit-history).
The package and workflow permissions stayed the same.

## Final verification

The revised suites caught **all 72 distinct faults** across the runs.
The first 60 were tried against the original suites. The 12 from
independent review were tried against the revisions that prompted
the comments. After correcting a test, I reran the faults it could
affect, including all 13 finite faults when the tuple fixture changed.
The final read confirmed that an invalid witness fails exactly one
premise in either order, that zero cannot silently fill a tuple
position, and that the raw byte limit is tested independently.

OCaml 4.14.5 built the install targets. The 19 relevant executables
passed twice before and after the review, with 174 groups originally
and 183 now. The four Phase 12 executables run directly without
process fixtures. Elapsed seconds include process startup and vary
with other local builds.

| Suite | Original groups | Seconds | Final groups | Seconds |
|---|---:|---|---:|---|
| Syntax | 5 | 0.024, 0.015 | 6 | 0.051, 0.059 |
| Finite | 6 | 2.930, 2.242 | 8 | 1.983, 1.976 |
| Rules | 5 | 0.181, 0.120 | 8 | 0.098, 0.099 |
| General | 6 | 1.593, 0.974 | 9 | 1.457, 1.000 |

The other 15 suites covered the answer policy, binary and scoped
terms, polyadic relations and ground tuples, finite structures and
decisions, numerical models and rules, Szabolcsi, proportions and
the three exact procedures. A supplementary full `dune test --force`
run in a separate copy used the local OCaml 4.14.4 switch with the
legacy translation test dependencies. Subsequent `dune test` runs
checked the revised files there. The full run is a development check.
The long oracle and differential runs for inference changes did not
apply to these test and documentation changes.
