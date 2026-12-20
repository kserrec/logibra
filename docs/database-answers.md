# Term Logibra checked answers

**Decision · Step 6.7 · 2026-12-20**
Operation `ask` · Answer schema `logibra-answer-0.1` · Profile `atomic-0.1`

This specifies one ground question Q about an entire compiled program K.
Ground means the question has no slots for the database to fill. For example,
`+Reader+Poet` is ground even though it names no particular reader. The
[decision table](../lib/tfl/answer_policy.ml) runs in
[Tfl.Runtime.ask](runtime-api.md#checked-ground-questions).
The [file command and REPL](command-line.md#ask) and
[JSON-lines engine](runtime-api.md#checked-answer-records) share that result.
The [legacy query](runtime-api.md)
keeps its first-proof behavior.

## One vocabulary

Use the [level-zero unary interpretation](ordinary-tfl.md#procedures-and-guarantees).
An atom denotes a set. Starred and primed atoms denote singleton sets.
Names may coincide. A domain can be empty if no statement or name requires
an individual. It can contain unnamed individuals. Negation complements
a set in that domain.

Fix the vocabulary to **all** atoms in K, including under complements. The
key is the parsed name together with the singular flag. Quoted `"A*"` is a
general atom distinct from the singular `A*`. Use the same keys for the
base check, Q, the contradictory of Q and every model. Reject an unknown
key as `name_resolution` before checking consistency. Even a fresh general
predicate is rejected, so a misspelling cannot turn into an open answer.
An empty program has no admissible questions in this version. A tautology
such as `−Z+Z` can introduce a general predicate without requiring any Z.
The [declaration](declarations.md) `@term Z` supplies the same premise.
`@object n*` supplies `±n*+n*`, which requires one denotation for n*.
Declaring a relation adds no unary atom to this vocabulary.

For example, `−A−A` makes A empty and `−(−A)+A` leaves no one outside A.
The empty domain satisfies both. Introducing `n*` would rule out that
domain and make both polarities of a new question provable. Even
`−A+(−n*)` and `−A+N'` therefore fail lookup.

| Operation | Where atoms may come from |
|---|---|
| Compilation and consistency | All program statements. No query symbols. |
| Checked `ask` | Every symbol must occur in the compiled program. No inference rule introduces a name here. |
| Legacy `query` and argument validity | The question or conclusion can supply new atoms, including denoting names. The argument includes those symbols. This can change consistency. |
| Legacy `describe` | The lookup term can use new symbols. It neither declares them in K nor adds a premise. |
| Equivalence | Both expressions supply their own symbols independently of any program. The [one-world procedure](ordinary-tfl.md#statement-semantics-must-be-explicit) has separate eligibility and interpretation. |
| Parsing, rendering and source inspection | Spellings are subject to their own syntax and validation. These operations assert no facts. |

A fresh proof witness in another operation remains local. No operation
extends the compiled vocabulary in place.

## Decision table

Validate the entire program and the question against the profile before
reasoning. Reject levels, brackets, relations and compounds, even if
irrelevant to the question. Allow complemented atoms and fixed wild
subjects. Compute the exact contradictory ¬Q by flipping quantity and
quality, retaining wild quantity for a singleton. Check its eligibility
too. For example, the denial of `−A+B` is `+A−B`. Merely negating B
would leave a universal and would permit empty A.

Check K first. If there is a model, check K with ¬Q (the **positive**
test), then K with Q (the **negative** test). Each test has three possible
outcomes. A closure proves its claim. A model refutes entailment of its
claim. Both outcomes are complete and retain the evidence. A check with
neither is unresolved. All three checks share one request budget.

| K | Positive test | Negative test | Result |
|---|---|---|---|
| Closed | Skipped | Skipped | `conflict` with the premise refutation only |
| Unresolved | Skipped | Skipped | Withhold the answer |
| Model | Closed | Model | `yes` |
| Model | Model | Closed | `no` |
| Model | Model | Model | `open` |
| Model | Closed | Closed | `conflict` with both refutations and the base model |
| Model | Unresolved | Skipped | Withhold the answer |
| Model | Either complete result | Unresolved | Withhold the answer |

With a model of K, at least one of Q and ¬Q holds in that model. Hence
the double-closure row signals contradictory evidence and requires
investigation. Never choose a winning side. With inconsistent K, classical
validity still permits any conclusion. Only the separate argument operation
offers that reading. Even if Q and ¬Q are literally stated, `ask` reports
the premise conflict and makes no claim of support on either side.

Withholding means a failure with **no logical result**, even if the first
side closed. Preserve the cause, including unsupported input
(`outside_fragment`), unknown atom, undetermined check (`incomplete_search`),
exhausted work (`resource_limit`) or an internal error. A cancelled check
cannot supply evidence. This table adds no cancellation command. Skipped
checks have no completeness or evidence fields. Per-side completeness
makes no promise about enumeration of bindings.

## Reading the evidence

Number atoms from one in parsed name order (UTF-8 byte order), breaking
ties by the singular flag, false first. Each model is a list of individuals.
Each individual is a sorted list of the atom numbers true of it. At an
individual, every omitted atom is false **in that model**. An empty outer
list means the domain is empty. A single empty row means one individual
belongs to no class. Each fixed name must occur in exactly one row.
Different names can share a row. For `−A+B` and `±a*+B`, the vocabulary
is A, B, a*. Both `[[2,3]]` and `[[1,2,3]]` satisfy the premises. The
first falsifies `±a*+A`, and the second satisfies it. Together they
establish `open`. No assumption of a closed database is involved.

Refutations use the [P/Z point numbering](runtime-api.md#operations-and-records).
For the positive test append the denial after all premises, and for
the negative test append the question. A local impossibility is a
one-node tree naming the closed point. A split names a point and gives
a reason for every possible join. Do not confuse these point numbers
with atom numbers. The checked procedure skips the optional cancellation
search.

## Replaying an atomic answer

`Tfl.Runtime.verify_answer program source result` takes the compiled program,
the question text and a typed result. The caller can supply a fresh compilation
of the original program. No solver session or previous search state is required.
An accepted result has `Ok true`. A bad certificate returns `Ok false`.
An ineligible input or exhausted replay gives a classified failure. None
of these return values is a new verdict about the question.

The evidence contains the following source occurrences.

- `premises` lists all assumptions in source order. IDs start at 1. Each
  occurrence records its exact trimmed statement text and half-open span
  in the program. Indentation affects the span. Trailing comments are
  omitted. Two identical lines have separate IDs and separate spans.
  Recompiling the same input gives the same IDs. They are local to a
  compilation and may move after edits.
- `goal` has ID 0. Its text is the question supplied to the runtime.
  Its span covers the parsed formula in that separate text. The positive
  test assumes the denial derived from this goal. The negative test
  assumes the goal itself. Both inherit every premise. There are no
  variable substitutions in this operation.

The checker compares those occurrences, the dictionary, the question
and the denial with the supplied inputs. It reconstructs the denial by
flipping both signs, preserving wild quantity. It uses the compiler's
canonical notation to number points. It checks a model by evaluating
the original signed terms and counting the individual assigned to each
name. The model checker is shared with production. The proof checker
does not call the search, assignment solver or cancellation display.

For example, `−A+B` and `±a*+A` establish `±a*+B`. Denying that
conclusion excludes the individual named a* from B. At the first point
the requirements include A and the implication from A to B. Excluding B
closes that point. The base model and the model with the question
asserted both have a single individual in A, B and a*. Reversing the
inclusion leaves that model intact but invalidates the proof.

### Why a branch closes

For each universal add its implication and its contrapositive to a
graph of signed atoms. A path means that membership at its start forces
membership at its end, with a negative literal denoting nonmembership.
If both signs of an atom imply each other, no individual can satisfy
the graph. The converse is the two-literal clause criterion in
[Petr Gregor, *Propositional and Predicate Logic III*, slides 3–4](https://ktiml.mff.cuni.cz/~gregor/logics2022/VPL03.pdf#page=3).
The checker tests this by propagating each sign in turn. Reaching a
literal and its opposite from one sign implies a path to that sign's
opposite by contraposition. A graph that permits no individual still
allows an empty model until an individual is required.

For a consistent graph, propagate all requirements of a particular point.
If propagation reaches both signs of an atom, the point is impossible.
Otherwise the reached literals can all be true. Set their opposites
false. Every consequence of a true literal is already true, and the
contrapositive of every implication to a false literal has already forced
its source false. The remaining graph inherits a satisfying assignment
from the original consistent graph.

The [checker](../lib/tfl/atomic_replay.ml) uses that test to reconstruct
forced names and merge points sharing them. It then follows the supplied
tree. A leaf must name a live impossible point. A split must name a
possible point that becomes impossible when it denies all names it
does not carry. Check each other owner once, in order, merging the
two sets of requirements in that case. A missing, extra or misdirected
case invalidates the split. Every branch removes one point. This checks
the [exhaustiveness argument](core-language.md#81-atomic-categorical-pz-decision)
without generating a choice tree.

Replay tests validity. It accepts another model satisfying the same
obligations within the size limit, even if the producer chose a smaller
one. Each supplied model may have at most one row per vocabulary entry
plus one per premise plus one for the question. This permits all generated
models, which need at most one individual per fixed name and one per
witness requirement. An oversized presentation is rejected even if the
extra individuals would be harmless. The checker verifies that the
reported search cost is within the public range without reconstructing
the original execution time or cost. It does not authenticate who
produced the evidence. Saved-record loading and a stable cross-profile
format remain [Phase 29](../PLAN.md#phase-29--stable-proofs-and-provenance).

## Cost and limits

Compilation records the vocabulary or the first incompatible statement.
Every question gets a fresh [P/Z work budget](ordinary-tfl.md#procedures-and-guarantees)
shared across all three checks. Deduct space for the envelope, question,
denial and dictionary before rendering. Reserve work for each branch,
each model row, conversion to atom IDs and evaluation of the original
premises and question in that model. Checking n individuals, a atoms
and p premises reserves n × (a + p + 1) units plus a units for singleton
counts. An invalid model is an internal error. The bound measures work
units. It supplies neither an elapsed-time deadline nor an exact byte count.

Replay has its own 8,000,000-unit ceiling, reducible with `max_work`.
It charges source comparison, row validation, graph construction, edge
visits, point merges and traversal of the supplied branches. It can
refuse a large check even if the original search finished. The input
question and the compiled statement text are included in machine
evidence. Treat those records with the same care as the source.

## Acceptance workload

Run these through the public operation. Each cell in K lists
separate source lines. Require all eight completed decisions to retain the
appropriate evidence, all four refusals to have no verdict, and a repeat
of the first case after exhaustion to return the original result. Measure
work, evidence size and elapsed time separately. The [exhaustive tests](../test/test_answer_policy.ml)
also evaluate Q directly in interpretations of K without constructing ¬Q.

| K | Q | Expected |
|---|---|---|
| `−A+B`, `±a*+A` | `±a*+B` | yes |
| `−A−B`, `±a*+A` | `±a*+B` | no |
| `−A+B`, `±a*+B` | `±a*+A` | open |
| `−A+B` | `+A+B` | open |
| `−A−A`, `−(−A)+A` | `+A+A` | no |
| `±a*+A`, `±a*−A` | `±a*+A` | conflict |
| `±a*+A`, `±a*−A`, `−Z+Z` | `+Z+Z` | conflict |
| `−(−a*)+b*`, `+X+Y`, `+X−Y` | `−(−X)+X` | yes by joint assignment |
| `−A−A`, `−(−A)+A` | `±n*+A` | name_resolution |
| `−A+B` | `+A+Z` | name_resolution |
| `−A+B`, `+C¹+D` | `−A+B` | outside_fragment |
| First case with work exhausted during the last test | `±a*+B` | resource_limit |
