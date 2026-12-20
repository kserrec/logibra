# Signed unary class decisions

Term Logibra · `signed-terms-0.1` · Step 7A.3

This profile decides consistency, ground questions and equivalence of
two propositions under the same class interpretation. The
[solver](../lib/tfl/signed_terms.ml) takes checked syntax. The
[typed operations](runtime-api.md#signed-class-operations) verify every
result before returning it. Use [the three signed commands](command-line.md#signed-class-commands)
or their [JSON-lines forms](runtime-api.md#signed-answer-records).
Existing commands retain their
[profile selection](ordinary-tfl.md#selecting-a-profile).

## What a term means

Use the [unary grammar and bound](core-language.md#extending-the-bound-to-boolean-unary-terms).
Admit only level-zero classes, fixed names, whole-term complements and
finite signed intersections. The [notation map](signed-dyads.md) records
the printed associations and the fixed-name convention. The procedure here follows the local class
interpretation. No new connective is needed.

For a program, every atom of the question must occur in a premise,
including atoms under a minus. Identify each atom by its name and star
flag. Count a fixed name even if it occurs only in the predicate of a
vacuous inclusion. A general atom can be empty. A fixed name denotes
exactly one individual. Different names may denote the same individual.
The domain may include unnamed individuals.

## Building a model

Call a required individual a **point**. Start a point for every fixed
name and another for each particular proposition. Each point carries
the names that must denote it and a list of requirements it must witness.
Every universal applies at every point. A wild subject is a fixed name,
so its universal reading suffices.

1. For each point, first try keeping it separate from every other point.
   Its own names are true there and all other names are false. Evaluate
   the universal constraints and its witness requirements. To witness
   `+S−P` require S and the exclusion of P together. To satisfy `−S−P`
   rule out simultaneous membership in S and P.
2. Evaluate terms under a partial assignment. A known false member makes
   an intersection false. An intersection with every member true is true.
   Otherwise choose an unresolved atom, preferring a required value to a
   choice among alternatives. Check the false case and, if it fails, the
   true case. Stop on a violated requirement or when all are true.
   A successful assignment may set remaining general atoms false. It
   returns the increasing list of true atom IDs for that individual.
3. If a point cannot be separate, try it again with other names free.
   Failure here rules out the point under any identification. Otherwise
   join the point in turn to each other point carrying at least one name.
   Combine all requirements and names, then check the resulting list.
   Stop on a model or retain a refutation for every choice. If there is
   no other named point, the first failure is already unconditional.

**Why this decides consistency.** A value determined under a partial
assignment holds in every completion by induction on the term. Trying
both values of an unresolved atom exhausts that choice. Separate
successful assignments give a model with one individual per point.
Each name is true at its owner only. All witnesses and universal
requirements hold. No points gives the empty model.

Conversely, take any model of the requirements. Map each point to
its name's denotation or to a witness of its particular. This map
need not be injective. If the image of a failed point carried only
its own names, membership of the general atoms in that model would
solve the separate test. Thus it carries another name, and the owner
of that name has the same image. At least one attempted join preserves
the map. Two unnamed points never need to be joined to each other.
No rule imposes an upper bound on a general class other than through
the fixed names and the per-individual constraints.

Each local split assigns one more atom. Each join removes one point.
For a atoms and k names there are at most 2ᵃ complete valuations per
local check and at most k choices per join, with depth below the initial
point count. Time and proof size can grow exponentially. The procedure
visits subterms as needed. It never expands the input into a list of
all possible conjunctions.

## Questions, equivalence and evidence

For `ask`, apply the [checked answer policy](database-answers.md#decision-table)
with the larger grammar. Test consistency first. Check K together with
the denial of Q, then K together with Q. Denial flips the outer quantity
and quality, preserving wild quantity and both original term trees for
evaluation. The displayed denial uses the existing canonicalizer and
may reorder terms or flatten a positive intersection.
Each completed test returns a model or a refutation.

For equivalence, take the union of both vocabularies, with no additional
premises. Try left true with right false, then right true with left
false. Exactly two refutations prove equivalence. A model on either
side exhibits a disagreement. For `+a+a` and `−(−a)+a`, the empty
domain satisfies just the second. Two people of whom just one is in a
satisfy only the first. The [one-world truth table](ordinary-tfl.md#statement-semantics-must-be-explicit)
has a different domain assumption.

Number the sorted vocabulary from one. A name starts at its atom ID.
Witnesses use vocabulary size + 1 + occurrence ID. Occurrences start
at one in premise order, with zero reserved for the extra assumption.
Witnesses precede owners in the initial point list. Joining a point
retains the target's ID and position among the surviving points.

- `Fails` cites a requirement false under the current partial assignment.
  `Cases` gives an atom and both children, false first.
- `Impossible` supplies a local proof with other names free.
- `Join` supplies a local proof with other names false and one child
  for each other owner in order. Each child checks the joined problem.

The caller shares one budget across the checks. The solver charges for
vocabulary entries, term construction, visits, model rows, searches
and joins. Each local choice and each search reserves space for a proof
node before expansion. Exceeding the allowance withholds the result.
The [independent tests](../test/test_signed_terms.ml) compare each side
with the census and evaluate the original formulas on every returned
model in the comparison grid.

## Independent replay

The [verifier](../lib/tfl/signed_replay.ml) takes the original syntax
trees, dictionary and evidence. It builds no search expressions. For a
model, validate increasing, in-range IDs, exactly one denotation per
name and a maximum of vocabulary size + premise count + 1 rows.
Evaluate membership at each point directly on the original terms.
Require every premise and, for a side test, the specified truth of the
original question. A countermodel must actually falsify the question.

For a proof, rebuild the initial points and track the witness occurrences
attached to each. A point may cite only one of its own witnesses or
a universal requirement. A local case must select a still-undecided
atom and give both subproofs. In a partial assignment an intersection
is false if any signed component is false, true if every component is
true and undecided otherwise. A leaf must demonstrate a definite failure.
For a universal this needs definite subject membership and a definite
predicate violation. A witness fails when either required part is
definitely false. Check a join against every other named point exactly
once and in order, preserving both sets of witnesses in each child.

For example, from `±Ada*+(+Reader−Staff)` ask `±Ada*+Reader`.
The dictionary is Ada*, Reader, Staff. At point 1 the name is true.
Split on atom 2. If false, premise 1 fails. If true, assumption 0
denying the question fails. This refutes the denial. One individual
with row `[1,2]` satisfies the premises and the positive question. The
proof needs no choice about Staff. The model must exclude Staff.

For equivalence the input list is left then right. In each direction
the proof's local occurrence 1 is the proposition assumed true and 0
is the denial of the other proposition. Thus the reverse direction
uses the right input as its premise.

## Direct rule replay

Term Logibra supports a [typed check of direct derivations](runtime-api.md#direct-signed-derivations)
in addition to the semantic certificate. A derivation lists a rule and
the text of its conclusion on every line. `Premise n` cites the original
occurrence n and its source span in the verified report. `Line n` cites
an earlier conclusion. Both start at one. No temporary assumption is
available. Every line must lead to the final question. Check each claim
and the goal using structural equality after the existing level-zero
[canonicalization](core-language.md#6-printing-and-canonical-identity).

An address starts at `On_subject` or `On_predicate`. Follow `Occ_neg`
through a whole complement and `Occ_at i` into compound member i.
Member indices start at zero in **written** order, before normalization.
The empty path selects the whole term. A missing address fails.

| Rule | Required evidence and inference |
|---|---|
| `Add (a, b)` | Both predicates are affirmative and the subjects have the same canonical term. Parent b is universal or its subject is a fixed name. Keep the quantity of a and intersect the two predicates. |
| `Simp (a, position, i)` | Delete member i of a compound at a positive occurrence in a. A minus at the root gives negative polarity. Every complement and negative member flips polarity. A lone remaining negative member becomes a whole complement. |
| `IN a` | Keep the subject and quantity, reverse predicate quality and complement the **entire** predicate. |
| `Identity (equality, host, position)` | An affirmative statement between two distinct fixed names proves co-denotation. Replace one specified occurrence of either name by the other in the host. This includes negative occurrences. |

For **introduction**, a witness to `+A+B` must satisfy `−A+C` at that
same individual. Thus `+A+(+B+C)` follows. With a second particular
`+A+C`, the two witnesses may differ. Two assertions about a fixed name
share its unique denotation. To use a negative predicate as a positive
term first apply `IN`, as in `−A−B` to `−A+(−B)`.

For **elimination**, deleting a conjunct enlarges an intersection.
Positive occurrences preserve that implication. At a negative occurrence
the implication runs backward. From `±Ada*+(+Reader−Staff)`, deleting
member 1 gives `±Ada*+Reader`. Deleting member 0 gives
`±Ada*+(−Staff)`. Applying `IN` yields `±Ada*−Staff` by double
complement. Excluding an intersection does not exclude each conjunct.

For **identity**, `±s*+t*` puts the unique s in the singleton t. These
two singletons have the same members, so replacing one by the other
preserves truth even under complement. With `−D+(+A−s*)` this gives
`−D+(+A−t*)`. The two premises `±s*+A`, `±t*+A` instead allow distinct
individuals in A. Both a common denotation and two denotations are
possible. An affirmative statement between general terms does not
supply identity.

The [checker](../lib/tfl/signed_derivation.ml) visits the supplied lines
in order and rebuilds one result per rule. Parent indices must decrease
backwards, and every line except the last must be cited. These conditions
exclude cycles and unused branches. Each use of a parent is charged
before rebuilding and canonicalizing the claim. The checker establishes
the supplied derivation only. It makes no completeness claim for the
four rules or for the legacy proof search.

The [inclusive union example](signed-dyads.md#what-can-be-flattened)
uses existing signs and complements. The checked conjunction pages
do not establish a new notation for disjunctive or implicational terms. This profile
adds no such connective or derived rule. A new operation needs its own
source check, equivalence argument and roadmap step.

## Acceptance examples

| Premises | Q | Outcome and evidence |
|---|---|---|
| `−X+(+Y+Z)` | `−X+Y` | Yes. A counterexample would have X and lack Y, contradicting the required intersection. The empty domain models the premises. |
| `−X−(+Y+Z)` | `−X−Y` | Open. One individual in X and Y outside Z refutes Q. The empty domain satisfies Q. |
| `+A+B`, `+A+C` | `+A+(+B+C)` | Open. Let A contain two people with just the first in B and the second in C. A single person in all three classes instead satisfies Q. |
| `±Ada*+(+Reader−Staff)` | `±Ada*+Staff` | No. The unique individual named Ada is required to lie outside Staff. |
| `±Ada*+(+Reader−Staff)`, `±Ada*+Staff` | `±Ada*+Reader` | Conflict. No value for Staff at Ada satisfies both premises. |
| `−A+(+B+(R+C))` | `−A+B` | Refuse. The embedded relation is outside this grammar even if removing it would leave an easy projection. |
