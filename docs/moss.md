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
| `some(Cat,all(Dog,inv(see)))` | `+Cat+(see₂₁−Dog)` | A common cat seen by every dog, with see declared comparative |

The last line illustrates the role notation only. Ordinary seeing
does not supply a transitivity premise. In an opposition profile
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
