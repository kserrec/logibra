# Phase 33 review of supervision and resource limits

## Scope and result

Reviewed the 62 changed files outside the generated graph from
`77c3f31` through `907146e` in Term Logibra. Read the worker, signal,
pipe, input, serialization and command changes and their tests closely.
Traced the shared limits to callers and checked policy, packaging and CI.
For mechanical substitutions the review covered the changed expressions
and relevant callers. The frozen reference and unrelated corpora were
outside this review.

[CLAUDE.md](../CLAUDE.md) says “Public operations are total and bounded”
and “Tests protect concrete threats”. One failure violated the intended
lifetime of a timed operation. A blocked worker could retain its input and
output descriptors indefinitely after its parent died. This was an
availability problem in Step 33.2. The reproduction required losing the
supervisor. It did not establish a way for input alone to kill the parent.

## Worker lifetime and result acceptance

A Linux test process took responsibility for collecting its own orphaned
descendants. It ran `tfl --timeout-ms 240 replay --json`, wrote 262,144
spaces, left the input pipe open and terminated the supervisor. With
SIGTERM, SIGHUP and SIGKILL the child was still asleep and the output
pipe open after another 420 ms. Previously only the parent checked the
deadline. After the change, all three runs reached end of file and the
test process collected the worker with SIGKILL.

[Operation.run](../lib/tfl/operation.ml) now arms a child timer before
the callback. On Linux it also requests termination on parent death and
checks the parent's identity after registration. The portable regression
test stalls the parent during polling and observes the last inherited
writer closing. It starts with SIGALRM blocked and ignored, checks the
caller's signal settings afterwards and fails if the worker inherits
either setting unchanged or loses its timer. A separate test reads the
worker's timer and, on Linux, checks the kernel's parent-death signal
setting through a [test-only binding](../test/worker_signals.c). The
actual parent termination probes ran separately on Linux.

