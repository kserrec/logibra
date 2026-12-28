# Term Logibra · Rechecking the Northstar repeat

[Decision](decision.md) · [Registration](replication-protocol.md) ·
[Repeat summary](replication.json) · [Original study](study.md)

## Verify both collections offline

Start from the repository root with the [build dependencies](study-protocol.md#reproduce-offline)
already installed. The first command verifies the historical archive.
The others grade the [repeat](replication/) in a new temporary directory.
Keep that directory to inspect individual case records and family totals.

```sh
set -e
python3 -ESB bench/northstar/reproduce.py
python3 -ESB bench/northstar/test_replicate.py
work=$(mktemp -d)
timeout 600 opam exec -- dune build --cache=disabled --build-dir "$work/build" bench/northstar/support_driver.exe bench/northstar/review_replay.exe bench/northstar/graph_driver.exe
python3 -ESB bench/northstar/replicate.py "$work/build/default/bench/northstar" "$work/grades"
cmp bench/northstar/replication.json "$work/grades/summary.json"
printf '%s\n' "$work/grades"
```

The [reader](replicate.py) invokes the existing offline graders.
It compares both sets of assignments and property draws, original
graph results, pilot requests and the timed sample. The summary
records a digest of the complete repeat tree and one per canonical
JSON grade, using the [existing encoder](zen_graph.py). The final
byte comparison is part of verification. A successful grader exit
alone does not establish agreement with the saved results.

`outcome_changes` compares individual review, discovery and maintenance
cases by implementation, stop, correctness, checked completion and
witness counts. Read it alongside `tasks`, which includes timing,
bytes and partial replay counts where available. Different valid
models and different numbers of replays before a deadline can yield
the same discovery classification. `breach_replay_changes` lists
each contract where the recorded replay progress gained or lost
coverage of both proofs for the first breach. The frozen
`breach_replayed_in_time` field uses that progress count. Individual
proofs have [no elapsed timestamp](phase-review.md#what-the-deadline-establishes).
Opposite changes do not cancel.
No additional orders enter the original denominators.

The [hybrid grader](grade_hybrid.py) combines two new evidence pairs
with nine from the earlier external grade for Python, Logibra and ZEN
with Python. That earlier grade is hardwired to the historical archive.
The repeat summary subtracts those nine contributions and substitutes
the repeated external outcomes. `external_counts` shows them separately,
including the post-update check. The other two hybrid methods each have
eleven fresh pairs in the hybrid recording itself. The grade hashes
cover the unmodified grader outputs.

`timing` records the frozen grader's result. That grader uses the
original review coverage and controls. It counts the warm-ups and
omits them from paired sums. `paired_decisions` separately checks
coverage, evidence controls, failures and all three call types,
including warm-ups, in both collections before applying the same
two-set rule to the repeat. A failed warm-up cannot qualify for a
timing win even if every measured pair is present.

## Collecting a separate repeat

A live run needs the optional dependencies and substantially more time.
The [stage index](study-protocol.md#original-collection-records) links
the exact collector commands. Use fresh directories and full local Git
history. Keep new data outside either checked-in collection. The
following records how this repeat was assembled.

* Reconstructed `558f553` in a clean local clone. Used separate clean
  checkouts at `136902c`, `5eaf434` and `c4ecf0c`. Verified the library
  and command sources against `631163e`. Built all three drivers from
  `136902c` using the default Dune profile. Use CPython 3.12.3 and the
  [four pinned wheels](../compare/requirements.txt). Use SQLite 3.45.1
  and the checksum-verified [SWI-Prolog 9.0.4 core](alternatives.md#reproduction).
  No tool was added to the product.
* From `136902c` run [discovery, review and reference](reserved.md#reproduction)
  in that order into [reserved](replication/reserved/). Derive the
  original freeze from Git history. Retain both splits before advancing
  a stage. The seeded inputs are public. These are repeated executions
  of the same policies and requests.
* At `5eaf434` use the [serial timer](timing.md#reproducing-the-timing-study)
  with the clean drivers, writing to [timing](replication/timing/).
  It selects the original masks and uses the original references.
  At `c4ecf0c` run the [pilot](maintenance.md#verify-or-reproduce) into
  [maintenance](replication/maintenance/) with the exact original
  executables. The original receipts remain the historical input.
* Also use `136902c` for the preceding public and development collectors.
  Keep the stage inputs from that freeze. Use directories named
  `zen`, `history`, `challenge`, `python`, `logibra`, `symbolic`,
  `graphs`, `alternatives`, `edits`, `external` and `hybrid` under the
  new output root. Write the development sample replay to `draws.json`.
  Use the repeat graph grade as the first two methods for the
  four-method comparison. The reason extraction is deterministic and
  is rebuilt by the original offline procedure.
* Some earlier adapters evolved before `136902c`. This reruns the
  methods as frozen for the final comparison. The initial development
  runs and [property replay discrepancy](python.md#replaying-the-property-samples)
  retain their historical scores. Several checks use earlier original
  records, including source tables and the external checker inputs.
  This tests reproducibility with those dependencies held fixed.

## Binary identity

The original [maintenance collector](collect_maintenance.py) requires
the exact executable hashes of the [original reviews](reserved_run/review/heldout/environment.json).
On this host a different checkout path changed debug information and
the ELF build ID. For comparison only, removing those two sections
with `objcopy --strip-debug --remove-section=.note.gnu.build-id`
gave identical files for each of the three drivers. All execution
used unmodified binaries. The pilot used the locally retained originals.
A reviewer without matching executables can grade every saved record
offline. A fresh pilot at a different path can fail that stricter
collection prerequisite even when its machine code matches.
