# Step 42.3 · Follow-up on the one-second check

Registered after the [phase suite](project-gates.md) reported
`comparison search used 1.052s CPU` in test_safe on the parent with
both long checks active. The test checks CPU before the result.
Preserve that observation. No changes to library, limits or tests.

Run the unmodified [Phase 41 probe](phase41/costs.ml) from a clean
parent export with the default development profile. The four cases
and 12 repetitions are fixed. Run once alongside long checks and once
after they finish with no other project jobs running. Expect the
argument work refusal every time. Count times at or above one CPU
second, including the third and fourth inputs separately. Cap each
probe at 180 seconds. These are diagnostic observations only. Two
runs on this host cannot establish causality or a latency guarantee.

Recheck the same test executable with the same random seed 390969926
once in isolation. Reissue the maintained suite command without
`--force` after the first pass completes, so Dune also repeats the
failed test under normal scheduling. Keep all outcomes, including
any other failures. Do not draw conclusions about the project
prototype from this separate test.

**Seed clarification before the isolated runs.** The maintained
executable calls `QCheck_base_runner.run_tests` directly. That function
does not parse command-line seed options. The fixed comparison
assertion runs before the randomized tests. Run the same executable
unaltered and log its generated seed. Also run a disposable copy
with `let () = QCheck_base_runner.set_seed 390969926` prepended to
the otherwise identical test source. This sets the runner state for
the subsequent randomized tests. Distinguish these two runs.
