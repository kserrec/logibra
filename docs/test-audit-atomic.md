# Test audit of checked atomic answers

Term Logibra, 2026-12-20, Step 6.9. This review covers answer policy,
the atomic runtime and replay, and the two command suites. The
[previous audit](test-audit-2026-12-20.md) covers the wider test tiers.
The [project standard](../CLAUDE.md#engineering-principles) says “Tests
protect concrete threats: a wrong verdict, hidden incompleteness, changed
proof, unsafe input, nondeterministic build, or interface drift. Do not
add coverage filler.” The [semantic standard](../CLAUDE.md#semantic-and-correctness-bar)
adds “New features require their own independent semantics and tests.”

## Findings

The first round found two work limits that could be removed without
failing the focused tests. The review below found additional gaps.
All faults were introduced deliberately in an isolated copy. The
unchanged implementation enforced the limits.

1. In [the verifier](../lib/tfl/atomic_replay.ml), discarding the supplied
   budget and calling `Derive.create_work_budget ()` at entry to `verify`
   passed all nine replay groups. Finding the smallest successful allowance
   and refusing one unit below it still worked because setup alone had
   a cost. This could let an expensive certificate bypass a caller's limit.
   [The added check](../test/test_replay.ml) keeps 100 tautologies fixed.
   Both the empty model and 100 individuals outside A satisfy them.
   Observed costs were 32,221 and 42,521 units. The final test reserves
   headroom for row traversal as described below.
2. In [runtime preparation](../lib/tfl/runtime.ml), replacing
   `256 + (6 * String.length origin.text)` with
   `0 * String.length origin.text` passed all eight runtime groups. It
   allowed a large echoed premise to escape the output reservation.
   [The new pair](../test/test_ask.ml) keeps the syntax tree fixed, adds
   60,000 spaces within a statement and requires the compact input alone
   to fit a 50,000-unit allowance.

After the two additions both changes failed their target suite.
Every experiment changed one behavior, restored the original file,
checked its hash and reran the passing control before the next change.
No product change or test deletion resulted from this review.

### Independent review and second round

One of ten further mutations failed immediately. In
[the model evaluator](../lib/tfl/atomic.ml), changing `id <= !previous`
to `id < !previous` permits ID zero as well as repeated IDs. Preserving
the zero check isolated a different result. Nine changes survived.

| Surviving change | What now distinguishes the failure |
|---|---|
| Replace the singleton test `<> 1` with `= 0`. | Give a* two distinct individuals that both satisfy its premise. The old example also falsified a premise. |
| Replace `id <= !previous` with `id = 0 \|\| id < !previous`. | Repeat the ID of a general predicate, leaving the singleton counts intact. |
| Raise or lower the allowed number of rows by one. | Supply valid rows exactly at the documented bound, then one over it. |
| Drop either reported-work range check. | Reject zero, negative cost and cost over the ceiling. Accept the ceiling even when the producer spent less. |
| Zero the question-length multiplier in preparation. | Pad the question alone, then the premise alone. Check exhaustion and successful recovery for both search and replay. |
| Give only `Atomic.satisfies` a fresh budget in replay. | A difference of 100 units for row traversal previously sufficed. Allow 9,999 extra units, still short of evaluating 100 premises on 100 individuals. |
| Give only `refutation` a fresh budget. | On identical inconsistent premises, offer a direct clash and a valid clash requiring 16 implications. Only the direct proof fits its minimum measured allowance. |

All nine now fail in the target tests. The two valid proofs took
9,690 and 9,706 units. The test compares the costs without hard-coding
either value. On the final pass the tests caught all 29 faults from
both rounds. All 29 controls passed after restoration. A fresh reader
checked the final test logic and the stated limits.

## Other controls

The other 17 deliberate faults were detected on the first pass.

| Suite | Change made separately for each check |
|---|---|
| [Replay](../test/test_replay.ml) | Ignore premises, goal, vocabulary or denial in the binding check. |
| Replay | Accept an arbitrary live leaf, a missing case, a trailing case, a split with a possible separate individual, or a wrong owner. Skip contradiction detection on the graph before adding local requirements. |
| Replay | Skip premise evaluation, permit a missing singleton, ignore the truth required of a model, or skip the base model. |
| [Engine](../test/test_cli.ml) | Increment every occurrence ID or use the goal span on every occurrence. |
| [Policy](../test/test_answer_policy.ml) | Use the denial for the second check as well as the first. |

Replaying a generated proof alone could miss a shared mistake. The
tests also offer a local refutation whether or not one was produced.
They compare acceptance with direct model enumeration for 256 clause
sets and five witness conditions each. A separate test alters 51 parts
or combinations of parts of the joint proof, including nested cases.
The [command session tests](../test/test_tfl_command.ml) were read and
rerun without injecting faults into that adapter. Their process and
reload checks cover a different boundary from the typed tests.

## Repeated runs

All baseline runs passed. Times below are wall seconds including Dune.

| Suite | Checks before additions | Three runs |
|---|---:|---|
| Policy | 4 | 0.24 / 0.25 / 0.22 |
| Runtime | 8 | 0.97 / 1.28 / 0.95 |
| Replay | 9 | 0.34 / 0.39 / 0.31 |
| Engine | 70 | 2.43 / 2.48 / 2.66 |
| Command | 31 | 2.67 / 2.71 / 2.58 |

The five suites together passed three further times with the first two
added groups (4.0 / 3.4 / 3.4 seconds) and three more with the final
125 checks (4.5 / 3.9 / 4.2 seconds). They need no provider credentials.
The new tests use deterministic inputs and work units. No clock threshold,
real network, extra package or new test tier was added. No flaky, vacuous,
misdirected or redundant test was established in this sample.

The integration runs used the same production code throughout. Before
the test changes and twice after them, all 36 permitted OCaml executables
passed (199.8 / 159.2 / 153.1 seconds) and all 201 JavaScript tests
passed (69.4 / 59.0 / 54.4 seconds). The dotenv test remained excluded.

A separate 50,000-case replay sample (seed 680912) passed three times in
7.8 / 6.8 / 6.6 seconds. Repeating a seed checks stability. Only the
independent enumeration described in the [verification record](../LOG.md#step-69)
checks those sampled verdicts against another semantics. The record also
covers integration runs and the excluded dotenv fixture.
