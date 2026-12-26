# Step 43.6 · Standalone safety suite

Preflight before collection. The first trace build needed an explicit
integer type for its mutable debit list. The parent safety executable
then reached the 12 s benchmark-child limit. Two isolated reruns at
the same limit reached the random nesting property with no reported
failure. Keep [all three stops](cancel/safe-probes.jsonl). The first
exception identified the executable but its progress was not saved.
The next two include captured progress. They used the maintained
QCheck runner's own seeds.

The standalone suite covers 16 unit checks and six properties with
102,000 generated cases. Give the full safety executable 180 seconds
per build, still with 768 MiB and its original per-input CPU guard.
Require exit 0 and all checks on both releases. Keep this separate
from performance collection. No changes to cases, product code,
measured children, calibration, thresholds or the 900 s archive cap.
