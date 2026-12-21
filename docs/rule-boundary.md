# When does a query need a rule?

Term Logibra · Step 22.1 · Design decision

## Acceptance workload

Use the existing OCaml operations at their default limits. Keep the same
four names throughout the chain example. Check each returned answer
against the original sources. Count a refusal separately from an open
answer. Measure work, evidence size and CPU time independently.

- Classify a from a single universal and a membership. The core answer
  must still verify after the other requests.
- Join two edges of a four-name chain. Expect two named pairs, both
  middle names and all 64 checked assignments. Joining through two
  spellings of the same individual must retain both witnesses.
- Distinguish the six nonempty paths from the three direct edges.
  Check all 16 directed graphs on two names including loops. Every
  ordered pair must agree with the independent one-or-two-hop test.
- Try an anonymous middle. Require a checked two-step consequence
  even when no named edge is established. Reject a quantified premise
  in the fixed-tuple operation. Exhausting work must give no verdict.

## Ordinary TFL first

Keep classification, one-off joins and logical consequences in their
existing profiles. Reserve a separate finite operation for **reusing
a derivation over named facts with evidence for every hop**. The
distinction matters even on a graph with only two names. This decision
adds no syntax, default axioms, evaluator or automatic profile selection.

### Classification

Give `Runtime.ask` the compiled program

```text
−Reader+Member
±a*+Reader
```

Every reader is a member. Since a is a reader, `±a*+Member` follows.
The universal stays in the program exactly once. Its original answer
still replays after all the other examples.

### A join with a shared middle

Use this graph as the whole input to [ground selection](filters.md).

```text
±a*+(Edge±b*)
±b*+(Edge±c*)
±c*+(Edge±d*)
```

In `Runtime.Ground.select`, ask for `±?x+(Edge±?y)` and
`±?y+(Edge±?z)` as relation conditions. Project to `?x` and `?z`.
The shared variable requires the same middle on both checks.

| Start | End | Supporting middle |
|---|---|---|
| a | c | b |
| b | d | c |

For a second file replace the middle edge by the identity `±b*+c*`.
The single resulting pair (a,d) cites both b and c. Equality justifies
using the two spellings for the same witness. The catalog retains both.

There are other ways to ask related questions. The [binary operation](quantified-relations.md)
proves `±a*+(Edge+(Edge±c*))` on the first graph. That question allows
any middle individual. For a fixed triple, [compound statements](statements.md)
can also make the conclusion reusable in a logical argument. Supply
these three premises to `Binary.Statements.ask` and ask `+[±a*+(Path±c*)]`.

```text
+[±a*+(Edge±b*)]
+[±b*+(Edge±c*)]
−[+[±a*+(Edge±b*)]+[±b*+(Edge±c*)]]+[±a*+(Path±c*)]
```

The answer is yes. Repeating that conditional for every ordered triple
takes n³ instances for n names. Its antecedent has classical meaning
in each model. The join instead checks each condition for support.

### Paths of arbitrary positive length

Use a fresh relation Path. For source a, add just these two TFL
inclusions to the original three edges.

```text
−(Edge₂₁±a*)+(Path₂₁±a*)
−(Edge₂₁+(Path₂₁±a*))+(Path₂₁±a*)
```

At point z the reversed roles in `(Path₂₁±a*)` mean Path(a,z).
The first inclusion puts every direct successor of a in that class.
The second includes every successor of anyone already in the class.
Thus a reaches b, then c, then d. The same argument by induction works
for every finite positive path length. The formula keeps a fixed while
the two variables range over the last edge. It gives no general license
to fix a different start. Path(b,d) remains open with just these two
inclusions.

Repeat the pair once per source, giving eight inclusions here. On
these premises `Binary_query.find` gives these supported pairs.

| Query | Pairs |
|---|---|
| `±?x+(Edge±?z)` | (a,b), (b,c), (c,d) |
| `±?x+(Path±?z)` | (a,b), (a,c), (a,d), (b,c), (b,d), (c,d) |

For positive edge facts alone with this transformation, a model can
give each name its own point, keep exactly the given edges and take
Path to be exactly the nonempty paths. This satisfies every inclusion
and defeats any extra pair. A second model with both relations full
allows every pair. Thus all other answers are open. No assumption of
distinct names is needed in the proof of support. A loop or a cycle
can establish a path back to the source. Merely naming it cannot.

The inclusions require closure in **every** model. A particular model
may give Path additional pairs. The exact characterization of forced
pairs above depends on fresh Path and the stated input restriction.
Adding arbitrary TFL constraints can change it.

## What the separate operation would gain and give up

For a database whose catalog changes, keep the same two instructions
across sources. Record each supported edge as a path and extend a
recorded path by one supported edge. In the example a proof of (a,d)
could cite the three edge occurrences and the two intermediate names.
A new source would use those same instructions without generating
another pair of TFL premises. For n catalog keys there are at most n²
distinct positive Path keys. That bound says nothing about the number
of walks around a cycle or the cost of checking support.

The price is visible on the sole premise `±a*+(Edge+(Edge±c*))`.
A model with three distinct points a, u, c and just a→u and u→c
satisfies it. Here u is unnamed. All four edge questions over a and c
are open. No named first hop is available. Yet with the single
two-step inclusion `−(Edge+(Edge±c*))+(Path±c*)`, the binary operation
proves Path(a,c). A request to the ground join with the quantified
premise receives `Outside_fragment`. An empty list of named proofs
cannot refute the existential.

Keep both readings available through explicit operations. The future
named operation must never make Edge transitive, invent a middle name
or infer a negative answer from a missing proof. The
[finite rule contract](finite-rules.md) specifies admission and feedback.
[Step 22.3](../PLAN.md#phase-22--determine-what-actually-needs-a-rule)
compares support for a rule body with reasoning across alternatives.

## Reproduce the checks

```bash
opam exec -- dune runtest test/test_rule_boundary.exe --force
```

The [test](../test/test_rule_boundary.ml) replays the answers.
On two vertices a shortest nonempty path is a direct edge or a
two-edge return, so the independent check covers all 64 graph and
endpoint combinations without a recursive rule evaluator. See the
[recorded measurements and refusals](../LOG.md#step-221).
