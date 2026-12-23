# Project build verification

The [engineering rules](../CLAUDE.md) say “Tests protect concrete
threats” and “Public operations are total and bounded.” This review
covers the [project contract](projects.md), compiler identity, build
and command output in Phase 27. Single-file inference is unchanged.

## Independent comparisons

Two clean directories received the named source files and reading
club inputs, with no Git metadata or previous build products.
One used Dune's package release build, the other its development build.
Their installed commands produced identical 996-byte JSON builds from
different working directories. A separate Python implementation using
`hashlib` reproduced the two [framed digests](projects.md#fingerprint-encoding).
The compiler inputs included all 97 kernel implementation, interface
and C files, the library's Dune file and the stamp generator.

The first independent calculation differed because Dune passed local
paths with a leading `./`. Including that prefix reproduced the original
digest. The generator now removes it before sorting. Adding a comment
to the linker in one isolated copy changed the compiler and project
digests while preserving the program. Restoring the exact bytes
restored the full original output.

A separate OCaml consumer checked both snapshots and replayed the first
copy's evidence on the second. The [project tests](../test/test_projects.ml)
also submit the returned source and rules directly to the rule engine
and compare the whole certificate. The [command tests](../test/test_tfl_command.ml)
compare the actual process output with reordered JSON and data, a
different working directory and conflicting ambient files.
See [work, size and elapsed time](../LOG.md#step-273).

## Review findings

- Reading an import before checking for overlap with data could quote
  a record as source in a diagnostic. Both command formats reproduced
  this failure. The loader now checks normalized paths before reading.
  Missing, valid, malformed and binary targets report the same data
  declaration. An indirect import exercises both commands and streams.
- A missing input now identifies the manifest, entry or original data
  index. A trailing comma after 128 paths used to report a 129th file.
  The parser now distinguishes a missing string from another path.
- The original tests could miss an omitted compiler identity, entry
  path or output charge. A hand-framed binary example pins the exact
  digest fields. A second check measures the ordinary module loader's
  minimum work and requires the project to cover source hashing and
  the expanded program on top of that amount.
- Incomplete JSON examples could be rejected for missing members alone.
  A manifest symlink led to an entry that was itself missing. Complete
  fixtures now isolate those failure causes. The command tests compare
  all expected module names and relative paths.
- Direct generator checks catch changes to the sort order, path
  normalization, source bytes and either dependency version. Dune's
  copy sandbox exposed a missing runtime dependency on the generator.
  The revised test declares it and passes there.

## Test strength and repeatability

Temporary changes in separate copies each ran against one focused
suite. Each experiment restored the exact file and repeated that suite
before the next change. The final checks detected all 33 changes,
including one substitution of a regular manifest for the symlink fixture.

| Area | Changes detected |
|---|---|
| Identity and work | Substitute an empty data path, data bytes, entry or source, omit the source feed, fix the compiler or work limit to a constant, reverse the data traversal or omit the output charge. |
| Parser and input checks | Relax the manifest, aggregate data or file count caps, accept duplicate keys, trailing text, either trailing comma or an in-object comment, count the trailing comma as a file, skip profile or overlap checks, or replace the symlink. |
| Diagnostics and commands | Force the first data index, omit the separator's field or index, point an overlap at the entry, leak the linked program through check, print the invocation path or omit module paths. |
| Compiler stamp | Ignore local path normalization, source contents, ordering or Digestif version, or sort before normalization. |

Other checks, including ordinary proof replay and the existing
single-file suites, ran without deliberate faults in the inference
engine. No test was removed. Timings below cover three runs of the
final executables, in seconds.

| Suite | Groups passed each run | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|---:|
| Projects | 12 | 0.341 | 0.362 | 0.335 |
| Modules | 24 | 0.800 | 1.022 | 1.039 |
| Source files | 12 | 0.061 | 0.071 | 0.048 |
| Commands | 43 | 2.917 | 2.671 | 2.528 |
