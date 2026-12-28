# Building and testing Term Logibra 1.1.0

Version 1.1.0 targets Ubuntu 24.04 on x86-64. Other operating systems,
architectures, older C libraries and musl are unverified. The
[installation guide](../release/README.md) covers the portable directory
layout, local installation, checks and removal. The [locked source
workflow](../README.md#build-and-test-from-source) remains available.

## Build from a reviewed commit

Use the locked opam switch on the target system with Git, Python 3.12,
GNU binutils and the ordinary OCaml build tools. Start at the repository
root on the exact revision to distribute. Use a new output directory.

```sh
opam install . --deps-only --locked --yes
opam exec -- python3 -ESB release/build.py _build/release
```

The [builder](../release/build.py) reads a restricted Git archive of
HEAD into a fresh directory. Local modifications and untracked files
are excluded. It checks the builder against that revision, both package
versions, all eleven non-test entries in the lock and the active compiler
and Dune versions. It builds six native targets in the release profile.
Three commands go in `bin`. A tour and two comparison workers go in
`checks`. The three public commands require no benchmark dependencies.
No test client, solver, network library or compiler is installed by
the three-file copy.

The builder writes separate copies without debug information or the
variable GNU build ID. Use the commit in `BUILD.json` and the hash of
the actual packaged bytes to identify a binary. The builder verifies
that each ELF file declares only `libc.so.6` and `libm.so.6` as needed
libraries and rejects embedded library search paths. These libraries
and the system loader come from the host. The checks concern declared
dependencies. They cannot certify the whole host or compiler.

| Linked component | Locked version | Notice in the bundle |
|---|---|---|
| OCaml runtime and standard libraries | 4.14.5 | `licenses/ocaml.txt` |
| Yojson | 3.0.0 | `licenses/yojson.txt` |
| Digestif | 1.4.2 | `licenses/digestif.txt` |
| Eqaf | 0.10 | `licenses/eqaf.txt` |

Keep the archive, adjacent SHA-256 file and tested commit together.
The archive contains the project license, component notices, a build
record and internal checksums. The builder fixes archive ordering,
modes, ownership and timestamps. CI requires two fresh builds on the
same runner to produce identical archives. For `v1.0.0`, the
[release host and three CI jobs](test-audit-release.md#archive-reproduction)
reported the same SHA-256. This result is specific to those builds.
A checksum identifies bytes. Check provenance through a trusted
distribution channel before running any program. The archive contains
no signature.

## Test before publication

Use the [check script](../release/check.sh) only with trusted build
output. It executes shell commands from the bundled installation
guide and tutorial. In a disposable Ubuntu environment with Python
and SQLite, the following exercise also checks the recorded comparisons.

```sh
bash release/check.sh "$PWD/_build/release" "$(git rev-parse HEAD)" comparisons
```

For a clean installation with **no** development tools, use a disposable
container. The image must already be available for a fully offline run.
The input mounts are read-only. There is no repository mount.

```sh
docker run --rm --network none --read-only --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:exec,nosuid,nodev,size=512m -v "$PWD/_build/release:/release:ro" -v "$PWD/release/check.sh:/check.sh:ro" ubuntu@sha256:561618e2c15bf2397621dd04f96926663a3b5616c189cf7e38db7e82f5c538ea bash /check.sh /release "$(git rev-parse HEAD)" clean
```

The clean check rejects a preinstalled toolchain or command. It checks
the revision and file hashes, then runs the guide's extraction and
installation commands in a fresh directory in a temporary home with
a space in its path. Installation and removal use separate Bash
processes without the checker's variables. The check compares all
three installed commands with the verified originals and resolves
their bare names from another directory. It starts the engine and
editor protocol, runs the tutorial and checks both family questions. An edit to an
import must invalidate a supplied-request replay. A different work
limit must stop guarded questions, export and replay even when the
logical request stays fixed. The script restores
the disposable example, checks 96 tour records and 52 frozen records,
rechecks file hashes and runs the guide's uninstall commands.
The installed directory must be gone.
The container discards the scratch tree at exit.

The [comparison driver](../release/compare.sh) repeats native work and
validates stored observations. [Live competitor runs](../bench/compare/README.md#reproduction)
are separate. Published timings belong to their recorded environments.
[CI](../.github/workflows/ci.yml) checks the locked installation, an
external OCaml consumer and the Python-enabled archive test. It does
not publish artifacts or tags.

For the historical 1.0.0 archive, use the [1.0.0 checker](https://github.com/kserrec/logibra/blob/2a9baf2fa74bde46e05a217c278b80f341008fe5/release/check.sh)
with its matching release commit. The current checker requires 1.1.0.

## Release decision

Run the [completion check](../PLAN.md#version-1-completion-check) and
review the results before seeking approval. Keep candidate work on
`next`. If a promotion or release edit changes the commit, rebuild and
repeat the checks on that exact revision. After approval compare the
downloaded archive with the tested digest and repeat the clean test.
