# Reasoning with disputed facts

Term Logibra · Phase 25 · Separate, explicitly selected support operation

## Acceptance workload

Take two assertions of Reader(a), one denial and an unrelated Book(b).
Keep both positive occurrences and the negative one through reordering.
Book(b) still has support. Neither side of Book(a) has a proof. Compare
with the [classical operation](database-answers.md) on the same program,
including a conflict created by a rule. Check a disputed identity, a
recursive cycle, a disputed join, incomplete work and the same inputs
across the process interfaces. Measure the checks separately from
timing, evidence size and work.

## Decision

For each signed key keep a set of reasons. Look up the question and
its explicit opposite separately. The sign of the **question** decides
which side comes first. Only a complete closure and two completed
lookups license a four-state answer.

| Written sign has support | Opposite has support | State |
|---|---|---|
| yes | no | supported only |
| no | yes | opposed only |
| yes | yes | both |
| no | no | neither |

Absence means no derivation in this operation. It supplies no evidence
for the other sign. A missing object or predicate, an unsupported
premise or a stopped closure withholds the answer. No successful state
stands for a timeout. Under classical `ask`, inconsistent premises
instead produce the premise conflict and neither side is searched.
That policy remains in force even for an unrelated question.

## What can supply a reason

1. A written ground fact has a fixed subject with ± and a signed
   atomic class, identity or fixed binary relation predicate. Use the
   [role convention](named-relations.md). Keep separate occurrences even
   when they have the same content. Declarations only introduce symbols
   and denoting names. An unused class alone supports neither polarity.
2. Positive identity generates a reflexive, symmetric, transitive
   equivalence on the fixed catalog. Transport either sign along
   positively supported identities, including in either edge position.
   Treat explicit difference symmetrically. Even when two names are
   also opposed, keep the positive paths. Negative identity alone never
   substitutes, propagates transitively or arises from opposing properties.
   In particular contradictory properties at two names never prove
   those names different in this operation.
3. A [finite rule](finite-rules.md) fires on evidence for every *written*
   condition at one assignment, even if a condition also has opposing
   evidence. The head adds exactly its written sign. As before, heads
   cannot create identities. Apply enabled instances in rounds, retaining
   earlier proofs as parents and alternatives as separate instances.
   A proof cycle alone has no first parent. No inference discharges an
   assumption by contradiction. There is no contraposition or reasoning
   across classical alternatives. Decline universal, compound, numerical
   and quantified premises outside the fact grammar. Never drop them.

