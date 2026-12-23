# Synthetic TFL

Which assumptions can be used together? Two exceptions among A and
five D known to be A leave at least three D to which the rule about A
applies. A modal argument also needs the right A at the right world.
A relevance check asks whether the same proof used every premise.

## Source and profiles

J.-Martín Castro-Manzano, [Sobre un método arborescente para una lógica
sintética de términos](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=20),
*Signos Filosóficos* 25(50), 2023, pp. 120–154. Section 2.5, Figure 9
and Table 7 (pp. 139–141 and 148) give eight systems. The four columns
below record the optional rules from definitions 13–15 and what a
closed proof must supply. All include assertion (α), signed cancellation
and the particular count (rules 1 and 2). The shorter printed names
omit the common α.

| System | Selection | Additional rules | Additional evidence |
|---|---|---|---|
| α | `tfl-alpha` | none | none |
| αν = ν | `tfl-alpha-nu` | 3 | zero numerical balance |
| αμ = μ | `tfl-alpha-mu` | 4, 5 | individual and world |
| αρ = ρ | `tfl-alpha-rho` | 6 | all flags in one proof |
| ανρ = νρ | `tfl-alpha-nu-rho` | 3, 6 | balance and flags |
| αμρ = μρ | `tfl-alpha-mu-rho` | 4, 5, 6 | indices and flags |
| ανμ = νμ | `tfl-alpha-nu-mu` | 3, 4, 5 | balance and indices |
| ανμρ = νμρ | `tfl-alpha-nu-mu-rho` | 3–6 | all three |

Join takes the union of the named features and meet takes their
intersection. Neither introduces an arbitrary extra calculus.
The rules here cover the common syllogistic forms. The separate
[monadic](numerical-terms.md), [modal](modal-tfl.md) and
[relevance](relevance.md) operations retain their wider individual
languages and their own guarantees.

## Reading a statement

