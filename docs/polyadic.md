# Higher arity

## Dyadic transcription

The [edition](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected)
on pp. 92–93 and 224–225 gives the sailor example. In role order
the sailor gives, the child receives, and the toy is given.
The printed nested form is +S₁+(−C₂+(+T₃+G₁₂₃)). In core source
write `+S+(G−C+T)`. Its reading is ∃s (S(s) ∧ ∀c (C(c) →
∃t (T(t) ∧ G(s,c,t)))). A different child can receive a different
toy. The absence of children never requires a toy.

`Tfl.Polyadic.parse` selects the `polyadic-0.1` profile for a signed
subject and a signed atomic-headed relation with one to eight
objects. All restrictions are level-zero signed unary terms. As
in 7B, a wild quantity requires a fixed reference. The predicate
sign scopes over the entire object block. Source order is binder
order. A trailing permutation of 1 through the arity maps each
binder to its argument position. Identity can be omitted. A
subscript on an individual such as `A₂*` is part of its name.
Writing that name twice gives one participant in two positions.
An index such as `G₁₁₃` is neither a permutation nor an instruction
to equate people. Reject it here. Other profiles retain their rules.

Each slot stores an integer role separately from its signed tree.
The nested display puts the role in braces and never serves as
parser input. Round trips use the canonical core source. The role
vector is a list of integers, so 10 is one value. This version
refuses arity above nine before converting to subscript digits.
A wider interchange must carry arity and a separate length-checked
integer array that sorts to precisely 1 through that arity. No
concatenation or splitting of multi-digit indices is defined.

Before returning a tree, `Polyadic.parse`, `Polyadic.associate` and
`Polyadic.project` parse its output spelling and check structural
identity. Expansion beyond the core byte or nesting limit gives a
located resource refusal, even when the input itself fit. This
guarantee concerns these source operations. The legacy low-level
`Relational.passives` returns raw syntax trees.

## Passive check

The exchange on p. 97 uses matched roles. The existing
[transformation](../lib/tfl/relational.ml) permits exchange through
the intervening participants only when every crossed pair commutes.
Equal quantifiers commute. A denoting fixed singleton selects one
point and therefore commutes with either. Swapping the positions
and their indices then evaluates exactly the same tuples.

With a negative predicate this transformation emits no passive.
Fixed-name negative tuples can still be compared directly by role
order. An exchange must preserve the scope of the denial. For
`±s*+(R−A+B)` with A and B empty the first exchange is licensed.
Exchanging s and B crosses different quantities on A and B, and
would falsely require B. Neither an unconditional anchor nor that
passive is licensed.

## Association

Pages 95 and 97 license regrouping at a common role. For
`+A+(R+B)` use `Tfl.Polyadic.associate ~paired:1`. The returned
`+(R₂₁+A)+B` predicates B of something to which some A bears R.
From a witness pair x,y use y as subject and x inside the term.
In reverse take the inner witness as subject and the outer one
as object. Both directions use the original ordered edge R(x,y).
Reversing R's written roles changes the required pairing to 2.
A and B have no shared role of their own. In particular moving
them into a common intersection can force x=y. An A-only point
related to a B-only point disproves that shift. The API admits
only this binary, positive, existential regrouping.

## Simplification

The examples on pp. 98–99 detach a positive paired dyad. The
truck example retains the same sale relation while forgetting
the seller and then the other participant. Here
`Polyadic.project ~hide:[1;2] "+Toy+(G₃₁₂+Sailor+Child)"` leaves
the toy at role 3. Every source witness tuple supplies an extension
of this visible participant. Encode each hidden role by existential
quantification over the whole domain, written as the complement of
U intersected with its complement. U has no special interpretation.
The original arity, role order and verb remain in the conclusion.

This is a forward rule on positive blocks of existential or fixed
participants. The rule checker `licenses` accepts exactly the
resulting conclusion. A tuple whose giver is outside Sailor can
satisfy the projection alone. Neither the original restrictions
nor any particular name for a hidden role follows. An unrelated
unary predicate such as Given has no defining connection to G.

## Fixed tuples

