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
of eight million units. A failed validation or exhausted operation
returns a structured error and no truth value.
