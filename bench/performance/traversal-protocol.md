# Step 44.1 · Source traversal protocol

Frozen before probes or timings. Linux, locked release settings from 40.1.
The fixed control is c40967762ce6521812d541b01451adf4bebf254a.
The second control is 7fae2a5d14877681212153094891234032a343c3.
Require identical lib and bin inputs across those trees. No seed or sampling.
Keep all compiler sources intact outside disposable counting builds.

## Prediction and scope

The 42.3 one-document cache can save compilation. It still calls Editor.inspect.
Predict at least two input lengths of UTF-8 decoding per warm inspection on
both a 48 KiB comment and a similarly sized non-BMP document. If confirmed,
try a per-request index of byte, LSP line and UTF-16 column every 128 scalars
on successful inspections of at least 1,024 bytes. Bound storage by source
bytes and the existing admission limit. No cross-request state. Predict lower
allocation and wall time there. Small documents stay on the dense path.
Expect repeated decoding of lines during safety checks and parsing even
when no cursor is requested. Trace that separately. Changing compiler inputs
would change the project fingerprint and is outside this experiment.

Measure warm hover and definition including late and early targets, tiny
and Unicode documents, the 1,023/1,024/1,025-byte neighborhood, a long
single line, many statements and a 1 MiB admitted document. Controls include
compile with diagnostics, malformed syntax with ordered errors, refused
size and invalid UTF-8, changed and stable formatting, completion and
valid / invalid / repaired full replacements. Verify the formatter's second
pass, independently predicted UTF-16 ranges, LF, CRLF and lone CR, combining
marks, surrogate interiors, overshoot and end positions. Compare direct
position maps and cursors including checkpoint edges. Compare exact process
bytes on real framed requests covering edits and recovery. Run source-file,
program, notation, formatter and stdio editor suites, plus 40.1 process,
project fingerprint and frozen replay checks. Any discrepancy blocks use.
No inference or proof generation in editor workloads. Logical work and
proof size are inapplicable.

## Measurement and decision

Use separate untimed counters on both implementations. Report byte visits
by site, with nested line processing, decoded array scans and UTF-8 reads
separate. These count logical traversals, never hardware traffic. Compare
outputs to uninstrumented copies. Exclude JSON transport and setup from
timing. Warm each child, major collect, then measure fixed batches with
the monotonic clock, CPU, allocated bytes, collections, peak process RSS
and post-collection live heap. Keep the inputs and one response live.
Do not hold a batch of replies. Check output stability outside the timer.
Freeze exact fixtures and batches in traversal_cases.py before collecting.
Use 40.1 limits (12 seconds and 768 MiB per child, 600 seconds per build,
15 minutes overall). Stop on failure and retain partial rows.

For every case run two series with opposite starting orders, alternating
nine fresh pairs each of fixed vs parent (calibration), then parent vs trial.
Apply the 40.1 rule with study.calibration and ground_report.decision.
Require confirmed wall and allocation gains on both long comment targets,
no adverse signal on wall, CPU, allocated bytes, peak RSS or live words on
any case, and no unresolved small inspection or memory control. Mark noise
above 10% inconclusive. Permit one predeclared fourfold batch repeat on
noisy timing controls only, retaining the initial observations. Never use a
repeat to erase a regression. An unsuccessful candidate remains private.
Reprofile a retained integration against the same controls. Keep raw pairs,
execution order, environment, counts, expected outputs or digests and the
decision reproducible. No timing assertions in CI or extrapolation to IDE
latency, unrelated programs or other machines.
