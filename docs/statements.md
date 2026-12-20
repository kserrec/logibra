# Compound statements

Term Logibra · Steps 7C.1–7C.5 · `statements-0.1`

## One world and its individuals

The [identified edition](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected)
uses the signs for conjunction and denial on pp. 77–78, defines a
conditional by excluding a counterexample on pp. 78–80, and expresses
inclusive disjunction by denying that both sides fail on pp. 81–82.
Pages 83–85 show bracketed complete sentences as components and
separate the inner signs from the outer assertion. Pages 203–207
interpret propositional predication at a single world. The world
is the common subject of the claims. It contributes no person to
the class model.

An interpretation has one truth value per bare statement label and
one shared class structure. The individual domain can be empty.
`+[−A+B]` then holds while `+[+A+B]` fails. Both `+[p]` and its denial
can individually have models with no people, with different values
for p. They cannot hold together. Nothing in this spelling makes p
a unary class. Label p and class p have separate interpretations.
Uppercase letters work in either position.

The inherited [equivalence procedure](../lib/tfl/program.ml) uses
lowercase-initial names and a one-element domain for an eligible
truth table. The [rewrite traversal](../lib/tfl/infer.ml) leaves the
inside of a bracket opaque. The [finite evaluator](../test/semantics.ml)
lifts true complete sentences to the whole domain and false ones to
the empty set. Its bare term case tests nonemptiness of a class.
On an empty domain the two lifted extensions coincide. A standalone
assertion needs a truth value, even there. The new operation is
selected explicitly. Core file parsing, rewrite behavior and legacy
equivalence keep their contracts.

## Grammar and precedence

A statement request has one expression per input string. Reuse the
core scanner and signed-term parser. The outer operands must be
brackets or their term complements. There are no infix chains.

```text
statement    ::= signed | signed signed
signed       ::= ("+" | "−") operand
operand      ::= "[" label "]" | "[" proposition "]" | "(−" operand ")"
label        ::= general name token
proposition  ::= core signed-term pair
```

Use core whitespace, minus aliases and grouping. A double minus
starts a [line comment](../lib/tfl/program.ml) outside a quoted name.
Use parentheses around a complement. Square brackets delimit its
component before an outer sign applies. A label has no star or final
prime. At statement level an initial plus on a lone operand asserts
it. A lone minus denies it. For a pair the first sign selects
conjunction or conditional. The second sign affirms or negates
the consequent or second conjunct.

| Spelling | Reading |
|---|---|
| `+[p]` | p |
| `−[p]` | denial of p |
| `+[p]+[q]` | p and q |
| `+[p]−[q]` | p and the denial of q |
| `−[p]+[q]` | if p then q |
| `−[p]−[q]` | p and q cannot both hold |
| `−(−[p])−(−[q])` | p or q, including both |
| `−[+[p]+[q]]` | denial of a conjunction |
| `−[p]+[−[q]+[r]]` | if p then, if q then r |
| `−[−A+B]+[+A+B]` | if every A is B then some A is B |

The last example fails with empty A. An entire pair inside a
bracket is itself a nested statement when both outer terms are
bracket operands. Otherwise it is a closed individual-domain claim.
In that claim a bracket used as a class denotes the whole domain
when its component is true and the empty class when false. Thus
`+[−A+[p]]` can be true with p false when A is empty. The outer
pair of `+[p]+[q]` always uses Boolean truth. The spelling supplies
no alternative class-pair reading for that shape. Restrict the
class grammar to level-zero signed unary terms with the documented
bracket extension. Admit further mixtures only in their own profiles.

## Discriminating examples

Literal repetition is repetition of a truth condition. In
`+[+A+B]+[+A+C]` the two existential requirements can use different
members of A. A model with A containing both people, B just the
first and C just the second suffices. In `+[+A+(+B+C)]` one witness
must satisfy all three tests. That witness suffices for both separate
claims. No rearrangement of brackets can supply sharing in the
reverse direction. Repeated names still designate one individual.

Require a checked assignment or a closed case for each side of a
question. For closed class components, use a single interpretation
for the entire assignment, including the denial of the goal. Check
all source trees and reject unsupported shapes before selecting a
branch. A size, nesting or truth-table refusal gives no verdict.

## Transcription

`Tfl.Statement.parse` takes one physical line. It returns the original
source, a code-point span excluding comments and surrounding space,
the signed syntax, a canonical spelling and a grouped reading.
For example `-[p]+[-[q]+[r]]` reads “(if [p] then (if [q] then [r]))”.
Quotation marks around a claim delimit a core reading. A quoted
label such as `["a--b"]` retains its punctuation. The reading is
illustrative. Only the syntax determines the truth conditions.
Core source and depth limits apply. The canonical spelling must
fit the same source limit and the reading at most four times that.
There is no automatic fallback to legacy equivalence.

## Decision and replay

Call `Tfl.Statements.ask ~premises:["-[p]+[q]"; "+[p]"] ~goal:"+[q]" ()`
and `verify ~premises ~goal report`. Every label gets a bit in
first-occurrence order. Evaluate the original connectives on every
assignment, first for consistency and then with each polarity of
the goal. A model records its mask. A closure specifies the full
interval starting at zero. Verification reconstructs the alphabet,
checks the sources and re-evaluates the interval, including its last
row. Detachment succeeds since the only row left makes p and q true.
Replace the second premise by q and p can take either value.

For k components and n formula nodes, each pass costs at most
2^k times n node visits. The caps are 16 components, 8 MiB of
signed row spellings, 8,388,608 visits per table, and 8 million work
units for construction, search and checking together. The first
exceeded bound refuses the request. No partial answer is returned.

## Shared classes

The same [API](../lib/tfl/statements.ml) admits the level-zero signed
unary fragment inside complete brackets. Distinct component trees
receive separate bits. A Boolean row that meets the requested signs
still needs one class model. Assert every true claim and the exact
contradictory of every false claim. This preserves the vocabulary,
even for a claim in a vacuous conditional or only in the question.
All fixed names denote throughout the request. The conjunction has
the signed small-model bound with particular witnesses counted
**after** denial. Every joint interpretation selects such a row.
Conversely its single checked class model and label bits realize all
components, hence the compound formula by induction. Cost adds one
signed decision per eligible row tried, subject to the same budget.

The interval proof lists a signed refutation in mask order for every
Boolean survivor. Proof occurrence numbers index its subsequence
of class claims. Row identifiers in a model are one-based positions
in the returned atom list. Verification reconstructs the signed
requirements and checks every supplied model or refutation.
For the separate-witness example above the returned rows are AB
and AC. Merging them would make the denied common witness true.

## One class lift per path

Inside a signed unary claim allow brackets wherever a class can
occur. Their contents can combine labels and bracket-free signed
unary claims to the ordinary nesting limit. No second descent
from class to statement is admitted on that path. For example
`+[+A+[-B+[p]]]` is refused at its source occurrence. Surviving
claims share the same valuation even under a term complement.

Number the outer claim first and then each lifted formula's leaves.
At a fixed assignment replace each lift by the empty class or its
complement. The empty class is an intersection of a predicate and
its complement. The extra atom with empty spelling in a returned
model is private to this identity and has no effect on truth.
This replacement is pointwise correct on every individual, hence
also on an empty domain. The outer truth value still comes from
testing the entire claim. For instance `+[−A+[p]]` together with
`−[p]` implies empty A, without forcing p to be true.

The API admits one physical line per string and reports a refusal
at the whole offending statement. Inputs are bounded before
branching. Evidence is typed OCaml data for a local caller.
There is no new protocol or command.
