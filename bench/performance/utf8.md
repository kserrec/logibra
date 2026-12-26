# Step 44.3b · Skipping the copy of valid UTF-8

[Protocol](utf8-protocol.md) · [Builds](utf8/builds.jsonl)
· [Original cases](utf8/primary.jsonl) · [Additional cases](utf8/lengths.jsonl)
· [Engine observations](utf8/heap.jsonl) · [Decisions](utf8/report.json)
· [Checks](../../LOG.md#step-443b)

**Keep the installed JSON writer.** Skipping the normalization copy
cleared both isolated serialization targets. Peak resident memory
rose by about 6% on two large engine requests and 19% on the JSON
REPL. Both exceed the 5% margin in both launch orders. The longer
engine runs narrowed the difference. The original regressions and
unresolved timing controls still exclude integration.

The [private build](utf8_trial.py) inserts one guard at the start
of [Runtime_json.escape_invalid_utf8](../../bin/runtime_json.ml).
A valid string is returned directly. For an invalid string the
original loop still walks the input and emits each bad byte as
`\xNN`. The latter case may scan a long prefix twice. Yojson still
encodes every scalar into a separate string. The complete reply has
the same bounds and publication path. The [44.2 writer](boundary.md)
combined two changes and remains rejected. Neither implementation
entered the release.

## What improved

On this host, the original tiny and large serialization batches
met the wall, CPU and allocation criteria independently. The two
orders each used nine fresh pairs. Wall time below is the median
of the individual trial-to-parent changes in each order. Bytes
are allocated per call, rounded to the nearest byte. The calibrated
wall noise was 9.80% for the tiny case and 7.10% for the large one.

| Serializer | Parent bytes | Trial bytes | Allocation change | Wall change by order |
|---|---:|---:|---:|---:|
| 48-byte parse reply | 3,472 | 2,896 | −16.59% | −46.18% / −40.79% |
| 512 statements | 7,711,880 | 6,293,928 | −18.39% | −39.64% / −39.25% |
| 65,536 tab characters | 1,180,356 | 1,049,172 | −11.11% | −29.59% / −33.43% |

The first-order large-render medians were 6.68 and 4.03 ms. This
interval starts after dispatch. The persistent two-request engine
batch includes compilation, framing and transport, and its wall
control varied by 15.38%, above the 10% ceiling. Batches of four
and eight large engine requests did clear the wall criterion, with
paired reductions of 17.44% / 24.44% and 19.80% / 19.30% respectively.
Short launches, large batches and isolated serialization have different
costs. These measurements do not establish a general application speedup.

## Peak memory and adverse lengths

The table includes every adverse peak decision and selected adjacent
or longer controls. Values are first-order whole-process medians in
KiB and the two paired median changes. A change above the calibrated
margin in either order flags the case. The two signed cases crossed
the threshold in only one order apiece.

| Workload | Calls | Parent | Trial | Change by order |
|---|---:|---:|---:|---:|
| Large serializer | 8 | 13,216 | 12,852 | −2.70% / −2.70% |
| Large serializer | 16 | 13,320 | 13,548 | +1.74% / +1.62% |
| Large serializer | 32 | 13,440 | 14,184 | +5.57% / +5.51% |
| Signed serializer | 256 | 10,308 | 10,792 | +4.73% / +5.02% |
| Signed serializer | 512 | 10,316 | 10,800 | +5.06% / +4.74% |
| Persistent engine | 1 | 12,484 | 12,868 | +3.08% / +3.04% |
| Persistent engine | 2 | 12,956 | 13,716 | +5.93% / +6.01% |
| Persistent engine | 4 | 13,884 | 14,228 | +2.28% / +2.56% |
| Persistent engine | 32 | 14,024 | 14,156 | +0.94% / +1.06% |
| REPL JSON lines | 16 | 16,912 | 20,104 | +18.87% / +18.77% |

At 32 requests the absolute peak still exceeds the two-request peak
for both engines. The parent grew more between these lengths.
Each length starts a fresh process and includes one untimed warm-up.
A gap that shrinks at a longer length cannot undo the shorter-case
result. The REPL received the same loaded source and lines commands
on both sides. The trial's smaller cumulative allocation does not
guarantee lower peak residency.

## Allocation and retained heap in the engine

The [observer](utf8_observer.ml) runs between requests in a
[separate build of the engine loop](utf8_engine.py). One warm-up
precedes the measurement. The window includes input, compilation or
parse, JSON rendering, flush and return. At the end of the batch the
observer records allocation and collection counts, then forces a full
collection and records live words. A further parse must succeed.
These are medians over 18 processes per side in the trial pairs.
Bytes per request include the amortized observer overhead and are
rounded to the nearest byte. Counts cover the entire batch.

| Request | Calls | Bytes per request, parent → trial | Minor collections | Major collections |
|---|---:|---:|---:|---:|
| Tiny parse | 2,048 | 8,016 → 7,440 | 7 → 7 | 0 → 0 |
| Large compile | 2 | 12,889,380 → 11,471,428 | 13 → 11 | 3 → 4 |
| Large compile | 8 | 12,889,329 → 11,471,377 | 50 → 43 | 17 → 14 |
| Large compile | 32 | 12,889,316 → 11,471,364 | 198 → 174 | 64 → 60 |
| Unicode comment | 64 | 267,282 → 248,530 | 7 → 6 | 2 → 2 |
| Late malformed byte | 64 | 211,826 → 209,122 | 5 → 5 | 2 → 2 |

All 648 observations ended at **14,629 live words**. The large engine
requests saved 11.00% of allocation at every length. The malformed
case saved 1.28%, inside the margin. Wall controls for the fresh
valid and malformed cases reached 22.81% and 20.01%, leaving the cost
of a second scan unresolved. The changing collection counts show
that the effect depends on the window. They cannot explain the
ordinary executable's peak or establish a long-run memory bound.

The ordinary persistent clients read Linux `VmHWM` after the batch.
That peak includes startup and warm-up. The native serializer probe
also includes a final collection and a result check before reading
its peak. Short command peaks come from a separate GNU time launch.
The REPL measurement covers its parent process. None of these peaks
sums the simultaneous memory of a process tree.

## Correctness and decision

- The [independent expectations](utf8_cases.py) decode using Python's
  `surrogateescape` and expand each undecodable byte separately.
  [All 526 inputs](utf8_strings.ml) matched on every build in nested
  keys and values, including duplicate keys. Each result fit at the
  exact limit and one byte above it. Each refused a one-byte-short
  limit. All three builds produced the final recovery string.
- The generated 4,104-scalar source line echoed exactly. A final
  invalid byte produced the expected lexical error at offset 4,104,
  column 4,105, with the escaped excerpt. The quoted-name check
  distinguished a genuine U+FFFD from the invalid byte.
- The builds reproduced the [44.2 checks](boundary.md), including
  the 33,554,432-byte ceiling, refusal and recovery, cancellation
  after rendering, the 39,320-unit search and 4,433 bytes of inline
  evidence. All nine paused pipes held 4,096 bytes after at least
  75 ms and delivered the expected frames after the reader resumed.
  These tests cover finite pauses.
- All 1,584 original, 1,224 additional and 648 observer measurements
  are included. Of 179 metric decisions, 37 showed a gain, 69 had
  no confirmed gain, 68 were inconclusive and five flagged a
  regression. The five regressions and 36 unresolved required
  comparisons each preclude integration. No thresholds changed.

## Reproduce

From the repository root, check the saved data and compare the report
byte for byte. The [tests](test_utf8_trial.py) independently pair and
score all 179 metrics. The [reader](utf8_report.py) checks the archive
digest, recorded identities, responses, schedules and measurements.
These consistency checks depend on the collector's account of the
execution. They cannot independently attest to it.

```sh
python3 -IB bench/performance/test_utf8_trial.py
python3 -IB bench/performance/utf8_report.py bench/performance/utf8 | cmp - bench/performance/utf8/report.json
```

A new run requires both Git revisions in the protocol, Linux procfs
and pipe controls, GNU time and a locked OCaml switch with the
project test dependencies. This recording used an i5-8350U, Python
3.12.3, OCaml 4.14.5, Dune 3.25.0 and Yojson 3.0.0. Run the four
stages serially. The temporary directory retains builds and raw data.

```sh
set -e
dir=$(mktemp -d)
opam exec -- python3 -IB bench/performance/utf8_trial.py builds "$dir"
opam exec -- python3 -IB bench/performance/utf8_trial.py primary "$dir"
opam exec -- python3 -IB bench/performance/utf8_engine.py lengths "$dir"
opam exec -- python3 -IB bench/performance/utf8_engine.py heap "$dir"
python3 -IB bench/performance/utf8_report.py "$dir/raw" > "$dir/report.json"
```
