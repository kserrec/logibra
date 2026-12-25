# Comparing quantity systems in Term Logibra

Several published systems use the same signs and words for different
quantities. A request selects one. Nothing carries over from a
previous request, and no system supplies a default meaning for “few”,
“many” or “most”.

## Sources

Printed page numbers are used where the source has them.

- P. L. Peterson, [How to Use Aristotelian Logic to Formalize Reasonings Expressed in Ordinary Language](https://cdn.aaai.org/Symposia/Fall/1996/FS-96-04/FS96-04-011.pdf),
  AAAI Technical Report FS-96-04, 1996, pp. 106–119. Peterson's own
  summary of the five-quantity system (pp. 108–110) and of the
  infinite-quantity system of fractions (p. 111). This is the
  authority for Peterson here.
- J.-M. Castro-Manzano, [Is Szabolcsi's Logic a Fuzzy Logic?](https://doi.org/10.21555/top.v710.2825),
  *Tópicos* 71, 2025, pp. 345–362, §3 and Tables 1–8. A secondary account of
  L. Szabolcsi and G. Englebretsen, *Numerical Term Logic* (2008).
- At Step 10.1 the 2008 book, Peterson (1979, 2000) and Thompson
  (1982, 1986) had not been read. The [release review](v1-literature.md#existing-profiles-and-access-gaps)
  checked selected passages of the 1979, 1982 and 1986 papers. Peterson
  (2000) and the 2008 book remain unverified. A claim about Szabolcsi
  below means the 2025 account.

## The readings side by side

| Written or said | [Murphree](numerical-terms.md) | Szabolcsi | Peterson | Inherited TFL⁺ |
|---|---|---|---|---|
| `+nS+P` | At least n | **More than** n | – | – |
| `+0S+P` | Refused as trivial | Some S are P | – | – |
| `−nS+P` | At most n are not P | The same | – | – |
| `+n*S+P` | – | At least n, since n* = n − 1 | – | – |
| Exactly n | `+nS+P` and `−nS−P` | `+(n−1)S+P` and `−nS−P` | – | – |
| More S than M are P | – | A comparison of two counts | – | – |
| m/n of S | – | More than, at least, at most, fewer than | More than or at least | – |
| All S are P, S empty | True | True | Not asserted, since every term needs an instance | True |
| Most | – | Source unclear | More than half | Level 2 |
| Many | – | An unspecified q | At least a contextual share | Level 1 |
| Almost all | – | – | More than the rest of that share | – |
| Few S are P | – | Source unclear | Almost all S are not P | Level 3 |

The printed “exactly n” that is wrong under “at least” (see the
[Murphree boundary](numerical-terms.md#the-four-forms)) is right under
Szabolcsi's “more than”. The 2019 papers combined the two conventions.

### Paired disagreements

| Premises | Question | One system | The other |
|---|---|---|---|
| `+1S+P`, `−1S−P` | anything | Murphree: exactly one S is P | Szabolcsi: conflict, more than one and at most one |
| `+2S+P` | At least three S are P | Murphree: open | Szabolcsi: derived |
| All S are P | More than half of S are P | Szabolcsi: open, S may be empty | Peterson: derived |
| More than 1/2 of M are P, more than 1/2 of M are S | Some S are P | TFL⁺ with `+M²+P`, `+M²+S`: unknown | Peterson: derived (TTI, figure 3) |
| All S are P | Some S are P | TFL⁺ and Szabolcsi: open | Peterson: derived |

## Szabolcsi's counts

Section 3.1.2 gives “more than n” for `+nS±P` and “at most n” for
`−nS±P`. A starred value n* is n − 1. All arguments are about finite
classes, as his rewriting with |S| requires.

The tables do not always follow that definition. Table 2 writes “at
least 30 S are M” as `+30S+M`. The inference is valid under either
reading. The definition is used here.

**Comparisons.** “More S than M are P” says that S ∧ P has more members
than M ∧ P. The printed formula fixes each count exactly and adds m > n.
Here the comparison is a single line that bounds the difference, so
that no count has to be known. Table 5 is the acceptance case:

> More S are in P than in B. Fewer P are S than C. Exactly 2,000,000 B are S.
> There are at most 10,000,000 P. So fewer than 8,000,000 P are not C.

The source prints the last statement without “not”, against its own
formula. Its conclusion is `−8000000*P+C`.

Differences follow four rules. They are arithmetic on finite counts and
are not attributed to the source.

| Rule | From | To |
|---|---|---|
| Raise, Lower | a − b ≥ n and a bound on b, or on a | The matching bound on the other |
| Compose | a − b ≥ n, b − c ≥ m | a − c ≥ n + m |
| Separate | a ≥ n, b ≤ m, n ≥ m | a − b ≥ n − m |
| Include | At most x S are not M | #(M ∧ P) − #(S ∧ P) ≥ −x, if each pair is compared in some statement |

So “more S than M are P” contradicts “all S are M”. A cycle of strict
comparisons is a conflict. The same rule covers “more S that are M than
M”, which nothing satisfies. A chain of about 40 comparisons fits the
default budget. If one S may be outside M, the comparison
implies that some S is not M. That needs the separate regions and stays
not derived.

**Interface.** [`Tfl.Szabolcsi`](../lib/tfl/szabolcsi.mli) has the same
operations and evidence as `Tfl.Numerical` with the profile
`szabolcsi-counts-0.1`. For example `quantified 7 "−M+P"`,
`quantified ~starred:true 3 "+S+P"` and `more "+S+P" "+M+P"`.
Use [Szabolcsi.Exact](exact-counting.md#comparing-two-counts) to
decide the same questions over every finite size.

**Excluded here.** Tables 4 and 8 count relational objects. The
[numerical relations guide](numerical-relations.md#what-each-step-preserves)
checks a corrected reading of Table 4 and explains why Table 8
still lacks a numerical interpretation.
“Most” and “few” are both printed as a `−` form with a value below half,
so nothing distinguishes them, and “many”, “enough”, “almost n” and
similar forms name unspecified values. They stay blocked until the
2008 book can be read.

## Fractions

Peterson's infinite-quantity system (p. 111) has “at least m/n” and
“more than m/n” of S are or are not P. All is at least 1 and some is more
than 0. The denial of “at least m/n of S are P” is “more than (n−m)/n
of S are not P”. Szabolcsi's four fractional forms (§3.1.5) are the
same two and their denials.

They differ on empty classes. Peterson presupposes an instance of
every term (pp. 107–108). A model with an empty term is therefore
inadmissible. Szabolcsi's universals hold of an empty class, so
“more than 1/2” never follows from “all” without a witness.
The [exact operation](exact-counting.md#asking-about-fractions)
checks both systems over all finite sizes. It can prove that
two strict majorities meet *inside* the subject class.

Peterson's rules for three terms (p. 111):

1. The distribution indices of the middle term add up to more than 1.
2. No term has a greater index in the conclusion than in its premise.
3. At least one premise is affirmative.
4. The conclusion is negative if and only if one premise is.

The index of a subject is its quantity. A predicate has index at least 1
in a negative and more than 0 in an affirmative. These rules are a test
oracle. The proofs use lines about shares, so they also cover
arguments with more than two premises:

| Rule | From | To |
|---|---|---|
| Chain | q of S are M, all M are P | q of S are P |
| Contraposition | All S are P | All non-P are non-S |
| Overlap | q of M are S, r of M are P, with q + r above 1 | Some S are P |
| Import | Peterson only | Some S are S |

Overlap needs an M to exist. When q + r is exactly 1 one of the two must
be a “more than”.

## Five quantities

Peterson's square (p. 109) with the threshold c for “many”:

| Affirmative | Negative | Reading | Share |
|---|---|---|---|
| A | E | All | at least 1 |
| P | B | Almost all | more than 1 − c |
| T | D | Most | more than 1/2 |
| K | G | Many | at least c |
| I | O | Some | more than 0 |

A and O, P and G, K and B, I and E are contradictories. “Few S are P”
means B, almost all S are not P (p. 108). The paper gives no number
for “many”. The caller must state c, with 0 < c < 1/2. At c = 1/2 “almost all”
and “most” would coincide.

The 105 printed valid forms (pp. 109–110) were compared with counts on
4,228 models. All agree except two misprints. `ADB` in the second figure
should be `ADG`, and `AAE` in the fourth should be `AEE`.

**Interface.** [`Tfl.Proportions`](../lib/tfl/proportions.mli) takes the
system on every call. The evidence profiles are `szabolcsi-fractions-0.1`
and `peterson-quantities-0.1`.

```ocaml
open Tfl.Proportions
let system = Peterson { many = Some (1, 3) }
let result = ask ~system
  ~premises:[{quantity=Most; body="+M+P"}; {quantity=Most; body="+M+S"}]
  ~goal:{quantity=Some_of; body="+S+P"} ()
```

This derives TTI in the third figure. More than half of M are P and more than
half are S, so some S is P. The proof has four lines: the two premises,
Peterson's presupposition that an M exists, and the overlap. Without a value for
“many” the words `Many`, `Almost_all` and `Few` are refused.
For a decision over all finite sizes use
[Exact.ask](exact-counting.md#petersons-quantities). Keep the same
system and share when checking a certificate with `Exact.verify`.

All 16,384 arguments of three terms over eight quantities agree with
Peterson's four rules, 240 of them derived. The 4,000 moods and figures of
the five quantities give exactly the 105 forms, whichever of three contexts
was used. For Szabolcsi a connected chain of about 70 universals fits the
default budget. Once a class is known to be inhabited its shares are also
compared with each other, which halves that to about 35. This always
applies under Peterson. Near the limit the order of the premises can decide
between an answer and a limit error. It never changes an answer.
See the [checks](../LOG.md#step-105).

## Boundary

Statements are dyads over general classes, complements and
intersections. Peterson subjects are not complements, since only
the terms themselves are presupposed to have instances. An intersection
used as a term needs an instance. That covers its positive parts and says
nothing about a class it excludes. Fractions have a
denominator up to 10⁹ and lie between 0 and 1. Excluded are counts mixed with
fractions of the same class, iterated fractions such as “most of 1/2”,
relational quantities, quantity levels, starred names and infinite
classes. As with Murphree, **not derived** says only that the rules were
exhausted.
