# Term Logibra ground-key experiment protocol

Step 40.2 inherits the [matrix](README.md), [review controls](review-protocol.md)
and [timing rule](review.md#timing-decisions). Run once on the locked
native Linux switch, with no CPU or machine changes. Use only temporary
exports. Keep the installed and historical sources unchanged. Retain
failed checks and incomplete measurements. No retiming to select a win.

## Candidate and predictions

Compare the fixed `c40967762ce6521812d541b01451adf4bebf254a` release
inputs to the parent `bd0e174a7be0c6a6c3e7475959dea35a542e5ca3`
and check they are identical. Change only `Support.instantiate` in a
disposable export of the parent. Retain the exact render charge. Skip
printing a discarded key only when the printer is known to succeed.
Use the existing weight as a conservative upper bound on printed bytes.
Require correct arity, sufficient remaining work and valid UTF-8.
Call the original renderer on every uncertainty. No change to assignment
enumeration, work limits, public functions or evidence.

Expect zero discarded renders for the short graph fixtures, unchanged
visits and refusal at path 16. Path 8 should save about half of the
11.68 MB solve allocation and somewhat less of the full allocation.
Predict lower elapsed time for path 8. Expect no benefit on signed
scans. No prediction of greater capacity.

## Correctness before measurements

- Compare the public inferred Support signature and the direct
  instantiation operation against grounding followed by the original
  render. Compare complete keys, exceptions, failure locations and
  remaining budget. Exercise both signs and role orders, fixed and
  variable slots, identity, classes, edges, aliases, quoted and Unicode
  data, invalid UTF-8 and arity, missing assignments and long inputs.
  Include exact and adjacent work and printed-byte limits, and both
  sides of the conservative bound. Check that a deliberately omitted
  charge, UTF-8 check and bound each fail this comparison in isolation.
- Require rejection under strict v1 for a changed compiler stamp.
  In the explicit private comparison require the separately predicted
  stamp and project ID and check both approval directions. Any additional
  byte, result, diagnostic, work or evidence difference rejects the idea.
  Reuse the frozen and cross-replay checks and the full eight-case grid.
  Run the repository suite on the disposable prototype. No deployment.
- Count renders, visits and parents in separately instrumented native
  copies and check their output against the uninstrumented builds. Keep
  all counters out of timed builds.

## Measurements and decision

Use the existing caps of 768 MiB and 12 seconds per measured child,
600 seconds per build and 900 seconds per comparison after setup.
Run the original nine-pair grid in both initial orders. Keep those
samples for allocation, retention, peak RSS, work, adverse effects
and exploratory latency. Do not use their ungrouped times to certify
a speedup. Check both series for adverse changes. Investigate a median
increase above 5% in physical memory or allocation before retaining a
prototype. Regard uncalibrated, inconsistent or noisy timings as open.

For a timing decision use only path 8, six calls, the exact four-pair
blocks of the [review](review-protocol.md#path-8-follow-up-after-the-batch-comparison)
and two orders of nine blocks each. Interleave a same-source control
with a candidate comparison, alternating which block comes first.
Use a common reference and separately built control and candidate.
Include solve and full pipeline wall, CPU and allocation. Use the
larger eighth absolute relative deviation of the two control series,
a 5% floor and a 10% ceiling. Over the ceiling is inconclusive.
A gain must beat the margin in the paired median with at least eight
of nine blocks lower in **each** order. A slowdown beyond the margin
in either order requires investigation. No claim from a zero denominator.

Keep the private prototype as an engineering lead only with exact
logical agreement, a qualifying reduction in path-8 allocation or
elapsed time and no unresolved material regression. Document a negative
or inconclusive decision too. Even a qualifying gain cannot pass a
strict comparison with a changed project ID. The results measure this
workload and host only.
