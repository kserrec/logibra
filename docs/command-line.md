# TFL command-line reference

| Contract metadata | Value |
|---|---|
| Human executable | `tfl` |
| Machine-output schema | `tfl-cli-0.1` |
| Interactive-stream schema | `tfl-repl-0.1` |
| Checked answer schema | `logibra-answer-0.1` |
| Signed class answer schema | `logibra-signed-0.1` |
| Saved evidence | `logibra-evidence-1` |
| Named answers | `logibra-bindings-0.1` |
| Introduced | 2026-08-10 |
| Source-span fields added | 2026-08-11 |
| Language contract | `core-0.1` |

The `tfl` executable handles single-file commands, interactive sessions and
[project builds](projects.md). File commands share the guarded `Tfl.Runtime`
operations with the long-lived [JSON-lines process](runtime-api.md).
Project commands use `Tfl.Modules`.

Prefix any command with `--timeout-ms N` immediately after `tfl` for
[supervised execution](operational-safety.md#time-limits-and-cancellation).
For example, `tfl --timeout-ms 5000 repl --json examples/readers.tfl`
allows five seconds for loading and another five per submitted command.
Ctrl+C during supervised execution cancels the pending operation.

The public command name is exactly `tfl`. During source development, `opam exec --` selects
an opam environment and `dune exec` launches a build-tree target; neither prefix is part of
the installed command. See [installation](../README.md#current-installation-status) and the
[error guide](errors.md).

## `.tfl` source files

A source path must have the case-sensitive `.tfl` suffix and resolve to a regular
filesystem file. Named pipes, devices, sockets, and directories are rejected as file input
without reading content or waiting for a pipe writer; a symbolic link is accepted only
when its opened target is regular. Regular-file bytes must be well-formed UTF-8 and fit the
existing one-mebibyte program-source limit. After removing surrounding
whitespace and a trailing `--` comment, every nonblank physical line is
one `core-0.1` proposition or one [optional declaration](declarations.md)
for ordinary single-file commands.
The compiler accepts `@object Ada*`, `@term Reader` and `@relation Reads 2`
on separate lines. [Module files](modules.md) have a distinct grammar with headers, imports
and rules. Query variables and commands cannot be written as facts.

Locations are stable across every `tfl` command:

- lines and columns are one-based;
- columns count Unicode code points in the original physical line, not UTF-8 bytes;
- indentation remains part of the location even though the parser ignores it;
- a tab is one source code point, not a display-dependent number of terminal columns;
- line feed separates physical lines; a carriage return before line feed is accepted as
  ordinary language whitespace.

Every located statement and diagnostic also carries a half-open `span`. Its `start` and
`end` positions contain the one-based `line` and `column` above plus a zero-based
`codepoint_offset` into the complete input. The field is deliberately named: no UTF-8 byte
offset is presented as a character column or an ambiguous generic offset. Statement records
retain both the original physical `source_line` and the existing trimmed,
comment-stripped `source`; file-backed statement records also retain `source_path`.

After the file size check, the loader rejects malformed UTF-8 before
compilation and reports the first malformed byte at the line and code-point
column where decoding fails. Within the [compiler limits](runtime-api.md#complete-program-compilation),
independent errors are reported together. No executable program is
returned from only the valid subset.

Human compile and query-input diagnostics print the path or input label, location, class,
and message, followed by the offending physical source line and a caret range. The carets
use the same code-point-column contract as the structured span; a zero-width end-of-input
error still receives one caret. Multiple independent file errors each receive their own
source line and caret range. An `internal` failure has no source excerpt or caret because it
identifies an implementation defect rather than blaming user input.

## Commands

Where supported, the machine-output flag may appear once anywhere after
`tfl`. The `evidence` command always writes a machine record on success.
Other commands default to human-readable output.

```text
tfl check [--json] FILE.tfl
tfl format [--json] FILE.tfl
tfl test [--json] [--snapshot SAVED.jsonl] FILE.tfl SUITE.jsonl
tfl test --record FILE.tfl SUITE.jsonl
tfl check [--json] [--max-work N] [--project] PATH/logibra.json
tfl build [--json] [--max-work N] [--project] PATH/logibra.json
tfl project-ask [--json] [--max-work N] [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
tfl evidence [--max-bytes N] (ask|signed-ask) FILE.tfl PROPOSITION
tfl evidence [--max-bytes N] project-ask [--max-work N] [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
tfl replay [--json] [--max-work N] [(ask|signed-ask) FILE.tfl PROPOSITION]
tfl replay [--json] [--max-work N] project-ask [--expect-fingerprint ID] PATH/logibra.json PROPOSITION
tfl query [--json] FILE.tfl PROPOSITION
tfl ask [--json] FILE.tfl PROPOSITION
tfl signed-ask [--json] FILE.tfl PROPOSITION
tfl support [--json] FILE.tfl QUESTION-OR-JSON
tfl why [--json] [--max-work N] FILE.tfl QUESTION-OR-JSON
tfl why-not [--json] [--max-work N] FILE.tfl QUESTION-OR-JSON
tfl signed-find [--json] [--max-work N] FILE.tfl QUERY
tfl signed-consistency [--json] FILE.tfl
tfl signed-equivalence [--json] LEFT RIGHT
tfl describe [--json] FILE.tfl TERM
tfl render [--json] PROPOSITION
tfl repl [--json] FILE.tfl
tfl [--json] --help
```

`PROPOSITION`, `TERM`, `LEFT` and `RIGHT` are each one operating-system argument. Shell users must quote an
expression when it contains spaces or shell-significant characters.

`--help` and `-h` print the command reference and exit successfully. With `--json`, help is
a successful `help` operation whose `usage` field contains the same reference text.

Human output keeps only the command's own line breaks raw. Control characters from an
interpolated path, diagnostic, or language value are rendered visibly: ASCII controls and
malformed bytes use `\xNN`, while C1, Unicode bidirectional, and zero-width formatting
controls use `\u{NNNN}`. Ordinary well-formed UTF-8 remains unchanged. A hostile filename
therefore cannot clear or retitle the terminal, create a terminal hyperlink, or forge
another output line.

### `format`

`tfl format examples/readers.tfl` writes checked UTF-8 source to standard
output. To save a copy, redirect to a **different** file. The shell
truncates a redirection target before the command begins. With `--json`,
read the `source` field of the successful `format` result.

Formatting uses the single-file `check` grammar. It prints compact signs
and terms and one space before a trailing comment. It keeps blank lines,
comment text and line endings. Before returning changed source, it compiles
the result and compares the original statement trees, declaration bindings,
line numbers and comments. A second pass produces identical bytes.
Invalid input and output beyond compiler limits produce diagnostics
without a partial program. The raw stream may contain private comments.
Terminal display refuses unsafe controls.

### `test`

Run a [separate assertion suite](program-tests.md) against a single
compiled program. The runner reports the assertion's location and the
specific comparison that failed. It never compiles the expectations
as facts. A completed suite returns a `tests` array in JSON mode.

Use `--record` to write [answers and checked evidence](program-tests.md#answer-and-evidence-snapshots)
to standard output after all assertions pass. The snapshot contains
the full program including comments. Redirect only to a new file.
Use `--snapshot` to compare a later run and replay its saved evidence.
A failed assertion or snapshot comparison exits 1.

### Saving and replaying evidence

If `replay` cannot read standard input, it reports a file error and
exits with status 2. The diagnostic omits system error text and input bytes.

`evidence` writes one complete [versioned JSON record](evidence.md) to
standard output without a trailing newline. It includes **the whole input
file, even comments**. Keep it private and preserve the exact bytes.
The optional `--max-bytes` ceiling ranges from 1 to 16,777,216.
On refusal the command writes diagnostics to standard error and emits
no record. Output redirection opens the destination before the command
runs, so choose a new file when saving a record.

`replay` reads one record from standard input and checks its evidence.
The default uses only the embedded inputs. For an independent comparison,
supply the original operation, file and question. Even a changed comment
will then cause a refusal. The JSON summary identifies which inputs
were used and includes the operation, outcome, record size and source
identifier. It omits the source, paths and proof itself.
`--max-work` lowers the semantic verification budget.

```sh
tfl evidence signed-ask examples/readers.tfl '±Ada*+Reader' | tfl replay --json
```

This yields `yes` for Ada. Both commands exit 0 on successful processing,
including when the verified result is open or conflicting. Invalid
records, changed requests and limit refusals exit 2. The summary
cannot be replayed as evidence.

### `check`

`check` loads and compiles the whole file. Success reports the number of
logical statements and, when present, declarations. The JSON reply includes
the [declaration table](runtime-api.md#declarations), as do REPL load
and successful reload. A failed reload retains the prior facts and
declarations. A well-formed file can still be inconsistent.

### Project check and build

Give the path to `logibra.json`, including its filename. The optional
`--project` flag explicitly selects this form. File checks ignore any
manifest nearby. Both project commands validate all inputs, link the
program and print a summary with the same fingerprint. The optional
`--max-work` takes an integer from 1 to 8,000,000 and defaults to the
upper bound. No project files are written.

Both JSON successes include `fingerprint` and `project`. Only
`build --json` adds `program`, which includes private declarations and
rules. See [build output](projects.md#build-output) for the fields,
their ordering and the inputs that change a fingerprint.

### `project-ask`

Ask a single-line ground question in the [entry module](modules.md).
The command builds the project, asks on that snapshot, then checks the
linked proof before returning `yes` (exit 0), `no` or `open` (1), or
`conflict` (5). Human output is the verdict alone. JSON adds `file`,
`profile`, `fingerprint`, `source_id` and `verdict` to the command envelope.
The optional work limit of 1 to 8,000,000 applies separately to build,
question and proof check. The last stage includes relinking. Evidence
size and traversal limits apply even to the short answer.

```sh
tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Reach±Eve*)'
```

The answer is yes. The recursive rule links two edges through Leo.
Use `evidence project-ask` to save the full proof, including all private
module texts. Supplying `project-ask` to `replay` rebuilds the project
and matches the normalized entry, exact reachable files and question.
This checks the logical request. Data files contribute no premises.
The replay work option also caps the fresh build separately.

**Development feature after 1.0.0.** Supply `--expect-fingerprint ID` before
the manifest path on any of the three project question commands to require
a [specific build](projects.md#checking-a-saved-fingerprint). Use the
`fingerprint` from a trusted `check --json` or `build --json` response.
The ID must be `sha256:` followed by 64 lowercase hexadecimal digits.
An invalid spelling is a usage error. The option requires a project,
so it cannot be used for embedded replay or single-file operations.

The command builds once. A failed build keeps its own error. A successful
build with a different fingerprint exits 2 with `different_build` before
answering, exporting or reading replay input. It gives no verdict or
record. After a match, the normal request and proof checks still apply.
Successful replay reports the matched fingerprint in human output and
in the JSON `fingerprint` field only when the option was supplied.
The proof bytes never include the expected fingerprint.

Use the same `--max-work` as the original build. On export it follows
`project-ask`. On replay it precedes `project-ask`. The separate
`--max-bytes` export limit has no effect on build identity.

### `query`

`query` asks whether one ground proposition follows from the compiled file.

- `yes` means the requested proposition has sound support and exits successfully, even
  when the wider procedure is not complete.
- a complete `no` means the contradictory proposition has sound support and the complete
  method establishes logical non-entailment.
- an incomplete `no` still carries sound support for the contradictory, but it does not
  establish that positive support is absent. It therefore uses incomplete-search status.
- a complete `unknown` means neither side follows. This is open-world non-entailment.
- an incomplete `unknown` uses exit status 3. A level-zero atomic query
  that runs out of work returns a resource error with no logical answer.

Human output names the method and its completeness. Structured output retains the full
runtime query record, including formal and English forms, evidence, and the explicit
completeness object.

For example, querying `+S²+P` against `−S−P` returns numerical
`unknown` with status 3. Dropping the quantity changes the question.
For `+S+P` the same file gives complete `no` with status 1.

### `ask`

Use `ask` for a [checked ground question](database-answers.md) about a
level-zero unary program. Every atom in the question must already occur
in that program. On a file containing `±Ada*+Reader` and `−Reader+Person`,
the following checks that Ada is a person.

```bash
tfl ask knowledge.tfl '±Ada*+Person'
```

`yes` exits 0. `no` establishes the contradictory and `open` has a model
for each side. Both exit 1. Add `±Ada*−Reader` and the operation reports
`conflict` with exit 5. No ordinary claim is authorized. This is a
completed operation with `ok:true`. An unsupported program, a fresh atom
or an exhausted work budget gives a diagnostic, exit 2 and no answer.
The human summary identifies the checks and the model sizes or closing
points. With `--json` the [answer object](runtime-api.md#checked-answer-records)
includes the models and refutations themselves.

### Named query example

From the checkout, use the [four-fact file](../examples/readers.tfl)
with the current development build. No account or network is needed.

```bash
tfl signed-find examples/readers.tfl '±?who+Reader'
tfl signed-find examples/readers.tfl '±?who+(+Reader−Staff)'
tfl signed-find --json --max-work 20000 examples/readers.tfl '±?who+Reader'
```

The first question returns the following lines. Each location is the
first mention of that name in the file.

```text
?who  consistent premises, complete coverage, 3 of 3 names checked
yes  Ada* (1:2)  ±Ada*+Reader
no  Ben* (2:2)  ±Ben*+Reader
open  Cal* (3:2)  ±Cal*+Reader
39320 of 8000000 work units
```

Cal is Staff. This leaves Reader membership open and rules out being
a non-Staff Reader. The second question gives yes, no, no. The
existential on the last line adds no candidate. With the lower limit
the third command exits 3 after Ada, leaving Ben and Cal unchecked.
Read the [machine evidence](runtime-api.md#named-query-records) to
inspect the ground reports, first mentions, work and remaining keys.

Use `tfl repl examples/readers.tfl` to ask again interactively. Enter
`signed-find ±?who+Reader` without shell quotes. If a copy of the
file gains `±Ada*−Reader`, use `reload` and repeat the question on
that copy. The answer now reports a conflict. Removing the added fact
and reloading restores the earlier evidence.

`--max-work N` takes one decimal integer from 1 to 8,000,000. The
default is 8,000,000. A complete enumeration exits 0 even for an
empty catalog or no positive answers. Partial enumeration exits 3.
A conflict takes precedence and exits 5 even when there are no rows.
Input or resource failure before enumeration exits 2 without rows.
See the [grammar and scope](query-variables.md) for the meaning of
the placeholder and the distinction from existential assertions.

### `why` and `why-not`

Trace a signed question or binding list, a named rule derivation or a
scoped argument. Use `why ±?who+Reader` inside the reader REPL.
`why-not ±Cal*+Reader` shows the two models that leave Cal's status
open. A missing link is labeled as a suggestion. See
[examples and request fields](explanations.md). The status follows
the underlying question, or the main argument for scoped projection.

### `support`

Use the [named support operation](support.md) to inspect a dispute.
For [the disputed example](../examples/disputed.tfl), run

```sh
tfl support examples/disputed.tfl '±a*+Reader'
tfl support --json examples/disputed.tfl '{"conditions":["±?who+Reader"],"columns":["?who"]}'
```

The first command prints `both` and cites each proof by number.
Follow those numbers to the original lines or rule applications.
The second lists the named bindings, including opposed and disputed
rows. In the REPL omit `tfl`, the flag and the filename. For a direct
question, `supported-only` exits 0, `opposed-only` and `neither` exit 1,
and `both` exits 5. A complete selection exits 0. Classical `ask` on
the same disputed premises exits 5 and withholds every ordinary answer,
including answers unrelated to the dispute. See the
[request fields](runtime-api.md#named-support) for adding rules.

To check [integrity constraints](support.md#integrity-constraints), give
one array of forbidden conditions per constraint. For the same file, run

```sh
tfl support --json examples/disputed.tfl '{"constraints":[["±?who+Reader","±?who−Reader"]]}'
```

A complete scan exits 0 when clear or 5 when it finds violations.
A partial scan exits 3 even when it has already found a violation.
Check `complete` before treating the list as exhaustive. A failure
before enumeration has no violation list. In the REPL the same request
uses the last successfully loaded file. A failed `reload` preserves
the previous facts and their source locations.

### Signed class commands

Use [signed unary classes](signed-terms.md) when a description contains
intersections or complements. For a file called `library.tfl` with the
single fact `±Ada*+(+Reader−Staff)`, both questions below return yes.

```bash
tfl signed-ask library.tfl '±Ada*+Reader'
tfl signed-ask library.tfl '±Ada*−Staff'
tfl signed-consistency --json library.tfl
tfl signed-equivalence '+a+a' '−(−a)+a'
```

- `signed-ask` uses the same verdicts and exit statuses as `ask`.
  Every atom must occur in the file, with the same star flag.
- `signed-consistency` returns `consistent` or `inconsistent`. Both
  completed checks exit 0. Inspect `answer.consistency.status` in JSON.
- `signed-equivalence` takes two propositions without a file. It exits
  0 if each implies the other and 1 on disagreement. The example exits
  1. With a single member of a two-person domain in class a, the first
  proposition holds and the second fails. In an empty domain the reverse
  holds. See [one-world equivalence](ordinary-tfl.md#statement-semantics-must-be-explicit)
  for the different reading available through the legacy operation.

The first two operations in this section check the whole program. An embedded relation,
a proposition in term position or a nonzero level anywhere in a premise
prevents a signed decision. An input refusal or work limit exits 2
without an answer. Use `--json` for the complete
[signed evidence](runtime-api.md#signed-answer-records).

### `describe`

`describe` asks what follows about one term. Every displayed answer has a derivation, but
the current bounded term-saturation procedure does not promise that the returned answer
set is exhaustive. The command therefore exits with incomplete-search status even when it
prints supported answers. Structured output retains every answer and proof.

### `render`

`render` parses one proposition and prints its deterministic English display reading plus
canonical source spelling. It does not load a file or make an inference. English remains a
display aid and never determines the formal parse or a verdict.

### `repl`

`repl` starts an [in-memory session](sessions.md) from a single file.
The initial load is all-or-nothing and has the same file,
UTF-8, compile, and location behavior as `check`. These commands are accepted one per
physical input line:

```text
query PROPOSITION
ask PROPOSITION
signed-ask PROPOSITION
support QUESTION-OR-JSON
why [--max-work N] QUESTION-OR-JSON
why-not [--max-work N] QUESTION-OR-JSON
signed-find [--max-work N] QUERY
signed-consistency
signed-equivalence LEFT <=> RIGHT
describe TERM
consistency
equivalence LEFT <=> RIGHT
lines
add TEXT
replace LINE TEXT
retract LINE
reload
help
quit
```

`query`, `ask`, `describe` and `equivalence` call the corresponding
`Tfl.Runtime` operation directly. The signed commands use `Tfl.Runtime.Signed`.
`consistency` and `support` with denial constraints use
`Tfl.Session.check_consistency` and `Tfl.Session.integrity` respectively.
Both comparisons use `<=>` outside quoted names to separate two propositions.
They are independent of the loaded program. `reload` reads the original path
again and replaces the session program only after the entire new file loads and compiles.
A failed reload reports every diagnostic and retains the last valid compiled program,
including unsaved edits. A successful reload discards all edits.

`lines` numbers the current source from one, including blank lines and comments.
`add` appends one line. `replace` and `retract` take a positive decimal
line number from that listing. The latter removes the line and renumbers
subsequent lines. Use `--` for an empty comment. These commands never write
the file. Quitting loses the edits. See the [precise line rules](sessions.md#atomic-changes).

In JSON mode `lines` returns `file` and a `lines` array in physical order,
without LF terminators. Successful edits return the same fields as a successful
`reload`, with the edit verb as `operation`. The path labels the in-memory
version. A failed compilation reports candidate locations, and subsequent
queries still refer to the preceding successful version. A malformed command
gives a usage diagnostic.

The REPL separates a command from its argument at a space or tab. It
trims surrounding ASCII spaces, tabs, carriage returns, line feeds and
form feeds before invoking the runtime. Other TFL whitespace such as
U+3000 remains in the argument. Positions start at the trimmed argument.
The file command and engine preserve whitespace supplied inside the argument.
Two extra leading ASCII spaces add two columns to a diagnostic. On those
interfaces they cost 128 extra work units for a checked ground answer
and 32 for a completed `signed-find` request.

Malformed operations and unknown commands are recoverable: the shell reports the failure
and reads the next command without changing the loaded program. `quit` and end-of-input
finish a normally initialized session successfully. In a human terminal, `Ctrl-C` cancels
the current input line and leaves the program loaded; `Ctrl-D` on an empty line ends the
session.

When standard input and standard output are terminals and `TERM` does not declare a `dumb`
terminal, the shell enables a small built-in line editor. Up and down arrows navigate up to
the newest 100 nonblank commands, with adjacent duplicates stored once and 16,777,216 total
command bytes retained. History exists only in editing terminals and only in memory for the
current process: TFL source and queries are never written to a history file. If the terminal
does not support this mode, the shell falls back to ordinary bounded line input. No
line-editing library or optional executable is required. Piped and JSON sessions retain no
history.

Piped sessions suppress the `tfl> ` prompt, which makes a transcript deterministic; every
input line is limited to 1,048,576 bytes and an oversized line is drained before the next
command is read. Interactive rendering also has a 16,777,216-byte output budget per input
line. If repeated redraw operations cross that ceiling, the shell discards the current line,
reports a `resource_limit`, and returns to a clean prompt. This keeps correct wrapped-line
redraws without permitting one edited line to produce quadratic unbounded output.

With `--json`, the session is a JSON-lines stream under `tfl-repl-0.1`. It emits one
`ready` record after the initial load, one record for every nonblank command, and one
`quit` record. Successful runtime operations reuse the exact proposition, term, method,
completeness, support, proof, certificate, truth-table, and rewrite encodings from
`logibra-runtime-0.1`. Every record has `command_status` and `command_exit_status`; these
describe that command's logical or operational outcome but do not terminate the session.
For example, a malformed query has command status `input-failure`, then the next input line
is still processed. The REPL process itself exits `0` on `quit` or end-of-input. A failure
to initialize the file occurs before the stream exists, uses the ordinary `tfl-cli-0.1`
failure record, and exits with status `2` for input problems, `3` for timeout
or cancellation, or `4` for an internal error.

## Exit statuses

| Status | Name | Meaning |
|---:|---|---|
| `0` | `success` | The file checked, all tests passed, a project checked or built, rendering succeeded, a query received positive support or a named enumeration completed without conflict. A support selection finished or a complete integrity scan found no violations. |
| `1` | `logical-non-entailment` | A complete query method established the contradictory or found support for neither side, or the compared propositions disagree. |
| `1` | `test-failed` | A suite ran and at least one assertion or snapshot comparison failed. |
| `2` | `input-failure` | Usage, path, suffix, file-read, UTF-8, compile, query, term, proposition, suite or snapshot input failed, or the test runner exceeded a limit. |
| `3` | `incomplete-search` | The requested result or answer set was not decided exhaustively by the current bounded procedure. This also covers `timeout` and `cancelled` without a logical result. |
| `4` | `internal-failure` | An unexpected implementation failure reached the command boundary. This is a defect, not user input or a logical result. |
| `5` | `conflict` | `ask`, `signed-ask`, `project-ask` or `signed-find` found inconsistent premises or conflicting evidence and withheld ordinary support. A direct `support` question found both signs and returns both proofs. A completed integrity scan found one or more violations. |

An operation can produce useful output with a nonzero status. In particular, `describe`
can return supported answers with status `3`, and `query` can return an exact open-world
`unknown` with status `1`. Inside a successfully initialized REPL these values are recorded
as per-command outcomes while the process remains available; only initialization and an
unexpected process-level failure determine the REPL process exit status.

## Structured output

`--json` emits exactly one compact JSON object and no human prose. Every object contains:

```json
{
  "ok": true,
  "schema": "tfl-cli-0.1",
  "operation": "query",
  "status": "success",
  "exit_status": 0
}
```

Every structured record, including a handled failure, is written to standard output and
leaves standard error empty. Outside a REPL, human successes and help use standard output,
while human input, file, usage, and internal failures use standard error. A human REPL is
one dialogue, so successful results and recoverable command diagnostics both use standard
output; an initialization failure still uses standard error. This separation lets scripts
parse machine output without merging diagnostic streams.

Successful operations add their corresponding stable runtime fields. File-backed
operations except replay also add `file`. The `check` statement records add `source_path`, the one-based
`line` and `column`, `source_line`, and `span`. Query and description results use the same
proposition, completeness, support, proof, and evidence encodings as
`logibra-runtime-0.1`.

Machine output is always well-formed UTF-8. Valid UTF-8 text is unchanged; if an
operating-system string contains a malformed byte, that byte is represented visibly as the
four ASCII characters `\xNN`, with uppercase hexadecimal digits. The raw path bytes are
still used for filesystem access; this display encoding exists only at the JSON boundary.

Failures set `ok` to `false` and contain an `errors` array. Each error has `class`,
`message`, `source`, `line`, `column`, `span`, and `source_line`; a field is JSON `null`
only when it does not apply. `line` and `column` duplicate `span.start` for compatibility.
The classes `lexical`, `syntactic`, `name_resolution`, `outside_fragment`,
`incomplete_search`, `resource_limit`, and `internal` remain distinct. An atom
outside the vocabulary in `ask`, `signed-ask` or `signed-find` gives `name_resolution`. After input size checks,
the decoder reports malformed UTF-8 in an argument or interactive formula as
`lexical`, including inside a quoted name.
A legacy query that finishes inside the 8,000,000-term-node inference work budget but exhausts an incomplete
logical bound reports `incomplete-search` and retains the precise reason in
`completeness`. Work-budget exhaustion instead reports `resource_limit`; neither case is
mislabeled as syntax or logical non-entailment, and an interactive session remains usable
for the following command.
For one-shot commands, the process exit status and the JSON `exit_status` field always
agree. REPL stream records instead use `command_exit_status`, whose deliberately different
session behavior is specified above.

The command does not require an account, network connection, or model. File reading, UTF-8
validation, argument parsing, terminal escaping, and exit classification use OCaml's
standard distribution; `yojson`, already required by the existing process boundary,
serializes explicit machine mode. The retained legacy translation client and its
Lwt/Cohttp/TLS dependency graph are test/development-only package dependencies and are not
selected by a normal Term Logibra installation.
