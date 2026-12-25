# Step 42.3 · Preparing and checking project questions

[Protocol](project-protocol.md) · [Fixtures](project_cases.py)
· [Builds](project_builds.py) · [Client](project_probe.ml)
· [Collection](project_trial.py) · [Report](project_report.py)
· [Phase 42 checks](../../LOG.md#step-423)

**Keep the current project implementation.** Retaining the compiled
program saved 7.22% to 17.30% of the bytes allocated per checked
project answer. Six of seven projects exceeded the limit for extra
retained memory. The clocks were too noisy to establish a speedup.
The private build also changed project fingerprints. No private
Phase 42 experiment qualifies for integration.

## Where preparation repeats

The test project imports People directly and through Members.
The first question asks whether Ada is a Member. The only rule makes
Readers members. The three sizes have 0, 16 or 64 extra copies of the
same unrelated Staff fact. This changes the parsing load with the
same number of people and rules. It is a synthetic test of duplicate
work, with very little reasoning.

In the middle case, [the loader](../../lib/tfl/module_graph.ml) read
five inputs totaling 710 bytes. Each reachable module was read once
even though two imports spelled its relative path differently.
The other two files were the manifest and a roster. The
[build fingerprint](../../lib/tfl/project_build.ml) uses the loaded
module sources and reads declared data in normalized path order.
No extra filesystem pass was needed to compute it.

The [linker](../../lib/tfl/module_link.ml) checks claims against
declarations, compiles the linked text and checks the rule fields.
The [first question](../../lib/tfl/modules.ml) starts a new evaluation.
The [rule engine](../../lib/tfl/rule_engine.ml) compiles the same text
again and then compiles the extended program after deriving Member.
Before returning a project answer, the CLI checks the proof against
a reconstruction from the request. That repeats both link and
evaluation on the supplied sources without opening the files again.

The private variant carries the immutable runtime program from
successful validation into evaluation of that snapshot. The generated
local function uses the same evaluation loop and pays the same
source charge before preparing the ground problem. Each independent
build and evidence check still constructs its own snapshot. The
additional value has the lifetime of the retained snapshot and
can be used on subsequent questions to that snapshot. There is no
global cache, lookup by path, delayed validation or new public entry
point. This experiment leaves rule parsing and later rounds alone.

| Middle project, one checked answer | Parent | Private |
|---|---:|---:|
| Bytes returned by file reads | 710 | 710 |
| Module header and body parses | 6 | 6 |
| Linked claim checks including questions | 36 | 36 |
| Rule field parses | 8 | 8 |
| Compilations of the initial program | 4 | 2 |
| Compilations after deriving Member | 2 | 2 |
| Bytes submitted to runtime compilation | 3,756 | 2,526 |

The [traces](project/checks.jsonl) record successful read lengths
and runtime compilation lengths and digests. They count parsing
calls at the indicated boundaries. Operating system caching, physical
I/O and parser internals were outside this measurement. Separate
instrumented builds produced the same logical answers and proofs.

## Which identity changes

The independent Python check reconstructs byte-length framing,
UTF-8 lengths, source order, code point positions and the logical
request from the generated files. Each private compiler gets a new
project ID. The trial predicts that field before comparing the complete
response to 39.1. The reference rejected each private pin, and
the reverse checks rejected the original pin. The [strict compatibility
contract](README.md) therefore blocks integration independently of speed.

| Project | Read bytes | Build work | Ask work | Evidence bytes | Result |
|---|---:|---:|---:|---:|---|
| Small | 502 | 13,821 | 39,341 | 6,998 | yes |
| Shared or relocated | 710 | 27,309 | 71,939 | 10,995 | yes |
| Normalized entry spelling | 720 | 27,349 | 71,939 | 10,995 | yes |
| Edited People | 696 | 26,453 | 41,260 | 9,928 | open |
| Changed roster | 711 | 27,312 | 71,939 | 10,995 | yes |
| JSON roster | 758 | 27,456 | 71,939 | 10,995 | yes |
| Added Unicode comment | 721 | 27,342 | 71,950 | 11,023 | yes |
| Reordered declarations | 710 | 27,309 | 71,939 | 10,995 | yes |
| Large | 1,334 | 67,773 | 167,075 | 22,947 | yes |

Moving the root or normalizing the manifest preserved both IDs.
Changing only the data changed the project fingerprint but preserved
the logical request and every proof byte. Checking that proof against
the old approval failed. A comment changed the proof despite identical
linked text. Reordering declarations changed the proof even at the same
length and work. Removing the only Reader fact changed the verdict to
open. The old snapshot remained usable while the new one rejected its
proof. Restoring the file reproduced the original build.

Failures include a missing manifest, dependency and data file, an
entry outside the root, normalized duplicates, data overlapping a
module, and a name error in People before a missing data input.
The reader checks original paths and spans. Manifest, declared data
and JSON import succeeded at 65,536, 1,048,576 and 1,048,576 bytes
respectively and refused the next byte. Successful projects checked
build and question work at the exact cost, one above, one below and
one unit, including recovery and a mismatched question.

### Additional controls after review

The original seven-case command check inspected selected fields on
replay and matched a substring on refusal. Its in-place edit required
different proof bytes, which can arise from a change of location alone.
The [follow-up protocol](project-cli.md) keeps that trial intact and
adds [complete replies](project/cli.jsonl) from the same binaries.

The [command check](project_cli.py) compared 99 complete outputs,
exit statuses and error streams. All matched, including all 15 stale
approvals. Direct questions on the edited project returned open and
exit 1. Replaying the corresponding valid record succeeded with exit
0. Human and JSON responses ended with LF. Exported proof records
ended at the closing brace, as in the original digests.

The [additional client](project_edit.ml) held a snapshot, changed
People and rebuilt at the same path, asked the held snapshot, then
restored and rebuilt. All three builds gave yes, open, yes, yes.
Each fingerprint, pair of work charges and complete checked proof
matched its fresh counterpart, including the open answer.

## Roster compatibility

The [example](../../examples/import_roster.py) ran against a temporary
installation of tag `v1.0.0` and the three fresh uninstrumented
engines. All four produced identical output. Ada had support for
Member, Ben had neither sign for Member and only opposition for
Reader. Ada's link to Ben was supported. The membership proof cited
the first record's reads field in both formats. The separate OCaml
[consumer](../../test/installed/consumer.ml) also passed outside the
checkout using the tagged installation.

The ambient opam switch reported package version `dev`. Its engine
returned `unknown cmd "embed"` at negotiation and the example exited
1. The [recording](project/checks.jsonl) distinguishes this explicitly
from the tagged installation. No changes to the switch were made.

The explicit [importer](../../lib/tfl/data_import.ml) decoded each
batch once. From base compile through the first ask, the two runtime
compilations covered different inputs, the declarations and the
expanded program. Keeping the latter check protects the correspondence
between generated facts and their actual compiled occurrences.
No data import optimization was attempted.

| People | Records per batch | Ask work | Proof bytes per format |
|---:|---:|---:|---:|
| 2 | 2 | 14,116 | 5,075 |
| 16 | 16 | 69,916 | 23,488 |
| 64 | 64 | 262,876 | 87,654 |

CSV and JSON expanded to the same facts and produced identical
records within each pair. Their snapshot IDs and field locations
differed. Replacing the first true flag with false removed support
without establishing opposition to membership. Replaying an old
proof after the batch edit failed. Malformed second rows reported
the offending field and left the initial batch empty. A separate
malformed reload left the previous proof replayable.

## Time and memory

The [648 launches](project/costs.jsonl) used a Linux i5-8350U host
and OCaml 4.14.5. Each entry below is the percentage change from
parent to private build, calculated as the median of nine paired
ratios per launch order. Negative means less. Allocation and live
word changes agreed across orders. Noise is the larger eighth
smallest absolute difference from the two series of controls,
expressed as a percentage of the 39.1 time.

| Case | Full wall time, first | Reversed | Noise | Full allocation | Live words |
|---|---:|---:|---:|---:|---:|
| Small | −3.68 | −2.21 | 37.56 | −7.22 | +3.74 |
| Shared | −16.97 | −11.43 | 27.90 | −13.86 | +12.10 |
| Large | −17.51 | −14.16 | 20.09 | −17.23 | +28.09 |
| Edited | −25.02 | −28.99 | 22.15 | −17.30 | +11.63 |
| Relocated | −10.36 | −16.66 | 20.57 | −13.86 | +12.10 |
| Changed roster | −22.02 | −19.76 | 16.97 | −13.86 | +12.10 |
| JSON roster | −19.12 | −13.34 | 11.82 | −13.86 | +12.10 |
| CSV import 16 | +9.93 | +3.82 | 24.74 | 0 | 0 |
| JSON import 16 | +2.70 | +0.64 | 16.77 | 0 | 0 |

Full project time covers building, asking and checking the proof.
It excludes process startup, export and rendering. For imports it
covers compiling the base, loading, asking and generating evidence.
The stages were warmed, including file reads. All 27 wall and 27 CPU
comparisons exceeded the 10% calibration limit. That includes the
slower import medians. The memory and identity results decide the
experiment even if future timing proves favorable.

Preparing a project allocated 56 extra bytes. Asking an already
prepared snapshot allocated 15.84% to 42.39% less. All seven full
project comparisons saved allocation in every pair. For the middle
project this was 2,356,072 down to 2,029,480 bytes per checked answer.
For the largest project, total live heap after a full collection with
one snapshot held rose from 24,653 to 31,577 words. This includes the
driver. The retained program survives across questions. Process peak
resident size moved by at most 3.61% in paired medians. It includes
all stages and batches and cannot isolate the cost of that program.
The report includes per-stage medians and ranges in native units.

## Phase 42 review

The [cumulative run](project/review.jsonl) compared 39.1 and the
pre-review release. Both use the same release inputs. The private
experiments remain separate. The 40.1 grid and 23 signed controls
cover 29 distinct cases, including work refusal and partial rows.
The 53 frozen records, three engine replies and CLI checks passed.
The 296 [application histories](history.md) matched all 6,528
observations, complete answer digests and serialized written
occurrences. The [selective reuse experiment](suffix.md) was checked
again offline, including both timing series and exact work. It is
absent from both release trees.

The reserved seed was 8246067176444793610. Eight new project cases
each asked about Reader directly, yielding two each of yes, open,
no and conflict. Eight additional graph seeds gave 40 distinct edit
histories disjoint by request hash from the earlier 296. The two
builds and independent models agreed. The selected ground graph
questions gave 313 supported only and seven neither answers in 320
events. That skew limits what these additional questions say about
negative and conflicting answers. The project holdout, earlier signed
cases and 42.1 payment controls exercise those outcomes separately.

The OCaml comparison tests shared implementation paths. The independent
models cover the specific fixtures, ordering, framing and locations.
Hashes bind the archived bytes relative to this checkout. They cannot
authenticate unseen executables or establish all possible answers.

Both [long checks](project/gates.json) passed with the existing
scope limits and differential exceptions. The maintained suite first
failed a separate short-compound search check on the parent at 1.052
CPU seconds. Its limit is one second. Both the unmodified isolated
executable and the Dune retry passed. A disposable copy setting the
original seed took 1.021 seconds on the same fixed check, which
precedes randomized testing.

The [follow-up](project-cpu.md) returned the expected work refusal
96 times. With both long checks active, one third-case and two
fourth-case calls exceeded a second in 48 measurements. One third-case
call exceeded it in 48 measurements with no other trial running.
The cause remains open. Keep both the work and CPU limits.

## Reproduction

Use the first three commands for offline validation. The last two
independently reproduce the native trial and the supplemental
checks. Use unused destinations, Linux,
Python 3.12, the locked OCaml 4.14.5 switch and a checkout with the
39.1, Step 42.2 and published 1.0.0 commits available. The script
builds the tag and installs under a disposable prefix. The ambient
engine, if present, is a separate observation. Run the [long checks](project-gates.md)
separately from timing.

```sh
python3 -IB bench/performance/test_project_trial.py
python3 -IB bench/performance/project_report.py bench/performance/project
python3 -IB bench/performance/project_cli.py
opam exec -- python3 -IB bench/performance/project_trial.py /tmp/logibra-423
opam exec -- python3 -IB bench/performance/project_cli.py /tmp/logibra-423-cli
```

The reader validates recording completeness, byte digests, loaded
builds, identities, input and trace predictions, request order,
resource bounds and the timing schedule before computing paired
distributions. The [work log](../../LOG.md#step-423) records the
additional local checks and their limitations.
