# Testing Term Logibra programs

Run the [reader suite](../examples/readers.test.jsonl) from a checkout.

```sh
opam exec -- dune exec tfl -- test examples/readers.tfl examples/readers.test.jsonl
```

Each result starts with the suite path and the assertion's physical
line and column. A failure shows the expected and actual observations.
The runner continues after a failed comparison. In scripts use
`--json` to get one record with `test_schema`, `file`, `suite`,
`passed`, `failed` and `tests`. Each test gives its name, method,
location, span, pass flag, mismatch reason, expected and actual
observations and work when available. A completed comparison has
`ok:true`. Exit 0 means all cases passed. Exit 1 with `test-failed`
means at least one assertion failed. Bad input exits 2. An internal
failure exits 4. Neither produces a partial suite report.

For an offline failure example, change Cal's expected `open` to
`yes` in a copy of the reader suite. The result on line 5 is
`wrong_verdict`. The all-readers case still reports Cal as open.

## Assertion contract

A test checks the answer from a specific method on a separately compiled
program. Only the named `.tfl` file supplies facts and declarations.
A suite cannot add facts, rules, names or imports, perform edits, load
other files or reuse an earlier result. Every case sees the same immutable
program. The expected result is compared only after the operation returns.

Use a separate UTF-8 `.jsonl` file with one JSON object per nonblank
line. The first object identifies the format. The remaining objects
are assertions, in execution order.

```jsonl
{"schema":"logibra-tests-1"}
{"name":"Cal is not known to read","method":"signed-ask","query":"±Cal*+Reader","expect":"open"}
{"name":"All three names","method":"signed-find","query":"±?who+Reader","expect":{"coverage":"complete","answers":{"Ada*":"yes","Ben*":"no","Cal*":"open"}}}
```

The [reader suite](../examples/readers.test.jsonl) uses
[these premises](../examples/readers.tfl). The [disputed suite](../examples/disputed.test.jsonl)
uses [two opposing facts](../examples/disputed.tfl). Each case requires
a unique, nonblank string `name`, a `method` and an `expect` value.
The three question methods also require a string `query`. The one
optional field is `max_work`, an integer from 1 to 8,000,000. The
default is 8,000,000. Duplicate and unknown keys, invalid expectations
and an empty suite are input errors. Validate the suite before running
any case. Names compare exactly, including case and Unicode spelling.
A name made entirely of [TFL whitespace](../lib/tfl/notation.ml)
is blank. This includes nonbreaking and ideographic spaces. Whitespace
around other characters stays part of the name.