Only the above operations are licensed. To see why they compose,
fix the equivalence classes before evaluating rules. Encode each signed
fact using its class representatives. Transport is exactly equality
of these keys, with the paths to the representatives as evidence.
No head changes the partition. Both signs grow independently by union.
Every enabled condition therefore stays enabled when support grows.
There are finitely many signed keys and ground instances by the
[head bound](finite-rules.md#finite-grounding-and-identity). At most
one growth step per possible new key is needed, then one stable scan.
Alternative proofs add no keys. Each new key has a finite proof by
induction on its first round. Conversely a proof of height h is present
by round h since its parents are present by the preceding round.
A contradictory pair introduces no rule with an unrelated conclusion.

## Combining bindings

For one complete assignment a conjunction has support if every
condition does, and opposition if any condition does. These two tests
can both succeed. A filter tests the written identity or difference
by the same rule. A repeated variable uses one catalog key. Projection
groups by structural names, preserving aliases as separate answers.
For each nonempty group the existential across those named assignments
has support if any row does and opposition if every row does. Keep the
supporting rows and the opposing reasons per row. No candidate means
no group. A catalog search says nothing about unnamed individuals.

These operations are monotone in both components and run on the final
closure. Projection never feeds a rule. No unfinished product can
certify a group. A denial constraint reports any assignment with a
supported body, including one that also has opposition. A stopped scan
cannot certify the absence of another violation.

## Direct checks

Use `Tfl.Support.ask program "±a*+Reader"` on a program returned by
`Runtime.compile`. A report includes the question as written, the
ordered source occurrences, an evidence table, both lists of reason
IDs, the four-state result and work. `Support.verify program query report`
reconstructs the complete supported set from the supplied inputs and
checks the record. This deterministic replay includes both empty sides.
Every occurrence has its own reason ID. The existing eight-million-unit
allowance applies to one call. `~max_work` can reduce it.

## Identity evidence

`evidence.identities` is a forest. For a non-root name, `via` records
the parent name and the one-based positive identity premise connecting
them. Follow the path to the representative named by `root`. Reflexivity
at that root has its own proof. To compare two facts follow this path
separately at every argument. Preserve role order for edges. Compare
identity arguments without regard to order. The original occurrences
and substituted question retain their own spellings. A disputed equality
transports both signs and never collapses the catalog.

## Rules in support mode

Pass `~rules` to both `Support.ask` and `Support.verify` using the
[rule field records](rules.md#input-fields). A body uses one reason for
each signed condition from the preceding snapshot. An application cites
its rule, assignment index, substitution, round and parent keys and IDs.
It is recorded once even if it adds a duplicate head. Duplicate written
facts and distinct applications remain separately inspectable. A single
application does not enumerate every combination of alternative parents.

For example Reader(a), ¬Flag(a) and Book(b) with Reader(x) ⇒ Flag(x)
give both signs for Flag(a), support only for Book(b) and neither sign
for Book(a). Classical rule feedback stops at the new conflict.

## Selection

Call `Tfl.Support_query.select ~rules program conditions ~columns`.
Use rule body strings as conditions. Each named substitution has
an index, binding, the two sets of reasons for each check, and the
conjunction state. Groups list all member indices in catalog order,
the supporting witnesses, and the opposed rows. A group is opposed
only when the opponents list covers its entire membership. Empty
columns give a single group if there is any assignment. An empty
catalog with a variable gives no rows or groups. Recheck with
`Support_query.verify ~rules program conditions ~columns report`.

## Process interfaces

Use [the command or REPL](command-line.md#support) for human results
and [the engine](runtime-api.md#named-support) for structured records.
The operation name explicitly selects this policy for one request.
The next classical query still checks consistency. Missing proofs
appear as empty step lists. A stopped evaluation cannot establish
that a list is empty.

## Integrity constraints

A **denial constraint** lists conditions that must never all have
support at the same named assignment. To flag anyone recorded as
both a reader and a non-reader, use

```ocaml
let denials = [["±?who+Reader"; "±?who−Reader"]]
let result = Tfl.Integrity.check program denials
```

Pass optional `~rules` and `~max_work` as for a direct question.
Use `Integrity.verify` with the same arguments and the returned report
to check it again. The nonempty list contains nonempty rule bodies.
Every body needs a signed class or edge fact. Identity and difference
are filters. Each constraint has its own variables. The list admits
up to 1,024 fields in total and 1 MiB of field text with the usual
65,536-byte limit per field. Rules have their own field allowance.
One work budget covers preparation, rule closure and the scan.

Validate the entire list before scanning. Compute rule closure once.
For each constraint visit its [selection](#selection) rows in order.
An assignment violates that constraint exactly when all the written
signs have evidence, even when there is also evidence opposing them.
Opposition alone never triggers a violation. Nothing is inferred from a
constraint and a violation leaves the facts in place. A single forbidden
fact such as `±a*+Reader` needs no dispute to trigger. Missing evidence
certifies no fact about the world.

Each constraint with v variables tries n to the power v assignments
over n names. A fixed constraint has one trial. An empty catalog gives
zero trials for each constraint with variables. Iterate the product
by index and refuse an unrepresentable total before enumeration.
The scan visits each row once, testing every condition against the
closed evidence and retaining only the matches. Each violation records
the one-based constraint number, zero-based index within that constraint,
binding and both sets of reasons for every condition. Aliases remain
separate bindings. Follow the shared identity and step tables back to
the original source lines.

A complete scan with zero matches is clear for those constraints on
those names. A refusal during validation or closure yields an error.
Once enumeration starts, a work or generated-field limit leaves the
current row and all later rows unchecked. Return only complete matches,
the number checked, the total, the first unchecked position and the
reason. A partial scan can establish violations. It can never certify
that the list is exhaustive, even if the list is empty.

On Reader(a), its denial, Book(b) and another Reader(a), the example
reports one violation at a, citing lines 1 and 4 for the positive
condition and line 2 for the negative one. The row at b has no support
for Reader. Adding a second constraint forbidding Book gives a second
violation at b. Stopping just before finishing that row leaves three
of the four assignments checked and only the first violation established.
