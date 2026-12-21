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