Use a signed subject and a signed predicate. The signs are `+` and
`−` (also `-`). Ordinary nonsingular atomic names and quoted names
use the core lexer. A count immediately after the subject sign requires
ν. Use the [integer readings](numerical-terms.md#the-four-forms) from
0 to 10¹². Minus allows that many exceptions, default zero. Plus
requires a positive minimum, default one. The ε on an uncounted
predicate in the paper is implicit. No exact counts, fractional
thresholds, quantity levels, singulars, proterms or nested statements.

With μ, put a box or diamond outside a parenthesized dyad, or on
its predicate. Follow [modal placement and denial](modal-tfl.md#placement-and-denial)
for aliases and signed predicates. A whole-statement operator
(de dicto) and an individual property operator (de re) have different
scope. The relational form below has a separate position for the
last object's modality. With ρ, premise numbers in input order
and the conclusion are flags. They come from the request. A caller
cannot write a flag to impersonate another source.

## What a proof checks

[Table 6 and Figure 12](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=25)
give two forms. Match a universal major premise about M and a minor
linking S to M. Keep the major's signed predicate P. S, M and P
are distinct in this fragment. Close S against the denied goal,
M between the premises and P against the denied goal. In the
particular case the minor supplies the witness. In the universal
case the denied goal does. All closures keep that individual.

* With m exceptions in the major and n in the universal minor,
  the conclusion allows m + n exceptions. With a minimum n in the
  minor, the conclusion requires n − m, strictly positive. Table 2
  gives 30 − 11 = 19 and Table 6 fixes the direction where the
  wording of rule 3 is ambiguous. A weaker bound can follow in
  ordinary counting without matching this exact rule.
* Charge each contributing occurrence once. A universal contributes
  minus its exceptions, a particular contributes its minimum and the
  conclusion contributes the opposite of its original value. This
  is the proof's vector. Semantic denial separately shifts an upper
  bound up one or a minimum down one. A zero total alone cannot
  close a branch. In particular an unrelated premise cannot pay
  for a missing unit.
* Check the strength order and count whole-statement diamonds as in
  definitions 8 and 14. A premise diamond needs a possible conclusion,
  and two cannot share a single choice. [Table 3](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=13)
  explicitly permits a necessary predicate carried through an actual
  inclusion despite rule 4's blanket wording. Record that case
  separately. As in [Phase 13](modal-tfl.md#barbara-as-a-discriminator),
  always check the actual indices. A possible world selected separately
  for each person cannot supply a single world for the whole group.
* Flags follow the positions of their source. All closures in one proof
  together must use every premise and the denied goal for relevance.
  A repeated conclusion also fails relevance. This agrees with the
  [Phase 14 convention](relevance.md#flags-and-closure) and distinguishes
  ordinary derivation from explanatory use in propositions 7–9.
  Extra premises can leave a proof valid and make it irrelevant.

### A relation with two object positions

[Table 5 and Figure 11](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=23)
supply a second schema, with a third premise for object substitution.
Use the [counted relation](numerical-relations.md#counted-positions)
spelling. The first object is a positive minimum, the second is
existential. The last diamond in the goal qualifies the last class.
The relation and both positions must stay fixed.

```text
□(-2A+(G+4B+C))
+5D+□A
-0B+E
∴ ◇(+3D+(G+4E+◇C))
```

At the actual world, at least three of the five D must satisfy the
relation. For each, the same four or more B are E. Each corresponding
C is possibly C by reflexivity. The actual world witnesses the outer
diamond. Figure 11 closes on A, D, G, B, E and C. Its vector is
5 − 2 + 4 − 3 − 4 = 0. The D and object counts must balance
**separately**. Adding a D cannot compensate for losing a B.
A positive exception allowance on the B-to-E rule would lose
the guaranteed preservation of all four objects.

## Decision boundary

Decide existence of the stated proof forms among supplied premise
occurrences. Try both orders and all eligible role assignments. Require
each premise role to have its own occurrence. The count and world
checks refer to the very same assignments as the flags. Preserve the
original claim, normalization, semantic denial, branch closures and
their source positions for replay. A missing derivation leaves general
entailment open. Unsupported syntax and resource exhaustion are errors.

For reduction, omit numerical annotations at zero exceptions and
one witness, remove modal operators for actual facts, and omit the
relevance test when flags are disabled. Check the shared fragment
at every adjacent pair of profiles. Test changes to a count, placement,
individual, object, flag and conclusion independently. The source's
trees motivate the proof rules. This procedure makes no completeness
claim for unrestricted term logic.

## Checking the indices

For a proof in μ or μρ, label its three matches S, M and P with
worlds. Start at the actual world. The minor connects the S and M
worlds. The major connects M and P. The denied conclusion connects
S and P. A plain occurrence requires both ends at the actual world.
An outer box permits any one shared world. An inner box fixes the
subject at the actual world and permits any predicate world. Replace
“any” by a fresh choice for a diamond. The label `Common f` denotes
a whole-statement choice of occurrence f. `For_member f` denotes a
choice for the particular individual. A box can be instantiated
at an available choice, including the actual world.

These constraints are small. There are at most three diamonds after
denial. Try the actual world and the fresh labels for each of the
three matches. Each equality is local to the same individual.
For example, the box of `□(-M+P)` can meet the particular world of
`◇(-S+M)` to prove `◇(-S+P)`. Replacing the box with an actual
assertion loses that step.

The published strength comparison uses the normalized placements
of the three claims. The explicit Table 3 exception is for an
affirmative universal with no exceptions, a necessary predicate
on the major and conclusion and a plain minor. The same reading
does not license changing the modal placement of a different rule.

### When an allowance can move

A count must apply at one common subject world. A universal with
zero exceptions can also be used pointwise. For example, take two
S, Ada and Ben. Ada is M only here and Ben only in another world.
Neither is ever P. Then `+2S+◇M` and `□(-1M+P)` both hold.
They cannot establish `+1S+◇P`. The exception can be Ada here
and Ben there. Replacing one exception with zero lets each use
their own world and establishes `+2S+◇P`.

In a checked inference the subject and middle terms each use
one world throughout their group, unless an exception-free
universal is instantiated per individual. Thus at most m
individuals are lost to the major's exceptions, independently
of n. This is why matching labels for a single person without
checking the scope of the allowance would be insufficient.

## Running and replaying the example

Use [`Tfl.Synthetic`](../lib/tfl/synthetic.mli) explicitly in OCaml.
The `profiles` list has eight entries. `join` and `meet` return another
entry in that list. For example, joining `Nu_rho` with `Mu_rho`
selects `Nu_mu_rho`, and their meet is `Rho`.

```ocaml
open Tfl.Synthetic

let profile = Nu_mu_rho
let premises = ["□(-2A+(G+4B+C))"; "+5D+□A"; "-0B+E"]
let goal = "◇(+3D+(G+4E+◇C))"
let result = derive ~profile ~premises ~goal ()
let checked = Result.bind result (verify ~profile ~premises ~goal)

let replay =
  Result.bind result (fun r ->
      match r.outcome with
      | Not_derived -> Ok false
      | Derived p -> verify_proof ~profile ~premises ~goal r.argument p)
```

Both checks return `Ok true`. The report includes the source text,
Unicode spans, operator positions, normalized claims, shifted denial
and work used. The proof names premises 1 and 2 as major and minor
and premise 3 as the object substitution. Its `participation` is
`Relevant`. Each `tip` records the precise positions that close
a branch, the world and the participant or tuple concerned.

| Match | Positive occurrence | Opposing occurrence | Index |
|---|---|---|---|
| A | 2, predicate | 1, subject | D from premise 2 |
| D | 2, subject | denied goal, subject | Same D |
| G | 1, head | denied goal, head | Same D and the two objects from 1 |
| B | 1, first object | 3, subject | First object from 1 |
| E | 3, predicate | denied goal, first object | Same first object |
| C | 1, second object | denied goal, second object | Second object from 1 |

All six matches occur at the actual world. For the last match the
denial requires absence of C at every world, so its actual presence
closes the branch. The denial negates the whole object block. It
does not negate each object restriction independently.

The checker also accepts this relational schema with other names
and bounds, either minor quantity, and the feature projections in
the table. A relational predicate is affirmative with an optional
whole-statement modality. Use two positive objects in their written
order. A relation head cannot end in a subscript digit, even in
quotes. This excludes both explicit permutations like `G₃₂₁` and
malformed indices like `G₁₁₃`. A class such as `B₂` and a head such
as `G₂x` keep their subscripts. Only the conclusion may have a diamond
on the second object. The first restriction changes through an
exception-free affirmative inclusion between different classes,
plain at the actual world or boxed at the selected world. The head,
first minimum and second class stay fixed. There is no rule here
for arbitrary relation composition or moving a count across roles.

### Interpreting a result

* `compile` checks every source before search. It can read a supported
  claim even when the selected proof forms cannot connect it to the
  other claims.
* Source diagnostics identify the premise or goal and the location
  of the error. An unrecognized character gives `Lexical`. A missing
  term or closing parenthesis gives `Syntactic`, with an empty span
  at the end if the text ran out. An excluded feature such as a
  singular name gives `Outside_fragment`. This can stop the reader
  before it checks the rest of the text. For example, `+S+(G+B+C+)`
  has a missing object, while `+S+(G+B+C+D)` has too many objects.
* `derive` chooses the first successful assignment in input order.
  The monadic rule uses exactly two distinct premises. The relational
  rule uses three. Every proof for a given goal thus has the same
  number of contributing occurrences. If there are more premises,
  no alternative in this family can use all of them. The list of
  unused positions describes this particular proof.
* `Untracked` leaves relevance unasked. The proof still records its
  sources. With ρ, `Irrelevant` preserves an ordinary derivation and
  identifies unused premises and repetitions of the conclusion.
  `Not_derived` gives no verdict about relevance or truth in all
  models. For instance, asking for just two D in the example misses
  the exact rule even though three D suffice for two.
* `verify_proof` reinstantiates the indicated roles on the supplied
  original argument. `verify` repeats the deterministic search and
  checks the complete report, including a negative search result.
* At most 64 premises are admitted. The ordinary argument byte limits
  apply. Reading, matching and internal proof replay share at most
  8,000,000 work units. A smaller `max_work` can be supplied to any
  operation. The search tries at most a cubic number of assignments.
  Exhaustion is a resource refusal and supplies no verdict.

The [conformance tests](../test/test_synthetic.ml) cover all twelve
one-feature reductions, both numerical forms, indexed counterexamples,
all six orders of the relational premises and forged evidence.