The explicit `polyadic-ground-0.1` operation uses the same named
model and [separation argument](named-relations.md) as binary
facts. For opposite literals to hold, the participants at **some**
coordinate must differ. Check every possible coordinate, recursively,
using one class structure. A contradiction at an already identical
tuple has no separating child. An added difference permanently
separates that pair. The finite number of opposite pairs bounds
the depth. After replacing the coordinates by their owner indices,
store precisely the required positive tuples. No anonymous point
is needed to satisfy another edge. The signed unary bound still
accounts for all fixed names and particular class witnesses.
The checker places participants by their original roles and
reconstructs all required children.

```ocaml
let premises = ["±Ada*+(Gives±Bea*±Book*)"]
let answers = Tfl.Poly_ground.find ~premises
  ~query:"±?giver+(Gives±?recipient±?thing)" ()
```

This yields 27 assignments. Only Ada, Bea, Book is supported.
Inspect each row's report, the ordered tuples and either a model
or a refutation for each side. Check it with
`Poly_ground.verify ~premises ~goal:row.report.goal.text row.report`.
Use `ask` with a ground goal instead of a pattern for a single row.
A repeated variable requires the same key. Aliases remain possible
between distinct keys. All participants must be fixed. Only known
symbols and the declared-by-use arity are admitted. A conflict
preempts enumeration. With k distinct variables and d named
candidates the search takes d^k ground checks, subject to one
shared work budget including consistency and replay. Ordinary
Ground operations keep their binary contract.

## General entailment boundary

For any admitted block evaluate the ordered coordinates in the
matrix M. Bind a positive participant by existential conjunction
with its restriction and a negative participant by universal
implication. With all names fixed, aliases do not invalidate this
translation. For varying objects, keep the written order even if
the role numbers are permuted. In the sailor example the formula
and its denial are

```text
∃s (S(s) ∧ ∀c (C(c) → ∃t (T(t) ∧ G(s,c,t))))
∀s (S(s) → ∃c (C(c) ∧ ∀t (T(t) → ¬G(s,c,t))))
```

Equivalently, deny the entire predicate block and flip the outer
subject quantity, giving `−S−(G−C+T)`. No internal sign changes
are needed in this spelling. A fixed wild subject keeps its sign.
For example the failure of `±a*+(G±a*−T)` needs a T lacking
G(a,a,t). The two a positions still have one owner.

| Form | Strongest established operation |
|---|---|
| Fixed participants in all roles, possibly repeated or aliased | Open-domain tuple decision with unary restrictions and checked separations |
| One or two live participants in the admitted binary grammar | [Binary](quantified-relations.md) and [scoped](scoped-proterms.md) decisions, including a diagonal or a shared edge conjunction |
| Fixed names repeated alongside quantified classes in a larger block | [Explicit structure or finite universe](finite-universe.md) with the same owner at every occurrence |
| General quantified giving | The same finite options. A licensed positive association or projection proves just its stated direction. No complete open-domain procedure here |
| A locally varying subject reused as a third role, or a cross-clause link from receiver to giver | Located refusal of this binding syntax. A concrete instance can use fixed names. A common name cannot stand in for a varying participant |

The first unrestricted giving matrix G(s,c,t) simultaneously reads
three points. Reusing the variable for s while binding t would
turn G(s,c,t) into a different condition such as G(t,c,t).
Repeated coordinates reduce the number of live points in some
individual atoms, but sharing tuples between a diagonal and another
use of the same verb needs a joint translation. Assigning independent
binary extensions to different slices would lose their agreement on
overlapping tuples. The present bound proves neither such a reduction
nor a rule for arbitrary higher-arity programs. No additional general
extension is licensed by this check.

The unary witness bound already fails on a simpler example. Keep
a named point s and an unnamed point t in D, with exactly the R
edges (s,t) and (t,s). Then `±s*+D` and `−D+(R+D)` both hold.
Restricting to the named point drops its successor, falsifies the
universal and would wrongly suggest that `±s*+(R±s*)` follows.
The checked binary answer is open. A size-one answer cannot certify
the unrestricted implication.
