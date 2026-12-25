# Security

Term Logibra includes a local OCaml library, a JSON-lines command process,
the human-facing `tfl` command and an optional stdio language server.
It has no network server, authentication layer, browser surface, or
multi-user state. Its primary hostile-input boundary is
nevertheless real: formulas, JSON, paths, and source files may come from language
models, scripts, repositories, or future integrations and must be treated as
untrusted.

The repository also retains an optional OpenRouter translation client from the
earlier research system. Invoking that client sends supplied text to a hosted
model and uses a local API key; it is not part of the current core-language
runtime.

Report a vulnerability privately to `kserrec@gmail.com`. Do not put a live
credential or private corpus in a public issue. Ordinary non-sensitive defects
can use the repository's GitHub issue tracker.

## Security boundaries

Untrusted complete programs must enter through `Tfl.Runtime`. Individual
propositions may enter through `Tfl.Safe`. Engine requests enter through
`bin/tfl_cli.ml` and editor messages through `bin/tfl_lsp.ml`. The editor
also scans bounded lines for incomplete tokens during completion. It uses
the guarded parser for a statement's tree and the file compiler for the
rest of the document. The low-level parser and inference modules remain
available to trusted OCaml callers and do not independently promise
hostile-input resource isolation.

The [operational limits](docs/operational-safety.md) also cover search,
grounding, recursion, proof size and output. The guarded input limits follow.

