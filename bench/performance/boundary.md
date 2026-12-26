# Step 44.2 · Rendering and delivering answers

[Protocol](boundary-protocol.md) · [Cases](boundary_cases.py)
· [Raw pairs](boundary/samples.jsonl) · [Results](boundary/report.json)
· [Peak memory follow-up](boundary-memory-protocol.md)
· [Checks](../../LOG.md#step-442)

**Keep the current JSON writer.** Writing into the private reply
buffer saved substantial allocation. Peak resident memory increased
in four comparisons, including the actual engine. Reference timing
variation also prevented a reliable speed decision. The trial passed
the sampled byte, work, proof, identity, interruption and recovery
checks. It stays in the benchmark area.

## Initial paired run

The [40.1 rules](README.md) apply separately to each workload and
metric. Each change below is the paired median trial difference
from the parent in the two opposite launch orders. Allocation changes
agreed across orders. Negative numbers mean lower costs.

| Stage | Allocated bytes per call, parent → trial | Allocation change | Peak RSS change, order 1 / 2 |
|---|---:|---:|---:|
| Serialize the 48-byte parse result | 3,472 → 1,024 | −70.51% | −0.04% / −0.04% |
| Serialize 512 statements | 7,711,880 → 1,442,032 | −81.30% | +23.65% / +24.21% |
| Serialize the signed search | 384,560.5 → 62,000.5 | −83.88% | +43.28% / +43.05% |
| Encode 65,536 tab characters | 1,180,356 → 655,724 | −44.45% | −11.72% / −11.89% |
| Refuse an escaped value one byte over budget | 98,905 → 99,017 | +0.11% | −0.04% / +0.08% |
| Stage a JSON file check | 13,749,288 → 6,604,432 | −51.97% | +5.15% / +4.97% |
| Stage REPL lines as JSON | 1,155,488 → 678,896 | −41.25% | −2.70% / −2.10% |

The real engine's large reply also raised peak RSS by 5.46% and
5.40% (12,956 KiB to 13,680 and 13,660 KiB at the respective
medians). The staged JSON file check crossed the 5% threshold
in one order only, enough to flag it. Dispatch, search and the
two staged human controls allocated the same amount. Of 90 metric
decisions, seven qualified as gains, 35 had no confirmed gain,
four warranted investigation and 44 were inconclusive. All 1,584
child measurements are included.

### Launch, rendering and throughput

Every timing calibration exceeded the 10% ceiling. The tiny and large
serializer wall controls reached 33.60% and 27.49%. The following
ranges span the two order medians on this Linux i5-8350U host. Treat
them as observed costs only.

| Operation | Parent | Trial |
|---|---:|---:|
| Start engine and exit on EOF | 5.82–5.88 ms | 5.25–6.11 ms |
| Start CLI and print help | 5.79–6.43 ms | 5.06–6.37 ms |
| Fresh JSON check through exit | 31.65–35.93 ms | 27.51–28.08 ms |
| Prepare large compile result | 8.22–9.02 ms | 8.43–11.92 ms |
| Serialize large result | 9.07–9.66 ms | 4.15–4.38 ms |
| Deliver pre-encoded large frame | 0.144–0.182 ms | 0.165–0.170 ms |
| Persistent tiny parse | 25,745–27,490/s | 28,136–30,072/s |
| Persistent compile, 220,698-byte frame | 43.0–44.4/s | 59.9–62.7/s |
| REPL lines, JSON | 351–364/s | 471–495/s |
| REPL lines, human | 469–540/s | 438–485/s |

A small persistent parse took tens of microseconds at the parent
medians. Starting the engine for each one would pay milliseconds
before doing much work. Reusing a process already addresses that
expense. These measurements do not implicate a specific build flag,
so no compiler or linker tuning was tried. The large reply makes
serialization worth investigating alongside compilation. The human
control moved in the unfavorable direction in both orders.

## Why allocation alone would mislead

The 8-call large renderer batch in the trial performed a median of
zero major garbage collections during measurement. The parent performed
six. The trial's post-collection heap was two words larger at the
median. On 256 signed renders, major collections fell from 14 to one,
and the final heap differed by one word. Lower cumulative allocation
can coincide with more transient data resident between collections.

A [separate diagnostic](boundary_memory.py) varied batch lengths
without altering collection settings or re-scoring the initial run.
All [162 observations](boundary/memory.jsonl) are retained.
Selected [medians of three](boundary/medians.json) follow. Each cell
is parent → trial. Peak RSS includes the child setup. Native collection
counts cover the batch before the forced final collection.

| Operation | Calls | Peak RSS, KiB | Major collections |
|---|---:|---:|---:|
| Large render | 1 | 11,544 → 11,512 | 0 → 0 |
| Large render | 8 | 13,204 → 16,432 | 6 → 0 |
| Large render | 16 | 13,320 → 21,548 | 11 → 3 |
| Large render | 32 | 13,428 → 21,428 | 20 → 4 |
| Signed render | 1 | 8,408 → 8,144 | 0 → 0 |
| Signed render | 256 | 10,316 → 14,720 | 14 → 1 |
| Signed render | 512 | 10,316 → 16,800 | 29 → 3 |
| Persistent engine | 1 | 12,512 → 12,640 | Unobserved |
| Persistent engine | 16 | 13,976 → 15,384 | Unobserved |
| Persistent engine | 32 | 14,024 → 15,380 | Unobserved |

The one-call peaks were within 5%. By the last doubling, the large
render and persistent engine peaks had leveled off in this sample.
The signed render peak kept rising. Native live medians after collection
differed by at most three words. These observations are consistent
with different collection schedules. They do not establish cause,
a leak or a long-run upper bound. Investigate temporary buffer sizes
and the lifetime of output copies across collections before considering
integration. Measure the actual long-lived engine alongside any new
writer. Keep worker ownership, bounded admission and atomic acceptance.

## What changes inside the trial

The original [encoder](../../bin/runtime_json.ml) builds one private
reply. For each string, including a field name, it allocates a buffer
to sanitize malformed UTF-8 and copies the result. It then asks Yojson
for a new string for each scalar and copies it into the reply. The
[trial](boundary_writer.ml) keeps the same private buffer, validates
UTF-8 and uses Yojson's buffer interface when two quotes and six output
bytes per input byte would fit. Division against the remaining allowance
avoids multiplication overflow. Suspect or tight strings still take
the original exact encoding path. Numbers and other scalars have the
same Yojson encoding and the accumulated length is checked. There is
no shared buffer.

The [engine](../../bin/tfl_cli.ml) publishes a complete string, LF
and flush. The [command and REPL](../../bin/tfl_command.ml) still
choose stdout or stderr, frame their result and stage a supervised
reply for the parent. The experiment keeps the final immutable string
and the command's extra LF copy. Streaming while encoding would change
the result of cancellation or a late output refusal. Blocking after
acceptance is outside the worker deadline, as described in
[operational safety](../../docs/operational-safety.md).

## What the measurements include

- The [native client](boundary_probe.ml) uses copies of both command
  modules without their entry points. Engine dispatch starts with a
  parsed request and includes preparing the answer tree. Rendering
  starts with that tree. The signed search includes compilation
  and evidence construction. It consumed 39,320 work units with
  Ada supported, Ben denied and Cal open. Its three inline evidence
  objects occupy 4,433 compact JSON bytes in total. These are part
  of the reply. No standalone proof export was requested. Other
  workloads have no logical work or proof metric.
- The staged CLI check includes loading the file and constructing
  fields, even for human output. The REPL measurements reuse a loaded
  document. The 74,752-byte file contains 512 identical statements
  with distinct comment lines, including Unicode, quotes and backslashes.
  This stresses fields and escaping with little reasoning.
- The [pipe harness](boundary_peers.py) times a lockstep request and
  exact-length read per operation after warm-up. It checks actual
  bytes outside the batch. Pre-encoded transport measures the engine
  output function and a short trigger, both pipes and the Python client.
  It omits parsing, solving and serialization. These independently timed
  means cannot be subtracted to give an exact cost breakdown.
- Launch measures process creation through exit on engine EOF and
  command help, including Python orchestration. A fresh check adds
  real work. Whole-child CPU for persistent peers includes initial
  setup, warm-up, follow-up and exit. Native timing and allocation
  cover the inner batch. Live words are a post-collection snapshot
  with the callable and one answer still in scope.
- The [protocol](boundary-protocol.md) records why the initial
  wait4 memory method was discarded before pairing. Native probes read
  their own high-water mark. Persistent peers are sampled from Linux
  /proc after the batch and before the final exchange. Short-lived
  commands have a separate untimed run under the already installed
  GNU time with the same response check. This host's 27,160-byte
  executable links only libc. No package was installed or added to
  the release. We did not assess the host utility's advisory status.

## Reply integrity and recovery

The [controls](boundary_cases.py) matched the fixed tree, parent and
trial on stdout, stderr, exit code and framing. Python constructed the
parse reply, all 512 statement records with scalar positions and the
human source listing independently. The private renderer also agreed
with the public engine and command bytes. The native suites checked
the editor and embedding, which share this serializer.

- The scalar exercise uses duplicate keys, control bytes including DEL,
  quotes, backslashes, non-BMP text, truncated and invalid UTF-8, extreme
  integers and floats. The client checks exact and adjacent limits and
  retries after refusal. Python checks the expected encodings, including
  individual hexadecimal escapes for malformed bytes.
- A 512-string payload reached 33,554,432 bytes exactly. A one-byte
  smaller allowance refused it. A one-byte larger payload with an
  oversized caller allowance also failed. A subsequent valid reply
  followed the complete framed result.
- The engine stream covers request sizes of 1,048,576 and 1,048,577
  bytes, depth 64 and 65, a blank, malformed JSON, a rejected timeout,
  supervised success and a final request without LF. The supervised
  REPL showed the prior lines after a refused edit and the new lines
  after a valid edit. The private worker signalled its parent after
  serialization. The candidate result was withheld and the next
  supervised reply succeeded.
- On each export, a 75 ms pause after readability filled the 4,096-byte
  pipe for engine compile, REPL JSON and REPL human output. All nine
  checks recovered the entire reply and completed the follow-up. The
  tests cover a finite delay with a reader that resumes. They make no
  guarantee that a disconnected or stalled reader eventually drains.

## Reproduce

From a checkout with both historical commits, run the recording checks
and compare the reconstructed JSON with the saved report.

```sh
python3 -IB bench/performance/test_boundary.py
python3 -IB bench/performance/boundary_report.py bench/performance/boundary/samples.jsonl | cmp - bench/performance/boundary/report.json
python3 -IB bench/performance/boundary_report.py bench/performance/boundary/memory.jsonl --memory | cmp - bench/performance/boundary/medians.json
```

For a fresh run, use a new output directory on Linux with the locked
OCaml switch, project test dependencies, Python 3.10 or newer, GNU time
and the Linux pipe interfaces. The [build script](boundary_builds.py)
uses disposable Git exports. The [collector](boundary.py) saves raw
observations and stops on failures.

```sh
opam exec -- python3 -IB bench/performance/boundary.py /tmp/logibra-44-2-repeat
opam exec -- python3 -IB bench/performance/boundary_memory.py /tmp/logibra-44-2-repeat/memory.jsonl
```

The [reader](boundary_report.py) checks historical bytes, source
and response digests, compiler and suite controls, trial assignment,
executable per sample, launch order, resource limits, throughput
and completion. These consistency checks cannot certify the claimed
execution independently of the collector.
