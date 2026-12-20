# Binary facts about named individuals

Term Logibra · Step 7B.1 · `named-relations-0.1`

## Reading a fact

In the [identified edition](missing-premise-priority-audit-2026-08-08.md#primary-source-inspected),
pp. 88–90 pair each participant with a side of the relation. Pages
91–93 distinguish that pairing from the order of the expressions in
a dyad. We use the [core syntax](core-language.md) and the existing
[role convention](../lib/tfl/infer.ml). The extra restrictions below
belong to an explicitly requested decision profile. The legacy parser,
rewrites and signed unary operations retain their contracts.

| Written claim | Ordered tuple in Reads | Required membership |
|---|---|---|
| `±Ada*+(Reads±Book*)` | Ada, Book | present |
| `±Book*+(Reads₂₁±Ada*)` | Ada, Book | present |
| `±Book*+(Reads±Ada*)` | Book, Ada | present |
| `±Ada*−(Reads±Book*)` | Ada, Book | absent |
| `±Book*−(Reads₂₁±Ada*)` | Ada, Book | absent |
| `±Ada*+(Reads−Book*)` | Ada, Book | present |

The outer predicate sign selects membership or exclusion. Each
participant must be an atomic fixed reference, starred or primed, at
level zero. Its own sign is a quantity. All three quantities select
the same single individual here. In particular a minus on Book in the
last row quantifies over the singleton. It leaves the edge positive.
No scope crossing of two varying quantifiers is licensed by this table.

With Ada and Book distinct, a structure containing exactly the first
tuple satisfies the first two rows and refutes the third. Identifying
the names instead makes this a self-edge. An absent fact in the file
leaves membership open. In a *specified model* the relation is exactly
its listed set of tuples. Two models that differ on one unspecified
edge can witness an open answer.

## Admission and source roles

1. Accept the [signed unary profile](signed-terms.md) alongside the
   fixed facts above. A relation occurrence is a complete predicate
   with an ordinary atomic head and one object. In a converted pair
   also allow the relation as subject with a fixed predicate when the
   two signs are both plus or both minus. Conversion restores the
   fixed subject with the same predicate polarity. Refuse a mixed
   pair in that orientation. It can constrain an entire class.
2. The relation key is the decoded base and arity, separate from
   unary keys. No star or final prime on a relation head. Use an
   unindexed base or exactly ₁₂ or ₂₁ after a nonempty base free of
   trailing subscripts. Quotation does not mask a suffix. In this
   profile refuse other trailing runs including ₁₁, ₃, ₀₁ and wholly
   subscripted bases. Keep the legacy name reading in other operations.
   A [declaration](declarations.md) supplies a base without a suffix.
   Uses and declarations must agree on arity. An unused declaration
   alone asserts no tuple.
3. Resolve every name and relation of a question from the program,
   including its declarations. Check the entire combination, including
   irrelevant premises and the denial. A new name, wrong arity,
   unsupported form or limit has a diagnostic and no verdict. A
   well-formed fact with the opposite polarity is a logical constraint.
4. Retain the original premise number (zero for the question), text
   and span before canonicalization. Keep the relation token and one
   token span per participant, including repeated spellings. Record
   roles in written participant order and each role's destination in
   the tuple. In the passive row Book fills role 2 and Ada role 1.
   Canonical conversion to `+(Reads₂₁±Ada*)+Book*` keeps the same
   tuple. In that spelling Ada is first in the text and fills role 1.
   Index the original tokens directly so occurrences of a quoted
   spelling or the same name twice cannot be confused.

## Decision and acceptance checks

Use a separate typed ground operation. Check consistency first. On
consistent premises check the question and its denial separately under
the [answer policy](database-answers.md). Retain the row's actual
question, source references and a checkable model or closed proof on
each side. Debit construction, search, output and replay from one
budget. A partial search cannot establish absence.

For an interpretation of the unary claims and fixed names, the
relation constraints extend to a model exactly when no required
positive and negative tuple of the same key coincide. A clash forces
at least one corresponding pair of names to differ. Try each such
inequality with the signed solver. A branch can close only with a
checked unary contradiction or another clash with every alternative
closed. A satisfying branch can list just its required positive tuples.
Each new split separates at least one previously coincident coordinate
of a contradicted pair and prevents that pair from clashing again.
There are finitely many opposite pairs. Replay must check the key,
polarity, coordinates and all alternatives. A model check evaluates
every original requirement including the tested side of the question.

Before implementing the operation, independently enumerate small models,
including all name maps and relation tables. Compare both orientations,
explicit negatives, a self-edge, an unrelated open edge, repeated
mentions and `±Ada*+A*` with a positive Ada edge and a negative A edge
to the same object. Removing identity permits a model. Conversely those
two opposite facts alone force Ada and A apart. Include a case where
either of two coordinates may separate. No arbitrary choice of a unique
name or of one particular separation is sound.

## Why the unary bound still works

The [independent reference](../test/ground_reference.ml) checks both
values of the question in one census. Retain one point per denoting
name (allowing repeats), one witness per particular unary premise
with a varying subject and at most one more for a varying unary
question. For that question the extra point witnesses a true particular
or a false universal. The other polarity adds a universal constraint.
A fixed subject already has its point. With no requirements the empty
domain remains possible.

Restrict each unary class and each relation to the retained domain.
Unary tests at a retained individual are unchanged by induction on
complements and intersections relative to that domain. Every required
name is present, preserving both equalities and differences. Every
tested tuple has only named coordinates, so restriction preserves
its membership **and its absence**. Conversely each counted structure
already is a full interpretation. This argument would fail for an
existential object varying with an arbitrary subject.

For size n, k names, p ordinary classes and r binary relations the
count is n^k × 2^(np + n²r), including the unique empty assignment
when k = n = 0. Check the sum through the bound before visiting a
model. Refuse unmodeled inputs, overflow and a count above the cap
separately. For the two-name, one-relation example, 2 + 64 structures
give 33 with the positive fact. Of those, 17 identify the two names,
25 satisfy its unmarked reversal and eight falsify it. Requiring the
explicit negative reversal leaves exactly those eight. They all
separate the names.
