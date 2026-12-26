# Step 44.2 · Peak memory follow-up

This diagnostic follows the [paired recording](boundary/samples.jsonl).
Keep the rejection and every initial decision. Changes to batching here
cannot qualify the writer or resolve the noisy times.

In the eight-call large render batch the trial collected the major
heap zero times at the median, down from six. In the 256-call signed
render it collected once, down from fourteen. Both peaks rose despite
lower allocation and nearly identical final live words. Test whether the
excess appears only at particular batch lengths and whether the real
engine shows it after more exchanges.

Use the same sources and cold child per batch on the three releases,
with no changes to heap settings, allocations, input, warm-up or final
collection. As before the trial is private. Run three passes rotating
build order. Use 1, 2, 4, 8, 16, 32 large renders or persistent large
engine calls, and 1, 8, 32, 128, 256, 512 signed renders. One warm-up
precedes each batch. Verify the original saved answer digests and
process outputs. Apply the same 768 MiB, 12 second, 600 second build
and 900 second overall limits. No sampling or new timing claims.

Describe the median of three peaks per cell and native GC counts and
live words. Predict similar peaks at one call, higher trial peaks as
collections separate, and final live words within 5%. Check whether
peaks continue increasing at the final doubling. Compare the real
engine with the isolated renderer separately. Changing the number of
calls cannot establish a causal role for garbage collection. No tuning
or timing decision follows from these descriptive observations.
