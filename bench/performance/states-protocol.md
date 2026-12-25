# Step 43.3 · Remembering repeated successor lookups

Freeze before measurement against 39.1 and parent
`bee45bf6c1672e9f3af4a53dbcf396e175cdd8c0`. Apply the
[40.1 protocol](README.md) and preserve [43.1](regions.md) and
[43.2](lazy.md). No change to the installed or public solver, compiler
identity scheme, verifier trust boundary, work or limits. No random draws.

## Hypothesis

The search already expands each state at most once. At tight width six
it formed 15,616 successors, 15,373 of them duplicates. Automatic
checking formed another 15,616 successors. Try memoizing successful
membership and its exact cost separately for each index. A successful
insertion can rebalance the ordered set and change a future comparison
count. Invalidate all saved costs on every insertion. Verification must
first read the supplied proof, build its own index and recompute the
digits. No shared state across calls, obligations, search or verification.

Use at most 256 direct slots, only with at least 16 digit sums and up
to 16 coordinates. Require full vector equality and the same index
generation. Use the original arithmetic and the original index on a
miss. Preserve the original sorted closure, first witness, path and
charge, including on a short allowance. Keep a separate forced
single-bucket build. Expect more hits checking a fixed proof than
inserting into the evolving search tree, lower allocation on tight
six and possible regressions at the threshold or on short searches.
Reject an expanded frontier, changed proof or changed resource outcome.

## Controls

* Build the fixed release, parent, candidate, forced collision variant
  and counter variant in fresh exports under the lock. Check all 53
  frozen records, executable and project controls, identities and old
  approvals. Keep changed compiler IDs private even if results agree.
* Rerun all 50 questions from 43.1 with their exact work, proof,
  cross-replay, damage, verification and refusal controls. Recheck
  the Python population and closure oracles. Run the maintained
  numerical, model, rule, exact count, comparison, share and evidence
  suites on parent and candidate, including the collision path.
* Add exception limits two and three per credential at widths three
  through six. Set the query bound one below the sum. Expect open
  where affordable. Empty satisfies the query. Disjoint exceptions
  saturate the sum, so any counterexample must use every allowance
  and cannot share an exception. Check the reconstructed model and
  bit path, including cases with the cache enabled. Keep refusals.
* In a separate observer compare ordered transition streams in bypass,
  ordinary and forced-collision modes. Count new states, expansions,
  lookups, hits, collisions, invalidations, retained bytes and peak
  queue. Separate automatic verification from search. Check search
  and verification charges immediately before, at and after cached
  operations at tight width six. Include stale entries, unfinished
  lookups, recovery, damaged closures and wrong requests. Check that
  a damaged proof is rejected even after a successful ask and replay.

## Timing

Use the uninstrumented releases with the 43.1 client and warm-up.
Collect checked ask, separate verify, evidence check, export, replay,
CPU, allocation, live words, peak resident memory and process duration.
Compare fixed to parent for calibration and parent to candidate, two
orders of nine alternating pairs each. Keep refusals separate.

| Question | Batch |
|---|---:|
| bound-1 | 64 |
| parity | 32 |
| repeat-128 | 4 |
| width-12 | 4 |
| tight-width-3 | 32 |
| tight-width-4 | 16 |
| tight-width-5 | 8 |
| tight-width-6 | 6 |
| tight-width-8 | 4 |
| width four with three exceptions each, query eleven | 16 |

Primary target is tight six, checked ask wall and allocation together.
Use ground_report.decision per metric with a 5% floor, a 10% noise
veto and eight favorable pairs per order. Require both gains, no
material regressions and full compatibility. No acceptance from
isolated checker timings. No pooled ratios, retuning or timing tests
in CI. Limit builds to 600 seconds per invocation, measured children
to 12 seconds and 768 MiB, recordings to 900 seconds each. Preserve
failed recordings and negative findings.
