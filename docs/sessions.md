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

## Try an edit

Run `tfl repl examples/disputed.tfl`. Try these commands in order.

```text
lines
support ±a*+Reader
retract 2
support ±a*+Reader
replace 1 ±a*+
support ±a*+Reader
add ±a*−Reader
support ±a*+Reader
reload
quit
```

Reader starts with both signs. Removing line 2 leaves two positive
occurrences. The incomplete replacement is rejected, so both positive
occurrences remain. Adding the denial restores the dispute. Reload
restores the original line order. See the [REPL stream](command-line.md#repl)
for JSON output and argument trimming.

An embedding can branch from any retained version. This example returns
either a new session or a list of located diagnostics.

```ocaml
let remove_dispute () =
  let open Tfl.Session in
  let ( let* ) = Result.bind in
  let* start = compile "±a*+Reader\n±a*−Reader" in
  apply start (Retract 2)
```

Pass `Tfl.Session.runtime` of the result to `Tfl.Support.ask` or
another runtime operation. The [standalone consumer](../test/installed/consumer.ml)
checks the signed verdict in four versions.

## What carries over

Every edit checks the full source. A declaration near the end can
invalidate a use near the beginning. Deleting a name's first mention
can also reorder every later assignment. The compiler rebuilds names
and locations together. Reuse starts after this check.

- `Session.check_consistency s` keeps a successful classical result
  while the ordered premise trees are equal. This evidence uses
  premise numbers. There are no source locations in that result.
- `Session.integrity ~rules s constraints` keeps the initial support
  index only while premises, occurrences, declarations and the name
  catalog match, including their spans. Each scan starts a separate
  table from the written and reflexive steps. Previous derived claims
  can never act as starting facts.
- The last completed rule evaluation can save work across a fact edit.
  All fields must resolve in the current program first. The ordered
  names and their identity representatives must match. For each rule
  in its original position, compare its source and the latest proof
  ID read for each signed key in that round, including absent keys.
  Only an exact match allows reuse of that round's applications.
  A difference forces that rule to run again from that round onward.
  Other rules check their own reads in turn.
- Every round still publishes in rule and assignment order, including
  duplicate heads. All bindings, violation rows and proof references
  have the same meaning as in a fresh check. Losing the last external
  fact for a cycle stops it from producing its first application.
  An independently supported cycle can still fire.

The index and rule rounds charge their original deterministic work.
When the remaining allowance is too small for a saved computation,
the operation runs it afresh to locate the precise failure. The scan
always runs against the resulting table. A limit before enumeration
withholds the report. A limit within enumeration preserves only
completed assignments and identifies the unchecked suffix. Use
`Tfl.Integrity.verify` with the same allowance, rules and current
program to check a report independently of the session cache.

Each version holds at most one initial index, one completed rule
history and one classical consistency result. There is no global
store or chain of parent sessions. Clients retaining multiple versions
pay for those versions. Reload starts a new session.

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

See the [independent comparison and measurements](test-audit-sessions.md)
for the results and reproduction command.
