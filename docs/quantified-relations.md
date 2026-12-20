# Quantified relations

## Meaning and direction

The [edition](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected)
separates an occurrence's role from its quantity on pp. 88–92.
Pages 93–96 develop nested dyads and the scope of a negative
predicate. Use the [named role convention](named-relations.md)
and the [signed class grammar](signed-terms.md). The explicit profile
`binary-0.1` adds atomic-headed binary terms in class positions.

A class is a set over the same possibly empty domain throughout.
A name (including a legacy fixed prime) denotes exactly one member.
Different names may denote the same member. A relation denotes a
set of ordered pairs. At point x, read the terms as follows.

| Term | Membership at x |
|---|---|
| `(R+T)` | some y in T has R(x,y) |
| `(R−T)` | every y in T has R(x,y) |
| `(R₂₁+T)` | some y in T has R(y,x) |
| `(R±a*)` | R(x,a) |
| `(−(R−T))` | some y in T lacks R(x,y) |
| `(R+(+B−C))` | some y in B outside C has R(x,y) |
| `(R+(S−T))` | some y related by S to every T has R(x,y) |

These clauses are biconditionals. The second and fifth include the
empty T case, true and false respectively. Complement the *entire*
set for a term minus. An object minus quantifies over that object's
set. A negative predicate denies membership in its denoted set.
In a dyad, plus subject takes an existential intersection and minus
subject takes inclusion, even for a relational subject. Wild quantity
is restricted to a fixed reference. A complete claim under statement
brackets has its own closed truth value in that same structure.

For `−Reader+(Read+Book)`, take readers 0,1 and books 2,3.
The only pairs are (0,2) and (1,3). Both readers qualify.
`+Book+(Read₂₁−Reader)` fails. Its converse direction of implication,
from a common book to individual choices, is valid. Equal-quantity
exchanges (and exchanges with a single denoting participant) preserve
truth in both directions if roles travel with their terms. For a
negated matrix first account for the scope of denial. A bare exchange
of unequal varying quantities has no such license. No predicate
spelling implies symmetry, transitivity or a converse edge.

## Two-variable admission proof

Check every occurrence before search. Admit ordinary atoms, fixed
atoms, signed intersection, complement, and a relation with one
signed object recursively in this grammar. All quantities must be
level zero. A relation uses a plain head with the 7B role suffix
rules. A term has one free point. A closed dyad has none.
At a later explicit binding site also admit a conjunction of edges
on **that pair** under a single object sign, or a diagonal edge at
the current point. Respect directions on each edge separately.
The variable names below describe the implementation argument.
They add no source operator. Closed statement combinations may use
a shared interpretation. Decline lifts within this profile.

For a chosen free variable v let w be the other of x,y.

- Translate an atom to P(v), complement to negation and a compound
  to the conjunction of its signed membership tests. For each fixed
  predicate N require ∃x N(x) and ∀x∀y ((N(x) ∧ N(y)) → x=y).
  There is no constraint between different N's. Inclusion between
  singleton predicates expresses identity and disjointness expresses
  difference. Equality has no additional use between arbitrary points.
- Translate an edge matrix M by reversing each indexed pair when
  required. A diagonal is R(v,v). Some object gives
  ∃w (T(w) ∧ M(v,w)). Every object gives ∀w (T(w) → M(v,w)).
  Wild on a singleton uses the first. Within T(w), v may be bound
  again. Its scope ends before the outer matrix. No reference to the
  previous v may enter T, including through a pronoun.
- For a dyad apply the same existential conjunction or universal
  implication with x as subject and signed predicate membership at
  x. The denial is the negation of the **whole** formula. Boolean
  operators on closed claims commute with translation. A label is a
  truth bit with no individual argument.

At depth zero the same extensions implement the predicates. If
translations of the proper subterms agree pointwise, their Boolean
operations agree, and the very same candidates w satisfy T and the
ordered edge tests. This proves the step for both object quantities
and, with the signed predicate, both subject quantities. In reverse,
interpret the predicates as sets, each singleton as its unique point,
and the binary symbols as their ordered extensions. The same induction
recovers the original terms. On the empty domain no name is possible,
universals are true, particulars false, and labels stay free. Check
this case explicitly if an implementation convention requires nonempty
domains. Thus models correspond in both directions for the entire
premise list with the query, with its denial, and with neither, using
one vocabulary throughout.

The target rule is ∀x ((Reader(x) ∧ ¬Staff(x)) →
∃y (Book(y) ∧ Chose(x,y) ∧ Kept(x,y))). Its instance at Ada has
denial ∃x (Ada(x) ∧ ¬∃y (Book(y) ∧ Chose(x,y) ∧ Kept(x,y))).
No matrix can replace the inner y by two independent witnesses.
A barber's self-test is Shaves(x,x). The first excluded dependency
is a chain from x to y to z with a further test from z back to x.
Rebinding x for z loses the first participant. This proof licenses
no such translation.
