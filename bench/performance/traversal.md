# Step 44.1 · Source traversal in the editor

[Protocol](traversal-protocol.md) · [Workloads](traversal_cases.py)
· [Raw comparisons](traversal/samples.jsonl) · [Paired results](traversal/report.json)
· [Checks](../../LOG.md#step-441)

**Keep the index experimental.** Both long-document targets cleared
the timing and allocation thresholds. The edit workload failed to
establish a reliable peak memory comparison, an explicit condition for
integration. Keep the installed editor and compiler as they are.

## Results

Each row gives the median trial change relative to the parent in the
two launch orders. Values are paired ratios from the first pass.
Allocation was stable across orders. Negative numbers mean lower costs.

| Operation | Wall time, order 1 | Wall time, order 2 | Allocated bytes |
|---|---:|---:|---:|
| Hover after a 48 KiB ASCII comment | −69.97% | −70.76% | −97.38% |
| Definition after a 48 KiB emoji comment | −61.49% | −59.96% | −88.54% |
| Hover before a long comment | −70.08% | −71.08% | −97.38% |
| Hover at statement 512 | −69.13% | −69.10% | −93.78% |
| Four edits including an invalid version | −18.73% | −16.32% | −27.37% |

The ASCII hover went from roughly 1.98 to 0.60 ms, allocating
about 10,347 bytes instead of 394,579. The Unicode definition went
from 0.67–0.72 to 0.27–0.28 ms and from 100,993 to 11,569 bytes.
Every target pair improved in wall time, CPU and allocation. The
four-edit batch still allocated 1,256,896 bytes. Recompiling the
ASCII input alone took about 5.9 ms in the parent and allocated
894,019 bytes. Compilation alone saw no allocation improvement.

Peak resident memory measures a whole child including setup, warm-up,
the batch and final result check. The two baseline orders for edits
gave a worst calibration deviation of 31.77% at the eighth of nine
pairs, above the 10% ceiling. The trial's median peaks were lower
in both orders, which cannot resolve that control. Post-collection
heap with the input and a response live was five words higher on
both targets and edits, within the 5% floor. A single snapshot cannot establish
long-running memory use.

Across 19 workloads the two orders gave 1,368 initial child measurements.
Thirteen noisy timing controls triggered the fourfold batch repeat
(936 more). Of the original 95 decisions, 27 showed gains, 41 showed
no confirmed gain and 27 were inconclusive. The repeat resolved
three of the latter (wall and CPU at 1,025 bytes and CPU on completion).
Twenty-three timing comparisons and one memory comparison remain
unresolved. No measured increase passed the adverse threshold on a
calibrated control.

In particular, the four-byte hover allocated the same amount. Its
repeat wall medians rose 5.65% and 3.88% with 21.50% control noise.
The tiny Unicode definition rose 5.09% and 2.67% with 23.62% noise.
This cannot rule out a small regression. The per-call cost of the
extra dispatch on the dense path is worth isolating before adoption.
Keep both orders, including the noisy results at exactly 1,024 bytes
and the full 1 MiB cap. Any new comparison should predeclare an
isolated host and an edit memory test that separates compilation,
per-request scratch space and retained documents. Do not generalize
these synthetic results to end-to-end editor latency.

## What was measured

The [40.1 rules](README.md) govern the comparison. As in
[42.3](project.md), preparation and repeated use have different costs.
One correction to the frozen protocol wording is due here. The single
successful-document cache in [tfl_lsp.ml](../../bin/tfl_lsp.ml)
dates to the Phase 35 follow-up `7a9f6ac`. Step 42.3 measured project
preparation. It did not add the cache.

In all three strict builds the editor keys that cache by URI and full
text, up to 65,536 bytes. The timed client calls the private editor
module with an already compiled source for inspections and formatting.
A 1 MiB hover therefore measures only the position and lookup part of
a request that the real server would also have to compile. The edit
batch compiles four successive sources, publishes diagnostics to
memory and requests a hover on each. Completion includes compiling
the surrounding lines when needed. A separate stdio transcript checks
the actual server, without timing the transport. No solver search,
proof generation or billable inference work is involved.

The [trial](traversal_sparse.ml) records byte offset, LSP line and
UTF-16 column in a flat array every 128 code points. It finds the
cursor on the same forward pass and decodes up to 127 more code
points per endpoint. At the public input limit the array has at most
24,579 integer slots (196,632 bytes of payload on this host).
No cross-request storage. The dense path remains for smaller documents,
completion, diagnostics and changed formatting. The trial depends on
successful source validation. It cannot decode arbitrary editor input
with the same assumptions.

## Where the scans go

On 49,159 bytes of ASCII input (a comment, LF and a statement), compilation
alone visited the following byte counts in each observer.

| Location | Bytes | Scope |
|---|---:|---|
| Source_file.validate_utf8 | 49,159 | Input validation |
| Safe line count and split | 98,318 | Two scans |
| Program split | 49,159 | Parsing |
| Source.codepoint_length | 98,316 | Line offsets in the two passes |
| Program.line_code_with_start | 98,316 | Input to the nested decoder, do not add again |
| Notation.decode | 196,648 | Count then decode, including tokenization |

There were no Source.position_at prefix visits in this case. Program
spans use line offsets. Optimizing that prefix search would miss this
work. The compiler inputs participate in the project fingerprint.
Moving the safety check, skipping validation or reusing a parse across
those stages was outside the trial.

The original warm hover decoded 98,318 bytes and walked two full
decoded arrays (another 98,318 source-byte equivalents), then walked
five bytes of the target line. The index read 49,169 bytes including
endpoint lookup. On the 49,174-byte Unicode definition the counts were
98,366 decoded bytes including 18 for the name lookup, 98,348 bytes of
array passes and 21 of line walks. The index read 49,187 plus the same
18 for the lookup. One pass can still scan almost the whole file for
an early cursor. These are logical visits at selected sites. They omit
buffer copies, general lexer and parser work, error text extraction,
constant lookahead and CPU cache effects.

## Correctness and scope of the evidence

- The [independent Python checks](traversal_cases.py) split lines at
  CRLF, lone CR and LF and count UTF-16 units using the host codec.
  All five exports agreed at 7,613 positions and 9,050 cursor inputs
  on 14 strings, including checkpoint boundaries, combining marks,
  surrogate interiors, empty lines, clamping and oversized positions.
  This exercises the index directly even on short strings.
- The real servers matched byte for byte on 124 responses and
  notifications. The stream includes stale versions, errors in source
  order, corrections, hover, definition and unchanged second formatting.
  The native suites also exercise close, reopen, refused edits and
  recovery. Invalid UTF-8 is checked at source admission separately from
  the JSON protocol. These finite checks do not establish equivalence
  on arbitrary documents.
- The strict builds passed the same 53 frozen replays, project
  fingerprint and pinned request, engine stream and CLI checks. Both
  untimed observers include their counter module in the compiler
  identity, correctly refuse the old pin and match each other. Their
  editor outputs still matched the strict controls.

## Reproducing the study

From a checkout containing both commits, on Linux with the locked
switch and the project's test dependencies, use a new output directory.
The first two commands only read the recorded evidence. The third
builds all five exports and collects a fresh comparison. It records
failures in the new directory.

```sh
python3 -IB bench/performance/test_traversal.py
python3 -IB bench/performance/traversal_report.py bench/performance/traversal/samples.jsonl | cmp - bench/performance/traversal/report.json
opam exec -- python3 -IB bench/performance/traversal.py /tmp/logibra-44-1-repeat
```

The [build script](traversal_builds.py) applies the changes in disposable
exports. The [client](traversal_probe.ml) times the inner call with a
monotonic clock and records process CPU, allocation, collections and
memory. The [collector](traversal.py) checks exact outputs before timing
and checks the warm-up and final answer in each child. It does not
compare every timed call. The native notation suite independently
selects and reports its QCheck seed for each build. The benchmark
fixtures themselves are deterministic. The [reader](traversal_report.py)
checks the archived bytes, input digests, build roles, controls, measurements,
pair order and repeat selection. This is a consistency check on the
recording. It cannot independently attest that a process ran.
