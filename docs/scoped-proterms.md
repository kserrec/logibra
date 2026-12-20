# Scoped proterms

## Source distinctions

In the [identified edition](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected)
pp. 99–101 distinguish recurrence of a word from repeated reference.
In the book's notation a shared superscript marks reference while
different role numbers can still distinguish the shaver from the
one shaved. In schematic transcription, +B′₁+S₁₂+B′₂ reduces to
+B₁+S₁₁ by internal pronoun elimination. Pages 151–153 distinguish
particular antecedents, separate marks and continued reference.
Pages 154–155 expand an assertion using a witness. The logical
witness is fresh. It does not license an answer naming someone.
Pages 156–157 carry the shared mark through the barber inference
and test a self-reference for contradiction. Pages 158–160
distribute the reference in a conditional such as
−[+S′+C]+[−S′+F]. Every cheating student is found out, with no
existence assumption. Page 161 treats a proper name and an
exception to a universal. Pages 227–229 give the one-variable
paraphrase for a shared subject and the repeated-index form for a
diagonal before translation. These printed forms illustrate the
book. Core syntax still treats primes as fixed.

| Use | Lifetime | May appear among named answers |
|---|---|---|
| Ordinary starred or legacy primed atom | Whole argument, possibly aliased | Yes |
| Fresh witness in [refutation](../lib/tfl/relational.ml) | Its proof assumption and anchors | No |
| Explicit local reference | Its subject or object binder | No |
| Query variable such as `?who` | Current substitution | Only its named value |

## Explicit scope

The OCaml profile `scoped-0.1` uses core TFL strings in typed
constructors. The binder field is an ASCII letter followed by letters
or digits, at most 32 characters. Its uses are the matching unstarred
name with one final prime in the slots below. Only a scoped constructor
has this reading. No heuristic scans backward for a matching word.

- Plain keeps a closed binary dyad, including legacy primes.
- Shared names one signed object restriction and a complete dyad.
  Its predicate conjoins two or more positive atomic verbs, each
  taking the very same local wild object. For example bind b to
  `+Book` in `+Reader+(+(Chose±b')+(Kept±b'))`. The outer predicate
  sign scopes over the whole quantified test.
- Self binds the subject to one local wild object, as in
  `−Barber+(Shaves±s')`. The diagonal expansion concerns that
  occurrence alone. It does not reinterpret an indexed verb name.
- Each binds a varying subject satisfying a particular description
  such as `+Student+Cheats` to the subject of a consequent such as
  `±s'+Found`. A Shared object may be introduced inside that body.

Reject a free prime in any other scoped slot, a shadowing binder,
an occurrence with the wrong role or quantity, or a reference across
a boundary. A proper name uses its star and remains fixed. Rename by
changing the binder and all its designated uses together to an unused
local key. Compilation eliminates local spelling before search.
Independent scopes may reuse a key. No implicit cross-sentence
coreference follows. Diagnostic locations name the source occurrence
and its field. A budget or syntax refusal yields no inference.

## One shared object

Call `Tfl.Scoped.ask ~premises ~goal ()` and
`Tfl.Scoped.verify ~premises ~goal report` with typed sources.
For example the following goal has one existential pair.

```ocaml
Shared { binder="b"; target="+Book";
         body="±Ada*+(+(Chose±b')+(Kept±b'))" }
```

Its ordinary inverse-role expansion is
`+Book+(+(Chose₂₁±Ada*)+(Kept₂₁±Ada*))`.
The [binary proof](quantified-relations.md#finite-bound) already copies
all edges on the chosen pair together. Under denial one must exclude
each candidate pair, by failing the restriction or at least one edge.
The tableau checks every failing-edge alternative. Under affirmation
it tests every edge at the chosen object. Two separate existential
goals can hold with choices (Ada,1) and keepings (Ada,2) and no
other edges. This model denies the shared goal. No name need denote
either object.

Core per-string, argument and nesting limits apply to the fields.
The combined tree and evidence share the binary solver bounds.
A typed source includes its field spans. The checked model contains
only actual names and extensions. The local letters never become
candidate names.

## The local diagonal

`Self {binder="s"; body="+Barber+(Shaves±s')"}` asserts existence
of a barber x with Shaves(x,x). Replace the first plus by minus
for every barber. Internal pronoun elimination identifies the two
participants and therefore checks the loop, never a new witness.
For instance, inclusion of barbers among philosophers transfers the
existential self-test to philosophers. A self-shaving philosopher
and no barbers refute the reverse. With no barbers the universal
holds vacuously. Two distinct barbers can each shave only themselves
without sharing a person they both shave.

## Distributed subject

`Each {binder="s"; guard="+Student+Cheats"; effect=Test "±s'+Found"}`
is equivalent to `−(+Student+Cheats)+Found`. Evaluate the guard at
each point and require the consequent at that very point whenever
it matches. This neither imports a student nor selects a fixed one.
A test of a different free prime, or an attempt to move this use
inside an object position, is refused. In another Plain source s′
is still an independent legacy constant.

## Reader argument

```ocaml
open Tfl.Scoped
let premise = Plain "±Ada*+(+Reader-Staff)"
let rule = Each {binder="r"; guard="+Reader-Staff";
                 effect=Same {binder="b"; target="+Book";
                              body="±r'+(+(Chose±b')+(Kept±b'))"}}
let pattern = {binder="b"; target="+Book";
               body="±Ada*+(+(Kept±b')+(Chose±b'))"}
let result = project ~premises:[premise;rule] ~pattern ()
```

At every qualifying point instantiate one existential pair matrix.
Denying the Ada goal would require every book at that point to
lack an edge required by the rule. The argument is supported.
Projection tests each fixed key in the union vocabulary as a
candidate object. It must satisfy the restriction and all inverse
edge tests against the fixed subject. The argument and every
ground instance retain separate, checked evidence. Here the only
candidate is Ada and that instance is open. No anonymous point is
exported. If the premises also specify Blue as such a book, Blue
is a supported answer.

The corresponding pair of unrelated existential restrictions
`−(+Reader−Staff)+(+(Chose+Book)+(Kept+Book))` allows Ada to be
the only reader, choosing only the first of two books and keeping
only the second. Conversely the actual rule permits two readers
with distinct objects. Even one reader may choose two books but
keep only one. Each of these is a model of the indicated premises
and the denial of the attempted strengthening.

## Further references

| Construction | Admission and first boundary |
|---|---|
| Nested | Each may bind a subject above one shared object. “Ada chose an unsold book that describes her” reduces to a conjunction of Chose and inverse Describes on one pair. The independently checked expansion quantifies the unsold book with both tests against Ada. |
| Relative clause reaching back | The girl, lover and mother example on pp. 100–101 would need the first point inside a further restriction. A Self body containing that nested relation is refused. |
| Three-place | A Self body `+Reader+(Gave+Book±s')` needs a nonbinary matrix. Its role is outside this grammar even when two positions coincide. |
| Backward | A use inside its own binder's guard or object restriction is rejected at that field. |
| Plural | A distributive class can use Each. A collective group or a different plural mark is unavailable. A mismatched object use is refused at the body. |
| Contextually bounded | Write the restriction, for example `+(+Book−Sold)`. A local mark in place of a missing contextual restriction is rejected. |
| Cross-statement | A proper name can recur. Independent binders remain local. A free mark in another scoped body is rejected there. Plain primes always keep their earlier fixed meaning. |

The constructors accept no discourse text. Error spans identify the
offending field, including for well-formed core dyads beyond this
profile. No case silently changes into a free existential.
