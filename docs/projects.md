# Reproducible projects in Term Logibra

To check the [reading club](modules.md) and inspect its compiled rules,
run these commands from the checkout with `tfl` installed.

```bash
tfl check examples/reading_club/logibra.json
tfl build --json examples/reading_club/logibra.json
```

Both commands build in memory and write to standard output. A check
reports the build identity. A JSON build also prints the linked program.
The commands create no files or cache. Keep build output as private as
the original modules.

## One project, one entry

Select a project by giving the exact path to its `logibra.json`.
The containing directory is the project root. One entry file supplies
the module identity and the scope for questions. Its imports determine
the rest of the program. This gives the existing [module loader](modules.md#loading-a-snapshot)
one root, one entry and one theory without a search path.

Here is the [reading club manifest](../examples/reading_club/logibra.json).

```json
{
  "schema": "logibra-project-0.1",
  "language": "core-0.1",
  "profile": "positive-rules-0.1",
  "entry": "club/main.tfl",
  "data": []
}
```

The entry declares `Main`. Its import of `../people.tfl` resolves to
`people.tfl` at the project root. The other import resolves to
`club/members.tfl`, which also imports People. The linked order is
People, Members, Main. People contributes its premises once.

Project selection is explicit. Resolve a relative manifest argument
against the caller's working directory when opening the root. A short
relative argument still works when the absolute working-directory path
exceeds the platform's path buffer. Never search parent
directories, inspect an ambient manifest or read options from the
environment. A [single-file command](command-line.md#commands) such as
`tfl check readers.tfl` ignores even a malformed `logibra.json` beside
the file. A project request with a missing manifest fails without
falling back to a single file.

## The five fields

Use a single UTF-8 JSON object without a byte order mark. Include
each of the five members exactly once. Compare names after JSON
escape decoding. Reject duplicate or unknown
members, missing values, wrong types, invalid Unicode, comments,
trailing commas and trailing non-whitespace. No defaults or version
ranges apply.

| Member | Required value |
|---|---|
| `schema` | The string `logibra-project-0.1`. This edition selects the [`modules-0.1` host syntax](modules.md#file-and-graph-contract). |
| `language` | The string [`core-0.1`](core-language.md) for the underlying TFL expressions. |
| `profile` | Either `positive-rules-0.1` or `acyclic-rules-0.1`. Every reachable module header, including the entry, must match exactly. |
| `entry` | One root-relative path string ending in lowercase `.tfl`. Its header supplies the name, so the manifest cannot rename a module. |
| `data` | An array of distinct root-relative file path strings. Use `[]` when there are no external inputs. |

Declared data contributes its path and exact bytes to build identity.
An empty file is a valid input and differs from an absent declaration.
Data may contain arbitrary bytes. Diagnostics and build summaries must
omit its contents. For example, `"data": ["roster.csv"]` requires that
file at the root. Its extension selects no decoder and a row naming
Ben creates no premise, binding or declaration.
The separate [mapping contract](data-import.md) defines how clients
explicitly introduce facts.

## Resolving and checking inputs

1. Open the selected root once, requiring a directory at open time.
   The caller may select a symlink to a trusted directory as the root.
   Apply the [module filesystem rules](modules.md#file-and-graph-contract)
   to the manifest, sources and data. Open regular files relative to
   pinned directories, reject symlinks below the root and never open
   dotenv names. The caller chooses the trusted root and must trust
   its hard links and mounts.
2. Check all field types, versions and path spellings before opening
   any named input. Decode JSON escapes before checking paths.
   Resolve entry and data paths from the root. Resolve imports from
   the importing file. Use slash separators and the module rules for
   lexical normalization, including rejection of escapes above the
   root. A data path must end in a filename, excluding `.` and `..`,
   and has no required suffix.
   Paths are literal, with no pattern, variable or home expansion.
3. Compare normalized paths by their UTF-8 bytes. Preserve case and
   Unicode spelling. Reject duplicate data paths even if written
   differently, such as `roster.csv` and `./roster.csv`. Reject
   `logibra.json` and the entry itself as data.
4. Load and validate the module graph in the [specified order](modules.md#file-and-graph-contract).
   Reject any overlap with data before opening an imported path as
   source. Check each module profile against the manifest. Read data files
   in ascending normalized path order. Use the same bytes for validation,
   compilation and build identity. Never reopen an input merely to
   compute its fingerprint. Concurrent edits can still affect which
   bytes are read, as with the module loader.

Limit the manifest to 65,536 bytes and two container levels, the
object and its data array. Limit data to 128 files and 1,048,576 bytes
combined, separate from the [module graph limits](modules.md#bounds-and-acceptance).
Apply the 4,096-byte path limit before and after normalization and
the 128-component limit after normalization. Charge parsing, path
work, input bytes, linking and output to one project budget of at most
eight million work units before expansion. A failed request publishes
no partial build.

Report invalid encoding at the first malformed byte. For malformed
JSON or fields, give the manifest location and the offending member
or array index when available. For a missing member, name the field
and point to the object. An unsupported version or profile must
identify the rejected value. A profile disagreement must identify
both the expected profile and the conflicting module header. Report
inaccessible inputs at their declaration or import, retaining the
target path. Preserve source diagnostics inside modules. Distinguish
file, syntax, compatibility and resource failures from logical results.

Rejected versions and profile values appear in quotes, including the
empty string. A project error message escapes control and formatting
characters, line separators and invisible Unicode marks. The original
path, source excerpt and character positions remain available separately.
A shared work limit can stop a build during declaration validation,
before any question is asked.

### Missing configuration

Both commands exit with status 2 for a missing manifest or invalid
project input. In JSON mode inspect `errors[0].source`, `class`,
`message` and `span`. A failed build omits `program`, `project` and
`fingerprint`. Fix the named input and rerun the same command.

| Diagnostic | Where to look |
|---|---|
| Cannot read project manifest | Check the exact path from the current working directory. Include the filename `logibra.json`. |
| Missing project member | The span starts at the opening brace. Supply the named field, including `data` even when empty. |
| `entry` or `data[i]` followed by a file error | The span selects the original string. The index is zero-based in the written array, even though reads use sorted paths. |
| A file error at an import | The path is relative to the importing module. The message includes the normalized target. |
| Project expects a different profile | Compare the reported module header with the manifest and the other reachable modules. |

## Build output

On success the [command envelope](command-line.md#structured-output)
contains a `project` object and a `fingerprint` string. The project
records the schema, compiler identity, language, profile, normalized
entry, `options.max_work`, dependency-first `modules` (each with
`name` and `path`) and sorted `data` paths. The CLI accepts work limits
from 1 to 8,000,000. The library caps larger requests at 8,000,000.

`build --json` adds `program.source` and `program.rules`, the checked
inputs to the rule engine. Names are qualified, including private ones.
Each rule has an ordered array of body strings and one head string.
The artifact omits data contents, comments, timestamps, absolute paths
and the work spent reading the particular JSON spelling.

Use [project-ask](command-line.md#project-ask) to ask in the entry module.

```sh
tfl project-ask examples/reading_club/logibra.json '±People.Ada*+Eligible'
```

OCaml callers can ask the entry module a question directly.

```ocaml
let eligible path =
  let module M = Tfl.Modules in
  Result.bind (M.build path) (fun p ->
      M.ask p.snapshot "±People.Ada*+Eligible")
```

`M.program p.snapshot` returns the linked source and rules. The snapshot
keeps the original source records for [replay](modules.md#questions-and-replay).
`p.work` counts the build separately from later questions.

### Fingerprint encoding

Prefix each byte string with its byte length in ASCII decimal, a colon,
then the bytes themselves. Counts are decimal strings framed the same
way. Use no padding or separators between items. The fingerprint is
`sha256:` followed by the lowercase SHA-256 digest of this sequence.

1. Schema, compiler identity, language, profile, normalized entry,
   the literal `max_work` and the effective limit.
2. Module count, then name, path and exact source bytes per module in
   link order.
3. Data count, then path and exact bytes per file in ascending path order.

The [compiler stamp](../tools/compiler_stamp.ml) uses the same framing
and the prefix `logibra-sha256:`. It covers the OCaml, Yojson and Digestif
versions followed by the sorted relative paths and bytes of the
[declared compiler inputs](../lib/tfl/dune). Paths are relative to
`lib/tfl` with the local `./` prefix removed before sorting. Include
new kernel sources in that rule. An identity comparison assumes a trusted compiler and
inputs. A fingerprint supplies no signature or guarantee of authorship.

## Checking a saved fingerprint

**Since 1.1.0.** Suppose a reviewer approved a
project that declares a roster. Editing one row changes the project's
build fingerprint. The roster supplies no logical premises, so replay
of a proof about the same source files and question can still succeed.
Use `--expect-fingerprint` to require both checks in the same operation.

The move from 1.0.0 to 1.1.0 changes the compiler identity and therefore
the project fingerprint, even when project files, answers and evidence
bytes stay identical.
After a compiler upgrade, a saved pin for a different build will fail
with `different_build`. Review the new compiler and project inputs,
run `tfl check --json` with the project path and save the new fingerprint
only after approval. Keep the old pin with the old build. Never retry a
failed approval check by automatically substituting the current ID.

Here is a Bash example from the source checkout or a matching bundle.
It uses Python 3 only to read a JSON field. In a review workflow keep
the approved fingerprint separately and reuse it later. Recomputing it
from the files under review would miss changes since approval.

```sh
(
  set -e -o pipefail
  project=examples/logibra.json
  goal='±Mei*+(PathsV1.Reach±Eve*)'
  approved=$(tfl check --json "$project" |
    python3 -I -c 'import json, sys; print(json.load(sys.stdin)["fingerprint"])')
  tfl project-ask --expect-fingerprint "$approved" "$project" "$goal"
  tfl evidence project-ask --expect-fingerprint "$approved" "$project" "$goal" |
    tfl replay --json project-ask --expect-fingerprint "$approved" "$project" "$goal"
)
```

Expect `yes` and a replay summary with `inputs` set to `supplied`,
`outcome` set to `yes` and the approved `fingerprint`. The `source_id`
covers the logical request, including the question. The fingerprint
covers the [build inputs](#fingerprint-encoding), including the compiler
identity, effective work limit and declared data. Reordering JSON fields
or relocating the project preserves it. A different goal still requires
its own proof even if the answer is the same.

Each command compares the supplied fingerprint with the same build it
uses for the operation. This checks the current project. It cannot prove
which historical build produced an existing record, identify the author
or prevent a subsequent file edit. To require a specific build at both
ends, check the saved fingerprint on export and again on replay. See
[command options](command-line.md#project-ask) for work and byte limits.

## Reproducibility checks

Two builds are equivalent when the compiler identity, effective options,
decoded version and profile fields, normalized entry, ordered module
identities, paths and exact source bytes, and sorted data paths and
bytes agree. Project location, timestamps, JSON formatting, member
order and data array order have no effect. Source comments count
because [proof replay](modules.md#questions-and-replay) retains them.
The build fingerprint identifies these inputs.

Use the reading club as the first clean-build comparison. For the
original inputs check Ada's eligibility (`yes`), Ben's (`open`),
the refused private reference to Staff and replay of both answers.
Record completed and refused requests, work, proof size and elapsed
time separately. Compare the compiled program and fingerprint across
the following changes, starting each case from a clean copy. On every
successful build repeat those checks with the expected changes below.

| Change | Required outcome |
|---|---|
| Relocate the directory, change working directory, write `./club/main.tfl` for the entry and reorder JSON members | Same program and fingerprint |
| Add an unreferenced `roster.csv` containing `Ben` and a newline | Same program and fingerprint |
| Add that file and list it in `data`, then change one byte in it | Each change to the declared inputs changes the fingerprint. Both verdicts stay the same. |
| Declare two files and reverse their array order | Same program and fingerprint as the other ordering |
| Append a comment to `people.tfl` | New fingerprint and source evidence, same verdicts |
| Append `±Ben*+Staff` to `people.tfl` | New fingerprint. Ben becomes eligible and the old evidence fails against the new snapshot. |
| Change only the manifest profile to `acyclic-rules-0.1` | Refuse the mismatch with Main even if the rules could pass the other profile |
| List both `roster.csv` and `./roster.csv`, or list `people.tfl` as data | Refuse duplicate inputs or a source used as data |
| Declare 128 files totaling exactly 1,048,576 bytes, then add a byte or a 129th file | Accept the boundary and refuse either excess with a resource diagnostic |
| Omit `entry`, repeat a key, declare an escaping path or list a missing file | Refuse each case, publish nothing, then succeed after the input is restored |
