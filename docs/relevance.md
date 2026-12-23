# Relevance in term logic

An ordinary validity check asks whether the premises can all hold
while the conclusion fails. A relevance check also asks **how the
conclusion follows**. Given “all M are P” and “all S are M”, both
premises help show that all S are P. Adding “all birds are animals”
preserves validity. The added premise contributes nothing to this proof.

## Sources and choices

* J.-Martín Castro-Manzano, [Toward Relevance Term Logic](https://www.scielo.org.mx/pdf/cys/v26n2/2007-9737-cys-26-02-761.pdf),
  *Computación y Sistemas* 26(2), 2022, pp. 761–768,
  [DOI 10.13053/CyS-26-2-4237](https://doi.org/10.13053/CyS-26-2-4237).
  Use pp. 762–764 for dependence, rejection and individual indices.
  Table 4 and Figures 4–7 on pp. 765–766 distinguish a contradiction,
  a tautology, repetition of the conclusion and a successful deduction.
  Theorem 1 concerns the Aristotelian criterion. The closing research
  agenda on p. 767 leaves broader metatheory open.
* [Lógica tradicional para razonamiento no tradicional](https://rcs.cic.ipn.mx/2022_151_5/Logica%20tradicional%20para%20razonamiento%20no%20tradicional.pdf#page=6),
  definition 8 and Figure 2 (pp. 123–124), explains why the categories
  can overlap. One deduction can be both *quia* and *non causa*.
  A proof here lists every applicable defect.
* The same author's [2023 synthesis](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=16),
  *Signos Filosóficos* 25(50), pp. 120–154, §2.4, definitions 10–12,
  note 4, proposition 4 and Figure 8 (pp. 134–138) give the
  categorical conditions and a worked tree. The formulas in Table 4
  and Figure 8 use plain dyads even though the table's wording
  mentions necessity. Follow the formulas here. Table 7 on p. 148
  distinguishes systems that also require quantities or modalities.
* [Syllogistic Relevance and Term Logic](https://doi.org/10.1007/s10849-024-09417-5),
  *Journal of Logic, Language and Information* 33, 2024, pp. 89–105.
  The [publisher's abstract](https://link.springer.com/article/10.1007/s10849-024-09417-5)
  describes a tableau interpretation using *propter quid*, *quia*,
  *non causa ut causa* and *non sequitur*. Only the abstract and
  preview were accessible. The detailed rules here come from the
  earlier papers. We make no claim to reproduce distinctions specific
  to the full 2024 article.

In this setting “causal” concerns the explanatory use of premises in a
deduction. It says nothing about causation between events. The following
profile fixes the proof choices on which an answer depends.

## Language and interpretation

Use `relevance-0.1` explicitly. A request has one conclusion and an
ordered list of up to 64 premises. Use either of these languages throughout
a request. Both share the ordinary tokenizer, signs and quoted names.

| Language | Forms | Interpretation |
|---|---|---|
| Classes | `−S+P`, `−S−P`, `+S+P`, `+S−P` | Every S is P, no S is P, some S is P, some S is outside P |
| Statements | `+[A]`, `−[A]`, `+[A]±[B]`, `−[A]±[B]` | A, its negation, a conjunction or an implication with a signed consequent |

Here ± in a scheme stands for a choice of plus or minus. ASCII hyphen
also spells minus. Each name denotes an ordinary atomic class or a
statement label. Classes can be empty in a nonempty domain. Labels
have a single Boolean valuation. Denial reverses both signs of a pair,
or the sign of a single label. Do not exchange the two positions.
Reject mixed languages, wild signs, quantities, singulars, proterms,
nested statements, compound or relational terms and modal operators.
This includes the relational extension illustrated in 2022 Figure 8.
Phase 15 has a separate contract for combinations. Existing ordinary
operations keep their own syntax and judgments.

## Flags and closure

A flag identifies an occurrence. Premises have flags p1, p2, … in
input order. The conclusion has flag c, retained by its denial.
The proof records each original spelling, its span and the canonical
claim. Two identical premises still have different flags. If a premise
is the canonical conclusion, record its position as a repetition
(*petitio principii*). Distinct occurrence numbers cannot disguise that
identity. This implements the disjointness test from the 2023 note 4
while retaining both sources for replay.

Start with the premises and the denied conclusion. Each indexed literal
inherits its root flag and position in the root. The two positions
distinguish the author's primed and unprimed descendants. A branch
closes on opposite signs of the **same name at the same individual**.
A pair of references at a tip identifies the exact literals used.
Classical closure permits a clash within a single source. A relevant
closure needs different origins.

* A particular provides both its signed terms at a fresh individual.
  The individual's label is the occurrence that supplied it. Test
  each such witness separately. Universal premises and universal denials
  are available at every witness. A universal class claim by itself
  requires no instance.
* For statements, all single labels and both terms of each conjunction
  are available at the same point.
* A pair beginning with minus splits into the negative subject or the
  signed predicate at the current point. Both branches have to close.
  Either side may close first, so a negative literal can be propagated
  backwards through an implication.

### Which proofs count?

We search **all focused proofs in this profile**, subject to explicit
limits. This is a local choice of proof form. A trace starts with one
literal supplied at a point. A split closes one child against that
literal. Its sibling becomes the active literal for the next tip.
Terminate by matching the active literal to an opposing fact at the
point or an earlier literal on this path. Other fact occurrences can
be selected at the terminal tip. An opposition already on the active
path must close immediately. Never continue by repeating a signed
literal on the path. This removes circular detours and prevents adding
a split with an unused child merely to collect its flag. A tip from
a closed sibling is unavailable. The proof lists every tip in order,
so the split parent and continuing side are recoverable at every step.

For example, take p1 `−M+P`, p2 `−S+M`, c `−S+P`. Its denial
`+S−P` provides the witness. Start with +S.

| Tip | Opposite literals and origins | Continue with |
|---|---|---|
| 1 | +S from c and −S from p2 | +M from p2 |
| 2 | +M from p2 and −M from p1 | +P from p1 |
| 3 | +P from p1 and −P from c | Both children of every split have closed |

Collect the flags of the closure pairs across **one whole proof**.
A single tip can carry only two origins. Requiring every flag on
each tip in isolation would reject the published Figure 5(a).
Combining the flags of two different proofs would accept an argument
that neither proves relevant.

### Judgments

Ordinary validity is witnessed by a closed proof. An open result
requires a checked countermodel (*non sequitur*). Ordinary validity
here is classical consequence, including validity from incompatible
premises. The database conflict policy remains separate.

A proof shows relevance if there are at least two premises, the goal
is distinct from each, every tip uses distinct origins and all flags,
including c, occur across its tips. For classes also check the signed
sum and particular count from definition 11. After adding the denial
there must be equal positive and negative counts for each name and
exactly one particular. These bookkeeping tests alone cannot prove
anything. For statements use the flag test as in 2022 Figure 7.

* A proof omitting c can prove anything from a contradiction
  (*explosion*). A proof using only c establishes a tautology
  (*verum ad*). Both miss the required dependence.
* A proof omitting a premise cannot show that premise helped cause
  the conclusion (*non causa ut causa*). A second proof may use it.
  For example, duplicate p1 in the worked proof. Each copy can
  replace the other. Neither proof uses both.
* A relevant proof settles the positive question. Only exhaustion
  of this proof family can establish that no relevant proof exists
  or that a premise never participates. In a truncated search an
  unseen flag is unknown. The result is unresolved if no relevant
  proof has been found. No claim extends to unrestricted proof systems.
  Any shortening for display comes after these checks.

## Why the search terminates

At one point the split pairs are clauses with at most one positive
literal. Begin with the supplied positive facts, close under positive
implications and interpret every remaining name as false. A negative
fact can rule this out. So can a pair forbidding two positive names.
In the first case follow a simple implication path from a positive
fact to the forbidden name. In the second, follow one such path to
one forbidden endpoint, cross the exclusion and follow the other
path backwards with signs reversed. An earlier clash can only shorten
this refutation. These are precisely steps of the focused proof form.
Conversely, each split preserves at least one satisfiable branch
whenever its parent is satisfiable, so a closed tree certifies
ordinary validity.

Independent witnesses can be combined into one interpretation since
the universal tests are local to each individual. With no particular
the singleton with empty classes suffices. Check a countermodel on
the original premises and the undenied conclusion. This argument
covers ordinary validity within the grammar. It supplies no transfer
of completeness to other readings of causal relevance.

The path grows by a fresh name or ends in a clash. Its length is
linear in the input occurrences. Alternatives can grow factorially
with the number of splits. Charge reading, all branches, evidence
and replay against bounded work. A resource refusal carries no
logical verdict.

## Checking an argument

Use [`Tfl.Relevance`](../lib/tfl/relevance.mli) in OCaml. Here the
first and third premises are two copies of “all M are P”.

```ocaml
open Tfl.Relevance

let premises = ["-M+P"; "-S+M"; "-M+P"]
let goal = "-S+P"
let first = analyze ~max_proofs:1 ~premises ~goal ()
let all = analyze ~premises ~goal ()
let checked = Result.bind all (verify ~premises ~goal)
```

Both searches find the same first proof in `validity`. The rest
of the proofs are in `alternatives`. Proofs are numbered from one.

| Field | `first` | `all` |
|---|---|---|
| `coverage` | `Partial` | `Complete` |
| `relevance` | `Unresolved` | `Irrelevant` |
| Use of premise 1 | `Used_in 1` | `Used_in 1` |
| Use of premise 3 | `Unknown` | `Used_in 2` |

Proof 2 uses the third premise in place of the first. No proof uses
both copies. The `usage` list gives the first proof using each flag,
so reading it alone would miss this distinction. Inspect `flags`,
`tips` and `defects` on the individual proofs. A later proof can
also establish relevance.

```ocaml
let later =
  Tfl.Relevance.analyze ~max_proofs:2
    ~premises:["+[A]"; "-[A]-[B]"] ~goal:"-[B]+[A]" ()
```

The first proof uses only the first premise and the denied goal.
The second uses all three flags. This establishes `Relevant 2`
even though more proofs remain.

If the premises can hold while the goal fails, `validity` gives a
`Countermodel` and `relevance` is `Non_sequitur`. For example,
`+S+M` and `+M+P` allow two different individuals. The rows
`[["M"; "S"]; ["M"; "P"]]` list their true classes. Neither
individual belongs to both S and P, so `+S+P` fails. For statement
labels the single row lists the true labels.

`verify_proof ~premises ~goal report.argument proof` checks one
proof directly. `verify` repeats the bounded search and checks the
whole report, including coverage, usage and countermodels. In the
first example `checked` is `Ok true`.

The default limit is 256 proofs. Set `max_proofs` between 1 and 1024.
Reaching that count yields `Partial` only if another proof exists.
The separate `max_work` budget defaults to and is capped at 8,000,000
units. Exceeding it returns a `Resource_limit` error.

## Acceptance checks

Check Figure 5's four first-figure moods, Figure 6's four traps,
Figure 7's detachment and the extra-premise example. Reverse the
premises, rename classes, repeat an occurrence, truncate before an
alternative proof and try to forge a closure. Compare ordinary results
against direct enumeration of all nonempty sets of three-class
membership patterns and all valuations of three statement labels.
Check the proof flags separately. Unsupported mixtures must fail
even in a contradictory argument.
