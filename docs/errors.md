# Handling Term Logibra results and errors

A process exit code alone cannot tell you whether a claim is false.
For a one-shot `tfl --json` request, capture stdout and the process status
even on failure. Require a complete UTF-8 object, the expected schema
and a matching `exit_status`. On success require the requested operation.
On failure read `errors`. The outer command handler can return
`"operation":"command"` for usage errors, timeouts, cancellation,
oversized replies and internal failures. Check `ok` before reading the
operation's result. A successful test, evidence export or replay says
that the operation succeeded. Read the actual assertion or outcome too.

| Exit | What to inspect | Example or recovery |
|---|---|---|
| 0 | Result, proof scope and coverage | A complete name scan can have no positive rows. |
| 1 | Verdict, comparison or test mismatch | `no` proves the opposite. `open` leaves both possibilities. Inspect `reason` on a failed test. |
| 2 | Failure class and location | Correct the current input, method, version, proof or budget. No logical answer. |
| 3 | `ok`, completeness, coverage and error class | Keep justified partial rows separate from unchecked names. A timeout or cancellation produces no result. |
| 4 | Internal error | Stop using this result. Keep the version and a minimal reproducible input, with private data removed. |
| 5 | Operation and policy | Classical conflict withholds the ordinary answer. Direct support can show both signs. A completed integrity scan can report violations. |

For instance, the following yields a handled error and exits 2. The
query uses a class absent from the compiled vocabulary.

```sh
tfl signed-ask --json examples/readers.tfl '±Ada*+Writer'
```

Look for `errors[0].class` equal to `name_resolution` and `source` equal
to `query`. Check the spelling first. If the class really belongs in
the vocabulary, declare it with `@term Writer`. That introduces no
membership fact. With only that change Ada's membership is open.

## What to do with a refusal

| Symptom | Response |
|---|---|
| Usage, file or project error | Check the exact argument order, case-sensitive suffix, UTF-8 encoding and project root. Resolve an import from its importing file. |
| Lexical or syntactic error | Read the diagnostic span. Lines and columns start at one. Offsets count Unicode code points from zero. The end is exclusive. The [editor](editor.md) uses zero-based UTF-16 positions. |
| Unknown name or private symbol | Check declarations, stars, qualifiers and exports. Never infer a negative fact from a missing name. |
| `outside_fragment` | Inspect every premise, rule and the question against the chosen method. Do not discard a premise or substitute a finite universe silently. |
| `resource_limit` or `incomplete_search` | Check the [specific ceilings](operational-safety.md). Lowered limits can be raised to their maxima. A bounded miss stays unresolved. A fresh scan must account for every skipped name. |
| `timeout` or `cancelled` | Check the deadline and process state. Retry a read on the same confirmed snapshot. Reconcile writes before retrying. |
| `different_build` on a project question, export or replay | Check the [saved fingerprint](projects.md#checking-a-saved-fingerprint), compiler identity, effective work limit, linked sources and declared data. Preserve the original expectation while investigating. |
| Incompatible version, invalid proof or `different_request` | Preserve the original bytes. Check the method, version, question, exact sources, options and record boundaries. Recompute from trusted inputs when they change. |
| Missing session or stale snapshot | Use the last confirmed snapshot or rebuild the session. Do not attach old row locations to new data. |

## Long-running processes

Once the [REPL](command-line.md#repl) starts, read each event's
`command_exit_status`. A clean exit can follow a failed command.
For [runtime requests](runtime-api.md), dispatch by command and schema.
Check framing and protocol errors before looking for a result.
[Embedding errors](embedding.md#diagnostics) have their own `class`
and `error`. A refused edit leaves the previous session active. After
a lost reply or unexpected end of stream, discard uncertain state,
restart and reload the independently stored base and data. Keep source
excerpts, test snapshots, proof records and logs private.
