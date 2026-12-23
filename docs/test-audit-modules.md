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

## Phase 26 follow-up

This review covered the changes from `9527b63` through `1157ab8`
and the repairs below. It traced the module graph, linker, public
operations, descriptor reader, C binding, declaration changes, reading
club and module tests line by line. The review followed calls into
the parser and rule engine and checked the package and CI settings.
It did not re-audit unrelated inference procedures or generated graphs.

### Correctness

- The earlier position repair fixed spans but left parser offsets and
  qualified names in some messages. An extra written `A` could appear
  as `Main.A`. The linker now removes the generated offset and restores
  the original name token. Core punctuation still uses the parser's
  canonical spelling.
- A permutation suffix on a three-place use of a binary relation could
  hide the declaration. The linker now reads roles at the written arity
  before reporting the mismatch and citing the original declaration.
- A malformed byte before or after a newline now receives a zero-width
  lexical error on its own physical line. For valid UTF-8, the first
  newline spans the end of one line and the start of the next.
- A borrowed descriptor previously advanced past the allowance by one
  byte on overflow. A first repair relied on reported file length.
  Independent review found Linux regular files reporting both too few
  and too many bytes. A positional read now distinguishes an exact fit
  from overflow while preserving the cursor. The ordinary disk tests
  include nonzero starting offsets. A procfs check runs where available.
- A failed read after a successful open could lose the import location.
  In an isolated harness I closed the descriptor before reading. The
  original diagnostic named the target with no line. After the repair,
  it pointed to the import at 2:3 and named the target. The permanent
  nested import test exercises the same error routing with a missing
  file. It does not simulate a disk fault.

### Local hardening

The example displayed literal tabs and Unicode line separators in source
records. A newline in a bad path also split a diagnostic. The subprocess
test checks visible escapes on both output streams and a missing default
directory. The example is a checkout tool. The installed commands and
the original source bytes in evidence retain their previous behavior.

With only 600 work units, the loader could still decode an invalid byte
after 4,000 characters. The linker could parse a bad head after the
1,024th condition. Both checks now run during input processing. Tests
separate a late lexical error from an earlier refusal, including a
dependency, several rules sharing one budget and 512 linked fields of
2,048 bytes each. The exact 1 MiB case is accepted.

The trusted root, hard links and mounts remain caller decisions.
Visibility governs names and does not make evidence confidential.
There is no guarantee of a consistent view during concurrent disk
edits. These checks found no incorrect logical verdict. The
[security record](../SECURITY.md#audit-history) covers packaging and
dependencies. A sample of 50 recent commit patches
excluded generated graph files and dotenv variants. No private key
headers or sampled GitHub, AWS or OpenAI key patterns matched. This was
a limited pattern check.

### Refactoring and test audit

The graph now distinguishes visiting and loaded modules explicitly.
Diagnostics are built independently of exception handling. A location
identifies either an original site or a linked field, removing the
duplicate reference to the original location. All 66 focused groups at that
point passed before and after the refactor. The reading club's output
matched after omitting elapsed time, including both work counts, proof
sizes, rule sites and bindings.

The review applied the same “Tests protect concrete threats” and
“Public operations are total and bounded” rules as the initial pass.
Each trial changed one behavior in a separate build, ran the module
suite, restored the original bytes, checked them against the checkout
and reran the suite. Six of 32 changes escaped the first assertions.

| Deliberate change missed on the first run | Added check |
|---|---|
| Skip the identity check on an already loaded dependency | Reach the same normalized file under another name in either visit order |
| Replace every source header path with an empty string | Compare all three ordered headers and their complete source bytes |
| Clear the question's owner | Require the entry identity, query path and exact question text |
| Substitute the supplied tuple list before comparing provenance | Reject removed, changed and repeated indices |
| Remove the question byte guard | Ask and replay at 65,536 bytes and refuse extra valid or malformed input |
| Allow 129 path components | Load a real 128-component file and check the refusal class for an extra component in entries and imports |

The other 26 changes covered content and binding substitutions, replay
work, count and byte guards, cursor movement, file size metadata, terminal
escaping, diagnostic locations and spelling, role arity, cycles, file
count, direct imports, privacy, tuple production, replay equality,
alternative premise numbers and rule sites. Other suites ran without
deliberate faults. No test was removed.

An independent reviewer suggested eight more changes, each of which
passed the first version of the repaired tests. The changes charged
only one work unit per byte, trusted a supplied source path, question
owner or question path, printed raw diagnostic messages, restored
parser offsets in malformed questions or imports, or sent errors to
standard output. The tests now use a file that fits only at the lower
price, edit each evidence field separately, inspect both streams
independently and check both diagnostic messages exactly.
The final tests caught all 40 changes. Each restored run passed all
24 module groups. Another reviewer checked the strengthened assertions.

A direct run from a clean build once failed because the example was
only a dependency of the test action. The build now generates its path
for the test executable. Both entry points passed in a clean build.

### Follow-up verification

On OCaml 4.14.5, the forced Dune suite passed three times with the
repaired implementation and the 23-group module suite. Those runs took
206.22, 201.67 and 172.90 seconds. The frozen JavaScript suite passed
201 tests in 144.72, 158.85 and 143.22 seconds. Runs overlapped other
checks. These times are not performance benchmarks.

After strengthening the tests, the module suite passed under Dune
and the incremental suite passed. Each focused run below passed all
67 groups. Times are wall-clock seconds.

| Suite | Groups | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|---:|
| Modules | 24 | 0.881 | 0.837 | 0.844 |
| Source files | 12 | 0.044 | 0.044 | 0.046 |
| Declarations | 8 | 0.185 | 0.188 | 0.179 |
| Rule syntax | 6 | 0.006 | 0.007 | 0.006 |
| Rule engine | 9 | 0.151 | 0.174 | 0.187 |
| Recursive rules | 8 | 0.240 | 0.289 | 0.258 |

Both the default and install targets built. Outside the checkout,
the staged `tfl`, `logibra-engine` and the separate OCaml consumer
passed their checks. The C binding compiled with warnings treated as
errors. No existing inference procedure changed, so the long oracle
and mass differential runs were outside the scope of this review.
