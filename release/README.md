# Term Logibra for Ubuntu 24.04 on x86-64

Download the archive and checksum from the
[Term Logibra 1.1.0 release](https://github.com/kserrec/logibra/releases/tag/v1.1.0).
Compare the digest with a separately trusted copy when available.
A matching checksum alone cannot establish who produced a file.

## Try the archive

Start in a fresh directory containing just the two download files. Run
the following in a UTF-8 shell. Stop if a check fails or the destination
already exists.

```sh
sha256sum -c logibra-1.1.0-linux-x86_64.tar.gz.sha256 &&
mkdir logibra-1.1.0-linux-x86_64 &&
tar -xzf logibra-1.1.0-linux-x86_64.tar.gz --strip-components=1 -C logibra-1.1.0-linux-x86_64 &&
cd logibra-1.1.0-linux-x86_64 &&
sha256sum --quiet -c SHA256SUMS
```

Run the commands directly from the extracted directory or install them
to a new directory you own. This example uses a private versioned
directory. It leaves other commands called `tfl` and shell startup files
alone. The PATH change applies to this shell.

```sh
mkdir -p "$HOME/.local" &&
mkdir "$HOME/.local/logibra-1.1.0" &&
install -m 755 bin/tfl bin/logibra-engine bin/logibra-lsp "$HOME/.local/logibra-1.1.0/" &&
export PATH="$HOME/.local/logibra-1.1.0:$PATH"
command -v tfl
tfl --help
```

Start the [tutorial](../docs/tutorial.md) from this extracted directory.
See the [manual](../docs/v1.md), [error guide](../docs/errors.md) and
[changelog](../CHANGELOG.md). The commands use the system C and math
libraries. They need no compiler, Python, account or network.
`logibra-engine` reads JSON lines and `logibra-lsp` speaks the editor
protocol. Keep their inputs and proof records private.

## Upgrading from 1.0.0

The two versioned installation directories can coexist. Check `command -v tfl`
before reviewing a project. The compiler changed, so a saved 1.0.0 project
fingerprint will differ even if the project files and proof are identical.
Keep the old build and approval for historical checks.

After reviewing the compiler, source files, declared data and work limit,
use `tfl check --json` with the manifest path and the same `--max-work`
setting to obtain the proposed fingerprint. Save it separately only
after approval. Use
[`--expect-fingerprint`](../docs/projects.md#checking-a-saved-fingerprint)
to require it when asking, exporting or replaying. Do not automatically
replace an approval when a command reports `different_build`.
Version 1 evidence records need no format conversion.

## Optional offline checks

From the extracted directory run the compiled tour and replay records.
The 22 sections check their own results. The record stream contains
complete sources including private module text.

```sh
checks/tour
```

For the [comparison checks](../bench/compare/README.md), use Python 3.12
with its standard SQLite module and the system `cmp` command. This
reruns native questions and checks the saved competitors, witnesses
and scores. It neither installs optional solvers nor reruns the original
timing experiments.

```sh
sh checks/compare.sh
```

`BUILD.json` identifies the source commit and build dependencies.
`SHA256SUMS` covers the other files in the extracted tree. The MIT
license is in `LICENSE`. Linked components have notices in `licenses/`.
For source-only links and developer commands in the guides, use the
matching revision of [the repository](https://github.com/kserrec/logibra).

## Build and test from source

Use the [source build instructions](../README.md#build-and-test-from-source)
for the matching commit when compiling OCaml clients or running live
comparisons. The offline comparison check always uses the bundled
executable, even if another `tfl` appears on PATH.

## Uninstall

After closing the programs, remove only the three copies you installed.
The last command refuses to remove a directory containing anything else.
Start a new shell to clear the temporary PATH entry. Keep your programs
and data separate from the download and extracted files.

```sh
unlink "$HOME/.local/logibra-1.1.0/tfl"
unlink "$HOME/.local/logibra-1.1.0/logibra-engine"
unlink "$HOME/.local/logibra-1.1.0/logibra-lsp"
rmdir "$HOME/.local/logibra-1.1.0"
```
