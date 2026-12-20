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
