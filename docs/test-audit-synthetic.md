# Phase 15 review of synthetic TFL

## Scope

The review covered Term Logibra from `3d41af8` through `018df08`.
I read the [implementation](../lib/tfl/synthetic.ml), [interface](../lib/tfl/synthetic.mli),
[tests](../test/test_synthetic.ml) and [contract](synthetic-tfl.md)
in full. I traced the shared lexer, relation labels, input limits,
modal ordering, source positions and work accounting. I checked the
changes in the test registration, plan, log, README and architecture
notes and skimmed the earlier reviews and CI workflow. Generated graph
data and unrelated calculi were outside the logic review.

The [project rules](../CLAUDE.md) say “Tests protect concrete threats”
and “Public operations are total and bounded.” The review found two
problems in the new reader and gaps in the tests for proof checking.

## Corrections

1. A relation head ending in `₁₁₃` could receive a verified proof.
   For example, `-A+(G₁₁₃+B+C)`, `+D+A` and `-B+E` proved
   `+D+(G₁₁₃+E+C)`. The core role decoder keeps any suffix that fails
   to describe a permutation as part of the name. The synthetic reader
   rejected only recognized permutations. It now checks the entire
   head with [the shared base check](../lib/tfl/ground_terms.ml).
   For all eight profiles the tests try quoted and bare heads on
   either side of the inference and on both at once. Ordinary class
   names may still end in subscripts. Interior digits remain legal.
2. The reader used the same refusal for an unfinished expression
   and an unsupported construction. It recorded a range only after
   success. It now retains the current token, including an empty
   range at end of input. For example, `-S+` gives a syntax error
   at offset 3, `-S+@` gives a lexical error on the character at 3,
   and `-S+P*` identifies the singular term at offsets 3 through 5
   (exclusive) as outside the profile. Tests exercise premises and
   goals, Unicode, line breaks and both kinds of parenthesis.

## Independent checks

A separate reviewer evaluated 500 counted modal cases across three
worlds and four individuals. The comparison used the reachable counts
of individual membership patterns, covering the effect of all 2³⁶
interpretations per case. All 140 proofs held. There were 340
counterexamples and 20 cases without a proof or a counterexample at
that size.

A second check varied the three premise roles, modal placement, object
diamond and quantities across 720 relational cases. All 216 proofs
replayed. The check treated the object block as a predicate and
required inclusion in the conclusion's block only at worlds licensed by
the substitution. This abstraction checks the transfer across worlds.
The permanent tests also evaluate concrete ordered tuples. Neither
finite check establishes unrestricted completeness.

## Checking the tests

I changed one condition at a time in a temporary copy of
`synthetic.ml`, compiled with its public interface, ran the synthetic
suite and restored the copy. Clean runs bracketed the trials.
The original 14 groups caught 17 of 44 deliberate changes. The checks
for arithmetic, world choice, exception scope and evidence tampering
already caught mistakes in those areas. They left several specific
failures unseen.

| What could pass the original tests | What the revised tests check |
|---|---|
| Prove an unrelated conclusion, use a negative minor or count a particular major as a universal | Change one name, sign or quantity while leaving the arithmetic intact. Try both orders. |
| Alter a count on the first object, substitute an unrelated class, use an identity inclusion, or assign one premise to two roles | Check each alteration separately. Supply a second copy of the inclusion to show when the two roles become legal. |
| Cite the subject of premise 3 where its predicate closes the branch | Check each pair of positions against the worked example. |
| Accept a proof for respelled input, match only literal repetitions or accept a different report with the same outcome | Check direct replay against changed sources. Use a normalized repetition. Alter the work total, proof and flags separately. |
| Verify only the first proof found | Give the verifier another legal assignment of the roles. Require the deterministic report to retain the first assignment. |
| Move the 64-premise boundary, ignore the compilation budget, allow a larger budget than the ceiling or miss expansion on printing | Exercise both sides of each boundary. Check recovery and exhaustion on an unsuccessful search. |
| Drop error positions or rename an intermediate profile | Compare the input occurrence, span, offsets and source line, and check each public profile name. |

The first rerun caught 47 of 48 changes, including four new trials on
the reader. The remaining change removed the strength comparison on
the object inclusion. There is no distinguishing input in this
fragment. Only a plain inclusion used for a boxed conclusion could
violate the comparison. Denying the box selects a fresh world, where
the independent world check already disallows a plain inclusion.

### Follow-up review

A fresh reviewer compared 212,320 inputs including quoted and bare
heads with one to four trailing subscript digits. All 178,008
previously admitted inputs that became refusals had such a suffix.
The 8,040 retained successes preserved their canonical text and spans.

That review also found two classification gaps. A misplaced `[]` was
split into brackets and `□` at the same position was treated as an
unknown character. The reader now recognizes both as a single
operator even when rejecting them. An extra object sign in
`+S+(G+B+C+)` used to trigger a refusal before checking whether the
object existed. The reader now checks the rest of an atomic object
list before reporting that it is too long. The tests also distinguish
`A₁` from `A` after an experiment dropping the subscript escaped the
initial regression test.

## Input and installation checks

A temporary driver compared `018df08` with the corrected reader on
40,000 inputs across all eight profiles (seed 15015). It varied
premises and goals using random bytes and edits to signed statements,
operators, quoted names, counts and ordered relations. All 4,684
retained reports were identical, replayed and preserved the claims
when read back from canonical text. Of 35,316 refusals, 888 previously
produced reports, all with a trailing subscript on the relation head.
The failure class changed on 5,475 previously refused inputs. No input
produced an internal error.

Both opam manifests passed lint. The install target contained all
329 listed files, including the synthetic interface. The tests stay
outside the installed library. The changes add no dependency, file or
network operation, command or workflow permission.

## Final verification

The revised suite caught 50 of 51 changes, including all three from
follow-up review. Only the redundant strength check described above
remained undetected. A further independent review passed 3,600 checks
of aliases, object lists, names, round trips and subscript-sensitive
proofs. Separate probes included 32,762 extra objects, incomplete
lists, and counts extending to the 65,536-byte limit. The expected
refusals and a subsequent ordinary derivation all succeeded.

On OCaml 4.14.5 the original 14 groups ran twice in 1.276 and 1.139
seconds. All 19 final groups passed in 3.419 and 4.104 seconds during
two runs of the 27 related suites, with other checks running
concurrently. Both runs passed all 270 groups. The example compiled
against the install tree and returned `Ok true` for both checks.
The forced development suite passed on OCaml 4.14.4, and the
incremental run after follow-up review reran the synthetic suite and
passed.
