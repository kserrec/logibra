# Term Logibra Step 44.4a · Follow-up to the CPU failures

Before profiling, all three unmodified safety runs exceeded one CPU
second in the fixed comparison test. Preserve all three results.
After the [original review schedule](reliability-protocol.md) finishes,
profile the four exact inputs in source order in a separate native
client, three fresh launches, no added worker. Use the same dev build
and logical CPU as the diagnostic. Cap each client at 30 seconds
and 768 MiB. Require the same work refusal. Do not use instrumented
durations for the threshold.

Use a 2 ms process profiling timer, at most 64 stack frames per
delivery. Count each sample once by the nearest named kernel frame.
Separately count the first frame under the donation or introduction
rules in each stack, with other and unknown observations retained.
The [earlier allocation profile](../../LOG.md#step-193) suggests
these rules as candidates. If either appears in more than half the
samples on each of the last two inputs in each launch, prioritize
that path for a later targeted profile. Otherwise keep the attribution
open. OCaml handles signals at safe points. These are clues to active
code, not exact CPU shares or proof that changing one function will
satisfy the limit.
