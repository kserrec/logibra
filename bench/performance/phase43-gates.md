# Step 43.11 · Local phase checks

Register before running at `2071ef3e46422fec601557df37210891c905f988`.
Use two clean exports of this integrated parent with the locked
OCaml environment. Keep the original language, public limits,
frozen JavaScript and the existing explicit exceptions. No shipping,
push or CI claim. Exclude graph output and local-only files.

Build the maintained executables once with Dune, three build jobs
and a 600 second build limit. Run the two long checks concurrently
as in [43.4](profiles-gates.md) with 7,200 seconds each. Use the
default oracle seed 20260704 with 20,000 iterations per group,
and mass differential seed 431143. Require seven passing oracle
groups, 18 passing differential groups and no unexplained differences.
Retain sampling, refusal, normalization and exclusion counts. Run
the full Dune suite in the other export with one job and a 3,600
second limit. Record failures and diagnose any CPU threshold before
retrying. Run all offline performance tests and the native selections
with the two strict builds. Get independent review before closing.

The cumulative correctness comparison and fresh holdout use
a separate protocol. The gates may overlap correctness checks.
There is no new optimization or timing decision in this review.
