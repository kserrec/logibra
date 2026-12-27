# Term Logibra · Offline reconstruction of the Northstar study

Step 45.19 starts from `4bfcac6cde3a9a343995ab271319ee35a2187986`.
This is a retrospective consistency check on the [registered study](protocol.md)
and its amendments. There are no new method runs, selections or thresholds.

1. Pin the matrix, protocols, source policies, fixtures, saved draws and
   recording trees, including environments, stopped executions and
   component summaries. Compare both relative names and contents.
   Treat the checked-out pins and verification code as trusted. A digest
   detects a changed archive relative to those pins. It cannot establish
   who collected it or that the original host reported truthful times.
2. Rebuild all 19 component summaries from the existing offline checks
   in a fresh Dune directory. Require byte agreement with the retained
   summaries and their pins. Check the [task matrix](tasks.csv) against
   those results, including split, implementation, unit, expected
   population and version. Depend on the component graders for the
   individual request, transcript and proof checks. Compare the
   reserved cases and timed subsample across stages.
3. Report assignments by the registered unit. Preserve separate counts
   for completed executions, checked conclusions and useful partial
   results. A timed repetition is no new order. One requirement stays
   one requirement regardless of its regression grid. Keep diagnostic
   controls and minimal methods separate from the matched comparison.
   Reapply the existing timing decision and expose all stops.
4. Generate JSON and Markdown without consulting the saved study
   answers. Require identical bytes on regeneration. Test missing,
   duplicate, substituted and stale observations, changed method labels,
   incomplete measurements and inconsistent summaries. A damaged
   archive fails verification. A faithfully recorded failure remains
   data.

Only the installed build toolchain and Python standard library are
needed. Replaying retained observations does not repeat a third-party
execution or reproduce elapsed times. Clean-checkout runs with optional
tools, independent review and any recommendation belong to Step 45.20.
