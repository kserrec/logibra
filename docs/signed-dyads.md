# Signed pairs and compound terms

Term Logibra · core-0.1 · Step 7A.1

The outer pair in `−D+(+A+(+B−C))` says that every D has the
description on the right. To satisfy that description **one individual**
must be A, be B and lie outside C. The inner signs combine properties
of that individual. They do not ask for more individuals.

## Source map

The printed page references below use Sommers and Englebretsen,
[*An Invitation to Formal Reasoning*](https://api.pageplace.de/preview/DT0400.9781351958615_A29558100/preview-9781351958615_A29558100.pdf#page=7)
(Ashgate, 2000). The publisher preview verifies the locations.
The [earlier review](../PLAN.md#what-counts-as-tfl-coverage) records the
distinctions it found in the book. For a separate published notation
compare Castro-Manzano and Reyes-Cárdenas,
[*Term Functor Logic Tableaux*](https://www.sa-logic.org/sajl-v4-i1/02-Castro-Manzano-Reyes-SAJL.pdf#page=5)
(2018), §1.2, pp. 33–34 and Table 4, abbreviated T below.

| Book location | Published notation or topic | Logibra reading |
|---|---|---|
| Ch. 3 §§3–6, pp. 50–52 | Use of signs on terms and sentences. T p. 33 parenthesizes a negative term. | `(−P)` denotes everything outside P in the domain. Denying a sentence acts on both outer signs. |
| Ch. 3 §§16–17, pp. 61–66 | T p. 33 gives SaP, SeP, SiP and SoP. | The four pairs in the next table. |
| Ch. 3 §§18–19, pp. 67–68 | Commutation and association of compound terms | Reordering an intersection preserves its members. Grouping below a minus matters. |
| Ch. 3 §§22–23, pp. 73–76. Ch. 5 §§8–10, pp. 129–132 | Unique denotation and identity. T Table 4 uses lowercase `s` in `+s + L`. | Use `+s*+L` or `±s*+L`. A bare lowercase letter in this syntax does not declare a singleton. |
| Ch. 4 §11, p. 92. Ch. 8 §7, pp. 224–226 | Dyadic normal forms | Preserve the pairing tree and scope in the transcription. The local examples below concern unary classes only. |

## Comparison with the printed pages

Checked the [identified scan](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected)
directly. In the following local transcriptions round parentheses
replace the book's angle brackets around a compound.

- **Pages 67–69.** The book allows the order of the two positive
  conjuncts to change. Its association law also moves the middle
  term across the outer pair. In Logibra, `+A+(+B+C)` and `+(+A+B)+C`
  both require one witness in all three classes. Replacing the initial
  plus by a minus loses one direction. With one A and no B, every
  A that is B is C, but every A being both B and C is false.
  The text on p. 67 mentions both “and” and “or”. Its displayed
  commutation and association laws concern conjunction. The union
  spelling below is our class construction. The statement disjunction
  on pp. 81–82 supplies no separate class operator here.
- **Pages 73–76.** The star marks at most one referent. The usual
  definite assertion supplies existence too. Page 74 gives the
  particular-to-universal inference and the double sign `±`.
  Page 76 allows two uniquely denoting terms in an identity and
  the converse reading. Page 75 also considers a person whose
  existence is uncertain. In that example absence of a counterexample
  suffices even if the name denotes nobody. Logibra always requires
  a referent for a fixed name. Writing `−a*+P` would therefore import
  an individual. An ordinary class `A` in `−A+P` permits emptiness
  but imposes no uniqueness. Neither spelling alone encodes optional
  unique denotation.
- **Page 92.** The first long predicate is a flat three-part sum.
  The nested display prints `<G+S>` in its inner pair, omitting the
  first plus that appears in the two-part example on the same page.
  We supply that plus to preserve the stated conjunction and the
  preceding flat form. With fresh letters this gives
  `+A+(+B+(+C+D))`. The relational example on that page also puts
  each quantified participant before its own predicate. Its role
  indices carry information that ordinary intersection lacks.

The [decision tests](../test/test_signed_terms.ml) check both positive
directions, the failed universal converse, the disputed nesting, the
import of a starred name and the converse of an identity against
independent class models.

## Reading a pair

For classes S and P in a domain U, write Pᶜ for U minus P.

| Form | Spelling | Condition | If S is empty | Denial |
|---|---|---|---|---|
| A | `−S+P` | S ⊆ P | true | `+S−P` |
| E | `−S−P` | S ∩ P is empty | true | `+S+P` |
| I | `+S+P` | S ∩ P has a member | false | `−S−P` |
| O | `+S−P` | S ∩ Pᶜ has a member | false | `−S+P` |

Under the [level-zero interpretation](ordinary-tfl.md#procedures-and-guarantees),
`−S+(−P)` says no S is P. The contradictory of `−S+P` is instead
`+S−P`. With S empty the first holds and the second fails. Negating P
twice gives P, so `−S+(−(−P))` and `−S−(−P)` both recover `−S+P`.
In the last form the outer predicate sign excludes the complement.

If Ada* denotes u, the three subject signs in `±Ada*+A`, `+Ada*+A`
and `−Ada*+A` all test u ∈ A. A name can occur on the right too.
`+A+Ada*` tests that same membership. The universal `−A+Ada*` allows
A to be empty and otherwise requires A = {u}. With two names,
`±Ada*+Bea*` requires co-denotation and `±Ada*−Bea*` requires two
different individuals. Two people can both be readers. Shared membership
alone supplies no identity. The domain can be empty only in the absence
of any requirement for an individual, including a fixed name.

## What can be flattened

The printer preserves the parsed grouping of all four examples.
The [canonicalizer](../lib/tfl/infer.ml) used during inference sorts
members and may splice a positive subgroup into its parent.

| Parser input and printed output | Class required of every D |
|---|---|
| `−D+(+A+(+B−C))` | A ∩ (B ∩ Cᶜ) |
| `−D+(+A+B−C)` | A ∩ B ∩ Cᶜ |
| `−D+(+A−(+B+C))` | A ∩ (B ∩ C)ᶜ |
| `−D+(+A−B−C)` | A ∩ Bᶜ ∩ Cᶜ |

The first two canonicalize to the second. For the last two, let D, A
and B all contain just u, with C empty. The third holds because u lacks
one of the two grouped properties. The fourth fails because u is B.

**Inclusive union** is expressible using existing terms. In
`−D+(−(−A−B))` the inner pair denotes Aᶜ ∩ Bᶜ. The outer complement
therefore contains each individual in A, in B or in both. No individual
is added if both classes are empty. This identity holds for any U by
testing membership of an arbitrary point. It introduces no operator
or new proof rule. The [atomic profile](database-answers.md#one-vocabulary)
still refuses a compound term.

## Two uses of normal form

Dyadic grouping exposes which two parts belong together at each
level. In the first example, B pairs with the exclusion of C before
that group pairs with A. This says nothing about truth-table rows.
Logibra's `dnf` result instead records a **disjunctive normal form**
for [one-world statement equivalence](ordinary-tfl.md#statement-semantics-must-be-explicit).
Each row is a conjunction of signed truth values. Any one listed row
is sufficient. For `−p+q` the rows are `−p−q`, `+q−p` and `+p+q`.
They omit just the valuation where p holds and q fails. This operation
does not decide equivalence over arbitrary class models.

The [round trips](../test/test_notation.ml), [class checks](../test/test_infer.ml)
and [truth-table checks](../test/test_program.ml) exercise these distinctions.