| Method | What the assertion checks | Expected result |
|---|---|---|
| `signed-ask` | A [signed class question](runtime-api.md#signed-class-operations), including a negative question | `yes`, `no`, `open` or `conflict` |
| `support` | The two independent signs of a [named ground question](support.md) | `supported-only`, `opposed-only`, `both` or `neither` |
| `signed-consistency` | Whether the premises have a model under signed class semantics, with no `query` field | `consistent` or `inconsistent` |
| `signed-find` | [Named enumeration](runtime-api.md#named-query-records), including incomplete searches | An exact result object as below |

`no` requires the contrary to follow. `open` allows both possibilities.
A signed conflict withholds ordinary conclusions. Named support keeps
both derivations when they exist. An assertion of `both` therefore
cannot be satisfied by a signed conflict.

### Answer sets and coverage

`answers` is an object mapping the printed TFL name of **every checked
candidate** to its signed verdict. Object order is immaterial. A missing
or extra name or a different verdict fails. Distinct spellings remain
distinct candidates even when they denote the same object. Use the
canonical TFL spelling including a star, prime or required quotes.

`coverage` is required. Use `complete`, `work_limit` or `ground_size`.
For a partial result supply the nonempty ordered `unchecked` suffix.
For a complete result omit `unchecked` or supply an empty array.
An unchecked name cannot appear in the answers. An optional `consistency`
defaults to `consistent`. Set it to `inconsistent` to check an inconsistent
base, even for an empty catalog. The base, coverage, checked verdicts
and remaining names are separate checks.

### Expected refusals

Any method can expect a refusal in place of a logical result.

```json
{"name":"Outside the signed method","method":"signed-ask","query":"±Ada*+(Read+Book)","expect":{"refusal":"outside_fragment","where":"query"}}
```

Match the exact runtime class and input label. Set `where` to null
for an unlocated failure. Acceptable classes are `lexical`, `syntactic`,
`name_resolution`, `outside_fragment`, `resource_limit` and
`incomplete_search`. A partial enumeration is a result with coverage.
Bad suite syntax, program compilation errors, runner limits, failed
proof checks and internal failures cannot satisfy a refusal assertion.

## Answer and evidence snapshots

Check today's results against the [saved reader example](../examples/readers.snapshot.jsonl).

```sh
opam exec -- dune exec tfl -- test --snapshot examples/readers.snapshot.jsonl examples/readers.tfl examples/readers.test.jsonl
```

To save a new reference, use `test --record` with a **new destination**.
The shell opens and truncates a redirected file before the command runs.
Keep snapshots private. They contain the entire program, including
comments, along with test names, queries, answers and proofs.

```sh
opam exec -- dune exec tfl -- test --record examples/readers.tfl examples/readers.test.jsonl > readers.new.jsonl
```

Recording writes a complete JSON Lines file to standard output only
when every test passes. Failures go to standard error. Review the new
file before replacing an existing reference. Use `--json` with a
comparison to get a machine report. Recording has its own format.

The first record contains `schema` set to `logibra-test-snapshots-1`
and the exact program `source`. Each following record saves the case
in suite order, with its `name`, `method`, `query` (null for consistency),
effective `max_work`, `answer` and `evidence`. Evidence is the canonical
[`logibra-evidence-1` record](evidence.md) encoded as a string. A refusal
has a class and input label in its answer and null evidence.

Comparison runs the live assertions first for each case. When a case
passes, the runner checks the source, case inputs and recorded answer.
Object field order is immaterial. The unchecked names must stay in
order. The runner replays the saved proof against the live request
and compares the proof bytes with the newly checked proof.

| Reported reason | What changed |
|---|---|
| `snapshot_source_changed` | Program text, including comments or line endings |
| `snapshot_case_changed` | Name, method, query, case order or work allowance |
| `snapshot_answer_changed` | The saved observation, including coverage and bindings |
| `evidence_request_changed` | The saved proof belongs to a different request |
| `invalid_evidence` | A required proof is absent, fails verification or accompanies a refusal |
| `incompatible_evidence` | The proof uses a different evidence version |
| `evidence_changed` | The saved proof checks but its bytes differ from the current proof |

A snapshot mismatch exits 1. The report identifies the assertion
and its saved row. JSON adds `snapshot`, `snapshot_schema` and each
test's `snapshot_span`. An unsupported snapshot version, malformed
record structure, wrong row count or exhausted replay limit exits 2.
The runner validates every row before evaluating any case. For example,
a number in place of the evidence string or null is a file error.
A string containing an invalid proof is a failed comparison. Input
diagnostics for suites and snapshots omit the offending line's text.

## Acceptance checks

Run both supplied suites offline. Change Cal's expectation to `yes`
without changing the facts. The answer must remain open. Remove Ben
from an expected set and require an unexpected binding. Remove a name
from the program and require a missing binding. Compare the 20,000-unit
reader scan with a complete expectation and require a coverage failure.
Save answers and their checked [evidence](evidence.md). Change an answer,
alter a proof while keeping the verdict, or substitute a different
program's valid record. Each must fail for its own reason.

This version covers single-file programs and the four host operations
above. It introduces no TFL syntax or inference rule. Project linking,
session scripts and host-supplied rule sets are outside the fixture.

## Limits

Each input must be a regular UTF-8 file of at most one MiB. The suite
allows 10,000 physical lines, 128 cases, 256 bytes per test name,
eight levels of JSON nesting and at most 32,768 entries in each list
of expected or unchecked names. The sum of the case allowances cannot
exceed 128,000,000 units, enough for 16 default cases. Set smaller
limits for larger suites. An operation and its independent evidence
check each use the case allowance, as does replay of a saved proof.
The complete snapshot is limited to one MiB including newlines. The
combined human and JSON case displays have a separate eight MiB limit.
This counts the human text and serialized JSON object for each case
before the renderer joins the rows and adds the summary. Limits on the
suite, snapshot or display produce an input error before any result
is emitted.
