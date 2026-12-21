# Finite rules over named facts

Term Logibra · Step 22.2 · Design for a separate host operation

## Acceptance workload

Use the existing [ground operation](named-relations.md) to check each
snapshot by hand before implementing a rule parser or evaluator.

- One name, two rules and two TFL universals form a cycle. With no
  seed, expect no output. With a seed, expect one new key in each of
  the first two rounds and none in the third. Check both rule orders.
- Two names and an explicitly negative condition produce opposite
  edge requirements. With identity open they must force a difference
  and enable a new alert. With identity established each output alone
  must be consistent and the batch must conflict in either order.
  An unrelated question must receive only the premise conflict.
- Reject stale evidence, a foreign object, a quantified edge outside
  the profile and an exhausted check. Keep an open condition distinct
  from an opposed one. Count assignments including aliases and test
  an empty catalog.
- Compare the grounded judgments with independent small models. Record
  completed checks, refusals, evidence size, work and CPU time separately.

## Decision

Allow feedback in **synchronous rounds**. Each rule reads the same
consistent set of premises for a whole round. Add all newly supported
heads together. Check the resulting premises for consistency before
anything can use them. Stop at a conflict or when a complete round adds
nothing. This makes a newly proved identity or difference available to
every rule at the same time.

This is a contract for the [named proofs](rule-boundary.md) operation.
There is no rule parser or evaluator yet. The examples below use
mathematical notation. They introduce no TFL tokens or program lines.
A core file still runs on its own. The future caller supplies a separate
ordered list of rules and explicitly requests this operation.

## Admissible inputs

