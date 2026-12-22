# Exact monadic counting

**Decision · Step 11.1.** Ask what holds in every model of a numerical
argument. *Monadic* means that each class describes one individual at
a time. The [exact operation](#asking-and-replaying) supports all four
[readings](#one-reading-for-the-whole-argument) below.
The ordinary `ask` operations search by particular rules,
and `evaluate` checks one supplied model.

## A bound the rules leave open

At most two applicants lack a badge. At most three lack a diploma.
How many applicants can be missing at least one of the two?

| Murphree | Meaning |
|---|---|
| `−2A+B` | At most two members of A are outside B. |
| `−3A+D` | At most three members of A are outside D. |
| `−5A+(+B+D)` | At most five members of A are outside B ∩ D. |

The set of applicants outside B ∩ D is the union of the two
exception sets. That union has at most 2 + 3 members. Any overlap
only reduces the total. The empty model satisfies both premises, so
the argument is consistent. The [rules](numerical-terms.md#counted-intersections)
give `Not_derived` for the bound of five. The exact answer must be **yes**.

At four the answer must be **open**. Take five applicants, two with
only a diploma and three with only a badge. In the empty model
the bound of four holds. These models rule out both entailments.

## One reading for the whole argument

Select one row for a finite list of premises and one ground question
(no variables to fill). Its denial uses the same reading. Exact evidence
must identify the input profile, decision procedure, domain policy and
any context value.

| Input reading | Admitted together | Domains |
|---|---|---|
| [Murphree](../lib/tfl/numerical.mli) | Bounds by constants and exact counts | Unrestricted, including infinite |
| [Szabolcsi counts](../lib/tfl/szabolcsi.mli) | Plain and starred values, exact counts and comparisons between two counts | All finite sizes |
| [Szabolcsi fractions](../lib/tfl/proportions.mli) | Fixed fractions, every and some | All finite sizes |
| [Peterson](../lib/tfl/proportions.mli) | The same fractions and the five quantities with their existence requirements | All finite sizes |

Use [Murphree, 1998, pp. 354–355](numerical-terms.md#the-four-forms)
and the [quantity source record](quantities.md#sources) for Peterson
(1996, pp. 107–111) and the 2025 account of Szabolcsi (§3). The
corrections and access gaps there still apply. The decision below is
Logibra's. It adds no rule to those calculi and reserves no file syntax.

Take all classes in the premises **and** question, including inside
complements. A class denotes any subset of a common domain U. Distinct
class names may denote the same set. U may contain unnamed individuals
in none of the classes. U and any class may be empty unless a constraint
requires a member. The finite rows range over every finite size. A name
catalog and a search limit impose no size restriction. Asking about a
[specified size](finite-universe.md) is a separate operation.

Use the [existing level-zero terms](../lib/tfl/class_terms.ml). Start
with general class names. A minus on a term takes its complement in U.
A signed intersection requires one individual to satisfy every part.
Both operations may nest. Someone in B alone belongs to the complement
of B ∩ D but fails the intersection of non-B and non-D. Write `#T`
for the number of distinct members of T.

**Singulars.** Keep the four input grammars. Refuse fixed names such
as `a*`, primed references and wild quantity, even inside a part. A
quoted general name such as `"a*"` remains general. In either count system
`exactly 1 "+A+A"` expresses `#A = 1`. If `#B = 1` too, the intersection
may have size zero or one. The [ordinary fixed-name convention](signed-terms.md#what-a-term-means)
could be expressed by such singleton constraints, one per name, without
assuming distinct owners.

## Counts and their denials

Let S be the subject class and T the predicate after applying its sign.
Write `x = #(S ∩ T)` and `y = #(S ∩ non-T)`. A minus marking the subject
quantity counts exceptions. It does not complement S.

| Form | Murphree | Szabolcsi counts |
|---|---|---|
| Positive subject, value n | x ≥ n | x > n |
| Negative subject, value n | y ≤ n | y ≤ n |
| Exactly n, positive subject | x = n | x = n |

For example, `−nS−P` bounds the number in S ∩ P by n in both systems.
Keep input values from 0 through 10¹². Both admit exact zero.
Murphree refuses `+0S+P`. Szabolcsi reads it as some. A star on **the value**
in his quantified form replaces n by n−1 before applying the row and
requires n ≥ 1. His comparison of two positive-subject dyads means
`x₁ > x₂`, even when the sets overlap. Its denial is `x₁ ≤ x₂`,
including ties.

Deny `x ≥ n` by `x ≤ n−1`, and `x ≤ n` by `x ≥ n+1`. Deny `x > n`
by `x ≤ n`. A written denial applies to the whole count or comparison.
The denial of an exact question
is **either** `x ≤ n−1` **or** `x ≥ n+1`. A refutation must exclude both
possibilities. For exact zero the denial is simply `x ≥ 1`. Keep these
alternatives internal. No denied exact premise is added. An internal
threshold can exceed the largest input by one.

## Shares and empty subjects

For a positive-subject dyad let `s = #S`. Compare a share with a fixed
fraction m/d by comparing **d × x** with **m × s** using the requested
relation ≥, >, ≤ or <. Denial exchanges ≥ with < and > with ≤.
Every means `x = s` and some means `x > 0`. Negating the predicate
replaces x by s−x and keeps the comparison.

* A written denominator of zero is invalid. Require 0 ≤ m ≤ d and
  1 ≤ d ≤ 10⁹. Keep the [input exclusions](../lib/tfl/proportions.ml)
  for ≥ 0, > 1, ≤ 1 and < 0 as fractions.
* An empty S makes both products zero. Under Szabolcsi ≥ and ≤
  both hold while > and < both fail. No value is assigned
  to 0/0. Thus all S being P leaves “more than half” open. The empty
  model and a single S in P witness the two possibilities.
* Peterson requires an instance of each subject and predicate term in
  the **original argument**. Use the normalized classes (flatten positive
  intersections, remove repeats and collapse a single remaining part).
  Ignore the outer sign but keep the signs inside an intersection. Include
  terms occurring only in the question. Keep these assumptions in every
  check, including consistency. A subject cannot be a complement.
  In `+A−B`, B must exist. In `+A+(+A−B)`, the intersection must exist
  and B may be empty. A supplied model missing an instance is inadmissible.
  Under this policy all S being P entails more than half.

For [Peterson's words](quantities.md#five-quantities), most means > 1/2.
Many means ≥ c, almost all means > 1−c and few means > 1−c in the
opposite predicate. Those three require one explicit rational c with
0 < c < 1/2 throughout the argument, subject to the same denominator limit.

## Why the checks terminate

**Unrestricted counts.** Split a denied equality into its alternatives.
In each resulting conjunction turn equalities into two bounds. From
any model retain n witnesses for each lower bound of n, taking the
union of the selected individuals. Restrict every class to that union.
Membership of a retained individual is preserved by intersection and
complement, since the complement is now relative to the smaller domain.
Every lower bound still has its witnesses and no upper bound can gain
members. With no lower bounds the empty domain suffices. Thus any
satisfiable branch has a finite model of size at most the sum of its
lower bounds. The converse holds because finite models are unrestricted
models too. This works separately for consistency and each polarity.

**The finite restriction matters.** If every B is A and some A is
outside B, then A has more members than B in every finite model.
Over the natural numbers let A contain everyone and B everyone except
zero. Adding one pairs each A with a distinct B and reaches every B.
The counts are equal. The share formula also relies on finite integer
counts, in particular `#(S ∩ non-T) = s−x`. Refuse unrestricted
comparisons and shares.

**Finite models for all four rows.** For k general atoms, partition U
by the 2ᵏ possible membership patterns, including the all-false pattern.
Give each region a nonnegative integer size. On each pattern evaluate
the signed terms as Booleans. Sum sizes where a term holds to obtain
its count. Conversely, create that many distinct individuals per region
with exactly its memberships. Induction on terms gives the same counts,
hence the same truth values, in both directions. Setting every size to
zero gives the empty model.

Every requirement now uses sums, integer constants, comparisons and
Boolean operations. Strict inequality between integers needs just one
unit of separation. Fixed shares multiply by constants only. Existence
of such integer sizes is decidable in Presburger arithmetic, the theory
of integers with addition and order. See Kuncak, Nguyen and Rinard,
[CADE 2005, §4, pp. 7–9, Theorem 2](https://people.csail.mit.edu/rinard/paper/cade05.pdf#page=7).

Writing out all regions can take exponential space. Before expansion
each check translates with polynomial size to quantifier-free Boolean
algebra with Presburger arithmetic. By Kuncak and Rinard
[CADE 2007, §§2–3](https://people.csail.mit.edu/rinard/paper/cade07.pdf#page=5),
satisfiable checks have polynomial-size witnesses using region sizes
in binary. This gives no such bound on refutations. The
[chosen procedure](#deciding-the-region-counts) checks both kinds of evidence.

Keep the rows separate. Even where the arithmetic stays linear, no
mixed reading has been selected. Refuse comparisons between two unknown
shares such as `x/s > y/t` since cross multiplication can multiply
two unknown counts. Also exclude nested quantities, subjective values
without a reading, inherited levels, relations, bracketed statements,
rule outputs and alternative existence policies.

## What must be checked

Validate the entire argument and denial before reasoning. With the
same vocabulary and existence assumptions throughout, follow the
[checked answer policy](database-answers.md#decision-table).

1. Check the premises. If no model exists, report **conflict** and stop.
2. Otherwise check the premises with the denial, then with the question.
   Refuting just the first gives **yes**, just the second **no**.
   Models for both give **open**. Two refutations contradict the base
   model and require investigation.
3. Retain the source occurrences, spans, reading and evidence for each
   check. Verify models against the original statements and require a
   checkable refutation for every excluded case.

Use exact integers. Charge expansion, arithmetic, branching, evidence
and checking against one request budget before doing the work. Neither
the [supplied model limits](numerical-terms.md#checking-one-supplied-model)
nor machine word size can cap a logical count. If a required value cannot
be represented, report a resource limit. Failed replay, unsupported input,
limits, cancellation and internal errors each withhold the answer with
their own cause. Never substitute a rule search.

For example, asking whether exactly two A are B with only a lower
bound of two must give **open**. Sizes two and three both work. With
only the upper bound of two, sizes two and one both work. With both
bounds the answer is **yes**, with a lower bound of three alone **no**,
and with that lower bound and the upper bound of two **conflict**.
These cases catch a checker that drops one branch of the denial.

## Deciding the region counts

**Decision · Step 11.2.** Use a finite automaton over the binary digits
of nonnegative integer region sizes. A state records the bounds still
to be met. A successful path gives a model. For an impossible branch
the checker needs only a set of states that contains the start, excludes
success and covers every possible next digit. This handles all four
readings above, one at a time. No solver package or change to the rule
operations is needed.

### Why this procedure

| Candidate | How to check an answer | Limitation |
|---|---|---|
| Enumerate individuals up to the sum of the lower bounds | Replay every size and membership assignment for a refutation | Complete for Murphree, but one input can already require 10¹² individuals. The witness argument does not cover shares or comparisons. |
| Allow rational region sizes | A contradiction over the rationals excludes integers too | A feasible solution can require half a person. See below. |
| Guess a small list of occupied regions using the [sparse witness bound](#why-the-checks-terminate) | Recounting a proposed model is cheap | To certify failure we would still need to cover every choice of region labels and refute its integer constraints, or check a proof of the combined encoding. |
| Check binary digits on explicit regions | Recount a model or check closure of a finite set | The region table and the number of transitions can both be large. The same transition rule covers counts, comparisons and fixed shares. |

**Test for integrality.** Let A and B each have exactly one member.
Can exactly one person be in just one of them? No. The count is
`2 − 2 × #(A ∩ B)`, hence zero or two. The question is
`exactly 1 "+(−(+A+B))+(−(−A−B))"`. Assigning 1/2 each to A alone,
B alone and both satisfies all three equations over the rationals.
This case requires a refutation even though the premises have a model.

### From an argument to inequalities

Use the [three checks](../lib/tfl/answer_policy.ml) above. For each
conjunctive branch, build `A x ≤ b`. The matrix A has one column per
membership pattern and one row per bound. The vector x gives the
region sizes and b the right sides.
For a class T, let `[T]` be 1 on a pattern satisfying T and 0 elsewhere.

| Requirement | Coefficient on each pattern | Right side |
|---|---|---|
| At most n in T | `[T]` | n |
| At least n in T, including Peterson's required instances at n = 1 | `−[T]` | −n |
| More in T than in V | `[V] − [T]` | −1 |
| At least m/d of S in T | `m[S] − d[S ∩ T]` | 0 |
| More than m/d of S in T | Same | −1 |

Use both rows for equality. Deny any one row `a x ≤ b` by
`(−a) x ≤ −b−1`. Keep separate branches for a denied equality as
[above](#counts-and-their-denials). A model in either suffices.
Refuting the denial requires evidence for every possible branch.
Keep source order, the polarity and the originating occurrence of
each row. Compute Peterson's required terms once from the original
argument. Use one row per distinct required term in every branch.

**Reduce the columns separately for each branch.** Try the empty
model first. Then try one occupied region at a time, in increasing
order of membership masks with the first sorted atom in the low bit.
For each column intersect the positive sizes allowed by all rows, rounding
lower bounds up and upper bounds down. A zero coefficient requires a
nonnegative right side. Try the least allowed size if the interval
survives. A miss proves nothing. Continue as follows.

1. In a row with only nonnegative coefficients and right side zero,
   every positive coefficient forces its region empty. Drop those columns.
2. Drop a column with no negative entry. Deleting its individuals
   cannot increase any left side. Of identical columns keep the first.
3. Drop a column v if another remaining column w is at most v in every
   row and smaller in at least one. All individuals of v can move to w.
   Following replacements reaches a retained column by strict descent.

These reductions preserve existence of a model. In the reverse direction
put zero in every dropped position. Always consider the pattern outside
every class, since a complement can require an individual there.

### Reading one digit

Start with the vector of bounds `c = b`. Stop successfully whenever
every entry of c is nonnegative, since setting the remaining sizes to
zero works. Otherwise write the remaining sizes as `x = e + 2y`, where
e chooses one low bit per retained region. This gives the transition

```text
A(e + 2y) ≤ c    if and only if    A y ≤ floor((c − A e) / 2)
```

Round down in every coordinate, including `floor(−1/2) = −1`.
The same bits serve every row. Choosing them independently would let
each premise count a different population. This is the inequality
construction in Nhat Minh Hoang, [Presburger Arithmetic, §3.1, pp. 3–4](https://www21.in.tum.de/teaching/sar/SS20/9.pdf#page=3),
applied to all rows together.

Only the sum `A e` matters for a transition. Start with the zero vector.
For each retained column v in mask order, take the union of the current
set of sums with a copy shifted by v. Visit the old set in insertion
order, excluding new entries so v occurs at most once. Keep the first
choice of bits for each sum. By induction this gives exactly the possible
sums, including zero even when no columns remain.

If a new sum already satisfies `A e ≤ b`, the bits themselves give a
model for this branch. Verify it and stop this branch. Otherwise
finish the whole set before using it to rule anything out.

Visit states breadth first, once each, trying sums in insertion order.
Store a predecessor and digit choice on first discovery. At success
follow predecessors back to the start, beginning with zero sizes and
applying `x = e + 2y` at each step. Conversely every integer solution
has a finite binary expansion. Padding shorter numbers with high zeros
gives a path to success. Merging equal states loses no possible suffix.

For row i let Cᵢ be the sum of absolute coefficients after reduction
and Bᵢ the larger of Cᵢ and the absolute initial bound. The initial
coordinate and every possible digit sum lie between −Bᵢ and Bᵢ.
Subtracting and halving stays in that interval, even after rounding down.
Thus the graph is finite. Exhausting it without success proves impossibility.
No fixed number of bits or independent domain cutoff enters the proof.

### Checking the evidence

Recompile from the original argument. Check its profile, context,
occurrences, spans, branch identities and answer shape before accepting
evidence. Do not trust a supplied matrix, list of regions to explore,
transition table or verdict.

* **Model.** List distinct full membership patterns with positive integer
  sizes. Omitted patterns have size zero. Check the vocabulary, then count
  directly on the original signed terms. Verify every premise and required
  instance. After the base check also verify the appropriate branch and
  truth value of the original question. Any valid model suffices.
* **Refutation.** Rebuild the columns, reductions and possible digit sums.
  Check a sorted set of distinct integer state vectors of the right width
  within the stated bounds. Require b, reject any state with all entries
  nonnegative and check that every successor of every listed state belongs
  to the set. This proves by induction that no path reaches success.
  The reachable states always supply such a set on failure. Extra states
  are harmless if they pass every check. No search order is trusted.

### Two majorities of the same class

More than half of M are P and more than half of M are S. Must **some M
be both**? Ask `Some_of` on `+(+M+P)+S`. The two counts sum to more than
the size of M, so disjointness inside M is impossible. One person in all
three classes satisfies both premises and the question.

Here is the entire refutation of the denial under Szabolcsi. The denial
forces the triple intersection empty. Outside M the two shares impose
nothing, and removing a member of M in neither class helps both bounds.
The remaining columns are `(−1,1,0)` for M with P alone and
`(1,−1,0)` for M with S alone. Taking both gives the same digit sum
as taking neither. The last coordinate records the denial.

| State | Zero sum | P alone | S alone |
|---|---|---|---|
| 1 = (−1,−1,0) | 1 | 3 | 2 |
| 2 = (−1,0,0) | 2 | 3 | 2 |
| 3 = (0,−1,0) | 3 | 3 | 2 |

State 1 is the start and every state has a negative entry. One strict and
one weak half still force overlap. With **two weak halves**, the
answer is open. Take two members of M, one in P alone and one in S
alone. The one-person model above still satisfies the question.
Both examples meet Peterson's requirements too, including an instance
of M ∩ P from the question. Keep those requirements in his refutation.

### Cost and acceptance

With k atoms, generating the 2ᵏ patterns requires evaluating the terms
on each. Pairwise comparison of columns can cost up to `m × 4ᵏ`
coordinate comparisons for m rows. After reduction let r be the number
of columns, D the number of distinct digit sums and N the number of
states in a refutation.

* D is at most 2ʳ and also at most the product of `1 + Cᵢ` over rows,
  since each sum coordinate ranges from the sum of negative coefficients
  to the sum of positive ones. There are at most `∏ᵢ (2Bᵢ + 1)` states.
  Constructing the sums takes at most rD shifted vectors.
* A refutation stores mN integers. Replay rebuilds the sums and checks
  ND transitions, each with m coordinates and a set lookup. This can
  cost as much as the search. Model checking only visits occupied
  regions and the original statements. Charge integer widths, set
  comparisons, predecessor storage and reconstruction as well.

Check sizes before shifting, allocating or multiplying. Check intermediate
integer operations, including subtraction before halving and doubling
during reconstruction. Return a resource limit on overflow.
Charge search and verification to the same [work budget](../lib/tfl/derive.ml).
Independent replay has its own budget. Never treat a partial sum set
or a stopped traversal as a refutation.

Require the [five-exception example](#a-bound-the-rules-leave-open),
the integrality test, exact denial in both directions and the majority
cases to agree with independent counts. Reject a missing required state,
an accepting state, a missing denial branch and a model with a changed
count that falsifies a premise. Exhaust the budget during expansion and
replay separately, then retry. The [design checks](../LOG.md#step-112)
record prototype results and a case where constructing the sums is costly.

## Asking and replaying

Use the [Murphree interface](../lib/tfl/numerical.mli) for unrestricted
models. Counts, denials and exact questions use the same constructors
as the rules. The example asks about the five applicants above.

```ocaml
open Tfl.Numerical
let premises = [count 2 "−A+B"; count 3 "−A+D"]
let goal = count 5 "−A+(+B+D)"
let result = Exact.ask ~premises ~goal ()
let verdict = Result.map Tfl.Exact_counting.verdict result
let checked = Result.bind result (fun report ->
    Exact.verify ~premises ~goal report.certificate)
```

The results are `Ok Tfl.Answer_policy.Yes` and `Ok true`. At four the
verdict is `Open`. Inspect [the certificate](../lib/tfl/exact_counting.ml)
for the model and countermodel. A closed check contains one sorted set
of states per branch. When denying a positive exact count, the first
set excludes smaller counts and the second excludes larger ones.
The procedure is `exact-monadic-0.1`. Keep the original sources when
replaying. A different occurrence, reading or domain invalidates the
certificate. Replay accepts any valid evidence for those inputs.

Both calls accept `~max_work`. The report includes the work spent,
including the automatic replay. The default ceiling is 8,000,000 units.
Sizes and their total must fit in an OCaml integer. A result beyond
capacity is a resource failure. See the [Murphree checks](../LOG.md#step-113).

### Comparing two counts

The [Szabolcsi interface](../lib/tfl/szabolcsi.mli) uses
`Tfl.Szabolcsi.Exact.ask` and `Exact.verify` with the same evidence.
They default to `Tfl.Exact_counting.Finite`. Passing
`~domain:Tfl.Exact_counting.Unrestricted` returns `Outside_fragment`.

```ocaml
open Tfl.Szabolcsi
let premises = [quantified 0 "−B+A"; quantified 0 "+A−B"]
let goal = more "+A+A" "+B+B"
let result = Exact.ask ~premises ~goal ()
```

Every B is A and some A is outside B, so there are more A than B.
Omit the second premise and the answer is open. The empty model gives
a tie and a single A outside B gives a strict difference. The two
comparison fields have separate spans in the certificate. The
[checks](../LOG.md#step-114) include overlapping counts, plain and
starred values and denials that allow equality.

### Asking about fractions

Use [Proportions.Exact](../lib/tfl/proportions.mli) for finite models.
Choose the system on both calls. This example asks whether two strict
majorities [overlap inside M](#two-majorities-of-the-same-class).

```ocaml
open Tfl.Proportions
let system = Szabolcsi
let majority body = {quantity=More_than (1,2); body}
let premises = [majority "+M+P"; majority "+M+S"]
let goal = {quantity=Some_of; body="+(+M+P)+S"}
let result = Exact.ask ~system ~premises ~goal ()
let checked = Result.bind result (fun report ->
    Exact.verify ~system ~premises ~goal report.certificate)
```

The answer is `Yes`. With `At_least (1,2)` in both premises it is
`Open`. Under Szabolcsi, `Every` on `+A+B` leaves a strict majority
open too. An empty A satisfies the premise and fails the question.
Adding `Some_of` on `+A+A` establishes the majority. A written zero
denominator or an unrestricted domain returns `Outside_fragment`.
See the [fraction checks](../LOG.md#step-115).

### Peterson's quantities

Choose `Peterson` to require an instance of every original term,
including terms that occur only in the question. The two majorities
above still force overlap. Now `Every` alone also establishes `Most`
for the same subject and predicate.

```ocaml
open Tfl.Proportions
let system = Peterson {many=Some (1,3)}
let premises = [{quantity=At_least (1,3); body="+A+B"}]
let goal = {quantity=Many; body="+A+B"}
let result = Exact.ask ~system ~premises ~goal ()
let checked = Result.bind result (fun report ->
    Exact.verify ~system ~premises ~goal report.certificate)
```

This gives `Yes`. Ten out of thirty qualify as many. Nine qualify as
few. With `At_most (3,10)` in the premise the answer is `No`.
Replay requires the supplied pair, even if a different pair would
give the same ratio. With `many=None`, fixed fractions, `Every`,
`Most` and `Some_of` remain available. `Many`, `Almost_all` and `Few`
return `Outside_fragment`.

For a question that changes consistency, assume every A is B and ask
`Some_of` on `+(+A−B)+A`. Peterson requires a member of A outside B
because that intersection appears as a term. The answer is `Conflict`.
Szabolcsi allows the intersection to be empty and answers `No`.
The [Peterson checks](../LOG.md#step-116) cover both readings.
