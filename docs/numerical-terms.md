# Murphree's Numerical Term Logic in Term Logibra

This profile counts the members of a class. It is a separate selection
from the inherited [quantity levels](core-language.md#35-quantity-levels),
where `^1` to `^3` stand for many, most and few. No level is read as
a count and no count is read as a level.

## Source decisions

Printed page numbers are used here.

- W. A. Murphree, [Numerical Term Logic](https://doi.org/10.1305/ndjfl/1039182251),
  *Notre Dame Journal of Formal Logic* 39(3), 1998, pp. 346–362. Read
  in full from an [archived copy](https://web.archive.org/web/20240416140504/https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-39/issue-3/Numerical-Term-Logic/10.1305/ndjfl/1039182251.pdf)
  of the publisher's PDF. This is the authority for the profile.
- J. M. Castro-Manzano, [Tableaux for Murphree's numerical term logic](https://ceur-ws.org/Vol-2585/paper1.pdf),
  *CEUR* 2585, 2019, pp. 1–12, and [Sobre un método de árboles para la lógica de términos numérica](https://doi.org/10.29092/uacm.v16i41.717),
  *Andamios* 16(41), 2019, pp. 103–125. Both were read in full, apart
  from the diagrams of the second. They supply test cases.
- Access gap: the 2020 version in *Electronic Notes in Theoretical
  Computer Science* ([doi](https://doi.org/10.1016/j.entcs.2020.10.003))
  and Murphree's 1991 book and 1997 paper were not read. Nothing here
  relies on them. Check whether the 2020 version changes the closure
  condition before attributing the problem below to it.

## The four forms

Murphree p. 354. The value n belongs to the subject. S ∧ P means the
things that are both S and P.

| Written | Reading | Condition |
|---|---|---|
| `−nS+P` | At least all but n S are P | At most n things are S ∧ non-P |
| `−nS−P` | At most n S are P | At most n things are S ∧ P |
| `+nS+P` | At least n S are P | At least n things are S ∧ P |
| `+nS−P` | At least n S are not P | At least n things are S ∧ non-P |

“All but n” has an implicit “at least” (p. 347). It never says that n
exceptions exist. All forms therefore bound one intersection. Obversion
and conversion (p. 354) keep the value because they describe the same
intersection. The value cannot move to a different one: `−3S+P` and
`−3P+S` are independent.

**Denial shifts the value by one** (pp. 354–355):
−[−nS±P] is `+(n+1)S∓P` and −[+(n+1)S±P] is `−nS∓P`.

| Boundary | Decision |
|---|---|
| Universal, value 0 | The ordinary universal |
| Particular, value 1 | The ordinary particular |
| Particular, value 0 or less | True of everything. Murphree reaches negative values in a proof (p. 358). Refuse them as input, since the denial would need a universal below zero. Drop them in proofs. |
| More than n S are P | `+(n+1)S+P` |
| Fewer than n S are P | `−(n−1)S−P`. Impossible for n = 0. |
| Exactly n S are P | Both `+nS+P` and `−nS−P`. For n = 0 only the second. |

The Castro-Manzano papers write “exactly n” as `+(+n−1S+P)+(−nS−P)`
(CEUR p. 5, Andamios p. 111). With “at least” as in their own table,
that also admits n−1. A class of two S, both P, satisfies the
printed formula for three.

## Rules

A line bounds an intersection of two signed classes. Conversion and
obversion are built into that representation.

| Rule | From | To | Source |
|---|---|---|---|
| Dictum de omni, universal | `−xM+P`, `−yS+M` | `−(x+y)S+P` | pp. 355–356 |
| Dictum de omni, particular | `−xM+P`, `+uS+M` with u > x | `+(u−x)S+P` | pp. 355–356 |
| Dictum de aliquo | `+uM+P`, `−xM−M` with u ≤ x | `−(x−u)M+P` | pp. 357–359 |
| Members | `+uS+P` | `+uS+S` | simplification, ordinary TFL |
| Within | `−xM−M` | `−xM±P` | the case u = 0 of the dictum de aliquo |
| Identity | nothing | `−0M+M` | ordinary TFL |
| [Simplify](#counted-intersections) | nothing | `−0(+A+B)+A` | ordinary TFL |
| Weakening | `+uS+P` or `−xS+P` | any smaller u or larger x | order of the integers |

A minimum membership is the premise `+uS+S`, a maximum the premise
`−xM−M` (pp. 352, 357). Neither is ever assumed silently.
The premises conflict when a derived minimum exceeds a derived maximum
for the same intersection, or when `+uM+P` meets `−xM−M` with u > x.

Each rule is sound for all models, including infinite ones. A group of
u things loses at most x to the exceptions of a universal. For the
third, M has at most x members and u of them are P.

## Why the printed tableaux are not the procedure

The 2019 papers accept an argument when every branch closes and the
values of all nodes add up to zero. Two features prevent using that
as a check.

1. Their denial keeps the value: −(−nS+P) becomes `+nS−P` (CEUR
   pp. 3, 8). For n = 0 this denies “all S are P” with “at least 0 S are
   not P”, which is always true. Murphree requires n+1.
2. The sum includes every premise. From `−6C+L`, `−20S+C` and the
   unrelated `+1X+Y`, the tree for `−25S+L` closes and the values are
   25 − 20 − 6 + 1 = 0. The conclusion is false when 20 S are outside C
   and another 6 are in C and outside L.

With Murphree's denial, and counting only the lines used, the sum for
a valid argument is at least 1. That is the number of things that would
have to exist outside every exception. For the example of Table 3,
27 − 20 − 6 = 1. The implementation derives lines with the dicta.
Each carries its premises and value, so an unrelated premise adds
nothing. The published valid arguments remain tests.

## What an answer means

The question gets one of four results.

- **Derived**: a proof of the question from the rules above.
- **Denied**: a proof of its exact denial.
- **Conflict**: a proof that the premises bound an intersection
  inconsistently. No answer to the question is reported.
- **Not derived**: the rules were run to completion without any of
  these. This makes no claim that a model exists.

Neither this rule set nor any other finite set of syllogistic rules
should be presumed complete for numerical arguments (Pratt-Hartmann,
[No Syllogisms for the Numerical Syllogistic](https://doi.org/10.1007/978-3-642-01748-3_13)).
[Numerical.Exact.ask](exact-counting.md#asking-and-replaying) decides
the same inputs over all models. A countermodel has the premises true
and the question false.

## Acceptance workload

| Premises | Question | Expected | Source |
|---|---|---|---|
| `−11M+P`, `−15S+M` | `−26S+P` | Derived | p. 355 |
| the same | `−25S+P` | Not derived, with a countermodel | nearest failure |
| `−11M+P`, `+30S+M` | `+19S+P` | Derived | p. 355 |
| the same | `+20S+P` | Not derived, with a countermodel | nearest failure |
| `+8A+B`, `−1B+C`, `−2C+D`, `−3D+E` | `+2A+E` | Derived | p. 356 |
| `−2M+P`, `−3S+M`, `+11S+S` | `+6S+P` | Derived | p. 357 |
| `+11M+P`, `+15M+S`, `−20M−M` | `+6S+P` | Derived | p. 357 |
| the same without the maximum | `+1S+P` | Not derived, with a countermodel | nearest failure |
| `−25M+P`, `−30S+M`, `+56S+S` | `+1S+P` | Derived | p. 361 |
| `+200M+P`, `+300M+S`, `−499M−M` | `+1S+P` | Derived | p. 361 |
| `+3S+P` | `−2S−P` | Denied | p. 354 |
| `+3S+P`, `−2S−P` | anything | Conflict | p. 354 |
| `−2A+B`, `−3A+D` | `−5A+(+B+D)` | Not derived, although it follows | rule-set limit |
| `−6C+L`, `−20S+C`, `+1X+Y` | `−25S+L` | Not derived | above |

Compare every derived line with an independent count over all small
region sizes. Change a premise, value, rule and line and require the
proof to fail. Exhaust and retry the budget.

## Boundary

One statement has a value from 0 to 10¹² and a level-zero dyad with
a `+` or `−` subject over general class names, their complements and
signed intersections.
All arithmetic is on integers. A proof can use a line repeatedly, so
derived bounds have their own limit of 10¹⁸, checked at every step. Two
such values still add up exactly in 63 bits. Beyond it `ask`
returns a limit error and `verify` rejects the line. Larger or
malformed input values are refused.

For counts on relational objects see the separate
[numerical relations](numerical-relations.md#limited-derivations)
operation for Murphree §4.3.2. Collective subjects remain excluded.
This monadic system also excludes fractions, percentages and the
subjective m of the 2019 papers (Phase 10), starred names, quantity
levels, proterms, compound statements, the existence policies of
Phase 8 and proof by assuming the denial.

## Checking one supplied model

A statement keeps its value apart from the dyad, so `count 11 "−M+P"`
is Murphree's `−11M+P`. `~denied:true` denies the whole statement. A
model lists the size of each region, meaning the things with exactly
the given classes. Unlisted regions are empty.

```ocaml
open Tfl.Numerical
let nearby = evaluate
  ~model:[{classes=["M"];size=11};{classes=["S"];size=15}]
  ~premises:[count 11 "−M+P"; count 15 "−S+M"]
  ~goal:(count 25 "−S+P") ()
```

Here both premises are true, as is the goal. Change the first region
to the classes S and M, and the goal becomes false. That model shows that the
conclusion does not follow. Only the supplied model is evaluated.
At most 1,024 regions are accepted, each with a size up to 10¹².

## Asking by the rules

`Tfl.Numerical.ask ~premises ~goal ()` derives lines until no rule
improves a bound. The certificate holds only the lines the outcome
needs. Each line names a premise, an identity, or a rule and its two
parents. The signed values of the parents add up to the signed value
of the line, as in Murphree's rule on p. 355. `verify` recomputes
every line from the original statements without searching. For `Not_derived`
there is nothing to recompute, so `verify` runs the rules again.

For `−11M+P` and `+30S+M` with the question `+19S+P` the certificate is

1. `−11M+P`, premise 1
2. `+30S+M`, premise 2
3. `+19S+P`, particular dictum from 1 and 2, −11 + 30 = 19

A conclusion weaker than the last line is also derived. The number of
bounds can grow with the square of the number of classes. All work
shares one budget, and an exhausted budget returns an error in place
of `Not_derived`.

## Exact counts

`exactly 3 "+S+P"` asserts `+3S+P` and `−3S−P` together. As a premise
it supplies both lines. As a question it is derived only with a line
for each half, in that order, and denied by the denial of either. An
exact zero is the single line `−0S−P`. There is no direct denial of an
exact count as a premise, since that is a choice between two bounds.

## Counted intersections

`count 1 "+(+Red−Tall)+Ball"` counts single things that are red, not
tall and balls. Order, repeats and nested positive intersections do
not matter. The one extra rule, taken from ordinary TFL, is **Simplify**:
an intersection has no members outside any of its parts, or outside an
intersection of some of them, for example `−0(+Red−Tall)+Red`. The intersection above therefore gives a red ball
and a ball that is not tall. Those two conclusions as separate premises
do not give it back.

Building an intersection from its parts is outside the rules. All
but 2 A are B and all but 3 A are D do imply that all but 5 A are both,
but the outcome is `Not_derived`.

## Interface and limits

The [OCaml interface](../lib/tfl/numerical.mli) is `Tfl.Numerical`,
with evidence profile `numerical-terms-0.1`. There is no file
directive or process command. Files keep the inherited levels.
Chains link every class to every later one, so a single connected
chain of about 80 statements fits the default budget and one of 120
does not. Unconnected premises cost far less. Contradictory minimum and
maximum memberships can also tighten each other by a small amount in
every round. With large values that exhausts the budget and returns
an error in place of `Conflict`. The
[checks](../LOG.md#step-96) list the comparisons and measurements.
