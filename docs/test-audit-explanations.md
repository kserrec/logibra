# Phase 30 explanation review

The review starts at `7300c2d`. It checks whether Term Logibra shows
the evidence that justified each answer. The project rules in
[`CLAUDE.md`](../CLAUDE.md) include “Contradictory support cannot be
hidden behind whichever proof the runtime found first” and “English
readings are a display aid, never the authority for a formal result.”

## Scope

Read the request decoder, proof and model rendering, support selection
and Phase 30 tests closely. Traced their calls through the engine and
file command, including session edits, source locations, role order
and the native signed, support and scoped reports. Checked the command
and runtime contracts and example inputs. Sampled the solver and replay
code at these boundaries. The review does not reassess the underlying
decision procedures or the generated knowledge graph.

Three consecutive runs of the original process tests passed on OCaml
4.14.5. The 161 engine checks took 2.45, 2.75 and 2.44 seconds.
The 51 command groups took 4.14, 4.16 and 4.69 seconds. These runs
establish a baseline only. They do not set performance thresholds.

## Two confirmed defects

1. **Selection of a support proof.** Comparing a fact with a differently
   spelled question walked from every argument to its representative.
   That counted matching arguments and shared parts of identity paths.
   In the [two Read facts](explanations.md#which-rule-and-which-parents)
   example the first root scored three, tied with the last and won.
   The last fact needs just one substitution and scores two. The trace
   now counts the connecting paths in the recorded forest for every
   parent and conclusion. It allows both orientations for identity.
   Relations preserve their roles. Proof steps and inference stay intact.
2. **Location of a scoped refusal.** A statement on line three with
   three leading spaces came back as line one, column one of a trimmed
   field. The adapter now translates that field through the original
   statement span. Both scoped methods retain file coordinates. Extra
   premises supplied as JSON still report positions in their own fields.
   Review also found a refusal before field parsing. A declaration
   anywhere in a scoped program produced no span. Its own compiler
   span identifies the offending directive, including a relation that
   contributes no logical premise.

The identity checks used three trees on four names. Each tree covered
256 combinations of written and requested ordered pairs and 16 identity
questions. All 816 comparisons matched the connecting paths or selected
root. A first implementation repeatedly walked the same paths and
exhausted the display budget at 160 links. Reusing paths for a single
request passed chains through 1,024 links. A 256-link case runs in the
suite alongside both signs, inverse notation, symmetric identities and
a rule parent below a common ancestor. The location tests cover Unicode,
comments, indentation, supplied input, edits and reload.

An additional comparison against the installed engine covered 3,072
traces. The inputs used the same three trees, every combination of
four names at written and requested relation positions, both signs,
direct facts and rule conclusions. Both commands retained all 9,216
selected steps exactly as recorded by native support. All 11,520
displayed identity links matched the original endpoint names, their
representative and the cited premise. This was a review experiment.
The permanent tests keep a smaller selection of these cases.

## Checking that the tests detect wrong evidence

Each row changes one thing in an isolated build of the process adapter.
The focused engine tests ran against each change and again after restoring
the original source. The command suite was run separately. Its existing
partial-result test already checked the number of unchecked names.
Three additional changes suggested by independent review tested the
two identity orientations and the description of the opposed compound.
For those rows the baseline includes the first set of test improvements.

| Deliberate change | Before the corresponding check | Revised engine tests |
|---|---|---|
| Set every scoped proof parent to zero | Passed | Failed |
| Drop the fact from a literal clash | Passed | Failed |
| Count each identity link twice | Passed | Failed |
| Rename the bound rule variable | Passed | Failed |
| Empty the unchecked suffix | Passed | Failed |
| Pair the wrong arguments of a reversed identity in two separate groups | Passed | Failed |
| Reverse the correct pairing for a direct identity in two separate groups | Passed | Failed |
| Replace the contradicted compound with the single word Staff | Passed | Failed |
| Reverse the directed edge endpoints | Failed | Failed |
| Remove the signed proof | Failed | Failed |
| Use the countermodel for both possibilities | Failed | Failed |
| Shift each name's assigned point by one | Failed | Failed |

The original assertions caught genuine errors but missed part of each
record. For example, a root with parent zero and the right total number
of children did not guarantee that any child cited its real parent.
The revised checks walk the native proof tree against the flat record
and compare every split, parent and clash location. For the opposed
compound in the reader example, they also check that the description
preserves Reader and the complement of Staff. The other checks
compare variable names, proof sizes and the ordered unchecked keys and
source positions. No test was deleted.

## Timing observation

One forced suite run with four Dune workers during the review missed
the [existing comparison deadline](test-audit-evidence.md#legacy-argument-timing).
The `Safe.check` regression took 1.094 CPU seconds against a one-second
bound. It runs before the generated inputs. The test executable links
the logic library without the process adapters changed here.

Without changing that library, the examples or the deadline, the four
fixed cases passed three times in sequence and in three simultaneous
processes. All 24 checks returned the expected work refusal in
0.110–0.612 CPU seconds each. Three reruns using the original seed
51733487 passed the 16 fixed checks and 102,000 generated cases
apiece. The test calls the QCheck runner directly, so a temporary
launcher set its seed before starting the unmodified test module.
The cause of the single timing overrun remains unverified.
The final forced Dune suite passed with two workers in 170.82 seconds,
including all 16 fixed checks with the original one-second limit.
