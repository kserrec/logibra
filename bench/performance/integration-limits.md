# Step 44.3 · Additional memory-limit check

The unchanged Phase 37 drivers apply the 768 MiB address-space ceiling
to the scaling children, cold baseline children and the payment study.
The legacy trials, native policy batches, holdout and explanation
subprocesses specify timeouts but do not set that memory limit.
Keep the first measurements. Supplement those cases by setting the
same per-process limit in the Python driver before starting the study.
Include the warm baseline operations in this follow-up too.

Use the same data, executable images, checks and per-study limits.
Run one series per export for the three original trials and one for
the four affected extended studies on the reviewed export. These
series may overlap. Expect unchanged answer, coverage, work, evidence
and complete-policy statuses. Keep witness choices and timings separate.
Do not use these runs for a speed comparison. Finish all series before
the isolated SQLite control.
