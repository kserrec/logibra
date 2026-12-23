# Moss compatibility in Term Logibra

## What the translation covers

[Castro-Manzano (2026), Tables 1–14 and 19–23](https://revistas.um.es/daimon/article/download/466741/391831)
transcribes rules and exhibits trees. Here a user supplies actual
premises and a question in the selected source language. Logibra
keeps their order, spelling and locations, prints the translation of
each, reads it back as ordinary binary TFL and checks the argument
under the recorded assumptions. The result is semantic evidence.
It does not assert that a particular printed rule list derives every
consequence.

| Profile | Source boundary | Example that tests the boundary |
|---|---|---|
| A | Inclusion of two nouns | Every hound is a dog. No witness follows. |
| S | A plus overlap | Some hound is a pet. Dogs can inherit this witness. |
| S† | Either noun may be complemented | Every non-dog is a pet. |
| R | A noun with a class or one quantified object | Every dog sees some cat. The cat can vary. |
| R† | Noun complementation also in subjects and objects | Some non-dog sees every non-cat. |
| RC | Relative clauses on both sides and inside objects | Everyone who sees a dog sees a mammal if all dogs are mammals. |
| RC† | Complemented nouns throughout the clauses | Everyone seeing a non-dog sees a non-hound under the same inclusion. |
| RC(tr) | Declare comparative relations transitive | A giraffe taller than a gnu inherits its comparisons. |
| RC(tr)† | The same declaration with noun negation | The gnu can be restricted to non-lions. |
| RC(tr,opp) | Converse of a declared comparison | Smaller reverses the arguments of larger. |
| RC(tr,opp)† | Converse and noun negation together | Some non-dog is smaller than a dog. |

### Which results apply

* [Kruckman and Moss, §1 and Figure 1](https://arxiv.org/pdf/1809.00656)
  describe A and the recursively nested term grammar. For A,
  reflexive transitive inclusion paths suffice. For positive S,
  extend each asserted overlap witness along inclusions. Distinct
  witnesses need not coincide. These are Tables 1–2 of the translation.
  S here is its positive S. The similarly named S in the relational
  paper below also has negative sentences.
* [Moss, §1.1 and Theorem 2.5](https://logic.indiana.edu/_archive/web/moss/comp2.pdf)
  allows an empty universe and complements relative to it. The
  source proof relation includes explosion. Logibra reports a
  premise conflict separately instead of offering arbitrary answers.
* [Pratt-Hartmann and Moss, Figure 2 and §§4–6](https://arxiv.org/pdf/0808.0521)
  assume a nonempty universe, possibly empty nouns, and independent
  binary relations. R has a refutation-complete system (Theorem 4.10).
  Their R* allows complex subjects and has a complete indirect system
  (5.5). Their R† and R*† have decidable, ExpTime-complete validity
  but no sound complete finite set of their syllogistic rules
  (6.3, 6.12). Their complex terms are one level deep. The deeper
  readings of Tables 7–9 use recursive terms as in Kruckman and Moss.
  That paper's results for unrestricted binary interpretations do
  not establish completeness for transitive interpretations.
* [Moss, §§2–3](https://logic.indiana.edu/_archive/web/moss/sylltrans.pdf)
  separates transitivity on nonempty models (Theorems 2.5, 3.1)
  from adding irreflexivity (3.5) and also requiring finiteness
  (3.10). Tables 11 and 22 use transitivity alone. Table 23 explicitly
  needs the opposition hypothesis for some inferences. Use one
  relation in opposite directions. No assumption of a total order,
  inequality, a scale, or transitivity of the **complement** is made.
  No completeness theorem for arbitrary combinations of nesting,
  complements, converses and transitivity is assumed here.

## Input and meaning

Select a profile and an interpretation of the domain. `Allow_empty`
permits zero individuals. `Nonempty` requires at least one without
requiring any particular noun to have members. For example, if every
non-P is P, some P exists only under the second convention. These
choices are explicit because the cited works use different hypotheses.

Use `all(x,y)` or `some(x,y)` for inclusion or nonempty intersection.
The symbols `∀` and `∃` work in the same positions. In a term,
`all(x,r)` denotes the things related by r to every x. Likewise,
`some(x,r)` selects those related to at least one x. Object
quantifiers occur inside the subject's scope. Write `~` or `¬` for
a bar on a noun or verb. Use ordinary or quoted TFL names, preserving
case. A noun and a verb have separate interpretations. Fixed names,
proterms, levels, subscripts at the end of verb names and direct TFL
input are outside the source notation.

For R, use Figure 2 of Pratt-Hartmann and Moss to include the
equivalent reversed forms. A term c is a noun literal or a single
quantified positive noun with a signed verb. With p a positive noun,
use `all(p,c)`, `some(p,c)`, `some(c,p)` or `all(c,~p)`. R† permits
noun literals in any slot and requires a noun literal on at least
one side. In RC the object restriction may itself be a positive
relative term. The outside pair follows the R* polarity test.
At least one of the two outer terms must be positive, with the sign
of a clause given by its outer verb. RC† permits either sign
throughout. These choices describe the supported readings of the
paper's examples without identifying R* with unrestricted nesting.

| Source | Generated TFL | Reading |
|---|---|---|
| `all(Dog,Mammal)` | `−Dog+Mammal` | Inclusion |
| `some(~Dog,Pet)` | `+(−Dog)+Pet` | A pet outside Dog |
| `all(Dog,some(Cat,see))` | `−Dog+(see+Cat)` | Each dog sees a cat |
| `all(Dog,some(Cat,~see))` | `−Dog−(see−Cat)` | Each dog misses a cat |
| `all(Dog,all(Cat,~see))` | `−Dog−(see+Cat)` | No dog sees a cat |
| `some(Cat,all(Dog,inv(bigger)))` | `+Cat+(bigger₂₁−Dog)` | A cat smaller than every dog, with bigger declared transitive |

In an opposition profile
use `inv(r)` or `r⁻¹` on a declared comparison. A negative verb
duals its object quantifier and negates the **resulting class**.
For example, missing a cat means failing to see all cats, including
when Cat is empty. Never negate the object noun to reverse a verb.

### Why the translation preserves truth

Interpret each noun by its original set and each verb by its original
ordered pairs. An atomic complement takes the set difference from
the same universe. Assuming membership agrees for the object term,
both readings range over the very same objects. A positive verb
keeps its quantifier. For a negative verb, existence of a missing
pair equals failure of universal inclusion of pairs, and universal
absence equals failure of existence. The inverse role swaps just
the two endpoints. This proves the induction even for empty
restrictions. The outer inclusion or intersection then has identical
truth. Conversely, read the sets and pairs back from any target
model satisfying the same declarations. The same induction applies
to each premise, the query and its denial. Raw TFL text alone does
not encode a nonempty domain or a transitivity declaration.

## Try an argument

From a development checkout, run the [example](../examples/moss.ml).

```bash
opam exec -- dune exec examples/moss.exe
```

The example asks the same question twice. Every giraffe is taller
than every gnu. Some gnu is taller than every lion. Some lion is
taller than a zebra. Is every giraffe taller than some zebra?

* **Open.** With an arbitrary relation, the four individuals in the
  printed countermodel form just the chain 0 → 1 → 2 → 3. The giraffe
  at 0 has no edge to the zebra at 3. A second model makes the
  conclusion true.
* **Yes.** Assume `taller` is transitive. Take any giraffe. It reaches
  the particular gnu, hence the particular lion and therefore the
  zebra. The argument requires no giraffe to exist. If none exist,
  the universal is true as well. The replay checks every branch of
  the attempt to satisfy the premises with the conclusion denied.

For your own example, put the conclusion last. The following is
Table 14 with the opposite comparative written explicitly.

```bash
opam exec -- dune exec examples/moss.exe -- rc-tr-opp nonempty --transitive bigger 'all(Dog,some(Hedgehog,bigger))' 'all(some(Dog,inv(bigger)),some(Cat,bigger))' 'all(Dog,some(Cat,bigger))'
```

Each dog is bigger than a hedgehog. That hedgehog is smaller than
a dog, so the second premise gives a cat smaller than the hedgehog.
Transitivity gives the answer **Yes**. Replace `inv(bigger)` with a
separate verb `smaller` and the answer becomes **Open**. The independent
verb might have no pairs at all.

The example takes a profile, `nonempty` or `allow-empty`, zero or more
`--transitive VERB` pairs, then the premises and conclusion. Profile
names are `a`, `s`, `s-dagger`, `r`, `r-dagger`, `rc`, `rc-dagger`,
`rc-tr`, `rc-tr-dagger`, `rc-tr-opp` and `rc-tr-opp-dagger`.
Use the exact decoded verb name in each declaration. Names are
case-sensitive. Only the four comparative profiles admit declarations.
Repeating a declaration or declaring a verb used nowhere in the
argument is an error. Without a declaration a verb remains arbitrary.
In model output individuals are numbered from zero. An unlisted
membership or pair is false in that particular model.

### From OCaml

```ocaml
open Tfl

let check () =
  let open Moss in
  let fragment=S_dagger and domain=Nonempty in
  let premises=["all(~P,P)"] and goal="some(P,P)" in
  let ( let* ) = Result.bind in
  let* report=ask ~fragment ~domain ~premises ~goal () in
  let* valid=verify ~fragment ~domain ~premises ~goal report in
  Ok (report.argument.goal.tfl, Answer_policy.verdict report.answer, valid)
```

This gives `Ok ("+P+P", Yes, true)`. Change the domain to
`Allow_empty` and the verdict becomes `Open`. Call `compile` with the
same arguments as `ask` to obtain the translation without searching.
The [interface](../lib/tfl/moss.mli) preserves each original occurrence
and its half-open source span. The example is a separate executable.
The ordinary language and `tfl` commands keep their existing meanings.

## Checking the result

The premises and goal share one vocabulary. In `Nonempty`, each check
with only universal assertions gets an existential over the whole
universe. Any existential already present supplies the required point.
Neither case introduces a named class.
The [binary tableau](quantified-relations.md) splits on choices of
witness and on whether each individual satisfies a universal's
restriction. It checks the premises first. A closed proof here gives
**Conflict**. Otherwise the result includes a model of the premises
and two further checks.

| With the conclusion denied | With the conclusion asserted | Answer |
|---|---|---|
| Closed | Model | Yes |
| Model | Closed | No |
| Model | Model | Open |

Every model must satisfy the original source, the translated
obligation and each declared comparison. Replay re-reads the inputs,
compares the report's spelling, spans, profile, domain, declarations
and translation, then checks the evidence. A proof records splits and
clashes. Replay reconstructs the states and checks every child of every
split. Reports are tied to the search rules of the build that created
them. Regenerate proofs from the saved source after a change to the
branching rules. A model is checked directly. A structure omitting the last edge
of a required transitive triangle fails the independent triple check.

A new positive pair for a transitive relation extends paths at both
ends. Each new pair is inserted at most once along a branch. An
opposed literal closes that branch. This is sound because every
model of the branch must contain all these pairs. Cycles can force
self-pairs. An arbitrary fresh point remains a choice for each
existential, alongside every existing point. This covers every way
an actual witness could relate to the points chosen so far, including
in infinite models. A complete finite refutation therefore rules out
all models. The ordinary two-variable size argument applies only
without transitivity. For declared comparisons the procedure makes
no claim that a finite refutation or finite model is always found.

Search and replay serve the oldest outstanding witness first. The
ordinary binary operation serves the newest first. This can change
how points are numbered, the shape of a proof and where a search
runs out of work. On the same assumptions the verdicts of completed
checks must agree. Raw TFL also permits other questions. For example,
from `+A+B` it derives `+(+A+B)+A`, which asks about an intersection
as a single term. That query is outside positive S.

### Limits and refusals

* A request accepts up to 64 premises, 65,536 bytes per formula,
  1,048,576 bytes of formulas combined, names up to 128 bytes,
  24 nested object clauses per side and 16 declared comparisons.
* The target allows 4,096 term nodes across the argument, 32 points
  and branch depth below 2,048. A search needing the next fresh point
  past the limit stops. It cannot use the cap to close a branch.
* The shared work allowance is at most 8,000,000 units. The optional
  `max_work` can reduce it. Searching can branch exponentially.
  Evaluating nested restrictions can visit each point at every
  nesting level. Checking transitivity costs up to the cube of the
  domain size per declared comparison, plus reading the model.
  Even a short argument with many unrelated inclusions may reach
  the work limit. Premise order can affect the cost.
* Invalid text, unsupported profile combinations and resource
  exhaustion give structured `Safe.failure` values. A resource
  refusal supplies no verdict. **Open** always comes with evidence
  for both possibilities.

## Reading the published examples

These are explicit readings of the [2026 paper, pp. 114–116 and
126](https://revistas.um.es/daimon/article/download/466741/391831).
The distinction matters where natural language leaves a quantifier
implicit.

* In Table 6, the mouse that sees a cat supplies the needed cat.
  Without the third premise, Cat may be empty even if every dog sees
  some mouse. In Table 7, using `all` for both object positions
  reverses inclusion twice, giving the stated direction.
* In Table 8 take `all(Dog,Mammal)` and ask
  `all(all(some(Dog,respect),fear),all(some(Mammal,respect),fear))`.
  One mammal that is no dog respects itself and fears nobody.
  Everyone fears all those respecting some dog, vacuously.
  The mammal fails to fear someone respecting a mammal.
* In Table 9 take `some(Dog,Mammal)` and ask
  `some(some(some(Dog,respect),fear),some(some(Mammal,respect),fear))`.
  A single dog that is a mammal with an empty fear relation refutes
  that conclusion. Both this reading and the preceding one also have
  models making the conclusion true.
* The sixth pattern in Tables 13 and 23 has the premise
  `some(all(P,r),some(Q,inv(r)))`. Take Q = {1}, P = {2} and
  r = {(1,0), (0,2), (1,2)}. At 0 the premise holds. The printed
  `some(Q,all(P,inv(r)))` would need (2,1), which is absent.
  The forward conclusion `some(Q,all(P,r))` follows by transitivity.
  The [tests](../test/test_moss.ml) keep both questions.
