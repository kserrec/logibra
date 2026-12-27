# Term Logibra · Step 44.4d local verification protocol

Freeze before execution. A and B use the identical executable from
`51e45c25c1274c8443bb2b97e082bcd30cc0ca86`. C is the integrated
`fcdbdfc71dd35d83cab57080c182373105597370`. Use locked OCaml 4.14.5
on this host. Preserve the accurate compiler IDs and approval rule
from [44.4c](adoption.md), the earlier results and all public limits.
Reuse that exact commit's long gates. No production edits or promotion.

## Distribution and behavior

Use the [44.4 distribution checks](confirmation_install.py) to package
C twice from Git. Expect identical archives and six identical packaged
executables between those two copies. Use a disposable installation
prefix for the external OCaml consumer. Run the maintained installation
guide through `release/check.sh` in a temporary host home with recorded
comparisons and in the existing offline Ubuntu image when available.
Never pull an image. Check project fingerprints independently in both
builds, require rejection of the other approval and compare proof
bytes. Require the packaged command to accept the approved proof and
reject both the old pin and the wrong request. No update to saved pins.

Reproduce the [application checks](confirmation_review.py) between A
and C. Require the historical client outputs, 254 native cases and
536 edit histories, including checked requests and costs in logical
work. Compare the actual bytes before recording digests. Exclude only
machine-dependent measurement fields from historical comparisons.
Preserve the previously recorded partial and refused cases. Use
600 seconds per build or distribution check, 1,800 seconds for the
applications and the existing child budgets. No timing inference
from these correctness controls.

## Safety and timing

Before pinning, run the unchanged development safety and resource
executables on C three times each, serially with 180 seconds per run.
Retain all exits and diagnostics. Then use the [single CPU and sibling
selection](short_search.py). No other test or build during timing.
Measure all eight Step 40.1 cases in release mode, in the original
order with batches 32 at size 2, four at 4 and one at larger sizes.
Check the exact earlier outcomes and cross-replay each available
record in both directions with request substitution and low work
controls. Compare per-call CPU and allocation for the warmed full
pipeline, or solve for a refusal. Also report whole child elapsed
and peak residence. These include setup and untimed checks.

Run the [four development arguments](short-search-protocol.md)
in a fresh process per quartet. Repeat under ambient load, a worker
on the same logical CPU, and one on the other hardware thread of the
same core. Rotate which condition goes first each group. Record
exact work refusal, per-input CPU and allocated bytes, elapsed per
quartet, peak residence and host counters. Count every CPU reading
at or above one second. Expect zero on C. Keep the failures in
[44.4a](reliability.md) regardless of the result.

For each case or condition rotate ABC, BCA, CAB for nine groups and
repeat with reversed launches. Apply the [margin and eight-of-nine
rule](README.md) separately to each order using B/A noise and C/A
change. Require confirmation in both orders, retain adverse signals
even in one order and do not infer equivalence from noise. Predict
lower CPU and allocation for searches 3 and 4 and complete graph
queries of at least four nodes. Expect no material change for signed
catalogs. Report small cases, refusals, process elapsed and peak
residence as diagnostics. No extrapolation to other loads or hardware.

Cap measured children at 768 MiB, 30 seconds per quartet, 12 seconds
per graph or catalog child, and 900 seconds per order for each study.
Retain partial recordings on failure. No timing gates in CI.