| Boundary | Limit | Refusal |
|---|---:|---|
| One JSON-lines request | 1,048,576 bytes and 64 levels | Protocol error with class `resource_limit`; the rest of the line is drained so later requests remain synchronized |
| One [editor message](docs/editor.md#language-server) | 8 KiB of headers, 8 MiB for the UTF-8 body, 64 JSON levels | Stop on invalid framing. Reject invalid JSON or unsupported encodings within a delimited frame and accept a later request. |
| Editor session | 64 open documents, 16 MiB of retained text, one successful compilation for up to 64 KiB of source | Refuse excess input and invalidate answers on a rejected replacement. |
| One proposition source | 65,536 bytes | `resource_limit` |
| One argument | 1,024 premises and 1,048,576 combined source bytes | `resource_limit` attributed to `argument` |
| One program | 1,048,576 bytes total, 65,536 bytes per line, 10,000 physical lines, and 1,024 parsed entries including declarations | `resource_limit` |
| One `.tfl` path | Opened target must be a regular file; read is capped at 1,048,576 bytes | `file` refusal for pipes, devices, sockets, and directories; `resource_limit` for excess bytes |
| One [module graph](docs/modules.md) | 128 files, 1,024 edges and the aggregate program byte and line limits | Reject escaping paths, symlinks below the trusted root and special files. Stop at the first failure. |
| One [project](docs/projects.md) | 65,536 manifest bytes, 128 data files totaling at most 1,048,576 bytes, one shared limit of 8,000,000 work units | Apply module path checks to all declared inputs and withhold the output on failure. |
| Parser nesting | 64 open parentheses or brackets | `syntactic` refusal before recursive descent |
| Complete truth-table equivalence | 16 atoms, at most 8,388,608 estimated DNF bytes, and at most 8,388,608 estimated AST-node visits | Falls back to bounded, incomplete rewrite equivalence |

The language server works on client-supplied snapshots. A URI is a
label. The server neither opens it nor reads workspace settings. A client
can address any of its open documents. Use a separate process for each
trust domain. Installing the [Neovim configuration](docs/editor.md#neovim)
opts into sending local TFL buffers to the executable found on `PATH`.
Trust that executable and the location of the configuration. Raw formatted
source can include private comments and terminal controls. The formatter
checks direct terminal output and preserves the original bytes of comments
when redirected. Review the destination before sharing that stream.

[Versioned embedding](docs/embedding.md) retains a base and one optional
batch per engine. Use a separate process for each trust domain. Imports
resolve canonical object, term and relation names against explicit
declarations. No import opens a path. Reports disclose record identifiers
and facts. Proofs contain the expanded program. Snapshot IDs can detect
stale inputs but cannot authenticate a file, sender or mapping.
[Import limits](docs/data-import.md#provenance-and-limits) apply before
publishing a candidate. A refusal retains the previous session.

The opt-in module reader requires a directory at root open time. Callers
select the trusted root, which may itself be a symlink to a directory.
Below the root, each directory and file opens relative to an already
open directory with no symlink following. Callers must also trust its contents, including hard
links and mounts. Module privacy controls name resolution. The proof
records complete reachable sources, including private text and comments.
Do not distribute certificates more widely than their sources.
Project builds select the directory containing the explicit manifest
as the trusted root. Build JSON includes private definitions. The
fingerprint depends on declared data even when a file is empty. Treat
the output as sensitive. Comparing fingerprints cannot authenticate a build.

`Tfl.Safe` tokenizes accepted proposition text once, returns a structured
result instead of raising, and distinguishes `lexical`, `syntactic`,
`outside_fragment`, `resource_limit`, and unexpected `internal` failures.
The CLI reads incrementally rather than calling `input_line`, so its request
limit applies before JSON parsing or whole-line allocation.

The TFL decoder rejects malformed UTF-8 at the first invalid byte of each
line or expression it decodes. This check precedes stripping comments and parsing
quoted names. Well-formed U+FFFD remains a distinct, legal quoted character.
Quoted names reject C0 and C1 controls, including terminal escape characters,
and Unicode bidirectional formatting controls. Independently, the human `tfl`
boundary visibly escapes controls, malformed bytes, bidi marks, and zero-width
formatting in every interpolated field. Operating-system filenames can therefore
be diagnosed without executing a terminal sequence or forging a second line.

The `.tfl` loader checks the path type, opens with nonblocking and close-on-exec
flags, then verifies the opened descriptor is still regular before reading. The
second check closes the type-check/open race for nonregular replacements; a FIFO
or symlink to one cannot wait for a writer before refusal.

The [evidence reader](docs/evidence.md) takes at most 16 MiB of
canonical JSON and checks it as typed data against the native profile.
Embedded module paths are resolved only within the supplied texts. A
source identifier can be recomputed by anyone. Use an independent
expected request to check which premises a record concerns. Keep full
records private. They contain comments and private module sources.
Replay summaries omit all source strings.

The optional translation client retains at most 1,048,576 body bytes per
attempt, including error responses. It discards overflow within the attempt
timeout and refuses to retry once overflow is known. This bounds the body
assembled by the application. It does not cap HTTP headers, transport
buffers or all memory used by JSON parsing. HTTP and provider-envelope errors
identify the status or category and size without copying the body. The
development commands escape control characters in model output displayed
in a terminal or written into a tab-separated field. The new report
header ends in `got-v2`. Back-checking decodes quoted fields before parsing
formulas and still reads legacy reports as literal text. Validation of the
model payload can quote rejected values. Cached successful replies still
contain the model text. A cache hit over the same size limit fails before
loading the text, without requesting a paid replacement. The historical
back-check requires one explicit judgment per eligible report row.
Both named translations must be graded wrong and flagged for the check
to pass. This check cannot detect unrelated rows omitted from the report.

## Secrets and repository data

- `OPENROUTER_API_KEY` belongs only in a local, owner-protected dotenv file.
  `.env`, `*.env`, `.env.*`, and `*.env.*` are ignored in every directory, and
  CI rejects any tracked dotenv filename. Tests, cached replies, and usage
  records must never contain the credential.
- Third-party benchmark corpora and cached model output stay under ignored
  data directories. CI checks that `data/raw/`, `data/results/`,
  `data/eval/`, and `data/cache/` remain ignored and untracked.
- The 2026-08-09 history scan found no credential-shaped value in tracked
  history and no tracked dotenv file.

## Build and dependency integrity

- The supported compiler line is OCaml `>= 4.14.5` and `< 5.0`. The lock
  and CI both select 4.14.5.
- `logibra.opam.locked` fixes the complete tested dependency graph, and CI
  installs it with `opam install --locked --with-test`. Every package reachable
  only through the retained translation client or test suite keeps its
  `with-test` filter in the transitive lock.
- The current opam source install selects OCaml, Dune, `yojson`, `digestif`,
  `eqaf` and OCaml's base Unix support. Lwt, Cohttp, TLS and Mirage Crypto
  remain outside the installed runtime. Those roughly
  70 packages remain available only for offline tests and manual development of
  the historical translation client. The [Linux bundle](docs/distribution.md)
  has separate checks for locked build inputs, linked libraries, provenance,
  checksums and installation without developer tools. The optional comparison
  scripts need Python. The checksum does not authenticate the publisher.
- The four development-only Mirage Crypto packages have a 2.4.0 floor
  and are locked at 2.4.1 from the opam index. No source pin is needed.
- GitHub Actions are pinned to full immutable commit hashes, and the workflow
  token has only `contents: read`.
- Both opam manifests pass `opam lint`. See the audit history for the
  version and scope of the latest advisory check.

The lockfile is a reviewed snapshot, not an instruction to ignore future
advisories. Updating a dependency requires regenerating the lockfile and
rerunning the dependency audit and full test gates.

## Accepted and unreachable risks

- `engine/` is the frozen JavaScript reference used by development-time
  differential tests. Production OCaml code does not execute it.
- The test shim launches a constant Node path with quoting and a fixed dispatch
  table. It is not reachable from the shipped OCaml library or JSON command.
- `find_cancellation` has a 500,000-node budget and may spend roughly 0.15
  seconds before omitting optional certificate decoration. The logical verdict
  is established before this search.
- Atomic implication and singleton search can branch exponentially. The
  default 8,000,000-unit work budget includes forced-name checks, point
  comparisons, implication traversal and joint choices. A search node
  and each attempted join reserve 64 units each for possible proof output.
  Both support directions share the limit. A local consistency proof uses
  what remains after closure. Exhaustion yields `resource_limit`. A stream test
  exercises this refusal on both query and consistency, then confirms
  that an ordinary query still works. The budget counts logical work,
  so it does not promise a fixed time or number of output bytes.
- Checked `ask` shares the same limit across the base check and both
  directions. It also reserves work for evidence and evaluation of
  returned models. A caller may lower the limit. There is no partial
  verdict on exhaustion, even after a proof. The checked operation
  omits the optional cancellation search.
- The three signed class operations use a shared 8,000,000-unit
  limit per request for search, evidence and replay. This includes
  both directions of a comparison. Local choices and joins can grow
  exponentially. Refutations are flat event arrays so their JSON depth
  is independent of the number of choices. Even a short request may
  return a proof larger than a pipe buffer. Clients must read each
  reply before sending another request.
- Rewrite equivalence is intentionally incomplete. Exceeding a truth-table
  resource budget can therefore turn a complete comparison into a documented
  rewrite result, never into a false claim of completeness.
- A regular file can wait on an unavailable network filesystem.
  [Opt-in supervision](docs/operational-safety.md#execution-conditions)
  enforces deadlines on worker results. Use trusted, single-threaded POSIX
  callers with exclusive child ownership. An uninterruptible kernel wait
  can delay reaping. Marshal is confined to the trusted fork's private
  result pipe. Apply independent transport and host resource limits.

## Audit history

- **2026-12-24**. The [Phase 35 review](docs/test-audit-editor.md)
  covered the local formatter, server and editor. The server checks the
  declared character encoding and rejects partial replacement metadata.
  Both opam manifests passed lint. All 74 locked versions matched the
  installed switch. The [OCaml advisory revision](https://github.com/ocaml/security-advisories/commit/46477496ea1e86f086371ce1a61ac67398a01b1b)
  matched the previous review. No new dependency or workflow permission.
  The sampled credential patterns matched none of 1,274 added lines
  from the five Phase 35 commits outside generated graph data.
  This limited scan cannot rule out every credential.

- **2026-12-24**. The [Phase 33 review](docs/test-audit-operations.md)
  reproduced a blocked replay worker retaining inherited pipes after
  its supervisor exited. A worker timer now backs up the parent deadline.
  Linux also requests termination on parent death. The parent checks
  the private frame length before allocating the payload. Trusted
  callbacks and separate host limits remain necessary. No dependency,
  lock or workflow change. Both manifests passed lint, all 74 locked
  versions matched the switch and the [advisory revision](https://github.com/ocaml/security-advisories/commit/46477496ea1e86f086371ce1a61ac67398a01b1b)
  matched the previous review. A scan of added lines found no matches
  for the sampled credential patterns. It cannot rule out every secret.

- **2026-12-23**. The [Phase 32 replay review](docs/test-audit-indexes.md)
  checked round-local reuse and altered proofs. Both verification
  paths rejected 1,262 changed certificates. Saved-record replay
  rejected 837 changes with the original request intact. No change
  to dependencies, lock or workflow permissions. Both manifests
  passed lint. All 74 locked versions matched the switch and the
  [previously checked advisory revision](https://github.com/ocaml/security-advisories/commit/46477496ea1e86f086371ce1a61ac67398a01b1b)
  was still current. A pattern scan of the Phase 32 commit diffs
  found no credential markers among the checked patterns. It cannot
  exclude every kind of secret.

- **2026-12-23**. The [Phase 31 review](docs/test-audit-programs.md)
  checked file types, input and output limits, terminal escaping,
  malformed records and proof substitution. A scan of 5,430 added
  lines from Phases 29–31 outside the graph and excluded files found
  no matches for the sampled key and credential patterns. The push
  workflow retains read-only permissions and pinned actions. The two
  opam manifests passed lint. All 74 locked versions matched the
  installed switch. The [OCaml advisory database](https://github.com/ocaml/security-advisories)
  still reported the [previously checked revision](https://github.com/ocaml/security-advisories/commit/46477496ea1e86f086371ce1a61ac67398a01b1b).
  The lock and runtime dependencies did not change.

- **2026-12-23**. The [Phase 29 review](docs/test-audit-evidence.md)
  checked all 52 saved operations. Replay now verifies the source
  identifier before decoding evidence or spending semantic work. An
  unreadable input stream produces a fixed file diagnostic. The module
  replay trace opened no embedded paths. An independent expected request
  remains necessary to detect substitution of an entire valid argument.
  Both manifests passed lint. The 74 locked versions matched the local
  switch and the [previously reviewed advisory snapshot](https://github.com/ocaml/security-advisories/tree/46477496ea1e86f086371ce1a61ac67398a01b1b/advisories)
  was still current. No new dependency or workflow permission.

- **2026-12-23**. The [Phase 28 follow-up](docs/test-audit-sessions.md#phase-28-follow-up)
  reviewed in-memory edits, source listing, command recovery and proof
  reuse. Each scan owns its mutable proof table. The initial index stores
  immutable data and the work charge. Tests cover short allowances and
  release of discarded programs. Retaining snapshots consumes memory.
  The REPL `lines` command includes comments and blank lines. Treat
  its output as sensitive to the same extent as the source.
- No dependency or CI change in Phase 28. Both manifests passed lint.
  The same 74 locked versions matched the installed switch and the
  [reviewed advisory snapshot](https://github.com/ocaml/security-advisories/tree/46477496ea1e86f086371ce1a61ac67398a01b1b/advisories)
  was still current. The earlier empty OSEC-2026-29 entry was a
  [reserved identifier](https://github.com/ocaml/security-advisories/commit/305304866aa382ba27e75c67e61ce88e245b22f3)
  under the [OCaml reservation procedure](https://github.com/ocaml/security-advisories#reserving-advisory-identifiers).
  It had no published package range to check at that revision.

- **2026-12-23**. The [Phase 27 follow-up](docs/test-audit-projects.md#phase-27-follow-up)
  hardened root selection. A trace showed that an ordinary file used
  in place of a directory acquired a read descriptor before rejection.
  The operating system now enforces the directory requirement in the
  open call. Traces confirmed rejection of files, links to files,
  pipes and sockets before descriptor acquisition. This is a precaution
  at the caller-selected root. No data read from that descriptor was observed.
  Project messages also display Unicode controls visibly. Raw source and
  path fields remain untrusted and need escaping when displayed.
- Checked the three Phase 27 patches for credential patterns, the twelve
  filename and directory ignore examples, 363 install entries, read-only
  CI permissions, pinned actions and the Digestif and Eqaf package recipes.
  All 74 locked versions matched the switch. The
  [advisory snapshot](https://github.com/ocaml/security-advisories/tree/46477496ea1e86f086371ce1a61ac67398a01b1b/advisories)
  was still current at review time. No matched package range applied.
  Of the two records without package fields, OSEC-2026-28 concerned
  the ocaml.org website. OSEC-2026-29 was an empty file in this snapshot
  and could not be assessed.

- **2026-12-23**. Project and compiler fingerprints use Digestif 1.4.2
  for streaming SHA-256. Its only additional package is Eqaf 0.10.
  Both moved from test-only to normal installation at the same locked
  versions, totaling about 10.9 MiB in the development switch.
  The [OCaml advisory snapshot](https://github.com/ocaml/security-advisories/tree/46477496ea1e86f086371ce1a61ac67398a01b1b/advisories)
  yielded no affected locked versions in the package ranges checked.
  Two records lacked package fields and could not be matched by that check.
  Independent review also found that parsing a conflicting import
  before rejecting its data declaration could expose the first data
  line in a diagnostic. The project now refuses the normalized path
  before opening it as source. Tests cover indirect imports, both
  commands and both output formats.
- **2026-12-23**. Reviewed the [Phase 26 module changes](docs/test-audit-modules.md#phase-26-follow-up).
  The loader now bounds input by the work remaining before decoding.
  The linker checks the shared field and byte limits while qualifying
  rules. The offline reading club example now escapes source text and
  diagnostic fields with the same renderer as the human command.
  Evidence still includes private sources. There is no new endpoint
  or dependency. The lock and the
  [OCaml advisory snapshot](https://github.com/ocaml/security-advisories/tree/70c753ab9a58d30003c3edf6cf15c2e7d2846d48/advisories)
  matched the December 20 dependency review. All 74 locked versions
  matched the installed switch. Both manifests passed lint. The
  installation manifest named 351 existing files and excluded examples,
  tests, datasets and the generated graph. The workflow still has
  read-only repository permission and pins the actions by commit.

- **2026-12-21**. Reviewed [Phase 9](docs/numerical-terms.md) from the
  typed fields through the proof checker. It has no file, network or
  process entry point and adds no dependency. Values stop at 10¹²
  and derived bounds at 10¹⁸. The first version lacked the second limit.
  A supplied certificate could add a line to itself until the value
  wrapped below zero, and `verify` then accepted a false conclusion.
  `ask` was not seen to produce such a proof. Both now stop at the limit. An independent review then found two ways to make `verify` run far past
  its budget on a hand-built certificate, by sharing values inside a
  class or by repeating a step whose large middle class cancels out.
  Classes are now paid for while they are walked, and parents on
  every use. The [Phase 10](docs/quantities.md) operations share this
  checker or its accounting. Fractions are compared without products,
  so no ratio can overflow. Parsing, class
  comparison, region counting, rule application and replay share one
  budget charged by symbol size. Tests cover values around the limit,
  exact exhaustion, recovery and forged certificates. The dependency
  audit was not repeated because the package and lock did not change.

- **2026-12-20**. The [Phase 8 follow-up](docs/phase-8-review.md)
  found two avoidable costs in local verification and evaluation.
  A supplied model now selects its exact alternatives directly.
  Refutations still require every alternative. The shared finite
  evaluator charges for symbol bytes before indexing coordinates and
  during repeated lookups. Long-key tests cover owners, memberships
  and tuples, including recovery after refusal. Both opam manifests
  passed lint. All 74 installed versions matched the lock. None
  fell in the 23 applicable package ranges in the
  [OCaml security advisory snapshot](https://github.com/ocaml/security-advisories/tree/70c753ab9a58d30003c3edf6cf15c2e7d2846d48/advisories).
  The snapshot had 39 entries with package ranges, one website
  advisory and two empty files. Checked 237 installation entries,
  read-only CI permissions and action pins. The package, lock and
  workflow did not change.

- **2026-12-20**. Reviewed [Phase 8](docs/existence.md) from the
  typed OCaml fields through the proof verifier. The operation has no
  file, network or process entry point of its own. A denied conjunction
  can require exponentially many cases. The evaluator walks them one at
  a time, charging the same work allowance for branching, ground checks
  and verification. In a separate client of the staged package, 126
  malformed, oversized or work-limited requests returned structured
  refusals and nine subsequent checks verified. Both manifests passed
  lint. Checked the 237 staged installation entries, the unchanged
  locked dependency and CI configuration, and the phase diff for
  common credential patterns. This limited pattern scan found no matches.

- **2026-12-20**. Reviewed the [support operation](docs/support.md)
  from guarded compilation through JSON and terminal rendering.
  Duplicate and misplaced fields are refused. A 100-assignment probe
  amplified a long variable name across the retained proofs. Each
  recorded binding now charges both names against the shared work
  limit. The command tests check visible escaping of zero-width
  characters in proof lines and recovery after a malformed request.
  These are work bounds, with no hard process memory guarantee.

- **2026-12-20**. The [Phase 7 review](docs/phase-7-review.md)
  found that a large fixed vocabulary made each binary search step
  scan the owner list. Search now shares the remaining names across
  branches and indexes assigned owners. Model replay checks the
  ordered list before indexing it. The legacy comparison workload
  also crossed its CPU threshold under load. Printing now validates
  each name in one pass without building a code-point array. Both
  work limits and malformed byte positions are preserved.
  The review covered 199 installation entries, the 74 locked package
  versions, and the read-only workflow with pinned actions. A pattern
  scan of 175 commits with the usual exclusions matched only the
  documented notation-printer example. This is a limited pattern scan.

- **2026-12-20**. Reviewed named unary queries from template parsing
  through enumeration and terminal output. The isolated installation
  handled 432 engine calls including 399 malformed inputs, 42 terminal
  cases and a 65,535-byte template. With 100 names the ordinary budget
  completed 13 and reported the other 87 as unchecked. With 1,024
  names the initial check refused the request. Repeated calls recovered.
  Checked 129 install entries. The manifests, lock, CI and ignore rules
  match the earlier review. The 133-commit scan repeated the documented
  notation-printer match. No new security finding was confirmed.

- **2026-12-20**. Reviewed [declarations](docs/declarations.md)
  through the compiler, engine, commands, reload and evidence. The
  isolated installation handled 650 streamed requests and 21 terminal
  control cases. This included malformed UTF-8, unsafe names, 1,024
  distinct relations of arity 32,768, refusal of the next entry and
  recovery. Declaring a count allocates no participants. Seven thousand
  incompatible uses on one line produced one mismatch. Echoed output
  can exceed input size. Fifteen large unary names in 983,054 source
  bytes produced a 9,838,835-byte compile reply including statements
  and metadata. Clients must drain each reply. Both manifests passed
  lint. Checked 123 installation entries and the unchanged dependency
  lock, CI configuration and ignore rules against the earlier review.
  A scan of 128 commits matched an OCaml variable named `token` in
  a documentation example. It calls the notation printer. No credential
  match or new security finding was confirmed.

- **2026-12-20**. Reviewed signed class commands from field validation
  and file loading through replay and rendering. No new finding.
  An isolated install rejected 665 malformed UTF-8 cases across the
  three operations, accepted the valid replacement character and escaped
  seven terminal controls. Tested line, expression, program, nesting and
  work limits followed by a valid request. Four names and five disjoint
  witnesses produced 8,228 proof events. The next three sizes returned
  only resource diagnostics. Checked 105 installation entries and both
  manifests. Dependency lock, ignore rules and read-only CI workflow
  matched the earlier review. Repeated the history scan across 124
  commits with no matches for the patterns below. This covered the
  local change and existing protections, without a live service test.

- **2026-12-20**. Reviewed the new `ask` operation from compilation
  through file, interactive and JSON-lines output. The existing file
  validation and diagnostic escaping left a gap for formula arguments
  and in-memory programs. The decoder silently turned distinct malformed
  sequences into the same quoted atom, including a match against a real
  U+FFFD. That could return a positive decision for the wrong input.
  The decoder now rejects the bytes before tokenization. Tests exercise
  arguments, quoted names, comments, program locations, session recovery
  and the valid U+FFFD control. An isolated installation passed 279
  engine requests including 266 invalid-encoding checks and five separate
  terminal-escaping examples. Reviewed the 89 installation entries,
  source caps, work limits and CI permissions. Both manifests passed lint.
  The lock and workflow match the preceding review. A repeat of the
  previous pattern scan across 117 commits found no matches outside
  excluded files. This is a local source-package review.

- **2026-12-19**. Compared the lock with 42 entries in the
  [OCaml Security Advisory Database](https://github.com/ocaml/security-advisories).
  No locked version matched an affected package range. The source install
  manifest contains the two commands and the TFL and verification libraries.
  Reviewed CI permissions, action pins, input limits and the development
  client. A pattern scan over 107 commits found no matches for private-key
  headers, common access-token formats or long literal secret assignments
  outside excluded files. This check cannot rule out all credentials.
  The earlier terminal protections covered the installed command. The
  development client still buffered entire replies and passed provider
  text into error messages and reports. Added the byte limit and protected
  output fields, tested offline with split responses, unsuccessful drains,
  malformed data, and terminal controls. Step 6.4 owns the separate work
  limit on atomic search.

- **2026-08-15:** completed the Dualithor identity cutover. The executable changes rename
  package, library, process, and runtime-schema identifiers; they do not change a parser,
  inference rule, resource limit, trust boundary, or network behavior. Both opam manifests
  pass `opam lint`; the locked path-pinned package installs successfully; installed `tfl`
  and `dualithor` probes work outside the repository; and the forced clean-cache full Dune
  suite passes.
- **2026-08-11:** audited the `f0da18c` maintenance delta and re-swept the full
  reachable product. Confirmed the new inference work budget is correctly wired
  to the public `resource_limit` class on both the `Tfl.Safe` and `Tfl.Runtime`
  boundaries, with live hostile probes (a 69-byte and a width-20,000 compound
  refused in well under a second on `query` and `consistency`, the stream
  recovering afterward). Found and fixed one real resource-exhaustion defect the
  maintenance budget missed: the `describe` operation's candidate-subsumption
  step is quadratic in the collected candidate count, and that count follows the
  program's proposition count rather than the line cap, so a legal ~9 KB program
  of ~1,000 same-subject facts ran the lockstep stream for ~6 seconds of CPU.
  The fix threads a single shared work budget through `query_term_detailed`'s
  main saturation and every pairwise `implies` search, so exhaustion now refuses
  as `resource_limit` in under a second and the stream stays synchronized;
  generator-scale inputs (≤5 candidates) stay far under the 8,000,000-node
  budget, so no differential-compared result changed. Pinned by a
  `test/test_program.ml` regression that fails if either saturation loses the
  shared budget, and by a `test/test_cli.ml` process-boundary gate (added in the
  same-day test audit) that fails if a dense-program `describe` is answered
  instead of refused as `resource_limit`. No secret, command-injection,
  path-traversal, network, or CI exposure was found; the legacy OpenRouter client
  remains dev-only and TLS-verified.
  A test audit the same day falsified the invariant-guarding suites (work-budget,
  request-size, terminal escaping, regular-file, and verdict tests) — every
  mutation was caught — and found no worthless or wrong-target test.
- **2026-07-30:** restricted the CI token to `contents: read`; identified and
  then bounded cancellation search.
- **2026-08-01:** added ignore and CI tracking guards for licensed corpora and
  cached model data; recorded parser and equivalence amplification risks.
- **2026-08-10:** audited the Phase 2 delta (the `Tfl.Runtime` production API,
  the JSON-lines commands, and their process boundary) with live
  hostile-input probes: million-level JSON nesting, oversized requests,
  premise floods under the request cap, terminal-control and invalid UTF-8
  bytes in program text, saturation-heavy term descriptions, and over-deep
  query nesting. Every probe was refused with the documented class and the
  process stayed synchronized; invalid bytes are replaced with U+FFFD before
  any echo, so replies remain valid UTF-8 JSON. Confirmed `unknown` never
  carries fabricated support, engine refusals classify as `outside_fragment`
  rather than `internal`, the package rename left CI's pinned, read-only,
  path-based workflow intact, and the commit adds no secret or stale-name
  leak. No new finding; no code change required.
- **2026-08-10:** audited the Phase 3 `.tfl` loader and human command. Concrete
  hostile filenames proved raw ESC/newline terminal injection, and a named-pipe
  probe proved that `open_in_bin` could wait indefinitely before the documented
  byte bound began. Fixed both boundaries with visible field escaping and a
  nonblocking, descriptor-verified regular-file loader; added direct FIFO,
  symlink, control-path, malformed-byte, and invalid-path regressions. Expanded
  dotenv ignores and CI tracking guards to every naming variant. Moved the
  legacy Lwt/Cohttp/TLS/Mirage graph behind `with-test` throughout the generated
  manifest and transitive lock, leaving the installed commands network-free.
  The locked dependency solve, full forced suite, opam lint, and an
  isolated-prefix install/check/query all passed under OCaml 4.14.4.
- **2026-08-10:** mutation-audited the Phase 3 regression tests after the
  security fixes. Ten deliberately invalid boundary changes initially survived:
  install-name drift, removal of nonblocking/close-on-exec/post-open checks,
  unbounded file reading, wrong output streams, truncated diagnostics, duplicate
  machine flags, incomplete control escaping, uppercase suffix acceptance,
  regular-symlink refusal, and internal-status misclassification. Added
  deterministic regressions for every case plus a clean non-test installation
  job that rejects any dependency beyond Dune and `yojson` before installing and
  invoking the public `tfl` executable outside the checkout.
- **2026-08-09:** audited the full working session and complete 70-package
  dependency graph. Fixed streaming request allocation, duplicate parser
  tokenization, proposition/program/argument size bounds, DNF output and work
  amplification, terminal-control names, public `resource_limit`
  serialization, non-object JSON crash handling, vulnerable compiler and
  crypto floors, the dependency lockfile, immutable Actions pins, local `.env`
  permissions, and stale security documentation. Revalidated the hardened port
  with all 18 differential gates (884,000 generated inputs plus the corpus) in
  the locked OCaml 4.14.4 switch. No secret exposure, command injection, path
  traversal, authentication/session defect, or HTML injection surface was
  found in the current reachable product.
