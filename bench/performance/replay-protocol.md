# Term Logibra Step 41.4 · Cost of reading and checking records

Freeze before collecting at `73b6fcbd594b5250a8f4a2aae27e23c5a9589e50`.
This is attribution only. Use [40.1's controls](README.md), Linux,
Python 3.12 and the locked OCaml release switch. No seeds, changes to
inference, new limits, dependencies, candidate optimizations or timing
decisions. Preserve unsuccessful observations. Do not mix in 41.2 or
the rejected 41.3 variant.

## Cases and controls

Build the fixed 39.1 reference and immediate parent independently.
Require identical release inputs, interface, generated codec bytes,
project IDs, process checks and all 53 frozen records. Use two
additional private copies of the parent for stage timing and counts.
Check their real fingerprints and rejection of foreign pins. No hooks
in the shipping code.

Keep the 1,573-byte original and one frozen example for every one of
the 52 operations. Include every [40.1](baseline.jsonl) case, preserving
the path 16 work refusal without evidence. Add conflict 64, 128 and
256 from [41.1](signed.jsonl). Require the same work, bytes, digest,
row order and status. People 64 must stop at 22 rows, conflict 128
at 99, conflict 256 at 50. Cross-replay and re-export in both
directions. For frozen data use the separate trusted fixture as the
request source. For new records use the original generator inputs.
Check the canonical envelope and request ID independently.

- Require valid self-contained replay, equality to an external request
  and rejection of a different valid record under the intended request.
  Include same-operation substitutions. A valid replacement is allowed
  when no request is held. Refuse stale request/proof combinations and
  well-typed false proofs. Reuse the 52 maintained request and proof
  edits. Recompute IDs for edited requests. Alter a source dependency
  on the original and row order or coverage on generated results.
  Check rejection order and recovery. A record that substitutes
  another argument must never satisfy the external check.
- For each record check export and expected-request replay at byte
  length minus one, exact and plus one. Find the first accepted work
  budget on both ordinary builds and test at ±1 on typed and wire
  verification. For frozen records bracket by binary search between
  zero and 8 million under the monotone-budget hypothesis. For large
  regenerated records use the saved scan limit or selection cost.
  Expect capped scans to need their saved allowance and legacy requests
  the full ceiling. Do not use producer telemetry as verifier cost.
- Test the absolute 16 MiB, 1,000,000 visits and 4,096 nesting limits
  on both sides and at equality. Extend the [maintained boundary
  examples](../../test/test_evidence.ml) for nodes and depth. A
  traversable wrong proof is invalid. Over-limit input should give
  a specific refusal before semantic comparison. Check zero work,
  mismatched request and stale identifier against malformed or
  over-limit proofs, and a successful recovery. Run the native
  evidence tests and relevant signed and support controls.

## Measurement

For each valid record run three fresh samples per build, reversing
launch order between samples. Warm each operation first. Batch 16
calls per frozen case and one for generated cases. Measure typed
check, export and expected-request replay separately. Hold the checked
result and record across a full collection for live words. Record
allocation, CPU, elapsed time, collection counts and process peak.
Use the two ordinary builds for medians and ranges. Flag median
allocation or peak increases over 5% for inspection, with no speed
claims from three samples.

Measure three private profiles using the same stages. Separate
generated request and proof readers, external request encoding and
equality, identity hashing, semantic verification, generated writers
and final buffer copy. Measure full-result equality inside verification
as a subset. Retain residuals. Count at the concrete sites in a
separate diagnostic build. Count completed top-level reconstructions
that compare an entire result, independent external comparisons,
selected internal signed searches, source replays and support closure,
typed visits, maximum nesting, token substrings, list reversal and
output bytes. Do not equate these events with all solver work, deep
copies, memory or elapsed time. Require traversal agreement across
typed inspection, export and decoding and no semantic work at export.
Check the generated codec and every returned record against ordinary
builds.

Predict semantic verification accounts for more than half of median
replay CPU on path 8 and people 32/64, with final equality a minority.
Expect proof decoding to take a larger replay share on conflict 128
than on people 64. Test those predictions using median per-process
shares. Report exceptions and tiny-case noise. Cap children at 12 s
and 768 MiB virtual memory, builds at 600 s per invocation and data
collection at 900 s after setup. No competing timed runs.
