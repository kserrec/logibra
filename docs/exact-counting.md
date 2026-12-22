# Exact monadic counting

**Decision · Step 11.1.** Ask what holds in every model of a numerical
argument. *Monadic* means that each class describes one individual at
a time. Start with Murphree's counts. The exact operation is planned.
The existing `ask` operations search for proofs by particular rules,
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
in binary. This gives no such bound on refutations. Step 11.2 chooses
the procedure and how to check its evidence.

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
