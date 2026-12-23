# Phase 14 review of relevance

## Scope

I read [the relevance operation](../lib/tfl/relevance.ml), its
[interface](../lib/tfl/relevance.mli), the [profile](relevance.md)
and the [original tests](../test/test_relevance.ml) at `e6a8cd3`.
I traced the shared tokenizer, statement reader, input limits, work
accounting and refusal handling. I skimmed the plan, earlier reviews,
packaging rules and CI configuration. Other calculi, the translation
client and generated graph data were outside the logic review.

I found no incorrect production answer or accepted false proof in
the checks below. I found gaps in what the tests detected. The
[project rules](../CLAUDE.md) say “Tests protect concrete threats”
and “Public operations are total and bounded.” Every addition targets
an observable mistake in an answer, a certificate or a refusal.

## Checking the proof family independently

The [reference implementation](../test/relevance_reference.ml)
starts with a truth table for each signed literal. It builds possible
chains backwards from the final split in either orientation. Only then
does it choose a fact and an individual or a valuation. Every
nonterminal active literal needs a fresh name. With three names, a
chain has at most three splits. The last literal may contradict an
earlier one.

For every generated argument the tests compare the entire collection of proofs,
including multiplicity, the individual, both source positions at each
closure, the flags and all the reasons a proof fails relevance. The
comparison permits different enumeration orders. In the returned order
it checks which proof first establishes relevance and which first uses
each occurrence. The reference shares the public evidence types with
the operation. It does its own denial, sign counting, proof generation
and classification.

| Permanent check | Classes | Statement labels |
|---|---:|---:|
| Zero or one premise, all orders and repetitions | 1,332 | 1,806 |
| Two premises, all orders and repetitions | 46,656 | 74,088 |
| Three to eight premises, seed 1402 | 6,000 | 6,000 |

