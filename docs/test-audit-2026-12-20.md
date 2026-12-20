# Test audit · 2026-12-20

Baseline [Step 6.5](../LOG.md#step-65), commit `d8e7e25`. The
[project standard](../CLAUDE.md#engineering-principles) says “Tests
protect concrete threats: a wrong verdict, hidden incompleteness, changed
proof, unsafe input, nondeterministic build, or interface drift. Do not
add coverage filler.” The [semantic standard](../CLAUDE.md#semantic-and-correctness-bar)
adds “New features require their own independent semantics and tests.”

## Findings

**Two weak assertions let three observable errors through.** Each failure
below was introduced separately in an isolated build. Neither was observed
in the unmodified product. Both tests still protected other properties.
No test was removed or weakened.

1. **Proof tree on the wire.** In [the runtime encoder](../bin/runtime_json.ml),
   changing the JSON `closed` point to `point + 1` survived all 49 process
   checks. So did setting every nested `split` to 1. Both responses used
   the same serializer. Comparing them and checking only the root could
   accept an impossible proof. Incrementing each owner did fail the old test.
   [The CLI test](../test/test_cli.ml) now follows every assignment of
   the three incompatible witnesses. Each branch must close at the owner
   that receives a second witness. The next witness must have the next
   identifier. Both missed mutations and the owner control now fail.
2. **Location of malformed UTF-8.** In [the file loader](../lib/tfl/source_file.ml),
   advancing the column by the decoded byte width instead of one survived
   all 11 file tests. The existing failure line began with three ASCII
   characters. A multibyte character on the preceding line cannot distinguish
   those counters because a newline resets the column. The
   [file test](../test/test_source_file.ml) now also places a mathematical
   minus and a quoted non-BMP character before the malformed byte on the
   same line. It requires column 6, the absolute code-point offset, a
   zero-width span and the original line. The mutation now fails there.

Both extensions reuse existing fixtures and test executables. They add
one small file load and a traversal of the already returned JSON tree.
After Step 6.6a the two revised executables passed together three times
(52 CLI and 11 file checks, 2.5, 2.1 and 2.1 seconds). Repeating all
three missed mutations and the owner control against that revision
produced four expected failures and four successful restorations.
The [earlier interface and timing decisions](../PLAN-ARCHIVE.md) remain
in effect. No new suite, dependency or production change is needed.

## What the sample caught

For each experiment, run only the named executable via forced Dune
`runtest`, restore the original file, verify the source hashes and rerun
the executable. All 20 restorations passed. The table includes three
spot checks selected with seed 6512 from nine small suites. The last
column names the test executable without the `test_` prefix.

| Deliberate change | Result before strengthening | Suite |
|---|---|---|
| Add one to every serialized owner | Caught | cli |
| Add one to every closing point | Missed, now caught | cli |
| Reuse root number for nested splits | Missed, now caught | cli |
| Close a coupled point without trying owners | Caught | joint |
| Renew the work limit for each query direction | Caught | joint |
| Keep introducing witnesses after a universal object | Caught | relational |
| Construct a denial for a quantified miss | Caught | program |
| Permit the same retry when premises also have levels | Caught | runtime |
| Label negative support with the question | Caught | runtime |
| Turn verification unknown into invalid | Caught | verify |
| Count bytes before malformed UTF-8 | Missed, now caught | source_file |
| Keep the old program after a successful reload | Caught | tfl_command |
| Fail to escape U+202E | Caught | tfl_command |
| Cap each HTTP chunk separately | Caught | llm_client |
| Reject an exactly full cache entry | Caught | llm_client |
| Echo a raw response in a parse failure | Caught | llm_client |
| Count flagged correct translations as caught errors | Caught | backcheck |
| Scan comments inside a quoted name | Caught | program |
| Retain double negation in the canonical form | Caught | infer |
| Accept confidence values through 2 | Caught | schema |

The sampled tests are meaningful but the exercise cannot establish that
every assertion detects every regression. The other permitted suites were run and
reviewed for scope and results without deliberately breaking their paths.
No proven vacuous, wrong-target, redundant or intermittent test surfaced.
No product defect was established by the mutations. The separate
[description defect](../LOG.md#step-66) came from comparing public operations.

## Repeatability

The same OCaml 4.14.5 build passed all 33 permitted executables three
times. Durations are wall seconds, including command overhead, with
long checks running concurrently. The build took 10.18 seconds.
The three sequential totals were 392.95, 346.15 and 349.84 seconds.
`test_env` was excluded because it creates and reads dotenv fixtures.
The counts distinguish individual tests from property groups. Each
safety run included 102,000 generated inputs. Each ordinary oracle run
used 1,000 iterations per suite.

| Executable | Passed per run | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|---:|
| `test_tfl` | 2 groups | 5.72 | 4.73 | 4.68 |
| `test_notation` | 68 + 2 groups | 4.45 | 3.94 | 3.74 |
| `test_infer` | 17 | 0.21 | 0.22 | 0.20 |
| `test_decide` | 27 | 0.25 | 0.21 | 0.20 |
| `test_atomic_reference` | 14 | 0.28 | 0.24 | 0.24 |
| `test_joint` | 5 | 0.79 | 0.57 | 0.54 |
| `test_relational` | 32 | 27.22 | 22.21 | 23.09 |
| `test_program` | 26 | 1.80 | 1.57 | 1.59 |
| `test_runtime` | 23 | 8.89 | 8.03 | 7.77 |
| `test_conformance` | 26 | 4.00 | 3.04 | 3.02 |
| `test_differential` | 18 groups | 155.88 | 129.98 | 133.39 |
| `test_semantics` | 9 + 4 groups | 6.17 | 5.19 | 5.14 |
| `test_numerical` | 14 | 0.23 | 0.21 | 0.23 |
| `test_readings` | 21 | 0.22 | 0.21 | 0.19 |
| `test_render` | 13 | 0.23 | 0.21 | 0.21 |
| `test_oracle` | 7 suites | 124.53 | 111.97 | 113.49 |
| `paper_cases` | 62 | 3.59 | 3.55 | 3.59 |
| `test_safe` | 14 + 6 groups | 20.59 | 20.92 | 21.48 |
| `test_verify` | 29 | 2.91 | 2.93 | 2.70 |
| `test_verify_cases` | 37 | 2.36 | 2.56 | 2.40 |
| `test_llm_client` | 72 | 0.28 | 0.29 | 0.31 |
| `test_schema` | 26 | 0.25 | 0.25 | 0.27 |
| `test_prompts` | 24 | 0.29 | 0.25 | 0.26 |
| `test_translator` | 12 | 0.28 | 0.25 | 0.29 |
| `test_fidelity_set` | 29 | 0.27 | 0.27 | 0.26 |
| `test_score` | 22 | 6.07 | 6.14 | 5.99 |
| `test_cfr` | 4 | 0.22 | 0.22 | 0.23 |
| `test_backcheck` | 17 | 0.24 | 0.29 | 0.29 |
| `test_anaphora` | 18 | 9.95 | 10.77 | 9.20 |
| `test_real_text_audit` | 9 | 0.22 | 0.25 | 0.24 |
| `test_cli` | 49 | 2.29 | 2.43 | 2.45 |
| `test_source_file` | 11 | 0.24 | 0.26 | 0.26 |
| `test_tfl_command` | 27 | 2.03 | 1.99 | 1.90 |

| Separate tier | Passed in each run | Wall seconds |
|---|---|---|
| OCaml model comparison at 20,000 iterations | 7 suites | 2,321.5 / 2,161.6 |
| OCaml and frozen JavaScript comparison | 18 groups, 884,000 inputs | 1,107.2 / 904.5 / 892.9 |
| Frozen JavaScript unit tests | 201 | 85.4 / 85.4 / 84.2 |
| Frozen JavaScript model comparison at 20,000 iterations | 6 suites | 7,502 / 5,946 |
| Temporary installation outside checkout | 6 smoke checks | 0.016 / 0.017 / 0.020 |

See the [verification record](../LOG.md#step-65) for seeds and exact,
sampled and refused cases. Model comparisons are the most expensive
tier. They ran in full. The command and JSON boundary tests exercise
real processes. The command delimiter check uses five seconds of wall
time and a query check uses two. A loaded scheduler can affect wall
measurements. No failure occurred in the repeated baseline. The earlier
cancellation regression still checks its deterministic budget and CPU
time separately.

The file tests use temporary paths, process controls and descriptor
inspection. The command tests use a temporary working directory.
JavaScript comparisons depend on Node on the executable search path.
HTTP tests use generated bodies and offline responses. No live provider,
paid request or real credential was needed. A temporary Dune prefix
exercised both installed names outside the checkout. The clean opam
dependency installation and hosted CI environment were not recreated.
