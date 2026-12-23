# Modal TFL

Use [Tfl.Modal](../lib/tfl/modal.mli) to read an assertion,
[Tfl.Modal_tableau](#running-and-replaying-a-proof) to check an
argument or [Tfl.Modal_model](../lib/tfl/modal_model.mli) to evaluate
one supplied interpretation. These operations are explicit in OCaml.
The ordinary parser, file language, commands and one-world statement
operations keep their existing meanings.

## What has to stay the same?

Let S mean student and P mean passed. Consider two ways things could
be. Ada and Ben are students in both. Only Ada passes in the first
world and only Ben passes in the second. Take the first as actual.

| Formula | Reading | Here |
|---|---|---|
| `□(+S+P)` | In every world some student passes. | True |
| `+S+□P` | Some actual student passes in every world. | False |
| `−S+◇P` | Each actual student passes in some world. | True |
| `◇(−S+P)` | There is a world where every student passes. | False |

A **de dicto** operator takes a whole statement. In the first row
the witness can change with the world. A **de re** operator takes a
predicate of an individual. In the third row the world can change
with the student. Moving a symbol across the subject changes which
choices can depend on which others.

Both operators are **alethic**. They express necessity and possibility.
Neither gives a duty, permission, date, duration, frequency or
probability. An assertoric claim is a plain statement at the actual
world.

## Source decisions

Page numbers below are the printed ones.

* George Englebretsen, [*Preliminary Notes on a New Modal
  Syllogistic*](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-29/issue-3/Preliminary-notes-on-a-new-modal-syllogistic/10.1305/ndjfl/1093637935.pdf),
  *Notre Dame Journal of Formal Logic* 29(3), 1988, pp. 381–395.
  The two Barbara arguments on pp. 382–384 motivate preserving scope.
  Sections 3–4, especially Tables 1–2 and Figures 2–5 on pp. 387–390,
  distinguish claims about domains generally from claims relative to
  a chosen domain and its accessible extensions. Accessibility by
  inclusion is reflexive and transitive. Section 5 gives the lists
  1.r–12.r and 1.d–9.d, the rule for joining necessities and the
  proposed strength and syllogism conditions on pp. 390–393.
* J.-Martín Castro-Manzano, [*Un método de árboles para la lógica de
  términos modal*](https://www.scielo.org.mx/pdf/rfoi/v11n23/2007-2406-rfoi-11-23-165.pdf#page=7),
  *Open Insight* 11(23), 2020, pp. 165–180,
  [doi:10.23924/oi.v11i23.422](https://doi.org/10.23924/oi.v11i23.422).
  Use pp. 171–172 for the two positions, duality, Ax1–Ax4 and
  the revised fifth condition. Tables 5–6 on p. 173 list examples.
  [Diagrams 1–4](https://www.scielo.org.mx/pdf/rfoi/v11n23/2007-2406-rfoi-11-23-165.pdf#page=10)
  on p. 174 introduce separate individual and world indices.
  Diagrams 5–16 on pp. 175–177 supply the proof cases. The argument
  on pp. 177–178 is a sketch. It does not establish a decision
  procedure for arbitrary modal TFL.

Keep the 1988 and 2020 conditions separate. In particular, the 1988
fifth condition counts all possible **statements** of de dicto form in
the syllogism and allows at most one. The 2020 fifth condition bounds
the number in the premises by the number in the conclusion. Footnote 7
on p. 172 explains this revision. Its date “1998” conflicts with the
1988 article cited on p. 171 and in the bibliography. The printed
inequality on p. 172 matters. Requiring equal numbers as suggested by
the sketch on p. 178 would even lose Table 6, entry 9.

Here is the footnote's test, using the 2020 version.

```text
□(−M+P)       In every world all M are P.
◇(−S+M)       In some world all S are M.
∴ ◇(−S+P)     In some world all S are P.
```

Choose the world supplied by the second premise. The first premise
holds there too, so inclusion composes there. This uses two de dicto
diamonds across the argument, one on each side. Record the source of
the rule even when a different method reaches the same conclusion.

## Which interpretations count?

Use the following fixed interpretation for the first Logibra profile,
`modal-indexed-0.1`. These are local choices for checking the indexed
rules. Englebretsen also discusses domains with varying membership.

* There is a nonempty set of worlds W with a distinguished actual
  world 0. Every world sees every world, including itself. With this
  frame, a box can be used at any world index on the branch.
* There is one nonempty set D of individuals shared by all worlds.
  Neither set has a finite size bound. Identity across worlds is
  literal identity in D. An individual label keeps its assignment
  across a change of world. Fresh proof labels need not denote
  different individuals or different worlds.
* Each ordinary class X has an independently chosen subset X(w) of
  D in each world w. Membership can change, including membership in
  a subject class. Use the complement in D at the world of evaluation
  for a negative predicate. Repeated occurrences of the same class
  at the same world must agree.
* Classes can be empty. A universal over an empty subject is true
  and a particular is false. There is no automatic existential import,
  even under necessity. The descent from universal to particular
  shown in some opposition diagrams needs an instance at the
  relevant world. The Phase 8 existence policies are separate.
* There are no individual constants, equality signs, proterms or
  unique-name assumption in this first language. Names in the
  examples are labels in a model. No designation policy for a
  future extension with singular terms follows from this choice.

For a dyad at w let B(x,w) be P(x,w) or its negation. A plus subject
requires an x in S(w) satisfying B. A minus subject requires B for
each x in S(w). The four plain forms in order are A `−S+P`,
E `−S−P`, I `+S+P` and O `+S−P`.

| Position | Necessity | Possibility |
|---|---|---|
| Outside the dyad | Evaluate the whole dyad at every v in W. | Evaluate it at some v in W. |
| Inside the predicate | At w, keep x and replace B by “for every v in W, B(x,v)”. | At w, keep x and replace B by “for some v in W, B(x,v)”. |

A judgment about an argument tests every premise at 0 with one
interpretation. A countermodel satisfies them all and makes the
question false at 0. One supplied interpretation or a finite
census is evidence for particular cases. Finding no countermodel
in a sample cannot establish entailment.

## Placement and denial

Use one ordinary nonsingular atomic class per position. Names,
including quoted names, follow the core lexical rules. Each subject
and each copula needs a sign. ASCII `-` aliases `−`. The modal reader
also accepts `[]` for `□` and both `<>` and the printed lozenge
`◊` for `◇`. Read an ASCII operator as a unit. Never replace symbols
inside quoted names. Whitespace may separate tokens.

| Source form | ASCII | Canonical | Reading at 0 |
|---|---|---|---|
| `□(−S+P)` | `[](-S+P)` | `□(−S+P)` | Necessarily every S is P. |
| `−S+□P` | `-S+[]P` | `−S+□P` | Every S is necessarily P. |
| `◊(+S−P)` | `<>(+S-P)` | `◇(+S−P)` | Possibly some S is outside P. |
| `+S+◊−P` | `+S+<>-P` | `+S+◇−P` | Some S can be outside P. |
| `−S−□P` | `-S-[]P` | `−S+◇−P` | Each S can be outside P. |
| `−S−□−P` | `-S-[]-P` | `−S+◇P` | Each S can be P. |

An outside operator requires parentheses around exactly one plain
dyad. Inside, place the operator after the copula, then an optional
sign on P. Omission means positive. A negative copula negates the
modal predicate, so dualize the operator and flip the inner sign.
The canonical form uses a positive copula before a modal predicate
and omits a positive inner sign. The placement itself never changes.

Denying the **whole** claim flips subject quantity and predicate
polarity and, if present, dualizes the modal operator in place. Use
the normalized inner sign for a de re claim. For example, denying
`□(−S+P)` yields `◇(+S−P)`, while denying `−S+□P` yields `+S+◇−P`.
Doing this twice must recover the original canonical claim.

Keep the original occurrence, spelling and half-open Unicode spans
for the whole statement and the operator through normalization.
Identity includes position, operator, subject quantity, signed
predicate and both class names. In particular, `+S+"□"` remains
a plain assertion. Do not infer modality from an English verb.
Reject missing parentheses, a split ASCII operator or a missing
participant. Reject modal subjects, nested or repeated modalities,
wild signs, levels, inline counts, relations, compound terms and
statement connectives in this profile. Unsupported combinations
must be refused even when other premises already contradict.

### Reading a claim

```ocaml
open Tfl
let result = Modal.parse "-Student+[]Enrolled"
let forms = Result.map (fun (s:Modal.source) ->
    s.canonical, s.reading, Modal.print (Modal.deny s.claim)) result
```

The three results are `−Student+□Enrolled`, “every Student is necessarily
Enrolled” and `+Student+◇−Enrolled`. With `[](-Student+Enrolled)` the
reading begins with “necessarily” and the denial is `◇(+Student−Enrolled)`.

`Modal.compile ~premises ~goal ()` numbers premises from one and
the goal at zero. Compilation checks the syntax of every occurrence.
The proof procedure checks the allowed combinations separately.
Reading takes linear work in source bytes. The original text, printed
claim and printed denial must each fit the 65,536-byte source limit.
The core argument limits and a shared work budget apply. The
[syntax tests](../test/test_modal.ml) check all 20 forms, both
negations, quoting, aliases, refusals and recovery. All 45 groups
passed across the modal, statement scope, statement, signed term,
existence model and counted syntax suites in Step 13.2.

## Which inferences are licensed?

Write x for one of A, E, I or O and write a trailing operator in
this paragraph only for a modality on its signed predicate. The
published strength order on pp. 392–393 of Englebretsen and p. 172
of Castro-Manzano is

```text
□x   →   x□   →   x   →   x◇   →   ◇x
```

Record the order when explaining a source. Check inferences separately.
Ax1 and Ax2 license `□x → x` and `x → ◇x`. Ax3 and Ax4 license
`x□ → x` and `x → x◇`. All four follow by using the actual world.
Englebretsen's Rule d lets two necessary statements be used together
in the same arbitrary world. This does not introduce a new input
connective.

The two arrows that **change position** cannot serve as general
rewrites under our interpretation. The students example refutes
the first arrow for I and the last for A. Even a universal necessity
can change meaning. Let Ada alone be S and P at 0 and let both
classes be empty at 1. Every S is P at both worlds. Ada is an
actual S who fails to be P at 1. A possible P need not still be
an S in the world where it is P. If Ada belongs to S only
at 0 and to P only at 1, she can be P but there is no world where
some S is P. Complementing P supplies the corresponding negative
examples.

### Barbara as a discriminator

Barbara composes “all M are P” and “all S are M” to get “all S are P”.
A single strength comparison cannot decide its modal variants.

* **Barbara I(r), 4.r and Diagram 15.** From `−M+□P` and `−S+M`
  infer `−S+□P`. Pick an actual S. It is an actual M, so that very
  individual is P in every world. The conclusion is stronger in the
  published order than the plain minor premise. Enforcing condition 4
  as a blanket veto would lose this listed argument.
* **Barbara II(r), Diagram 16.** From `−M+P` and `−S+□M`, the same
  conclusion fails. One person is S and M at both worlds, P only at
  0. The major premise tells us nothing about P at 1.
* **Barbara I(d), Diagram 14.** From `□(−M+P)` and `−S+M`, the
  conclusion `□(−S+P)` fails. One person is S at both worlds, M
  and P only at 0. The inclusion from S to M can fail at 1.
* **Barbara II(d).** From `−M+P` and `□(−S+M)` the same de dicto
  conclusion fails in the model for II(r).

The 2020 diamond count is also insufficient by itself. Replace the
boxed first premise of the [footnote example](#source-decisions)
with `−M+P`. Use two people a, b. At both worlds S is {a} and P is
{b}. M is {b} at 0 and {a,b} at 1. The actual major holds and the
minor is possible at 1. The conclusion fails everywhere. Two diamonds
on separate premises likewise cannot supply a shared world.

### First proof checks

Use a **tableau**, a tree starting with the premises and the denial
of the conclusion at world 0. A path through the tree represents
requirements that must hold together. A proof must close every
path. Use these restrictions of the 2020 diagrams.

| Diagram | Step on one path |
|---|---|
| 1 | For a universal at w and a chosen individual i, split into i outside S at w or i satisfying the signed predicate at w. |
| 2 | For a particular at w, take a fresh i and require both S and the signed predicate for i at w on the same path. |
| 3 | Use a box at any world, including 0. A predicate instance keeps its individual. A whole dyad still has to be instantiated there. |
| 4 | Use a diamond at a fresh world. Retain any bound individual. Each separate existential choice gets its own fresh label. |

A universal or box remains available for later labels. Close only on
opposite signs of the same class at the same individual and world.
Freshness is local to a branch. An earlier branch's assignments cannot
supply another branch's contradiction. These rules preserve the
possibility of a model along at least one child whenever the parent
has a model. For example, in I(r) the denied conclusion gives an
actual S, say i, and a world k where i lacks P. The minor splits
into absence of S or presence of M at 0. The first path closes.
On the second the major splits into absence of M at 0 or necessity
of P for i. Absence closes at 0. The box gives P for i at k, which
closes the remaining path. In II(r) P at 0 cannot close against
absence of P at k.

Keep the diagram numbers and check the displayed formulas. On
p. 176, Diagram 11 displays two boxed premises and a diamond goal,
Table 6 case 3, despite its caption naming case 5. In Diagram 12
the denial of `◇(−S+P)` must be `□(+S−P)` to justify the following
line. The intermediate `□(+S+P)` has the wrong predicate sign.
Diagram 13 combines `□(−M+P)` and `−S+M` to obtain `−S+◇P` by
using the actual world and Ax4.

For the first implementation, check finite derivations only.
Retain the source calculus and profile, exact premise occurrences,
question and its denial, parent and branch links, selected rule,
world and individual labels and both closure references. Replay
must rederive the lines and check all branches under one work
budget. Check freshness, including reuse across different diamonds.
One missing branch, changed position, switched index or stale source
invalidates the evidence. Stop at the work limit with a refusal.
An unfinished proof establishes neither falsity nor consistency.
A model used to disprove an implication must be checked independently
against the original statements.

For finite evidence each step has a finite list of parents and
labels to check. A direct checker can scan the earlier lines at
each step, taking at most quadratic time in the length of the
evidence including its formulas. Search can branch exponentially.
The diagrams alone give no bound here on the number of fresh
individuals and worlds. This contract makes no completeness claim.

### Running and replaying a proof

The [tableau procedure](../lib/tfl/modal_tableau.mli) checks one
strength comparison with the same signed dyad on both sides, or a
supported first-figure argument. For example, run the footnote 7
argument and independently replay the returned certificate.

```ocaml
open Tfl
let premises = ["[](-M+P)"; "<>(-S+M)"]
let goal = "<>(-S+P)"
let report = Modal_tableau.derive ~premises ~goal ()
let checked = Result.bind report (fun r ->
    Modal_tableau.verify ~premises ~goal r.certificate)
```

Here the outcome is `Derived` and replay returns `Ok true`.
`Countermodel` is also checkable evidence. Look at the outcome to
tell which result was verified. A certificate records the interpretation
in its argument and the procedure as `castro-manzano-2020-indexed-0.1`.
The roots are the source occurrences in order, then the denied goal.
Each split reserves both line numbers but gives each branch only its
own conclusion. Replay reconstructs every step from live lines, using
the first unused index for each reusable rule and the next fresh
index for each existential choice. The published strength and both
fifth-condition counts are explanatory. Neither can close a branch.

On an open, fully expanded path the positive facts give a candidate
model. [Modal_model.evaluate](../lib/tfl/modal_model.mli) evaluates
original claims directly, including the goal without denial.
`members` lists distinct triples of class name, world and individual,
with indices starting at zero. Omitted facts are false in that supplied
interpretation. Every class mentioned in the list must occur in the
argument. For instance, making **both** premises possible gives a
counterexample with one individual in S at both worlds, in M only
at world 1 and in P at neither. The major holds at 0 and the minor
holds at 1. The goal fails at both.

Derivation includes replay. A request shares at most 8,000,000 work
units across reading, search and checking. Each path has at most
128 line positions, including reserved ones. A limit returns
`Resource_limit` with no verdict. An unsupported family returns
`Outside_fragment`. On an admitted argument a stale certificate
gives `Ok false`. These operations make no general decision guarantee.

### Supported mixtures

The proof procedure accepts either premise order and records which
source occurrence supplies each role. The major premise relates M
to P and the minor relates S to M. These are class variables in the
examples. The same name may fill several positions.

The table gives every listed Barbara conclusion for each pair of
premises in Tables 5 and 6. Numbers in parentheses are entry numbers
in that source table. A plain argument appears in both.

| Source | Major | Minor | Conclusions |
|---|---|---|---|
| Table 5 | `−M+□P` | `−S+□M` | `−S+□P` (1), `−S+P` (2), `−S+◇P` (3) |
| Table 5 | `−M+□P` | `−S+M` | `−S+□P` (4), `−S+P` (5), `−S+◇P` (6) |
| Table 5 | `−M+◇P` | `−S+□M` | `−S+◇P` (7) |
| Table 5 | `−M+P` | `−S+□M` | `−S+P` (8), `−S+◇P` (9) |
| Table 5 | `−M+P` | `−S+M` | `−S+P` (10), `−S+◇P` (11) |
| Table 5 | `−M+◇P` | `−S+M` | `−S+◇P` (12) |
| Table 6 | `□(−M+P)` | `□(−S+M)` | `□(−S+P)` (1), `−S+P` (2), `◇(−S+P)` (3) |
| Table 6 | `□(−M+P)` | `−S+M` | `−S+P` (4), `◇(−S+P)` (5) |
| Table 6 | `−M+P` | `□(−S+M)` | `−S+P` (6), `◇(−S+P)` (7) |
| Table 6 | `−M+P` | `−S+M` | `−S+P` (8), `◇(−S+P)` (9) |

The procedure also checks these cases.

* Each of the three statements is modal and all three use the same
  placement. This includes both choices of which premise is possible
  in footnote 7 and the case of separate possible worlds.
* Diagram 13 allows `□(−M+P)` and `−S+M` to yield `−S+◇P`.
  This is the only syllogism combining both placements. For example,
  changing that minor to `−S+□M` puts the argument outside this
  procedure, even though the stronger premise can imply the plain one.
* The [three Barbara counterexamples](#barbara-as-a-discriminator)
  test a necessary conclusion with just one necessary premise.
  With a possible statement as the conclusion and one possible
  statement as a premise, the other premise may also be plain.
  Both choices give countermodels with three distinct class names.
* Diagrams 5–8 check the four plain first-figure inferences.
  Besides plain Barbara they include EAE, AII and EIO. For example,
  EIO uses `−M−P` and `+S+M` to establish `+S−P`. Attaching
  a modal operator to that particular conclusion is outside scope.

Here is the distinction between Diagrams 15 and 16. The first call
proves that an actual S has to be P when every actual M has to be P.
In the second call only membership in M is necessary. It returns a
countermodel. The supplied two-world interpretation also shows why.

```ocaml
open Tfl
let goal = "-S+[]P"
let first = Modal_tableau.derive ~premises:["-M+[]P"; "-S+M"] ~goal ()
let premises = ["-M+P"; "-S+[]M"]
let second = Modal_tableau.derive ~premises ~goal ()
let model = Modal_model.{ worlds=2; size=1;
    members=["S",0,0; "S",1,0; "M",0,0; "M",1,0; "P",0,0] }
let evaluation = Modal_model.evaluate ~model ~premises ~goal ()
```

Both premises in the second call hold. The individual lacks P at
world 1, so `goal_holds` is false.

### Proof checks

The [tableau tests](../test/test_modal_tableau.ml) independently
use set operations on two labelled individuals at two worlds.
Across all 256 assignments to S and P, the evaluator agrees on
5,120 claim values. All 100 strength comparisons match the bounded
test, with 52 proofs and 48 checked countermodels. The 16 wholly
modal Barbara patterns within the two placements give seven proofs
and nine countermodels. The independent check searches up to 4,096
assignments of S, M and P per pattern. Only the closed trees establish
validity beyond those assignments.

Step 13.3 passed 52 groups across seven suites, including altered
branches, wrong indices, invalid models and exhaustion followed by
retry. The footnote proof took 9,727 work units including replay
and its OCaml marshalled certificate occupied 1,117 bytes in this run.

Step 13.3a checked all 125 combinations of scope and force for
Barbara with three distinct classes, in both premise orders.
Independent enumeration covered all 4,096 assignments per combination.
Of the 39 patterns without a counterexample at that size, 23 have
checked proofs here. Fourteen others have checked countermodels.
The remaining 88 patterns, including 16 without a small counterexample,
are outside the supported families. Among the 64 plain first-figure
patterns, the four controls proved and 60 were refused. See the
[final checks](../LOG.md#step-133a) for repeated names and regression
tests.

## Acceptance cases

1. Round-trip all four plain forms in each of five positions
   (plain, both outside operators, both inside operators). Check
   ASCII aliases, signed predicates and quoted names. Preserve scope
   and original spans. Denial is involutive. Distinguish the four
   [student readings](#what-has-to-stay-the-same) and reject
   `□−S+P`, `−□S+P`, `□(−S+◇P)` and `+2S+□P`.
2. Check Ax1–Ax4, the same-world use of two boxes and the two
   different fifth conditions. Test the twelve de re and nine
   de dicto entries individually. Plain Barbara occurs in both.
   Check both orders of the boxed and possible premises in the
   footnote pattern, and the nearby countermodels above.
3. Keep the permitted mixtures explicit. First check the modal
   cases alone. Then check the listed combinations with plain
   premises or goals and the mixed placements in Diagram 13
   separately. Use the four ordinary control arguments in Diagrams
   5–8. Refuse other families until they have their own checks.
   A change of individual or world in a closure must fail replay
   even if the two signs still oppose one another.

See the [independent checks](../LOG.md#step-131) for the reference
counts before implementation.
