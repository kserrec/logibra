# Term Logibra incremental sessions

A session is one editable, in-memory TFL source. The path labels diagnostics
and evidence. Only an explicit file load or REPL reload reads disk.
Edits never write the file. Module graphs and project manifests still use
their own build operations.

## Atomic changes

Use [`Tfl.Session`](../lib/tfl/session.mli) to compile a string or adopt
the result of `Tfl.Source_file.load`. The session keeps the exact bytes,
including indentation, blank lines, comments and line endings. Use
`Session.runtime` for the immutable program and `Session.snapshot` for
the file label and located statements. A retained version remains usable
after successful edits as well as failures.

- `Add text` appends a line. It inserts LF only when the original source
  is nonempty and lacks a final LF.
- `Replace (n, text)` replaces the bytes up to the next LF or end of
  input, including any CR before that LF. It leaves the LF in place.
- `Retract n` removes that line and its terminating LF if present.

Use **current one-based physical line numbers** including comments,
declarations and blank lines. Empty input has no lines. A final LF
terminates a line without creating another target. The compiler still
counts the empty segment following a final LF for its line limit.
An edit supplies one nonempty line without LF. To replace a line with
a comment use `--`. An absent target or malformed edit is rejected.

The entire candidate must satisfy the [file limits](command-line.md)
and pass UTF-8, syntax, declaration and fragment checks. An error can
point to an earlier use of a changed declaration. Diagnostics describe
the rejected candidate. Keep using the previous version on error.
After success, get statements, name mentions, answers and proofs from
the new version together. Statement IDs and spans can move. A statement
ID counts logical inputs and is unsuitable as an edit address.

## Acceptance workload

Start with two names, disputed Reader facts, a duplicate positive fact and
a Book fact as in [the example](../examples/disputed.tfl). Forbid a Reader
dispute and forbid Book. Compare the complete result, the result one unit
short and a refusal before closure with a fresh compilation after each
edit. Include failed changes, deletion of a duplicate, relocation of
surviving facts and removal of the final independent fact supporting a
rule cycle. Every assignment, proof reference, span, work count and stop
position must agree. Repeat with seeded random edits and replay the results.

Measure a larger batch with a recursive rule component and unrelated
edits. Compare fresh and session CPU time, completed scans, partial scans,
refusals, proof size and charged work separately. Keep reuse only where
it saves measured work without changing any observed result.
