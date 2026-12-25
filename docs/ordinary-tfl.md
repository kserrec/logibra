# Ordinary TFL profiles and capabilities

**Revision 0.2 · 2026-12-20 · Steps 6.6–7F.9**

A profile fixes the grammar, interpretation, permitted mixtures and available
procedures for a language version. [Core-0.1](core-language.md) remains
the program language. Its [runtime schema](runtime-api.md) separately
versions the transport. The checked `ask` operation selects `atomic-0.1`.
The [signed commands](command-line.md#signed-class-commands) select
`signed-terms-0.1` for an individual request over the same syntax.
The core parser has no profile directive or general binder. [Modules](modules.md)
use a separate host grammar.

## What the sources establish

The source column below uses three references. Page numbers are printed numbers.

- **S** — Fred Sommers and George Englebretsen,
  [*An Invitation to Formal Reasoning*](https://www.routledge.com/An-Invitation-to-Formal-Reasoning-The-Logic-of-Terms/Englebretsen-Sommers/p/book/9780754613664),
  Ashgate, 2000. The [publisher preview](https://api.pageplace.de/preview/DT0400.9781351958615_A29558100/preview-9781351958615_A29558100.pdf)
  verifies the chapter, section and page map. The
  [earlier review](../PLAN.md#what-counts-as-tfl-coverage) reports reading
  those sections. The [edition record](missing-premise-priority-audit-2026-08-08.md)
  identifies the scan. The [signed dyad comparison](signed-dyads.md#comparison-with-the-printed-pages)
  records the pages rechecked directly. Elsewhere an S citation alone
  locates a topic. Rule admission requires its own source check.
- **T** — J. M. Castro-Manzano and P. O. Reyes-Cárdenas,
  [*Term Functor Logic Tableaux*](https://www.sa-logic.org/sajl-v4-i1/02-Castro-Manzano-Reyes-SAJL.pdf),
  *South American Journal of Logic* 4(1), 2018, pp. 29–50. Checked the
  categorical forms in §1.2, examples in Tables 2–7 and the comparison in
  §2.1. Examples constrain readings. The correspondence of calculi does
  not prove termination or completeness of this implementation.
- **P** — J. M. Castro-Manzano, L. I. Lozano-Cobos and P. Reyes-Cárdenas,
  [*Programming with Term Logic*](https://brain.edusoft.ro/index.php/brain/article/viewFile/839/970),
  *BRAIN* 9(3), 2018, pp. 22–36. Checked §5, especially pp. 29–31,
  Tables 8–13. The numerical extension uses a stricter condition here.

## Construction table

All rows describe **core-0.1** unless marked proposed. A source formula
illustrates the cited convention. The adjacent column gives Logibra syntax.
Rows marked local specify our semantics without attributing them to the book.
An unavailable extension must be refused by a caller requiring that extension,
even if the parser accepts a similar string.

| Construction and source | Source notation or access limit | Logibra and interpretation | Check and boundary |
|---|---|---|---|
| Signed dyad · S ch. 3 §§16–17 pp. 61–66, T pp. 33–34 | A, E, I, O use the four sign pairs | `−S+P`, `−S−P`, `+S+P`, `+S−P` mean inclusion, disjointness, overlap and a member of S outside P. | `−A+B` and `−B+C` entail `−A+C`. The denial would place one A outside C despite both inclusions. |
| Domain and import · local, compare T p. 32 n. 2 | T omits moods requiring existential import. The empty-domain policy is local. | A model has an arbitrary domain, possibly empty. Every general atom denotes a subset. Universals add no witness. Particulars and names require one. | The empty domain satisfies `−A+B` and falsifies `+A+B`. On `−A−A` and `−(−A)+A` it is the only possible domain. Adding a name changes the problem. |
| Complement · S ch. 3 §§3–6 pp. 50–52, T p. 33 | T writes a negative term inside parentheses. | `(−A)` is the complement of A relative to the domain. Negating twice restores A. A predicate minus excludes the entire following term. | `−S−P` permits empty S. `+S−P` requires a witness. `−S−(−P)` means every S is P. |
| Singular and identity · S ch. 3 §§22–23 pp. 73–76, ch. 5 §§8–10 pp. 129–132, T Table 4 | S uses a star and allows wild quantity for a definite subject. T uses a lowercase singular such as `s`. | Use `s*`. Each fixed name denotes exactly one individual. Distinct names may coincide. On a singleton, `±` admits either quantity. A singleton predicate tests identity by membership. | `±a*+b*` and `±a*+M` yield `±b*+M`. A one-person model refutes the assumption `±a*−b*`. That explicit difference itself requires two individuals. |
| Proterms and explicit anchors · S ch. 4 §17 pp. 99–101, ch. 6 §§8–9 pp. 151–162, ch. 8 §8 pp. 227–228 | The [scope comparison](scoped-proterms.md#source-distinctions) distinguishes fixed names from locally bound references. | `Boy'` is a fixed name. `±Boy'+Boy` explicitly puts its individual in Boy. A fresh indirect-proof anchor is local to its branch. | In a one-person model with Boy empty the name still denotes. Adding the anchor entails `+Boy+Boy`. No automatic pronoun resolution. |
| Signed compound term · S ch. 3 §§18–19 pp. 67–68 and ch. 4 §11 p. 92 | See the [source map and local dyads](signed-dyads.md). The printed all-positive association preserves a single witness. | `(+Red−Tall)` intersects Red with the complement of Tall for **one** individual. Positive nested intersections can flatten. Preserve the scope of a negative group. | `−X+(+Y+Z)` yields `−X+Y` by Simp. With X = Y = {1}, Z = {2}, `−X−(+Y+Z)` holds and `−X−Y` fails. |
| Role order · S ch. 4 §§8–16 pp. 88–98, ch. 8 §7 pp. 224–226, T Tables 3, 6–7 | T uses indexed participants and heads such as `T₁₂`. | `±p*+(Teach±a*)` has tuple (p,a). `±a*+(Teach₂₁±p*)` keeps that tuple by exchanging the roles. Object quantifiers scope left to right. | Pass proves the second. Teach = {(p,a)} with p distinct from a refutes the unmarked reversal. Only permutations through arity nine participate in Pass. `R₁₁` is a name. Repeated roles, new arity bridges and general associative shifts are unavailable. |
| Brackets · S ch. 4 §§1–7 pp. 77–87, ch. 7 §§1–9 pp. 163–177 and §§16–17 pp. 201, 209, T Table 5 | T has `−[s]+[p]` and a one-sided assertion. | `−[p]+[q]` and `+[p]+[p]` yield `+[q]+[q]` by DON and Simp. The parser requires a second side. A bracketed proposition is opaque to ordinary term substitution. | `+[p]` alone gives a syntax error. In the finite test interpretation a true enclosed proposition denotes the whole domain and a false one the empty set. This gives no general decision for statements. |
| Contextual restriction · S ch. 4 appendix §§18–20 pp. 102–108 | Exact marker grammar unverified. | Unavailable. A database name list does not restrict the domain, create contextual classes or enforce unique names. | A vocabulary with only `a*` still admits another, unnamed individual. Reject a request for a closed universe under this profile. |
| Inherited quantities · P §5 Tables 8–13 | The paper assigns levels 0–3 and states a maximum-premise condition. | `+S²+P` keeps the quantity on S. Logibra requires the matching subject to carry the level, in addition to the algebraic sum and particular count. | On `+C³−H`, `−C+E` the conclusion `+E−H` passes. On `+S¹+P`, `+S²+P` fails the level test and remains unknown. No complete numerical decision or general denial rule. |

The local [model evaluator](../test/semantics.ml) models atomic relation
heads and bare bracket interiors restricted to plain unary atoms. It ignores
numerical levels. The [independent exhaustive reference](../test/atomic_reference.ml)
uses structural atom identity including the singular flag and refuses anything
outside its level-zero unary fragment. Neither evaluator licenses a new mixture.

## Procedures and guarantees

Check every premise and the original request before choosing a method. When
there is an exact denial, check that it and the rule outputs also belong to
the selected fragment. Retain vocabulary, signs, scopes, roles and quantities
in identity keys whenever they affect meaning. A proof certifies the supported
claim. A model must satisfy the original premises and falsify that claim.
A search interruption supplies neither.

| Operation on core-0.1 | Procedure in execution order | Evidence, completeness and limits |
|---|---|---|
| Argument | A nonzero level anywhere selects the numerical rules first. Otherwise an atomic counterclaim gets P/Z. Remaining cases try direct proof, indirect proof, direct denial and indirect denial, stopping at the first proof. | Numerical success gives conditions and levels, failure gives incomplete unknown. P/Z is exact within budget. Search gives a proof of the requested or opposing claim or an incomplete unknown. The legacy JSON `check` trace need not contain the internal certificate. |
| Consistency | Any level gives undetermined. Atomic closure checks all facts together. On a local clash it also tries to extract a proof by refutation with the remaining work. Other inputs use bounded refutation. | An internal P/Z model establishes consistency and is discarded. A clash or closed tree establishes inconsistency. Other refutations can establish inconsistency, but a miss stays undetermined. |
| Ground query | Check the question first. A success returns yes immediately. P/Z checks the exact denial after a miss. A numerical retry requires a level-zero question and an eligible denial. Relational search already tried both sides on a miss. | At most one support. A complete atomic unknown establishes countermodels in both directions. An incomplete unknown makes no such guarantee. From `±a*+P` and `±a*−P`, the legacy query even answers yes to `+Z+Z`. Use consistency separately. |
| Checked ground question | Restrict to atomic-0.1 in the compiled vocabulary. Check K first, then K with the denial and K with the question. | Retain a model or refutation for every completed check. A premise conflict prevents either follow-up. Report open only with two countermodels. Withhold the result on any refusal. |
| Description | Require level zero throughout the program and [lookup term](core-language.md#102-term-description-query). Saturate via IN, Contrap, Simp and DON. Keep relevant orientations, filter by bounded unary implication and sort. | Each answer has a derivation. The set is always incomplete. It does not enumerate bindings or decide that a term has no other properties. |
| Equivalence | Reject numerical inputs. For eligible statements try a one-world truth table. Otherwise search immediate rewrites from the left input. | The truth table decides this one-world meaning. Rewriting is marked incomplete even on success. A path witnesses equivalence. A miss carries no evidence. Use the separate signed operation for class equivalence. |

**Cost and termination.** The [P/Z proof](core-language.md#81-atomic-categorical-pz-decision)
uses finite binary splits on literals and joins that strictly reduce the
number of individuals. Search can grow exponentially. It shares 8,000,000
work units across a query. Optional cancellation has its own 500,000-node
limit. Numerical checks traverse a finite list with term and coefficient
comparisons. Direct and indirect searches share a work limit and use a
400-line expansion threshold. Description uses 300, plus 60 for each
pairwise implication check, sharing its own work limit. Seeding can exceed
these line thresholds. Comparing many retained candidates can require
quadratically many implication checks. See [implementation limits](core-language.md#12-known-limits-and-bounds)
for the other bounds. Exceeding an inference work limit refuses the operation.

**atomic-0.1.** The checked operation admits only level-zero unary literals under
negation and fixed names, including primed names and well-formed wild
subjects. Use the local domains above. Check a finite vocabulary fixed
before inference. The [small-model bound](core-language.md#small-model-bound-for-unary-literals)
is the name count plus required witnesses, including the witness to denial
of a universal. Atomic consistency and support use P/Z. The checked ground
operation follows the [database answer policy](database-answers.md).
No bracket, role, quantity or compound
can be discarded to obtain an atomic answer.

**signed-terms-0.1.** Extend those terms recursively by signed
finite intersections and whole-term complement. No wild element or
nonzero level. Keep names fixed. Every reduction must preserve the truth
of each original term at each individual. Two facts `+A+B` and `+A+C`
permit different witnesses, as A = {1,2}, B = {1}, C = {2} shows.
The [extended model bound](core-language.md#extending-the-bound-to-boolean-unary-terms)
supports the independent test reference. The [class procedure](signed-terms.md)
branches on unresolved atoms and possible coincidences. Existing core proof
search may still derive a compound consequence when explicitly requested.
Do not offer its bounded misses as decisions. Other systems need their own
source and admission records before use.

## Explicit OCaml operations

Term Logibra offers additional profiles by calling a specific
OCaml operation. The versioned command and JSON-lines operations
keep their own admission rules.

| Question | Operation | Guarantee |
|---|---|---|
| Which fixed names satisfy a binary fact or a join? | [Runtime.Ground](runtime-api.md#named-ground-relations) | Checked ground evidence over the catalog, with separate binding coverage |
| Is a compound statement forced? | [Statements.ask](statements.md) | Shared class model or checked truth-table closure, including the documented class lift |
| Does a quantified relation follow? | [Binary.ask, Binary_query.find, Binary.Statements.ask](quantified-relations.md) | Joint tableau or model over the admitted two-variable fragment |
| Does the object have to be the same? | [Scoped.ask, Scoped.project](scoped-proterms.md#reader-argument) | Local binding and a separate question at each candidate name |
| Who gave what to whom? | [Poly_ground.find](polyadic.md#fixed-tuples) | Unrestricted domain with fixed participants at arities two through nine |
| Is the claim true in one supplied structure? | [Finite_structure.evaluate](finite-universe.md#evaluating-a-given-model) | Direct evaluation with total extensions |
| Is it forced on a supplied carrier? | [Finite.ask, Finite.find](finite-universe.md#checking-a-finite-decision) | All interpretations of that exact size, including aliases |

Each operation checks its own admission limits. Unsupported
mixtures and exhausted work do not establish a verdict.
[General entailment limits](polyadic.md#general-entailment-boundary)
explain why the finite answers cannot be promoted automatically.

## Selecting a profile

Ordinary single-file programs have no profile fields. An existing file and an unqualified
legacy operation keep core-0.1. `signed-ask` and `signed-consistency`
validate the entire program, including unrelated premises.
`signed-equivalence` compares its two inputs without a program. These
selections last for one operation, including inside a REPL.
The following agreement rules apply to a
future profile-aware interface, before inference or any reload takes effect.

| File declaration | Caller request | Result |
|---|---|---|
| Absent | Absent | Preserve core-0.1 including legacy operation dispatch. |
| Absent | Explicit supported profile | Validate the entire file and operation under the requested profile. No implicit conversion of incompatible inputs. |
| Present | Absent or exactly matching | Use the declared version if supported. |
| Present | Different name or version | Reject at the declaration with the caller's requirement as related context. No precedence override. |
| Unknown, repeated or unavailable profile | Any | Reject the offending selection. For a duplicate point to both declarations. |

Locate a file selection by its half-open Unicode code-point span, including
the path. Identify a caller-only selection by the option or request field.
For an incompatible construction point to the actual source term or query
and identify the selected profile. Refusal leaves any previously compiled
program active. Freeze the resolved profile on compilation and carry it in
the answer and evidence. A request requiring a decision must be refused if
that decision is unavailable. These rules reserve no new source spelling.

### Statement semantics must be explicit

In a profile-aware operation require explicit **one-world statement semantics**
before using a truth table. Each atom is a Boolean variable. For `+a+a`
and `−(−a)+a`, both formulas have just the satisfying row `+a`.
In class semantics take two individuals and interpret a as {1}. The first
holds and the second fails at 2. Never use the statement equivalence as a
class rewrite. `signed-equivalence` reports a model of disagreement
in **each** direction for this pair. If class equivalence is unavailable,
refuse the request.

Legacy `equivalence` still selects the one-world interpretation automatically
when there are no relations, all names begin with ASCII a–z and no
singular flag is set. This includes `a'` and the quoted general names
`"a*"` and `"aö"`. These count as Boolean atoms here. Eligibility
does not carry singleton meaning across operations. A table costs up to
2ⁿ valuations for n distinct names. The legacy method falls back to bounded
rewriting beyond 16 names or either 8,388,608-unit estimate for bytes or
node visits. A request specifically requiring a truth table must instead
report the limit.

## Reader acceptance check

The [scoped operation](scoped-proterms.md#reader-argument) implements this test. Take Ada to be a reader
outside the staff. Each such reader chose a book and kept that same book.

```text
Reader(Ada) ∧ ¬Staff(Ada)
∀x ((Reader(x) ∧ ¬Staff(x)) → ∃y (Book(y) ∧ Chose(x,y) ∧ Kept(x,y)))
```

Instantiate x with Ada. Both parts of the antecedent hold. The consequent
therefore supplies one y satisfying all three conjuncts. It follows that
Ada kept a book she chose. No book name follows. The existential lies
inside the reader's scope and covers both relations.

- With Blue and Gold as the only books, let Ada choose Blue and keep Gold.
  Both separate existential claims hold. There is no shared book. This
  refutes the attempted proof from two independent witnesses.
- Let Ada choose both and keep Blue, and let Bea choose and keep only Gold.
  Both are readers outside the staff. The rule holds. No common book works
  for both, and Ada need not keep every book she chose.

**Admission boundary.** The shared y requires an explicit binding.
Neither two independent `+Book` objects nor a fixed `Book'` expresses
that dependency. A rule about giving a book to someone and having
that person return it would keep three participants live. The scoped
operation refuses that further dependency.

For a reproducible finite check, give each of the two eligible readers an
arbitrary chosen subset and an arbitrary kept subset of the two books.
There are 4⁴ = 256 assignments. For one reader 3 × 3 = 9 have both sets
nonempty. Of those, two disjoint pairs fail the intersection test. For two
readers the separate reading accepts 81 and the intended rule accepts 49.
In all 49 Ada has a common witness. Each named book works for Ada in only
28. Requiring a single book for both readers leaves 31 assignments. Requiring
both readers to choose at least one book and keep all chosen books leaves 25.
