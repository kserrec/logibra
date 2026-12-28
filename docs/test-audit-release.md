# Term Logibra 1.0.0 post-release review

The published Ubuntu archive passed the checks below. Two gaps in
the tests could have let a later release regress. The revised tests
run the actual installation instructions and check work limits after
loading succeeds. No changes to the engine, command, evidence format
or published files were needed.

The [engineering rules](../CLAUDE.md) say “Tests protect concrete
threats” and “Public operations are total and bounded.” The
[project command contract](command-line.md#project-ask) distinguishes
work spent building the project, answering the question and checking
the proof. Each stage receives the caller's limit separately.

## Work limits

The original one-unit test stopped before a question could run. In
a disposable copy, removing the work limit from the question still
passed all 75 command tests. A small direct fact also demonstrated
the effect of losing the proof-check limit. Asking took 9,332 units.
Checking the proof including relinking required 11,813. With the
check running at its default allowance, a caller offering only 9,332
could get a verdict. The released command correctly refused.

The new [command test](../test/test_tfl_command.ml) measures the work
on its own fixtures. In the reading club the three observed minima
were 18,630 for the build, 116,827 for supplied replay and 195,954 for
the checked answer. The measurements apply to this revision.
Future releases may spend different amounts of work. A second fixture reverses the relative
costs of answering and checking. A larger declared data file makes
the build exceed a limit that otherwise suffices for replay.

Each row below changes one call in [the command](../bin/tfl_command.ml)
in isolation. Restore the exact source and rerun the command suite
before the next change. The original assertions missed all five omissions.
The revised test caught all five. Restoring the code produced 76 passes each time.

| Change in the temporary copy | What detected it |
|---|---|
| Omit the limit on `Modules.build` inside `project_request` | The effective limit belongs to the fingerprint. The answer and explicit build must agree. |
| Omit the limit on `Modules.ask` | With one unit less than the measured question, replay succeeds and asking must refuse. |
| Omit the limit on `Evidence.check_detailed` in `run_project_ask` | The direct fact fits the question allowance but its proof check must refuse. |
| Give `run_replay` the default limit for a supplied project | At the measured build cost the build succeeds and verification must refuse. |
| Give only the replay branch's `project_request` the default limit | A data file pushes the rebuild over budget. With enough work the original proof must still verify. |

A refusal must report exit 2 and `resource_limit`, with no usable
verdict, outcome or source identifier. Existing tests already caught
two controls. Dropping the expected request changed `inputs` from
`supplied` to `embedded`. Returning the build fingerprint in place
of the logical source identifier disagreed with the replay summary.

## Released and development commands

Compared the [download](https://github.com/kserrec/logibra/releases/tag/v1.0.0)
with a clean development build from `1af98bf`. Both use the same
inference and verification code. This checks compatibility between
builds. It cannot establish soundness independently.

- The tour generated identical streams from the two roots. The tour
  reads example files by relative path. An initial invocation from an
  empty directory failed at `examples/readers.tfl`. Running each tour
  from its documented root worked. Both commands produced byte-identical
  JSON summaries for each of the 96 generated and 52 frozen records.
- A temporary copy of the [reading club](projects.md) used a path
  containing a space. The questions covered Ada's eligibility, its
  denial and Ben's eligibility. Appending `±Ada*−Staff` to `people.tfl`
  created a conflict. Both commands agreed on yes, no, open and
  conflict, the exported bytes and the supplied and embedded summaries.
- Checking Ada's eligibility proof against `±People.Ada*+People.Reader`
  failed even though that answer was also yes. Moving the entry to a
  differently named file with identical contents or adding a comment
  to any reachable file also invalidated the original request.
- A normalized `./club/main.tfl` preserved both identities. Declaring
  an empty roster and then changing its bytes twice produced three
  further build fingerprints and the same proof. Naming a missing
  roster gave a file error on supplied replay. Embedded replay still verified the recorded answer.

When the exact data inputs matter, retain the [build fingerprint](projects.md#fingerprint-encoding)
as well as the evidence and original question.

## Installation instructions

The old check copied three programs with its own command. Removing
`bin/logibra-lsp` from the bundled README's install command and renewing
the checksums still passed that check. Running the altered instructions
left the language server absent. The [revised check](../release/check.sh)
extracts the guide from the trusted archive, verifies file hashes and
commit first, then exercises the actual setup and removal commands.
It rejected the omitted command and identified it by name. Omitting
the final `rmdir` in a separate copy also failed the check. A wrong
revision stopped before running any guide command.

A fresh reviewer found that sourcing the commands in the checker
could hide an undocumented dependency on its shell variables. In a
disposable archive, changing the uninstall command to use `$prefix`
passed because the checker defined it. The revised test runs the
guide snippets in separate Bash processes with only the temporary
home, search path and locale supplied. The altered guide then failed
at the undefined variable.

The clean run uses an offline container and a temporary home whose
path contains a space. It checks the location and exact bytes of each
installed command from outside the extraction directory and requires
the install directory to disappear after removal. Only use this
script with a trusted build in a disposable environment.

## Archive reproduction

The local archive for `45080b7` and both builds in each of the
[next](https://github.com/kserrec/logibra/actions/runs/51704591420/job/159833862557),
[main](https://github.com/kserrec/logibra/actions/runs/51705265529/job/159836054365)
and [tag](https://github.com/kserrec/logibra/actions/runs/51705260985/job/159836041041)
jobs recorded the same SHA-256 as the published file.

```text
b1b93cbc7971fbde2add4ab28db5a96fc5649ba0f3e79cc6842733eef11b88c2
```

Those jobs used the locked build on Ubuntu 24.04 x86-64. The check
compares logged digests with the actual download. It makes no claim
about other compilers, operating systems or signatures.

## Repeat the checks

Use a [test switch](../README.md#build-and-test-from-source) for the source
tests. See the [distribution procedure](distribution.md#test-before-publication)
for the two archive checks. When checking the 1.0.0 archive with the
[reviewed script](https://github.com/kserrec/logibra/blob/2a9baf2fa74bde46e05a217c278b80f341008fe5/release/check.sh),
supply the commit from `git rev-parse 'v1.0.0^{commit}'`.
A development archive built at a later commit has a different build
record and digest even if the executables are identical.

```sh
opam exec -- dune runtest test/test_tfl_command.exe --force
opam exec -- dune build @examples/offline @bench/trials/recorded @bench/compare/verify --sandbox=copy --force
```

See the [run record](../LOG.md#step-386) for repeat counts and timing.
