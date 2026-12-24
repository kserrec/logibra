# Phase 31 program test review

## Scope

Started at `82c7914`. Read the three program test modules, command
dispatch and status changes, file reader changes, and all Phase 31
command tests closely. Traced the four operations through the runtime,
evidence checks, terminal escaping, and human and JSON output. Checked
the examples, Dune dependencies and [contract](program-tests.md).
Sampled the shared runtime, proof checker and other command paths.
The underlying calculi, unrelated commands and generated graph were
outside this review.

The [project rules](../CLAUDE.md#engineering-principles) say “Tests
protect concrete threats” and “User mistakes, resource limits, and
internal defects are different result classes.” A runner can display
the right verdict and still fail those requirements.

## Two confirmed defects

1. **Malformed snapshot rows looked like changed results.** The reader
   checked for the six keys but accepted a null name, an array as a
   query or an object in place of a proof string. The runner then
   evaluated the suite and returned exit 1. A bad last row now stops
   the run before the first assertion. It reports the saved file and
   location, omits the line and exits 2. A string containing a corrupt
   proof still fails comparison with `invalid_evidence` and exit 1.
2. **Whitespace could stand in for a label.** OCaml's `String.trim`
   left a vertical tab, nonbreaking space or ideographic space in
   place, allowing an apparently blank test name. The same check
   accepted blank keys and unchecked names. All three now recognize
   TFL whitespace, preserving the spelling of every nonblank name.

Both affected the completed Phase 31 contract. Neither changed
inference. The reader shares validation for names, work allowances,
refusals and answer sets. Snapshots must contain the fields that a
suite may leave at their defaults. The renderer constructs the actual
answer once and uses the same value for comparison and display.
Recording and reporting share the inclusive byte check.

## Independent comparisons

For each of three named individuals, generated all four combinations
of positive and negative membership in A. The resulting 64 programs
each ran 16 questions and checks. The installed runner matched
`logibra-engine` on the observation and reported work for all 1,024
cases, both directly and after recording and replay. These included
320 signed questions, 320 named support checks, 320 enumerations and
64 consistency checks. The enumerations produced 64 complete scans,
127 partial scans and 129 work refusals. Another 64 questions required
a different method.

Both commands share the runtime. A separate permanent test derives
the expected results directly from the four choices of signs for
each of two names. Its 96 checks distinguish local support from
inconsistency of the entire program.

Compared stdout, stderr and status before and after the output
refactor on 174 invocations. All matched. Across both example suites
143 snapshot runs covered the following outcomes.

| Outcome | Runs |
|---|---:|
| Changed case name, method, query, allowance or order | 65 |
| Invalid, absent or unexpected proof | 25 |
| Changed answer, coverage or bindings | 17 |
| Proof belonging to another request | 12 |
| Incompatible proof schema | 12 |
| Malformed header version or row count | 6 |
| Changed source text | 2 |
| Unmodified or reordered object keys | 4 |

## Tests of the tests

In an isolated copy, changed one behavior at a time, restored it
and reran the unmodified behavior after each trial. The original
seven groups caught 10 of 28 changes. All seven had real checks.
The missing cases were narrow enough to let the following errors
pass unnoticed.

| Error introduced | Missed before |
|---|---:|
| Accept a refusal in place of an answer, the reverse, or the wrong input label | 3 |
| Ignore a saved name, method or work allowance | 3 |
| Allow one more byte of snapshot or case display | 2 |
| Relax the name, case count, line count or nesting limit by one | 4 |
| Allow zero work or one extra unit per case or suite | 3 |
| Allow an extra checked or unchecked name | 2 |
| Print a terminal control sequence in a label | 1 |

The original groups caught a missing binding, changed coverage,
reordered unchecked names, substituted proof, unchecked proof bytes,
changed source or query, leaked input line, self-confirming assertion
and output from a failed recording. No tests were removed.

All 14 revised groups passed with the code restored. They caught
the 28 changes on retest, including a one-byte relaxation in the
shared output check. They also caught all six additional changes.
Those omitted JSON from the display cost, allowed blank names,
skipped the type of a saved name, proof or answer, or changed
conflicting support to neither sign.

## Limits and privacy

Checked one below, at and one above the file and recording byte
limits, suite and snapshot line counts, case count, UTF-8 name
length, JSON nesting, both binding counts, both per-case work
endpoints and the aggregate allowance. A structurally invalid array
at depth eight gave a syntax error. Depth nine gave a resource error.
The complete snapshot included its last newline at 1,048,576 bytes.
The next byte left standard output empty.

Measured the sum of human case lines and serialized JSON case objects
using a long quoted name repeated in the unchecked suffix. Totals of
8,388,607 and 8,388,608 bytes produced complete comparison reports.
One more byte produced only a resource error. The permanent tests
pin the shared arithmetic, count the last newline and check that
oversized reports include the cost of both representations.

A separate installed check tested which error wins. With 34 cases
and structurally valid saved rows the display limit stopped the run
on suite line 34. Changing only the final snapshot query to an array
produced a syntax error on snapshot line 35 instead. A bad last row
therefore takes precedence even over an earlier display failure.
Source review confirmed that the complete snapshot is read before
the first operation runs.

Pipes without a writer and directories were refused as both suites and
snapshots. Control characters in labels remained visible escapes in
human output. Machine output preserved the label. The malformed UTF-8
checks kept locations without revealing the input line. The snapshot
itself contains the full source and must be handled accordingly.
No additional security defect was confirmed in the reviewed paths.
The [documented filesystem limitation](../SECURITY.md#accepted-and-unreachable-risks)
and Phase 33 work on cancellation remain separate.

## Verification

Three baseline runs on OCaml 4.14.5 gave the following results.

| Suite | Checks per run | Seconds |
|---|---:|---|
| File command | 59 | 4.16, 3.63, 3.84 |
| Engine | 203 | 2.86, 2.67, 2.63 |
| Source file | 12 | 0.04, 0.04, 0.04 |
| Evidence | 79 | 1.05, 1.07, 1.03 |

Three consecutive runs of the revised suites also passed. The 66
command groups took 10.07, 9.83 and 10.03 seconds. The 203 engine
checks took 3.76, 3.34 and 3.69 seconds. The 12 file groups took
0.05 seconds each run and the 79 evidence checks took 1.64, 1.45
and 1.44 seconds. The command tests now construct reports up to
the display limit. The timings include other load on the machine.

Installed into a temporary prefix. The installed reader recording
matched the checked-in bytes and a separate OCaml consumer passed.
The installed directory had both expected commands and no test
fixtures, snapshots, translation tools or generated graph.

The forced full Dune run with two workers passed in 292.71 seconds,
including all 66 command groups and the 16 fixed safety checks.
Fresh independent review found no blocking issue. The review did
not change any inference result, so the long inference-only gates
were outside this pass.
