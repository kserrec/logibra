# Step 44.3b · Valid UTF-8 in the existing JSON writer

Freeze before collection. Use Linux, the locked release switch, the
[40.1 rules](README.md) and the unchanged [44.2 cases](boundary-protocol.md).
Reference c40967762ce6521812d541b01451adf4bebf254a.
Parent f957a08e16843241c3df52a3277f6c795170d366. Check that library
and command sources agree. The private trial inserts only
`if String.is_valid_utf_8 text then text else` at the start of
`Runtime_json.escape_invalid_utf8`. The old loop handles malformed
bytes. Keep per-scalar Yojson encoding, bounds, cancellation, complete
publication, build settings, limits and garbage collection unchanged.
No use of the rejected direct-buffer implementation.

## Expectations

* Predict identical output bytes, statuses, framing, work, evidence,
  diagnostics and subsequent replies. Require the 44.2 suite totals,
  frozen, process and project checks, requested vs actual 32 MiB
  ceiling, adjacent limits, escape expansion, worker interruption
  after rendering, recovery and paused-pipe checks. Run all three
  exports. Retain the invalid inputs and compare exact bytes.
* Predict lower allocation for valid strings, with smaller savings
  than 44.2. Test whether tiny and large render wall times also
  improve. A late invalid byte adds a validation pass and may cost
  more. Predict no material peak or retained heap regression. Test
  especially the adverse lengths from the [follow-up](boundary-memory-protocol.md).
  Never infer a leak or a collection mechanism from a peak alone.
* Use Python's UTF-8 codec with surrogateescape and uppercase byte
  literals as an independent oracle. Test both keys and values, duplicate
  keys, controls and quotes, each byte, truncated sequences, overlong
  forms, surrogate encodings, invalid high scalars, valid boundary
  scalars and genuine replacement text. Add 128 random byte sequences
  and 128 valid mixed strings from the first eight big-endian SHA-256
  bytes of ASCII "logibra-utf8-44.3b-" and the full parent. Keep the
  final confirmation seed unused. Require the exact size and one
  byte above to succeed, one byte below to refuse and a valid follow-up.
* Add persistent compile of one statement with a seeded 4,096-scalar
  Unicode comment, and a lexical failure after the same comment with
  an invalid byte near the end. Require independent positions, original
  excerpts, escaped bytes, class and recovery. Exercise a malformed
  quoted name and literal U+FFFD separately.

## Sessions and decisions

Repeat the 22 original cases and batch sizes. Add all 15 distinct
additional lengths of the three 44.2 memory series, keeping the original
three overlapping cells once. Add 64-call batches of both new engine
cases. For every cell run the same two opposite orders of nine fresh
alternating pairs, fixed vs parent and parent vs trial. Reuse the
44.2 timing client, pipe observations and executable peak method.
Hold 4 KiB pipes for 75 ms on the three original large peer cases.
Collect those separately from timing.

For the persistent engine cases also run a separately linked copy
of the real input loop with a probe between requests on all 72
launches per case. Include engine input, computation, serialization,
flush and return to the reader. Measure allocated bytes and collections
after one warm-up through the batch, then live words after a full
collection at the loop boundary. Require all exact replies and a
successful next parse. The ordinary executable supplies timing, CPU
and natural high-water RSS. Never ascribe the observer's collection
schedule to the unmodified executable.

Select one permitted CPU per measurement series by three seconds of
idle observations, as in 44.3a. Keep measurements serial. Limit each
child to 12 seconds and 768 MiB, each build invocation and native suite
to 600 seconds, each of preparation, primary, additional lengths and
engine heap series to 900 seconds. Keep partial output on any failure.
Use the original margin (larger of 5% and the worse eighth of nine
absolute relative control deviations across both orders). Above 10%
is inconclusive. Flag any paired median increase beyond the margin
in either order. For a gain require a reduction beyond it and at least
eight improvements out of nine in each order. Require wall and allocation
gains on both original render targets, no adverse signal anywhere and
resolved timing and memory gates on the original required workloads,
all added lengths and all engine observations. No retiming or tuning.
Stop at a private rejection if any gate fails. A clean result permits
a separate integration and reprofile. No speed assertions in tests.
