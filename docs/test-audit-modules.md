# Term Logibra module review

The [engineering rules](../CLAUDE.md) say “Tests protect concrete
threats” and “Public operations are total and bounded.” This review
covers the [module loader and replay interface](../lib/tfl/modules.mli),
the graph, linker, descriptor reader, declaration reader,
[example](../examples/reading_club.ml) and
[module tests](../test/test_modules.ml) added since `9527b63`.

## Review findings

- The original extension test tried to load an absent uppercase file.
  It passed with the extension check removed. The revised test supplies
  a real file, and traversal tests distinguish an invalid path from
  a later file lookup.
- A missing term on a four-character line could refer to position 11
  after name qualification. The combined program could also misidentify
  an imported relation declaration. Diagnostics now use the written
  field's positions and the declaring module's path and line.
- Direct use of the declaration reader could raise on malformed bytes
  or accept an oversized declaration. The public wrapper checks both
  the raw and stripped byte limits. Supplying identical strings to the
  test initially hid removal of either guard. Separate cases now fail
  if either guard disappears.
- Admitting a reversed relation suffix alone says nothing about its
  direction. The query test now checks both directions, the variable
  order and the second proof for the same conclusion.
- Independent review found three more faults the first evidence checks
  could miss. Substituting a file header for the entry rule, widening
  the declared name to the full declaration and skipping the final
  answer check all survived. The revised assertions catch all three.
  The last test borrows Ben's open answer without changing Ada's
  premise records, rules, substitutions or conclusions.

## Independent checks

The reading club's entire rule certificate matched the handwritten
single-file theory. A fresh load from a second directory containing
conflicting filenames reproduced both reports exactly. Editing only
a comment invalidated replay against a new snapshot. The old one still
verified. A subsequent fact changed Ben's answer only after reload.

For each of the 16 directed graphs on two names, the tests compare
all four path questions against direct adjacency or a two-edge walk.
These 64 comparisons exhaust that workload, including both loops.
They do not exhaust larger graphs or arbitrary combinations of rules.
The suite separately covers denied goals, conflicts, aliases, a shared
dependency, lexical and profile refusals, cancellation, limits and retry.

In isolated copies, the final groups caught 17 sampled loader and
diagnostic faults and 12 evidence and evaluation faults. Each run
changed one behavior and restored the baseline before the next.
The sample included file and import limits, aggregate byte and line
caps, profile equality, symlinks, lexical containment, cycles, private
access, invalid bytes, field and declaration positions, proof inputs,
rule application, tuple indices, binding origins and final replay.
Other tests ran without deliberate faults. Independent reviewers
checked the strengthened assertions.

## Local verification

On OCaml 4.14.5 the forced suite passed. A run with all 17 module
groups took 113.08 seconds for the whole suite. Two focused runs of
the six module, file, declaration and rule suites passed all 60 groups
each time. The module executable took 0.20 and 0.22 seconds during
those runs. The final strengthened assertions passed again, including
in the incremental suite. Both opam manifests passed lint. The guide's
OCaml excerpt compiled against the install tree and ran in a separate
directory.
