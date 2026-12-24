# Named rules in Term Logibra

## Acceptance workload

Use a two-edge chain, a declared output relation and three names. Accept a
shared middle and reject an unbound head, a constructed term, absence as
negation, an unknown object, an incompatible premise and a cycle with
a location. Compare the derived pair with ground selection, including
aliases. Check the proof against the exact sources, change a substitution
and remove a parent. Refuse a short work allowance, then retry. Count work,
evidence size, completions, refusals and time separately.

The [finite rule contract](finite-rules.md) and [uncertain facts
example](rule-alternatives.md) govern this explicit OCaml operation.
Program lines, the legacy CLI and the meaning of TFL stay independent.

## Input fields

`Tfl.Rule_syntax.compile program sources` validates a list of records.
Each body is an ordered list of separate strings. The head is one string.
Here is an OCaml example for a program with declared binary Edge and Path.

```ocaml
let join : Tfl.Rule_syntax.source =
  { body = ["±?x+(Edge±?m)"; "±?m+(Edge±?y)"]; head = "±?x+(Path±?y)" }
```

Use ± then a known fixed name or a variable beginning with a question
mark and an ASCII letter, followed by ASCII letters, digits or underscores.
After a plus or minus write a general class, or a parenthesized binary head
with one more ± participant. The core scanner handles quoted names,
whitespace and sign aliases. Role suffixes keep their [meaning](named-relations.md).
A fixed name or variable on the right gives an identity or difference
filter, for example `±?x−?y`. Bind its variables in earlier facts.
Each field has its own Unicode span. Diagnostics identify the one-based
rule and condition or head.

For acyclic admission every output predicate must appear only in
declarations in the input program and receive a single polarity.
Check dependencies between writers and readers in either polarity.
Reject cycles and possible feedback through other TFL constraints.
Check the whole program even if no substitution would succeed.
Limit the rule list to 1,024 fields including heads, 1 MiB combined
and 65,536 bytes per field. Refuse a product or sum too large to count.

## Asking and checking

Use `Tfl.Rule_engine.ask ~source ~rules ~goal ()` with a complete program
string, a list of the records above and a ground TFL question. The result
contains the work charged and an evidence record. Check it with
`Tfl.Rule_engine.verify ~source ~rules ~goal report.evidence`. Both
operations accept `~max_work` up to the usual eight million units.
Queries and all rule symbols must resolve in the original program.

For example, use the join above with this source.

```text
@relation Path 2
±a*+(Edge±b*)
±b*+(Edge±c*)
```

For `±a*+(Path±c*)` the answer is yes. Zero-based assignment 5 binds
x, m and y to a, b and c respectively. The first round checks all 27
assignments against the original program. The next round checks the
added fact and finds no further additions. The goal is evaluated on the
resulting program. A premise conflict stops before the next scan.

Each round records its consistency evidence and one two-sided report
per distinct tested fact. Parent keys refer to that table. An application
also records the one-based rule number, assignment index, substitution
and signed result. Append the additions as ground lines in rule and
assignment order. Keep later witnesses separately. This gives every
generated premise an unambiguous earlier derivation. Replay reconstructs
the exact sources, rechecks the models and refutations and repeats
grounding to detect missing instances, extra heads and incomplete rounds.
It uses no inference search. A refusal withholds the entire answer.

## Positive recursion workload

Run every directed two-name graph against an independent path test,
a four-name diamond with two proofs, a cycle through TFL and opposing
heads that force a separation or a conflict. Expect stable endpoint sets,
one finite derivation per key, and replayable alternative witnesses.
A short work allowance must withhold the answer. Measure the cost of
rechecking every instance before choosing an optimization.

## Reference evaluator

Use `~mode:Recursive` on both `Rule_engine.ask` and `verify` to admit
positive cycles and TFL feedback. The default remains `Acyclic`.
Each scan reads the preceding consistent snapshot, beginning with no
rule outputs. The first producer of each signed key is its derivation.
A later instance giving that key is recorded as an alternative only once.
Its parents may refer to an earlier derivation of the same key. No proof
path is part of a key. With I finite instances and H possible heads,
at most I applications can be recorded, and at most |H| growing scans
and one final scan occur by the [finite bound](finite-rules.md#feedback-and-stopping).
A conflict stops before reading the new batch. No instance can justify
its own first application.

For nonempty graph paths use the two records in the
[executable example](../test/test_rule_recursion.ml). The first copies
edges into Path and the second extends a path by an edge. The empty
graph gives no paths. A return to a source needs a loop or cycle. The
base Edge relation stays independent of Path.

## Incremental evaluation

`~mode:Incremental` has the same logical result as `Recursive`. It groups
mutually dependent rules and visits producer components first. Every
component still reads the same snapshot in a round. Order the enabled
applications by original rule number and assignment before choosing the
first proof. Replay repeats this schedule and checks the reduced tables.

When each output has only one polarity and appears only in declarations
in the base, a model can interpret any **other** output predicate as full
or empty to accommodate all its requirements. Thus new facts can affect
only readers of changed predicates. Wake the entire predicate including
aliases. A failed test on an unwritten predicate stays failed. Otherwise
keep one component and revisit every unresolved instance, including
identity filters. A fired instance never needs to be recorded twice.
Consistency is mandatory in both cases.

Supply a nonblocking `~cancelled` callback to either operation. The
evaluator polls at round and component boundaries, between assignments
and before publication. A single bounded ground decision may finish
before cancellation is observed. An `Incomplete_search` failure identifies
the round and pending components by their one-based rule numbers, or the
final check. No partial answer is published.

## Inspecting a rule plan

Use `Tfl.Rule_engine.plan ~source ~rules ~goal ()` before running a
question. The default mode is `Acyclic`. Supply the same `~mode` as for
`ask`. The planner validates the inputs and computes the initial
schedule without enumerating assignments or drawing conclusions.
It returns a typed record or a diagnostic under the same `~max_work`
ceiling. The separate call has its own budget. A zero allowance
fails before parsing, without a source location.

- `rule_profile` identifies the selected semantics. `replay_strategy`
  is `Indexed_atoms` by default. Use `~indexed:false` for the plan
  corresponding to `ask_reference` and `verify_reference`. These
  traverse source terms directly and preserve the selected rule mode.
- `catalog_size` counts named candidates. `total_assignments` sums
  each rule's possible bindings in one full scan. This count can
  exceed the work budget. A successful plan makes no guarantee that
  evaluation will finish.
- `components` gives the ordered rule groups. Each entry contains the
  compiled `definition`, including its original number, signed patterns,
  relation orientations and variables in binding order. The last
  variable varies fastest. `assignments` gives that rule's product size.
- When `isolated_outputs` is true, `stable_conditions` lists one-based
  positions whose predicates are unaffected by new heads. Otherwise
  the schedule retains a full group. Later rounds can skip work
  according to the [incremental rules](#incremental-evaluation).
- `planning_work` counts preparation and constructing this description.
  The record describes a schedule. It cannot be supplied as evidence
  or used to override the checks made by the evaluator.

See the [four-node example and measurements](database-planning.md#reading-the-plan).
