# Step 44.2 · Publication costs

Freeze before measurements. Follow [40.1](README.md) on one Linux host
with locked release builds. Fixed tree c40967762ce6521812d541b01451adf4bebf254a,
parent 8840a32b0d9b90b804232886551670e9ebd253c9. Require identical bin and lib sources.
Use temporary exports. No random sampling. Keep the candidate private
unless it passes the comparison. No change to the solver, public limits,
programs, schemas, concurrency or worker policy.

## Hypothesis

Runtime_json.to_string allocates and copies a normalized string for
each field and asks Yojson for a fresh buffer and string per scalar.
Try writing straight into the private reply buffer using the locked
Yojson encoder for valid UTF-8 when the worst case fits. Preserve the
checked fallback for malformed input and tight budgets. Never emit a
prefix to a channel. Keep the final immutable reply, LF handling and
parent publication exactly where they are.

Expect lower allocation and wall time for serialization of tiny parse
and large compile results. Expect a smaller effect once preparation,
search, pipes or startup dominate. Human and solver-only controls should
not benefit. Attribute only the measured stages. Leave build flags
alone unless a comparison identifies a build-specific cost. A large
launch fraction alone does not identify a compiler or linker problem.

## Checks and scope

Use a four-byte proposition, a 512-statement source with Unicode and
escaped comments, a real signed search, malformed input and adversarial
serialization values. Include a long single string and a refusal after
escaping. Check scalar and nested encodings including invalid UTF-8 keys
and values, quotes, backslashes, controls and numbers against independent
expectations and the reference at exact and adjacent sizes. Exercise
the actual 32 MiB cap including an attempted override, followed by a
good reply. Include engine request byte and depth limits, blank lines,
partial EOF, malformed lines, supervised success and classified stops.
Check worker cancellation, absence of partial publication, recovery,
REPL edits, both output modes, explicit flush before EOF, blocked readers
and subsequent requests. Compare exact stdout, stderr and exits before
interpretation. Reuse the native operation, CLI, command, embedding and
LSP suites and 40.1 frozen, pin, process and work controls. Reject on
drift. No assumption of atomic pipe writes after acceptance.

## Measures

Use a private native client built from the same command modules with
only their entry points omitted. Separate engine dispatch and reply
construction from serialization. Measure command check output and REPL
lines on a loaded source, with the command's own staging slot. Include
a small signed search to price computation separately. Record time,
CPU, allocation, collections, post-collection live words and high-water
RSS, bytes and result identity. Measure independent fresh launches,
whole CLI calls, persistent engine and REPL throughput and transport
of already serialized replies through a real pipe. Record paired
process times, CPU and memory separately. Throughput is the reciprocal
of batch mean wall time. Slow reader checks are functional observations
with a deliberate delay, outside all speed decisions. Record work and
proof bytes where defined. Reserve no credit for reduced proof, work or
answer content. Freeze the exact batches and case sequence in the
collector before starting timing.

Use the 40.1 resources (12 s and 768 MiB per measured child, 600 s per
build invocation or native suite, 900 s overall). Stop on failure,
retain observations. Warm each timed repeated operation. Use two
series of nine alternating fresh pairs starting in opposite orders,
fixed vs parent for calibration then parent vs trial. Apply the shared
eighth-deviation rule with 5% floor and 10% noise ceiling. Require
confirmed wall and allocation gains on tiny and large serializers in
both series, no adverse signal anywhere, and resolved timing and memory
controls for the tiny and large serializer and the persistent JSON
workloads. No second selection or tuning on this run. Treat noisy
comparisons as inconclusive. Reprofile any retained integration before
acceptance. No timing test in CI. Record rejected experiments.

## RSS preflight clarification before paired collection

For an empty engine, growing the Python driver by retaining byte arrays
gave identical driver and child wait4 peaks of 26,104, 58,732 and
124,140 KiB. That includes the pre-exec process image. Reject this
method. Running the same command under the installed GNU time yielded
6,880, 6,908 and 6,876 KiB with driver peaks of 24,244, 57,116 and
122,652 KiB. Use the executable's own Linux VmHWM for native and
persistent samples. For short-lived commands repeat the exact command
under /usr/bin/time -f %M outside the latency timer and require identical
output. CPU for real peers covers the whole original child including
startup and shutdown. The private client measures CPU inside the batch.
Use boundary.py for fixed batches and order. Trigger each repeated pipe
reply in lockstep. On the separate paused checks, reduce pipe capacity
to 4 KiB, wait for readability, withhold reads for 75 ms and require
queued bytes, a reply larger than the pipe and a clean next exchange.
No change to hypotheses or thresholds.