The generated longer cases run in both premise orders. At every
premise count, the ordinary validity checks enumerate the 255 nonempty
sets of class membership patterns or the eight valuations of the labels.
All generated reports agreed with the proof reference. These checks
cover the [focused proofs](relevance.md#which-proofs-count) defined
for this profile. They do not establish completeness for other
interpretations of relevance.

### Additional probes

* A temporary four-name version used seed 14044 and 5,000 arguments
  per language with three to nine premises. It compared all proofs
  and checked ordinary validity by intersecting the allowed membership
  patterns and checking existence requirements. For valid arguments it
  also compared shorter searches against the full sequence through
  the smaller of 12 proofs and one past the last proof. There were
  51,098 partial and 11,020 complete searches. In 33 partial searches
  the evidence already established relevance. All verdicts and
  occurrence reports agreed.
* In six arguments, two categorical and four labelled, a separate
  driver offered the direct verifier every list of zero to three
  closure pairs over seven source positions, including a nonexistent
  premise. It supplied the corresponding flags and defects. The
  verifier agreed with the reference on all 720,600 candidates.
  It accepted 14 proofs. The other 720,586 failed verification.

## What the tests caught

Each trial changed one condition in a private copy of the analyzer,
compiled against the same interface. I ran the relevance suite, restored
the clean copy and reran it between trials. The original ten groups
caught 23 of 40 changes. They already caught omitted proof alternatives,
pooling different witnesses, reversed closure choices, the wrong first
proof, an off-by-one error at the exact proof count, and several changes
to defects and branch checking. No original group was removed.

One missed change ignored an absent first premise. The classifications
of the two-premise labelled cases jumped from 4,545 relevant arguments
to 14,064 while the original suite passed. Checking ordinary validity
alone could not expose that mistake.

### Changes that passed the original suite

| Deliberate change | What the revised tests exercise |
|---|---|
| Remove the same-origin defect, permit a single premise, or skip the first premise when checking for omissions. | Compare every proof and its complete list of defects, including zero and one premise. |
| Drop the conclusion from usage. | Compare the first use of each premise and the conclusion with the individual proofs. |
| Ignore the report's proof limit during verification. | Reject a limit above 1,024 on a proof and zero on a countermodel. |
| Continue past a contradiction or repeat a signed literal in replay. | Supply two locally correct pairs with a forbidden path between them. Accept a valid alternative absent from the returned prefix. |
| Ignore the direct proof checker's work allowance or let zero reach the work constructor. | Exercise negative, zero and one-unit limits across all three operations. |
| Reject precisely 64 premises or precisely 1,024 proofs. | Replay a 64-step chain and compare the default prefix with a 1,024-proof prefix. |
| Remove the global work ceiling, skip replay during search or ignore name length in opposition checks. | Bound a duplicated chain with a short alternative, a large family of proofs, and symbol comparisons on 60,000-byte names. Check smaller cases after refusals. |
| Mix a class with a label in one pair or allow wild signs. | Try both positions, both languages and both premise and conclusion roles. |

The first revision detected 39 of the 40 changes. The remaining
change let the terminal lookup inspect all facts in place
of the other facts. This adds no eligible closing literal. At the start
the extra literal would have to contradict itself. After the first
split it is already on the live path. The other half of the initial
fact, if present, was on that path from the start. I did not require
a particular number of lookup comparisons to distinguish these two
ways to find the same literal.

### Independent review

A fresh reviewer found gaps in the first revision. Nine additional
changes passed the relevant tests before correction. The three
large generated groups use ordinary names in a single language and
exercise generated proofs. For the targeted syntax and direct replay
trials I also ran the smaller groups separately.

| Additional changes | What now distinguishes them |
|---|---|
| Attach a proof to a countermodel outside the two-premise cases. Replace the assignment by an empty row when there are no premises. | Check every countermodel against the premises and goal. Reject proof alternatives even when the proof list helper would otherwise return an empty list. |
| Detect only adjacent repetitions. Detect contradictions only at the start. | Replay a return to A through B, a later clash with A followed by a spurious split and a nearby legal proof. |
| Let replay use every individual's facts at once. | Try a clash across two individuals in both orders. Move a legal proof to a different existing individual. |
| Admit singulars in class or label positions, a primed label or a nested statement. | Exercise ordinary signs and matching languages, so an unrelated refusal cannot mask the missing check. |

The corrected tests detected each of the nine changes. The underlying
analyzer already rejected the invalid inputs and proofs.

A second reviewer observed that the first loop examples returned to
the starting literal. Two changes still passed the focused tests.
One forgot intervening literals when checking repetition. The other
forgot them when checking for a clash. The final tests walk chains
of one to five splits and attempt to return to each name with each
sign. A fresh name supplies a legal control for each continuation.
Both changes now fail. A third reviewer checked the generated paths,
including the case where the repeated name lies between the first
and last names.

## Resource and packaging checks

The new operation is available through OCaml. Phase 14 added no
command, network, process or file interface. I found no confirmed
security defect in the reviewed paths. A temporary input driver
used seed 14143 for 20,000 cases and added 144 depth, encoding and
size cases. Of these, 125 returned reports that replayed and 20,019
returned structured refusals. None raised or returned an internal
error. The work ceiling counts operations and does not promise a
wall-clock deadline.

Both opam manifests passed lint. All 323 installation entries were
present. The test reference is absent from the package. The Phase 14
history scan found no matches for the sampled key and token patterns.
The workflow still uses read-only contents access and pins actions by
commit. The package, lock and workflow match the Phase 12 review.
This focused review did not repeat the dependency advisory search.

## Verification

Across the revisions the tests caught **50 of 51 deliberate changes**.
The sole survivor was the terminal lookup described above. I reran
the first 49 changes against the focused groups, then both new changes
and the four earlier loop and closure changes after the last correction.

On OCaml 4.14.5 the original ten relevance groups passed twice in
1.024 and 0.996 seconds. The final 18 groups ran in 7.323 seconds
on their own and in 7.583 and 8.113 seconds during the two runs of
26 related suites. Both runs passed all 251 groups. The tests run
offline with a fixed seed. The full development suite passed with
`dune test --force` on OCaml 4.14.4. After the last correction
`dune test` reran the changed suite and passed. The public
implementation, its interface and dependencies are unchanged.
Search and direct replay remain separate so that each can check
the other.
