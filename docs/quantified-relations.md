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

## Choosing a procedure

Choose a native signed tableau. A branch is a partially built
structure. The alternative is grounding the translation for successive
finite sizes up to the bound below. The latter would need up to
2^(un + rn²) × n^k interpretations at size n for u classes, r
verbs and k names, before any pruning. At four points the reader,
book and single verb alone have 2^24 possible extensions. A complete
grounding with a Boolean solver could share subformulas, but would
still require a size argument, a checked refutation for each failed
size and extra machinery for proof import. No new package is needed.

Both methods can put two edges on one chosen pair, check a self-edge
and exhibit the two-reader model. A procedure which tests verbs
independently loses the common book. One that assumes a new person
for each object loses the self-edge. One that exchanges mixed
quantifiers loses the reader countermodel. These are logical
discriminators. There is no timing claim or unresolved dependency
requiring a prototype.

### Finite bound

Let k count fixed names, r count relation symbols and m count
quantified object subterms. Let t count all unary subterms, including
atoms and diagonal tests. In any model record each individual's
truth bits for those t terms, its r loops and both directions of
each relation to every name. There are at most
T = 2^(t+r+2rk) such types. Keep all named points exactly once,
including aliasing. For every realized unnamed type create three
layers each with max(1,m) copies of that type. Thus
k + 3 max(1,m) T points suffice. Preserve the empty case as is.

Copy unary atoms, loops, links to named points and named pairs.
Choose a representative of each unnamed type. For its true “some”
and false “every” tests choose witnesses in the original structure.
Named witnesses and self witnesses already work. For each remaining
request j from a copy in layer i use copy j of the witness type
in layer i+1 modulo three. Copy **both directions of all verbs**
from the original pair. No two requests prescribe different values
on a pair. The slot distinguishes requests from the same point
and the third layer prevents a reverse collision. Named requesters
have links to all copies of each required type. Complete other
pairs using any original pair of the corresponding types, possibly
the same point twice. There is no off-diagonal inequality test.

Every copied pair respects the universal obligations at both ends,
including false existential tests. Conversely all existential needs
have witnesses. Induction on depth therefore recovers the recorded
truth of every subterm and closed dyad, including its denial.
All realized types remain present and no new type is introduced.
This is a bound for the admitted grammar, independent of any
practical budget.

### Search and checking

Assign names to existing points or one fresh point in order. Instantiate
a universal at each existing point and again for each new point. For
an existential try each existing point and one fresh point up to the
proved bound. Unused points are interchangeable until introduced.
Reduce Boolean obligations by signed conjunction and case splits.
Terminate a branch at opposing literals or complex demands, a false fixed test or an
exhausted existential. A saturated branch yields a model, treating
unspecified atoms and edges as false **in that witness only**.
Every branch choice is forced or exhaustive by the truth clauses.
Following a bounded model always leaves a matching child. Terms
descend structurally and each universal is instantiated at most once
per point per occurrence, so the unrestricted mathematical procedure
terminates. Practical limits can stop it earlier without a verdict.

A semantic certificate records complete branching, including choices
of aliases and witnesses, and contradictions. The checker reconstructs
the required children and verifies every leaf. A model is independently
evaluated against the original signed requirements. Search can be
exponential in the expanded finite obligations. Evidence and replay
cost scale with the explored refutation tree or one model, respectively,
plus the cost of reconstructing each transition. A stopped search,
timeout or sample supplies neither form of closure.

## Argument API

`Tfl.Binary.ask ~premises:["±a*+(R+b*)";"±b*+X"] ~goal:"±a*+(R+X)" ()`
returns a checked Yes. The b witness defeats the denial. Remove
the classification and a one-person model with a loop and empty
X defeats the goal. Call `verify ~premises ~goal report` to replay
the evidence against supplied sources. Inputs are self-contained
core proposition strings. The goal contributes its vocabulary even
to the base check. No catalog or declarations are inferred.

Models number individuals from zero and list every fixed owner in
structural key order and exactly the true unary and ordered binary
facts. Replay requires each key once, with an in-range owner. Several
keys may share an owner. Refutations record
name, object, universal and complement choices in order. A clash
cites a contradictory fact, opposed term demands or an impossible fixed assignment.
Search and replay share the transition rules. Model checking uses
a separate structural evaluator. The default eight million work
units include replay. The implementation refuses above 4096 term
occurrences or before exploring a 33rd point or a branch at depth
2048. The latter are safety limits, never semantic bounds. Each of
these refusals has kind `Resource_limit` and names the applicable
bound. Only exhaustion of the shared work budget reports the
inference work limit.

## Nested terms

At an atomic leaf evaluate its extension at the current point. At a
relation, save that point in the edge test and recurse on the object
at the newly chosen point. Apply this operation at either side of a
dyad. Only a role suffix swaps the ordered edge arguments. Hence the
induction above covers an object with a further restriction without
altering either quantifier. The checker for the returned structure
uses the same membership definition at every depth.

A branch remembers complex requirements by the point and the entire
signed tree. Repeating one is redundant. Opposite demands on that
key close the branch immediately. Previously registered universal
constraints still run on future points. The refutation names the
opposed point and term. No state is reused between branches.

## Closed statements

`Tfl.Binary.Statements.ask` and `verify` take [statement strings](statements.md).
Each leaf must be a label or a whole admitted binary-profile claim.
No bracket may occur inside an individual restriction. For every
Boolean survivor, pass all claim polarities together to one tableau.
The [shared-class proof](statements.md#shared-classes) applies verbatim
with a joint class and relation model at each surviving assignment.

For example `−[±a*+(R±b*)]+[±b*+(R₂₁±a*)]` is valid. The one Boolean
row that would falsify it requires and forbids the same ordered pair.
Remove the suffix and a structure containing just (a,b) with distinct
owners defeats the conditional. Changing a verb's extension from one
component to the next is never allowed.

## Variable queries

`Tfl.Binary_query.find ~premises ~query:"±?who+(R±b*)" ()`
uses the 7B two-slot variable spelling and every fixed key occurring
in the premises. Try names in structural key order. Return complete
assignments and the two checks for each, or one conflict before
enumeration. With no names the consistency check still runs.
`Binary.verify` checks each instantiated report against its ground
goal. Anonymous points in models never enlarge the catalog.

For premises `±a*+P`, `−P+Q`, `−Q+(R±b*)` and `±b*+(S±b*)`,
a is supported and b stays open. Both rows include the S fact.
Adding `+Z+Z` and `−Z−Z` changes the result to conflict. No premise
selection is used. The candidate product and all checks share one
budget. An exhausted request returns no partial table.

Every instantiated question must fit both the source and aggregate
argument byte limits and the combined term limit of the ground
operation, even when the original variable spelling was shorter.

For a universal at a point branch on failure of its restriction
or on **both** the restriction and the required body. These cases
are disjoint and exhaustive. This avoids generating unnecessary
witnesses outside the restriction. After assigning the fixed names,
a singleton guard needs only its owner's body test. Apply that rule
before splitting on other restrictions.