The parent reads a fixed header on its private pipe, bounds the frame,
requires a complete payload, end of file and normal exit, then decodes
and checks cancellation and time again. The same trusted executable is
the only writer. The host must enforce the [execution conditions](operational-safety.md#execution-conditions),
including single-threaded POSIX use and exclusive child ownership.
External effects, slow peers, uninterruptible system calls and total
process memory remain host concerns. No public type, logical rule,
evidence format or dependency changed. The compiler identity includes
the [supervision sources](../lib/tfl/dune). Rebuilding with these changes
therefore produces [new project fingerprints](projects.md).

## Limits and diagnostics

Checked all 52 definitions in [Limits](../lib/tfl/limits.ml) using the
repository tests and separate OCaml probes. A guard admitting a value
only means that particular check allowed it. For example, an admitted
path may still fail to open and accepted-size evidence can be invalid.

- A temporary driver ran 108 checks, one below, at and one above each
  of 36 thresholds. All matched. They covered source and program size,
  lines, entries and nesting, modules, imports, paths, data files, work,
  statement reading and atoms, model regions, modal lines, Moss,
  Relevance and Synthetic limits, binary terms and points, finite slots,
  request depth, editor and history limits, suite depth, report bytes,
  checked and unchecked bindings, evidence bytes, reply and transfer
  bytes. Private modal and suite guards ran in test copies.
- [Resource tests](../test/test_resource_limits.ml) count the conclusion
  in the 1 MiB argument and exercise 1,023 to 1,025 premises. At 16
  statement atoms, changing one byte or visit per row changes the full
  estimate by 65,536. The tests distinguish both 8,388,608 limits.
  Engine and interactive lines were checked at 1 MiB plus or minus one
  byte and at the limit, followed by valid requests. Timeout validation
  includes 0, 1, 2 and 86,399,999 through 86,400,001 ms.
- [Suite declarations](../test/test_tfl_command.ml) cross 128 cases and
  128,000,000 requested work units. For evidence depth 4,096 and node
  count 1,000,000, malformed proofs reached ordinary rejection just
  below and at each limit, then a specific resource failure above it.
  A temporary extension supplied the below-limit cases.
- Saturation seeded one below 400, 300 and 60 reached those thresholds
  with obversion alone. Seeding at or above left the initial count
  intact. These checks are between batches. Binary goals with 2,045
  distinct names reached depth 2,047. A further name stopped at 2,048,
  as did larger inputs. A test copy recorded the visited depth. A second
  copy set the prior visit count for the optional cancellation display.
  A match on visit 499,999 succeeded. Visits 500,000 and later exhausted
  the display allowance before testing a match.
- Assigning 16, 17 or 18 names to two objects gave 65,536, 131,072
  or 262,144 combinations. Only the last exceeded the case limit. The
  internal multiplier was also checked directly at 131,071 through
  131,073, independently of the public 32-point guard. With two names
  in the binding catalog, 61 variables fit and 62 exceeded the integer
  range. Summing rule products admitted 4,611,686,018,427,387,902 and
  the next integer, OCaml's maximum here. Adding two products of
  2 to the power 61 produced a resource refusal before overflow.

## Which tests catch changes

Three unchanged runs of the nine focused suites passed in 30.22, 32.91
and 29.69 seconds. Each included 102,000 generated safety inputs. In an
isolated copy, each trial changed one condition, rebuilt, ran the relevant
test, restored the source and checked the test again. After the additions
the targeted suites detected all 34 selected faults.

| Suite | Changes detected |
| --- | --- |
| [Operation](../test/test_operation.ml) | Reject either valid timeout endpoint, omit the final check, reject the exact frame cap, invert exit status, fill over the header, misclassify cancellation or timeout, remove the timer, keep alarms blocked or keep them ignored |
| Operation after independent review | Move cancellation before decoding, stretch a subsecond timer to one second, drop the Linux parent watch, allow a raised transfer cap, change the cap by one byte in either direction, tolerate trailing data or publish after a failed exit |
| [Command](../test/test_tfl_command.ml) and [engine](../test/test_cli.ml) | Dispatch blank lines, lose the previous interrupt handler, reject exact reply bytes or exact JSON depth |
| [Boundary samples](../test/test_boundary_fuzz.ml) | Reject exact line length or exact program line count |
| [Resource limits](../test/test_resource_limits.ml) | Lower the term cap, confuse substitution diagnostics, admit an extra premise, reject the exact argument total or either exact statement estimate |
| [Evidence](../test/test_evidence.ml) | Admit an extra level, stop a node early or lose the specific diagnostic |

The previous focused tests let blank dispatch, loss of the last
cancellation check, rejection of either timeout endpoint, loss of the
interrupt handler and early line-count rejection pass. A session test
already covered the line count separately. The first timer test also
missed both inherited alarm settings. Each of these faults now fails
its focused test. Moving blank-line handling into the reader makes it
possible to check whether dispatch happens without racing a deadline.
The command test also checks eight consecutive interrupts and recovery
with a caller-installed handler.

Independent review identified six more changes that passed the initial
tests. All six failed after strengthening the checks. A compact array
of small integers expands into full words in the parent. A cancellation
predicate watching allocated bytes distinguishes receipt from decoding.
A private test compiles the supervisor from the production source with
its internal definitions visible. It supplies a valid frame, then varies
trailing bytes and exit status independently. This keeps fake workers
out of the public API.

A second review found two more surviving changes. The large test used
the string size before framing. It now checks complete frames of
67,108,864 and 67,108,865 bytes with the caller requesting the maximum
integer. Raising or lowering the shared cap by one byte fails that test.
Running the oversized case first avoids forking with a large result
already in the parent heap. Peak resident memory reported by GNU time
across three supervision suite runs fell from 269,668 to 142,828 KiB.

The generator now asserts admission as well as recovery for empty lines
and comment lengths. Its 512 source samples yielded 114 acceptances and
398 refusals. Moving the line samples to include the trailing empty line
accounts for the change from 111 acceptances. All 2,080 follow-ups
across the six generators passed. Modules, projects and the general
safety suite ran without targeted mutations. Other assertions outside
the table were read or exercised by the suite. No test was removed.

## Repeated calls and memory

A Linux run before and after the reader refactor sent 7,750 requests
per run. Each long-lived engine handled 3,000 timed parses, 750 forced
timeouts and 250 interrupts. Each long-lived REPL handled 3,000 line
queries, 500 rejected edits and 250 interrupts. Signals alternated
between the parent and its process group while a worker was present.
All 6,000 control replies per run matched the initial replies. The
parent had no children after each control. Both processes had three
open descriptors at every 250-control sample.

The old reader grew a buffer and copied the result. The replacement
allocates the bounded frame once. Parent allocation in bytes was
measured with `Gc.allocated_bytes` for a single returned string, including
the decoded value. These are cumulative allocations within the call.
They exclude the fork's construction and encoding costs.

| Frame bytes | Before | After |
| ---: | ---: | ---: |
| 1,048,576 | 4,199,712 | 2,098,360 |
| 33,554,433 | 201,348,136 | 67,126,112 |
| 67,108,864 | 268,473,472 | 134,251,512 |
| 67,108,865, refused | 134,255,744 | 1,016 |

Small replies showed a tradeoff. In the mixed runs, peak sampled
resident memory changed from 7,180 to 7,168 KiB for the engine and
11,292 to 20,688 KiB for the REPL. Separate runs of 12,000 successful
line queries sampled every 500 reached 11,120 and 20,776 KiB. The new
reader repeatedly returned to 13,628 KiB. These samples cannot establish
a memory bound or rule out slower growth.

## Verification and limits of the review

The two-worker forced suite had one failure in 285.42 seconds. A fixed
comparison took 1.030 CPU seconds against its one-second assertion.
The [previous review](test-audit-indexes.md#existing-comparison-deadline)
recorded the same sensitivity. Five direct repetitions of each of the
four inputs produced the expected work refusal in all 20 calls
(0.132–0.979 CPU seconds). The unchanged safety executable then passed
three times. The cause of the timing variation is unconfirmed. The
assertion and inference budget remain unchanged. A forced run with one
Dune worker passed in 282.34 seconds. After the independent review the
expanded 14-test supervision suite passed three consecutive runs.

The installed OCaml consumer, timed project build, seven-case snapshot
suite and timed engine compilation passed outside the source tree.
All 409 installed files were under `bin`, `lib` or `doc`. Both opam
manifests passed lint. All 74 locked versions matched the switch.
The OCaml advisory database revision matched the prior review. The push
workflow still has read-only contents access and four pinned action
references. Eight ignore checks passed. A pattern scan covered 1,337
added lines in Phase 33 history plus the follow-up diff outside generated
graph files and excluded paths. No sampled credential pattern matched.
This is a limited check. See the [security record](../SECURITY.md#audit-history).
