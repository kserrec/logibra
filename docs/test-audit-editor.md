# Phase 35 review of formatting and editing

## Scope and evidence

Reviewed the 18 changed files outside the generated graph between
`c8adac2` and `c42eeca`. Read the formatter, stdio server, editor
operations, Neovim configuration, new tests and command and JSON changes
closely. Traced their calls into the tokenizer, original syntax trees,
declaration rules, compiler diagnostics and terminal escaping. Reviewed
the changed documentation, Dune stanzas and installation steps. Skimmed
the surrounding command, earlier security decisions and release plan.
The inference engine, archived JavaScript, corpora and generated graph
were outside this Phase 35 review.

[CLAUDE.md](../CLAUDE.md) says “Tests protect concrete threats” and
“Public operations are total and bounded”. The following checks cover
local files, generated text, private subprocesses and a clean installation.
No personal editor settings or external service credentials are needed.

## Findings and corrections

| Observed on the reviewed code | Cause and correction |
|---|---|
| Completing a name in the space before `Re` could leave `Reader Re`. | The scanner treated every gap as an empty operand. It now checks the next token before proposing insertion. |
| Completing `Re₂₁` could drop the permutation, changing the participant order. A two-participant head could also be inserted into a three-participant use. | The scanner knew only the preceding parenthesis. Completion and definition now share token-to-tree lookup. Where the statement parses, completion checks arity and transfers the written suffix to the selected base. For a blank head the parser first counts objects with a temporary name in that slot. |
| Completion disappeared after 9,999 lone carriage returns even though the compiler accepted the program. | The compiler counts physical LF lines. The editor also needs lone CR boundaries for cursor conversion. The index now keeps these counts separate. |
| An edit carrying only length metadata and replacement text could displace the entire document. | The server checked only for `range`. Both `range` and `rangeLength` invalidate a purported [full replacement](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/#textDocument_didChange). A later complete version recovers. |
| A frame labeled with a different encoding reached dispatch. | The server ignored the [content encoding](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/#baseProtocol). It now drains known-length frames and refuses unsupported encodings. Follow-up review covered quoted parameters containing semicolons and escaped quotes. |

The protocol findings affect the integrity of a local client's session.
They require malformed or inconsistent input from that client. The
server treats URIs as labels. No workspace read, terminal execution,
credential disclosure or network entry point was demonstrated.

## Formatter and protocol checks

The three baseline runs each passed the four formatter tests
(0.87–0.98 s), 19 protocol tests (0.26–0.30 s), 74 command tests
(13.01–13.56 s) and the headless Neovim smoke (0.36–0.38 s).

- Constructed expected UTF-8 output independently for 1,652 entries
  in four programs, including one with 1,024 entries. Compared exact
  output twice, ordered statements and readings, names, declaration kinds,
  arities and IDs. Six control characters in comments were each refused
  on terminal display with and without supervision. A redirected stream
  preserved the bytes in all 12 cases.
- The formatter tests retain the 500-tree generator. The new tests
  submit plausible, separately compilable changes to names, roles, scope
  and comments directly to the same check that gates publication.
- A seeded four-document client compared the latest reading or rejection
  after 600 changes, old versions, closures and reopens. It saw no stale
  reading. Separate probes covered one byte below, at and one byte above
  both the 8 KiB header and 8 MiB body limits.
- [Neovim 0.11.5](../test/neovim_edits.lua) ran 300 edit cycles across
  two buffers on one client. Each cycle applied the returned completion
  and checked hover. Every fifteenth cycle checked the other buffer,
  definition, diagnostic byte column after an emoji, undo, redo and
  formatting. The test closes and reopens a document and checks that
  neither buffer produced a file. Three consecutive runs took 6.78–7.02 s.

## Testing the tests

Each deliberate change ran against the targeted executable in an
isolated copy. The driver restored the source, checked its bytes against
the checkout and reran the original executable between changes.
Of the first 24 changes, 12 escaped detection. In particular,
direct requests still succeeded with disabled capability advertisements,
and a missing result could look like an explicit JSON null.
Other blind spots included duplicate versions, same-spelled relations
declared first, disabled semantic comparison, document count, retained
bytes and completion limits. All 24 were caught after strengthening the
assertions, along with eight mutations of the new behavior and checks.

Four additional one-byte changes to framing limits initially passed
because early EOF could cause the expected refusal. Complete frames now
distinguish a raised cap from a lowered one. A separate mutation restored
the incorrect physical-line count. Independent review also found that a fixed
hover ID and counting retained characters in place of bytes survived
single-ID and ASCII-only examples. The tests now vary IDs and include
multibyte text at the aggregate limit. Removing the empty-head check
or ignoring quotes in headers also failed the expanded tests. Across
these batches, all 41 distinct mutations were caught after repairs.

The CLI and Lua checks ran unmodified. Mutation testing sampled the OCaml
formatter and server, without changing compiler or inference behavior.
No test was deleted or weakened.

## Repeated reads and memory

Previously each hover and definition request compiled its document
again. The server now reuses one successful compilation with a matching
URI and exact source, only for inputs of at most 64 KiB. It retires
that entry on changes and close. Completion checks the other lines
separately, so it cannot use the same result.

These are local median round trips in milliseconds for 14 requests
per operation on a 1,024-entry source. Each measurement includes
the client, pipes and JSON. Measurements bracketed the cache change
and preceded the final line-count and protocol refinements.

| Operation | Before | After |
|---|---:|---:|
| Replace document | 19.14 | 22.84 |
| Hover | 18.50 | 1.51 |
| Definition | 16.96 | 1.72 |
| Completion | 19.84 | 22.97 |
| Formatting | 44.91 | 32.53 |

Hover and definition benefited most. Replacement and completion were
slower in this sample. These measurements give no latency guarantee.
In 1,000 further 16-entry edit cycles with three reads each, resident
memory at every 200th cycle was 10,096 KiB before and 10,616 KiB after.
That measures one process and workload. It cannot exclude every leak.

## Packaging and trust

Both opam manifests passed lint. The 74 locked versions matched the
switch, and the [advisory revision](https://github.com/ocaml/security-advisories/commit/46477496ea1e86f086371ce1a61ac67398a01b1b)
matched the preceding review. No dependencies changed. Checked
426 source-install manifest entries for unexpected test or private
paths. The workflow runs on push, grants read-only contents access
and pins all four action invocations to full commit hashes. The
[security record](../SECURITY.md#audit-history) describes the limited
credential-pattern scan. Release packaging remains part of Phase 38.

## Verification after review

The six formatter tests (0.47–0.69 s) and 30 protocol tests (2.43–2.64 s)
each passed three consecutive runs on the final build. The larger
protocol cases exercise real byte ceilings. The harness now uses
unlinked private input for test transcripts so large requests cannot
block the child while its output pipe fills.

The only failure during the 560.40 s forced run was the
[previously measured comparison deadline](test-audit-indexes.md#existing-comparison-deadline)
in `test_safe` at 1.052 CPU seconds. The unchanged executable exceeded
one second in one of three reruns (1.027 s). All 20 direct calls
returned the expected work-limit refusal in 0.135–0.901 CPU seconds.
No inference or threshold change. The subsequent project run passed
in 26.13 s, including the failed safety suite and updated protocol
suite. Dune reused unaffected successful results. The intermittent
timing failure remains a test-suite limitation.

Both headless Neovim tests passed against the clean installation.
The installed command and server agreed on 127 single-file cases,
including 52 refusals, 75 two-pass formatting checks and 84 hover
readings. The independent follow-up found no further material issue
in the final fixes.
