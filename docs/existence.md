# Existence in Term Logibra

The [ordinary profile](ordinary-tfl.md#construction-table) gives every
fixed name exactly one owner in the domain of quantification. Two names
may share an owner. General classes can be empty. Phase 8 adds three
explicit choices for arguments. A file, command or prior request
cannot switch the policy of the next question.

## Source decisions

Printed page numbers are used here.

- J. M. Castro-Manzano, [¿Es la lógica de términos una lógica libre?](https://doi.org/10.25009/st.2020.21.2592),
  *Stoa* 11(21), 2020, pp. 98–109. See [the full issue](https://dialnet.unirioja.es/descarga/articulo/7988033.pdf#page=101),
  especially pp. 104–106, Fig. 1 and Tables 9–10. The tests for
  instantiation and generalization compare a bare name with one
  accompanied by an existence premise. Read the particular conclusion
  as `+X+A` following Table 9 and the subsequent paper. The analogy
  concerns these inferences. It establishes no identity calculus for
  Logibra.
- J. M. Castro-Manzano, [Árboles semánticos para la lógica de términos libre](https://miscelaneafilosofica.unach.mx/index.php/arche/article/download/161/119),
  *Miscelánea Filosófica* 20, pp. 72–88. The [issue](https://miscelaneafilosofica.unach.mx/index.php/arche/issue/view/21)
  was posted on 29 December 2023 and dated 2024. Use pp. 75–77 for
  the nonempty outer domain D, its possibly empty subset X of existing
  items and quantification over X. Tables 2–4 on pp. 80–81 and 86–87
  supply positive and negative tests. Our procedure below is a local
  reduction. It makes no claim to reproduce every printed tree.
- F. Schang, G. Englebretsen and J. M. Castro-Manzano,
  [The Forms of Categorical Proposition](https://arxiv.org/pdf/2204.06734),
  *EPTCS* 358, 2022, pp. 227–239. In §3.2.1, pp. 233–235, restrict
  the models. For a single square the three regions of possibility
  correspond to all, mixed and no S being P, with S inhabited.
  In §3.2.2, pp. 235–238, change the formulas. Separate independent
  commitments about the two classes from their signed dyad and allow
  denial of the whole. The cases of p. 237 include an empty domain.
  Test the extensions over the 16 occupancies of the four regions.
  The combined historical squares have additional assumptions. No such
  assumption is implicit in a single restricted class.

## Which questions change

In this table the question follows the premises. “Open” means models
on both sides. A conflict stops the comparison.

| Input and question | Ordinary 7A | Free | Model-adaptive with S required | Language-adaptive with bare formulas |
|---|---|---|---|---|
| `−S−S`, is `+S+S` true? | No | No | Conflict | No |
| `−S+P`, is `+S+P` true? | Open | Open | Yes | Open |
| `−S+P` and `+S+S`, is `+S+P` true? | Yes | Yes | Yes | Yes |
| `±t*+A`, is `+A+A` true? | Yes | Open | Yes | Yes |
| `±t*−X`, is `±t*+t*` true? | Yes | No | Yes | Yes |
| `±a*+b*` and `±a*+P`, is `±b*+P` true? | Yes | Yes | Yes | Yes |

Only Free reserves the unstarred class X for existence. In other
policies X is an ordinary class. For language-adaptive **explicit**
import on S, the universal includes a witness and therefore supports
the particular. Its contradictory includes the empty-S case. An empty
S alone never supports a bare particular.

## Free terms

A star assigns one outer item. A name can fail to denote **in X**.
The papers give a two-domain reading. A missing outer assignment is
outside this reading. Use `±t*+X` for E!t and `±t*−X` for its denial.
A general subject quantifies over its extension intersected with X.
A singular assertion tests the outer item directly. Hence the model
D = {u}, X = ∅, t = u, A = {u} satisfies `±t*+A` and refutes `+X+A`.
Adding E!t makes u an eligible witness. Likewise `−X+A` gives
`±t*+A` only after t is known to exist.

**Identity convention specific to Logibra.** The public identity
`±a*+b*` means that some existing item is the value of both names,
equivalently E!a and equality of the two outer values. Its exact
denial `±a*−b*` means failure to share an existing item. Even two
occurrences of the same absent name satisfy that denial. It establishes
distinct outer values only when the existence conditions are met.
There is no exposed primitive for equality of arbitrary outer values.
This distinction matters because [positive and negative free logics](https://plato.stanford.edu/entries/logic-free/)
differ on identity. This operation makes no general identification
with either calculus.

A positive identity authorizes substitution in either place of a
fixed binary tuple, in signed membership and in existence. Passives
permute roles on D and need no existence premise. They add none.
Quantified roles, unrestricted substitution of non-denoting names as
witnesses and transferring an arbitrary witness to a chosen name are
unlicensed. Distinct spellings alone never give a negative identity.

## Acceptance workload

Run the table and the two guarded rules. Include absence, a pair of
aliases, a disputed inner identity, both directions of a passive and
an incorrectly reversed tuple. For restricted models vary just the
required class. For explicit import test a negated conjunction with
an empty class and with a genuine counterexample. Compare independent
interpretations, require replay, change a source, profile, proof and
model, and retry an exhausted call. Count completions and refusals
separately from work, proof bytes and local CPU time.

The boundary is a level-zero categorical dyad over atoms, with an
optional complemented general subject, or a ground assertion with
starred names. Ground edges have two fixed roles. Exclude proterms,
quantified edges, complex descriptions, numerical levels and mixtures
with other extensions. Every operation checks the combined argument
vocabulary including the question. The single-structure operation
and the unrestricted entailment operation have distinct meanings.

## Checking one supplied model

Use `Tfl.Existence.compile ~policy ~premises ~goal ()` for validation.
A `Plain` field contains a single TFL proposition. The core lexer
handles signs, quoted names and whitespace. Use + or − on general
subjects and predicates, ± on starred subjects and starred objects
in tuples. A class predicate is atomic. A starred predicate on a
general subject tests that individual's membership in the quantified
region. For instance `+X+a*` says that a exists under Free. A repeated
class or name keeps its meaning across all fields. A binary relation
has its own namespace and respects the [role order](named-relations.md).

```ocaml
open Tfl.Existence
let structure : Tfl.Finite_structure.t =
  { size=1; owners=[("a",true),0]; members=[("A",false),0]; tuples=[] }
let absent = evaluate ~policy:Free ~structure
  ~premises:[Plain "±a*+A"] ~goal:(Plain "+A+A") ()
```

`absent` returns a true premise and a false goal. Adding membership
`("X",false),0` makes the goal true. This input specifies all
coordinates of a [finite structure](finite-universe.md). Missing facts
in that structure are false. Unknown coordinates, repeated entries
and missing owners are errors. The supplied carrier has at most 32
points. Free requires at least one and always includes X in the
vocabulary. `X*` is a name, distinct from X. Every class dyad visits
at most the size of the carrier. Tuple and membership lookups use
ordered indexes. The result includes the exact input, profile,
premise IDs starting at one, question ID zero and Unicode spans.

A call admits at most 1,024 premises, 1 MiB of combined source and
65,536 bytes per field. `~max_work` can reduce the shared allowance
of eight million units. Indexing an owner, class membership or tuple
charges for the bytes in its symbol each time it occurs. A failed
validation or exhausted operation returns a structured error and no
truth value.

## Asking and checking

```ocaml
open Tfl.Existence
let premises = [Plain "−X+A"; Plain "±t*+X"]
let goal = Plain "±t*+A"
let result = ask ~policy:Free ~premises ~goal ()
let checked =
  Result.bind result (fun r -> verify ~policy:Free ~premises ~goal r.certificate)
```

Use `Tfl.Answer_policy.verdict r.certificate.answer`. This example
gives Yes. The denial puts t outside A. The second premise places
t in X, so the first requires A at that same item, a clash. Without
the second premise the one-point outer model with empty X and empty
A falsifies the conclusion. Putting the point into A shows the
opposite is also unforced. The answer is Open. Explicit absence of
t entails the denial of its existing self-identity. Both sides of
one assertion in the premises yield Conflict before the question.

**Reduction.** On the whole vocabulary introduce a tautology per
atom. For Free require a point outside the
empty intersection X ∩ ¬X, written
`+(−(+X−X))+(−(+X−X))`. This forces D to be inhabited and says
nothing about X. Replace each general subject S by X ∩ S under
its original quantity. On a singular subject keep a class or
fixed tuple literal and replace a singleton predicate b by X ∩ {b}.
Apply a minus to the entire new predicate. These translations agree
point by point with the direct interpretation and are reversible by
taking the extension of X as the existing items. Hence negating
the **translated** dyad tests precisely the original denial.

Use the [ground procedure](named-relations.md) on the premises,
then with the denial, then with the question. Each branch lists
its ground requirements in order. A `Source` number refers to the
original field, zero to the question or its denial, and `Carrier`
and `Vocabulary` mark the explicit semantic requirements. This keeps
ground proof indices interpretable even after passive conversion.
The certificate records the source argument and sorted atom keys.
Each model row lists one-based keys. Relation coordinates are
zero-based row numbers. Verification recreates the obligations,
checks the proof or model without search, and directly reevaluates
the original statements on every returned model. A successful
`ask` has already performed this replay under the same budget.

The expansion is linear in source size. At most one representative
per named owner and one per required particular suffice, including
the outer carrier witness. Remove other points, preserving all
memberships of the chosen points and the named tuples. Universals
still hold. This transfers the finite bound and exponential search
of signed classes and fixed ground tuples to this operation. The
32-point limit applies only to a supplied model. Failure to fit
the proof search in the work allowance withholds the entire answer.

## Restricted models

`Model_adaptive ["S"]` selects `restricted-classes-0.1`. Require
at least one member of S in every model, independently of where S
occurs. A condition may name a general atom or its complement such
as `(−S)`. Requiring both forms needs at least two points. The list
must be nonempty and distinct after parsing. Each entry has its own
source, number and span, counts against the premise allowance and
contributes to the vocabulary and byte limit. Name owners need
no link to the required classes. A supplied model that violates a
restriction is inadmissible and returns an error.

This operation uses the ordinary quantifier domain. In particular
a starred name denotes in that domain, identity is equality, its
denial is difference and X is an ordinary class. All S being P
entails some S being P under the restriction on S. Under a restriction
on P alone, take D = {u}, P = {u}, S = ∅ as a countermodel.

Use the same `ask` and `verify` calls with the same restriction
list. A requirement C contributes a numbered `Required` line
`+C+C`. Each such line has exactly the models where C is inhabited.
These lines apply during consistency and both question checks.
No global existence assumption is added for other classes. The
ground bound gains one possible witness per requirement. For a
proof, take the witness of `+S+S`, apply `−S+P` at that point, and
obtain `+S+P`. The denial `−S−P` would exclude that same point.
No name was chosen. The domain restriction cannot justify
`±a*+S` for an arbitrary a.

## Explicit import

`Language_adaptive` selects `explicit-import-0.1`. Interpret a
`Plain` field just as in the ordinary profile. Allow empty classes,
and an empty domain when no name requires an owner. To say that
S exists and all S are P, write

```ocaml
let all_with_witness = Tfl.Existence.Imported {
  body="−S+P"; subject_import=Inhabited;
  predicate_import=Unspecified; denied=false
}
```

An `Imported` field requires two general classes. For each **base**
class choose `Inhabited`, `Empty`, `Complement_inhabited` or
`Complement_empty`. The last means that every individual belongs
to the class. The two choices apply independently of the signs
in the dyad. For example the base subject of `−(−S)+P` is S. The
four choices on each side, eight signed dyads and two outer
polarities implement the 256 forms. Logibra also allows leaving
one side `Unspecified` for a single commitment. Use `Plain` to
leave both unspecified.

Conjoin the chosen requirements with the body, then apply
`denied` to that **entire** conjunction. The denial in the example
holds when S is empty or some S lies outside P. The second condition
alone misses the empty case. To express the conditional reading
“if S exists, all S are P”, deny the conjunction of S being
inhabited and `+S−P`. Only this policy accepts import fields.
In every supplied structure a single commitment needs at most
one scan of the domain.

### Proof and coverage

An inhabited term T contributes `+T+T`. An empty one contributes
`−T−T`. For a condition on the complement take T to be the
complement of the base atom. These generated requirements have
origins `Subject_import` and `Predicate_import` with the same input
ID as the body. They apply only within the scope of that statement.

To assert a conjunction add all its requirements. To deny one,
branch once for each requirement, denying that one alone. Negating
a denied field restores the entire conjunction. These are exact
by the truth conditions of conjunction and negation. A model
can satisfy several branches. One is sufficient. The verifier checks
the header and consumes each field in source order. An assertion
must match its complete block of lines. A denial selects exactly
one line by origin and claim. This takes at most three alternatives
per field, regardless of which path the model supplies. The model
must satisfy both the selected path and the original statements.

To prove impossibility check every branch in order, including
repeated premises. The verifier reconstructs each case and refuses
a lost, altered or extra branch.

For example, `+S+S` and `−S+P` establish both that S and P are
inhabited and that every S is P. Deny these three conjuncts in
turn. The first conflicts with the written witness. The second
conflicts with that witness after applying the inclusion. The
third supplies an S outside P, contradicting the inclusion.
With only `−S+P`, the empty model leaves the first branch open.

With d denied import fields on one side, including the question
when relevant, there are at most 3 to the power d combinations.
Visit the alternatives in source order, building one set of
requirements at a time. Each branch is a finite ground problem
and inherits the proof and witness bounds above. Retaining all
refutations can use exponential space. One budget covers the
product, every ground check, all evidence and replay. A work
refusal leaves no answer.

### Independent checks

For two general classes and no names, only occupancy of the
four regions S∩P, S∖P, P∖S and the outside matters. Keeping one
point per inhabited region preserves all eight dyads and both
import conditions. Thus the [16-model comparison](../test/test_import.ml)
is exhaustive for these 256 forms, including their use as
premises and questions. For all 128 single commitments it fixes
each region to be empty or occupied and tests the formula as a
premise and as a question. It also checks the three subject-import
squares of p. 237. The [restriction cases](../test/test_restricted.ml)
select only the allowed occupancies before comparing truth sets.

For [the free-term comparisons](../test/test_free_terms.ml),
the six premise options are facts at one name or universals.
One owner plus at most one witness or counterexample for the
question suffices. This bound is specific to that test set.
For the measurements and additional checks see the
[Phase 8 record](../LOG.md#step-87) and the
[follow-up review](phase-8-review.md).
