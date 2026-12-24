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
check each use the case allowance. The combined human and JSON case
displays have a separate eight MiB limit. Limits on the suite or its
display produce an input error before any result is emitted.