Fix K to one complete program accepted by
[`Runtime.Ground`](runtime-api.md#named-ground-relations). It can include
signed unary universals as well as named binary facts. Resolve every
constant, class and relation in K, using [declarations](declarations.md)
for unused symbols. Validate the entire request including rules, output
shapes, query and denial before considering a successful answer.

1. An argument is a variable local to one rule or a fixed name from K.
   A fact is membership P(x) or an ordered edge R(x,y), with **either**
   polarity. P is a general unary atom and R a binary relation base.
   Encode P(a) as `±a*+P`, ¬P(a) as `±a*−P` and ¬R(a,b) as
   `±a*−(R±b*)`. Object quantity alone never negates an edge.
2. A body is a nonempty conjunction of such facts with optional equality
   and difference filters. Require at least one fact. A filter x = y
   asks for identity, x ≠ y for its explicit denial. Check `±a*+b*`
   or `±a*−b*` respectively. Filters introduce no variables.
3. A head is exactly one signed fact of the same shapes. Each variable
   must occur in a body fact, and before its first use in a filter.
   Either polarity binds. A body-only variable is allowed. Repetition
   means the same substitution throughout. A known constant can occur
   anywhere, including in a head whose body never mentions that name.
   A fully ground rule has one substitution, the empty one.
4. A positive test asks for a proof of the **written** condition.
   This includes an explicitly negative condition even when its proof
   uses a universal. Only a checked yes qualifies. Both open and no
   leave that instance disabled, with different evidence. Failure to
   prove P(a) never enables ¬P(a). Rules apply forward only.

For example, Edge(x,y) and ¬Blocked(y) may produce Allowed(x,y).
The following refusals belong at the offending occurrence, with the
rule and input position retained.

| Candidate | Reason |
|---|---|
| P(x) ⇒ Q(y) | y has no binding fact |
| P(x) and x ≠ y ⇒ Q(y) | a filter cannot bind y |
| P(x) ⇒ Q(f(x)) | a constructed term can grow with each application |
| P(x) ⇒ Q(c) with c absent from K | a rule cannot add a denoting name |
| P(x) and “no proof of Q(x)” ⇒ R(x) | absence can disappear under extension |
| P(x) ⇒ x = a | identity is a test only in the rule language |
| P(x) ⇒ a universal, a quantified edge or a ternary fact | outside the head language |

Use no anonymous slots, variable predicates, generated declarations,
model witnesses, or calls to incomplete search. A quantified relation
anywhere in K that the ground operation declines still blocks this
request. Other TFL profiles keep their own guarantees.

## Finite grounding and identity

Freeze the catalog C of fixed [structural keys](runtime-api.md#named-objects)
in first-mention order. Let n be its size. Use each rule's distinct
variables in first-occurrence order, with the last varying fastest,
as in [binding enumeration](query-variables.md). For v variables there
are nᵛ assignments. A nonempty variable list over an empty catalog
gives none. A ground fact mentioning a missing constant fails validation
even if another condition would have disabled it.

Equal names retain separate catalog keys and distinct spellings never
by themselves prove difference. The ground checker decides each
instantiated condition against **all** the premises of that round.
A proof about a can therefore establish the same membership at b through
identity. Even an edge clash can force two names apart. Preserve both
substitutions in the evidence. Never merge the catalog based on a
particular model or on the current equality proofs.

Let H contain every possible instantiated head. A key includes polarity,
predicate namespace, decoded base, arity and the ordered structural keys
of the arguments. Resolve [role order](named-relations.md) before
comparing keys. Source positions and proof paths do not change a key.
For u distinct signed unary head predicates and b distinct signed binary
head predicates,

```text
number of instances I = sum over rules r of n^(variables in r)
|H| ≤ min(I, u·n + b·n²)
```

The bound counts possible output keys, including aliases. It places no
bound of n on the domain of a TFL model.

## Feedback and stopping

Begin with no rule outputs, S = ∅. Use K together with the keys in S as
a single ground program. Keep the original declarations and catalog.
A completed round has the following meaning.

1. Check consistency first. An inconsistent program is terminal.
2. Check the signed conditions of every grounded instance on this
   snapshot. Collect the heads of instances with all conditions
   established. Union them with S to form T. Every head enters the
   rule output set at most once, even if K already entails it.
3. If T = S, the closure is complete. Answer the requested ground
   question on K together with S, preserving both sides of the
   [answer policy](database-answers.md). A missing head alone says
   nothing about a negative answer.
4. Otherwise check K together with T for consistency as one batch.
   A conflict ends the operation with the premise refutation and its
   rule parents. With a checked model, use T as the next S. No head
   from this batch can support another head in the same round.

For the termination argument order output sets by inclusion and put a
separate terminal conflict above all sets. A conflict stays terminal.
If S ⊆ S′ and both snapshots are consistent, every model of K with S′
is a model of K with S. A proved signed condition therefore stays proved,
including negative facts and difference. Every enabled head stays enabled.
If the smaller batch is inconsistent no larger batch can have a model.
The round operation is thus monotone and only adds keys until it stops.
Starting at ∅ gives the least stable result, with at most |H| growing
rounds and one final scan. Conflict carries no license to use arbitrary
facts. There is no rule that can appeal to its own future conclusion.

This proof concerns completed logical checks. A direct evaluation makes
at most (|H| + 1)·I instance visits. Each visit can require several
ground decisions. Count variable products with checked arithmetic,
enumerate lazily and charge a single request allowance before expansion,
including generated bytes, decisions, replay and evidence. Keep all
existing program, question and proof limits. A refused check, incomplete
coverage, cancellation or exhausted allowance withholds the result.
Retain the cause and position. No partial batch becomes a premise.

## What a verifier checks

- Bind the request to the ordered original occurrences and spans,
  declarations, catalog, rule occurrences, query, procedure and profile.
  Bind every body, filter and head position to its original expression.
- For each new key retain the first supporting rule in source and
  assignment order, its complete substitution, instantiated conclusion,
  round and checked parents. Store alternatives separately. A generated
  occurrence identifies its rule application. It cannot masquerade as
  an original premise.
- Reconstruct each snapshot from K and earlier batches. Replay its
  consistency evidence and each condition against that exact snapshot
  and signed question. Recompute the head from the substitution.
  An equality proof can justify another grounding, never a silent change
  of key. Reject a changed sign, stale snapshot or same-round parent.
- For a complete result check coverage of the entire product, including
  a reason for each disabled instance, and compare the proposed batch
  with every enabled head. A witness for one head cannot certify closure.
  Replay the final question or the terminal conflict on the reconstructed
  program. On conflict retain the derivations needed for diagnosis and
  report no ordinary query verdict.

## Two distinguishing examples

### A cycle across the boundary

Use one name a, the TFL premises `−Linked+Ready` and `−Accepted+Seed`,
and two rules.

```text
Seed(x)  ⇒ Linked(x)
Ready(x) ⇒ Accepted(x)
```

Declaring a alone enables neither rule. Add `±a*+Seed` to start.

| Round | Supported body facts at the start | New heads |
|---|---|---|
| 1 | Seed(a) | Linked(a) |
| 2 | Seed(a), Ready(a) | Accepted(a) |
| 3 | Seed(a), Ready(a) | none |

TFL supplies Ready(a) between rounds. Accepted(a) in turn implies
Seed(a), which is already available. Reversing rule order gives the
same batches. This cycle would be invisible in a graph linking only
identical head and body predicates.

### A conflict created by two outputs

Use two names a and b, declare Blocked, Alert and binary Edge, and
give `±a*−Blocked`. Use these ground instances.

```text
¬Blocked(a)             ⇒ Edge(a,b)
¬Blocked(a)             ⇒ ¬Edge(b,b)
¬Blocked(a) and a ≠ b   ⇒ Alert(a)
```

Initially difference is open. The first two heads together force
a and b to denote different individuals.
A model with two distinct points and just the edge from a to b
witnesses consistency. The next round therefore adds Alert(a).

Now include `±a*+b*` from the outset. Each edge requirement separately
has a model. Together they require and forbid the same loop. Both
orders give the same terminal conflict. No rule can read that batch.
Without the negative Blocked fact, its absence alone enables nothing.

## Implementation boundary

The [tests](../test/test_rule_feedback.ml) hand-expand these cases
using the current APIs and an independent model census. The
[measurements](../LOG.md#step-222) cover the checks on those snapshots.
[Step 22.3](../PLAN.md#phase-22--determine-what-actually-needs-a-rule)
compares individually established conditions with classical alternatives.

The later acyclic evaluator must account for dependencies mediated by
TFL, including identity. Admit a dependency order only when it is
justified and check the final round for stability. A simple sufficient
case has an acyclic graph from producers to readers. Each output
predicate occurs only in declarations in K and all heads for that
predicate have the same polarity. In any model of K one can choose
the full extension for positive outputs and the empty extension for
negative outputs without changing any other predicate or individual.
So these facts cannot impose new constraints on the remaining
vocabulary. Reject possible feedback cycles in the acyclic operation.
The later positive recursion phase handles them. Both tiers must agree
with the round semantics on their shared inputs.
