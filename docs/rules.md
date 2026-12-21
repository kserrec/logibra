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
