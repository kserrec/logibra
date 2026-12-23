# Phase 16 review of Moss translation

## Scope and criteria

The [engineering rules](../CLAUDE.md) say “Tests protect concrete
threats” and “Public operations are total and bounded.” This review
covers Phase 16 from `bcb20bb` through the final working tree. It
covers the [reader](../lib/tfl/moss.ml), [public operations](../lib/tfl/moss.mli),
[shared obligations](../lib/tfl/binary.ml), [tableau](../lib/tfl/binary_tableau.ml),
[tests](../test/test_moss.ml), [example](../examples/moss.ml) and
[guide](moss.md). Existing inference operations keep their prior
witness order, bounds and policy. No dependency or network operation
was added. Generated graph files were checked for inclusion of the
new implementation and tests. They were outside the logic review.

## Reader and search findings

* A missing term before a comma produced a lexical failure. An
  unknown character after a term produced a syntax failure. The
  punctuation checks and the name reader used different alphabets.
  The reader now recognizes misplaced source operators and uses the
  TFL lexer to check other characters before reporting a syntax error.
  Tests check error classes and code-point positions in multiple slots.
* In Table 6, serving the newest existential first could keep adding
  witnesses ahead of a pending contradiction until the 32-point limit.
  The Moss path serves the oldest first in both search and replay.
  Independent review found a difference in individual numbering for
  two overlaps. Re-reading the TFL must agree on the verdict under
  the same assumptions. Exact numbering is specific to the search.
* The guide's nonempty Table 14 example initially exceeded 8,000,000
  units. An extra arbitrary individual was introduced even when
  the denied goal itself was existential. With that redundant
  obligation removed the denial closed in 234 branches. Only checks
  consisting entirely of universals need the extra existential.
  The tests now cover both domain conventions with and without the
  opposite comparison. All obligations share one vocabulary.
* The procedure can still reach the work limit on simple inclusions.
  One reviewer observed this with `all(A,B)` followed by fifteen
  independent reflexive inclusions and the query `all(A,B)`. Moving
  the matching premise last allowed the contradiction to be reached
  earlier. The [limits](moss.md#limits-and-refusals) describe the
  cost and the distinction between refusal and an open question.

## What the tests detect

The original eleven groups passed twice. In an isolated build, each
deliberate fault was applied separately and removed before rebuilding
and retesting the original code. The original groups caught eleven
of nineteen changes. They missed eight.

| Faults that escaped | New check |
|---|---|
| Skip report replay or accept an incomplete split | Reject an empty child list, altered evidence and a false conflict |
| Skip transitivity on a supplied structure | Reject a three-point chain missing its implied pair even with no premises |
| Remove name, premise or nesting limits or ignore the requested budget | Accept boundary cases, refuse overflows and recover on the next call |
| Change the default witness order | Check ordinary model replay and the numbering of separate witnesses |

The eleven detected changes concerned negative verbs, inverse roles,
source binding, relation suffixes, lexical errors, domain choice,
R† shape, oldest-first service, both orders of joining paths and the
scope of transitivity. The expanded groups caught all nineteen,
then also caught a redundant universe witness and two changes to
diagnostic classification. A final independent review identified
one more distinction. Requiring only a nonempty list of children
instead of every child passed the empty-list test. The revised test
also truncates a real split to a nonempty prefix and caught this
change. Together these experiments exercised 23 individual faults.
The remaining checks were read or run without deliberate changes.

## Independent comparisons

* The committed test enumerates 128 single-clause forms on all
  interpretations of two nouns and one binary relation over zero,
  one and two points. The 33,920 comparisons use direct set
  operations against the re-read target. This checks formula
  translation before imposing transitivity. It does not enumerate
  arbitrary nesting.
* All 512 three-point relations in forward and reverse insertion
  order agreed with an independent matrix closure, including cycles.
* A separate reviewer checked 152 reports against models through two
  points. Eight more cases reached a reduced work limit. Another
  reviewer checked 544 unary S† verdicts and replays in both domain
  conventions with zero or one premise. Two points suffice there
  because at most two existential witnesses are needed.
* A temporary driver with seed 16161 varied bytes, quoted names,
  operators and punctuation across all eleven profiles. Of 44,000
  trials, 2,438 reports replayed and 41,562 requests were refused.
  No internal failure appeared. This is a sample.

## Verification

On OCaml 4.14.5, both final runs of 28 related suites passed all
290 groups in 67.03 and 43.84 seconds. The 20 Moss groups took
0.495 and 0.297 seconds during these runs. They passed twice more
after the strict-prefix test. Both opam manifests passed lint and
all 335 install entries were present. Both domain variants of the
guide's OCaml example compiled and ran against the install tree.
The runnable example produced each of the four answers on the
corresponding inputs. The forced development suite on OCaml 4.14.4
passed, as did the incremental runs after the last changes.
The standalone long inference gates were not repeated for this
opt-in extension. No inherited inference behavior was changed.
