# Step 44.4 · Term Logibra final comparison

> **Follow-up in [44.4a](reliability.md).** The release decision
> stands. The private join recommendation below is withdrawn.
> The one-second CPU assertion also failed in three later focused
> runs. The results below describe the original confirmation.

[Protocol](confirmation-protocol.md) · [Long checks](confirmation-gates.md)
· [Machine-readable report](confirmation/report.json)
· [Reader](confirmation_report.py) · [Validation](../../LOG.md#step-444)

**Keep the current implementation and limits.** No optimization from
Phases 40–44 qualified under the strict v1 rules. The biggest opportunity
remains recursive support on paths. The most promising smaller change
for repeated conflict queries is sharing preparation. Both require a
decision about project identity before integration can even be tested.
The editor and JSON experiments had a different problem. They reduced
allocation while raising peak memory in the direct editor benchmark
and in selected engine and REPL workloads.

## What actually ran

The [six Phase 44 revisions](confirmation/builds.json) through
`9517464` have the same release inputs as Step 39.1 (`c409677`).
We also checked the frozen engine, gate sources, installation client
and database workload. This step adds measurement and review files.
The immediate parent supplies the final product inputs. No historical
code, fixtures, thresholds or measurements changed. Everything here
was run locally on Ubuntu 24.04, Intel Core i5-8350U, locked OCaml
4.14.5 and Dune 3.25.0.

* The [tag rebuild](confirmation/packages.jsonl) matched the
  [published checksum](../../docs/test-audit-release.md) for v1.0.0.
  Independent archives of the parent were byte-identical. All six
  packaged executables agreed across the reference and both copies
  of the parent. The archives retain different revision metadata
  between 39.1 and the parent.
* On each of the three revisions, the distribution checker passed
  in an [offline Ubuntu container](confirmation/clean.jsonl) and
  [with recorded comparisons](confirmation/comparisons.jsonl) on
  the host. Each checked installation, tutorial, project, replay,
  96 tour records, 52 frozen records and uninstall. The existing
  OCaml consumer also built and ran against each installed library
  in a separate prefix. The collector checked the actual link path.
* All nine writer and reader pairs accepted the same 41,322-byte
  project record for the original reachability question and rejected
  the direct-edge question with `different_request`. The later
  `--expect-fingerprint` option is absent at the tag. In both later
  clients the approved project passed and a stale approval stopped
  ask, export and replay with `different_build`.
* During initial setup the integration linker needed `bench/database.ml`
  for its metrics companion. The release export omits that benchmark.
  Preparation stopped before sampling. We supplied the file from each
  exact Git revision in the disposable trees and started clean.

## Cumulative correctness

Counts below describe overlapping checks on the two strict builds.
A row can represent a batch. None is a measure of language coverage.

| Comparison | Result |
|---|---|
| [Cumulative controls](confirmation/cumulative.jsonl) | All 1,108 rows matched. The first 787 include the earlier profile, project, signed and history checks. The 317 named jobs span 241 distinct inputs. One tour row and three direct batches cover the remainder. |
| [Evidence edits](phase43.md#what-the-releases-reproduced) | Repeated 1,213 rejected edits per build, plus the original controls on requests, refusals and re-export. Direct batches include 1,558 cancellation displays, 47 saturation boards and 324 counted decisions. |
| [Questions](confirmation/questions.jsonl) | All 216 earlier results reproduced. Each of the two reserved sets added 72 distinct requests and matched every prediction. |
| [Native grid](confirmation/applications.jsonl) | Reproduced 194 earlier cases, then 60 new completions. In total 240 complete, four partial and ten work refusals. The other build checked every available record in both directions. |
| Edit histories | Reproduced 456 histories with 7,808 observations. Another 80 histories added 640 observations against the graph model. Checked failed edits, reversals, occurrences in the source, proof steps, charges and replay. |
| Real clients | Five editor sessions with 578 responses each and five three-response Unicode engine sessions per build. Checked locations, invalid input, framing, recovery and the six previous transcripts. |

Each reserved question set returned 18 yes, 18 open, two no and
two conflict results, 16 valid arguments, four complete irrelevance
results, four partial unresolved results, four derivations and four
bounded misses. An open result does not establish denial. A partial
search or bounded miss says only what the procedure found. The new
[inputs](confirmation_cases.py) vary earlier families and vocabulary.
Disjoint serialized requests do not imply independent problem shapes.

The [clients](confirmation_review.py) compared actual results and
wires before reducing repeated records to digests. Checks include
separate models for membership, graph states and finite witnesses,
and direct reconstruction of selected proof dependencies. These are
stronger than agreement between two builds of the same source.
Native replay still trusts Logibra's checker. A record that checks
internally may answer the wrong question. Supplying the intended
request to replay tests that separate obligation. Offline digest
checks establish agreement with the saved observations and inputs.
They cannot rerun omitted proofs or attest how a process executed.

## Clean checks

The [gate recording](confirmation/gates.json) retains the commands,
seeds, output summaries, exceptions and original log digests.
The [wrapper](confirmation_gates.py) changed the target revision
for the [Phase 43 procedure](phase43-gates.md). Its recorded protocol
digest still identifies that procedure. The report separately pins
the [44.4 gate instructions](confirmation-gates.md).

* `dune runtest` at one job passed in 927 seconds with 102 passing
  summary lines. A line can represent many checks. This one pass
  leaves the [one-second CPU risk](phase41-review.md#the-one-second-cpu-check-remains-open)
  open. No threshold or test changed.
* The oracle passed seven groups of 20,000 iterations in 2,793 seconds.
  It checked 85,731 rule steps and 1,805 relational proofs. Categorical
  exactness checked all 20,000 through size four, including 19,044
  also checked through the full bound. The other 956 exceeded the
  additional enumeration cap. For indirect proof,
  3,670 refutations were exhaustive through size three, 242 sampled and
  zero refused. All 3,642 two-object refutations were exhaustive through
  size two.
* The mass differential passed 18 groups and 884,000 generated cases
  in 1,890 seconds. Coverage matched the pinned run including 45
  skipped program sources, 63,087 normalized numerical abstentions,
  5,397 normalized display-control refusals and the existing rendering
  exceptions. This comparison covers the inherited language where the
  frozen JavaScript reference applies.

## Final profile

[Builds](confirmation/profile.json) · [First order](confirmation/forward.jsonl)
· [Reverse order](confirmation/reverse.jsonl) · [Probe](probe.ml)

A and B are separate builds of 39.1. C and D are separate builds of
the parent and the final product respectively. All four measured
executables were byte-identical after stripping debug information
and the build ID. The launches used the same executable path.
Each order used nine rotating quartets per case on one allowed CPU.
A versus B estimates variation. D/A and D/C compare the final copy
with both references and share D. There are 576 measured child
processes. Seven workloads produced 504 records for separate replay,
re-export, changed-request rejection and one-unit refusal. Path 16
produced 72 work refusals. People 64 checked 22 rows and left 42
unchecked on every launch.

Full time includes compilation, solving, evidence checking, export
and replay inside a warmed process. Path 16 reports solve alone.
The process measurement also includes startup, warm-up, individual
stages, boundary checks and output. It is a separate cost. Wall
and CPU times and allocated bytes are per call. Collection counts
are per batch. Peak memory covers the process. Live words are sampled
after a major collection. The [report](confirmation/report.json)
gives every stage, including compilation, with min, median, max,
paired median ratio, improving pairs, control margin and decision
by workload. Raw records retain the collection counts.

### Reading the numbers

Each cell with a slash gives first order / reverse order. Time is
the median for D in milliseconds. Ratios are medians of nine paired
ratios, where a value above one means a higher elapsed cost for D.
Work is the logical debit returned with an answer. A refusal returned
no debit or evidence. The last column gives allocated bytes per call,
identical on every copy and in both orders.

| Case | Rows | Work | Proof bytes | D ms | D/A | D/C | Allocated bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Path 2 | 4 | 39,139 | 3,619 | 0.52 / 1.41 | 1.037 / 0.972 | 0.957 / 1.021 | 594,556 |
| Path 4 | 16 | 436,284 | 10,864 | 4.02 / 8.94 | 1.084 / 0.958 | 0.937 / 0.938 | 3,436,648 |
| Path 8 | 64 | 6,166,650 | 38,704 | 54.45 / 130.49 | 1.053 / 1.000 | 0.917 / 1.020 | 38,041,352 |
| Path 16, refused | 0 | — | — | 42.54 / 51.48 | 1.048 / 1.026 | 0.979 / 1.067 | 14,930,984 |
| Cycle 8 | 64 | 6,801,464 | 58,021 | 68.18 / 138.11 | 0.945 / 0.995 | 1.000 / 0.928 | 43,475,824 |
| Dense 8 | 64 | 2,259,848 | 255,531 | 90.40 / 115.20 | 0.989 / 1.071 | 0.828 / 1.047 | 35,633,056 |
| People 32 | 32 | 3,649,376 | 226,160 | 458.31 / 679.27 | 0.987 / 0.971 | 0.951 / 0.907 | 132,024,832 |
| People 64, partial | 22 | 8,000,000 | 303,522 | 1,487.19 / 1,878.41 | 1.100 / 0.984 | 1.015 / 0.986 | 326,575,920 |

**All 96 timing decisions per reference were inconclusive.**
The worse eighth control deviation exceeded 10% on all 44 wall,
44 CPU and eight process measures. For full calls it ranged from
16.7% to 40.9%. The one-minute machine load rose from 5.00 to 11.48
to 13.71. The two orders used CPUs 5 and 6 respectively and took
394.46 and 562.89 seconds. These factors vary together. Their separate
effects cannot be estimated here. There was no change in executing
code to explain the differences. For example, on dense 8 the apparent
17.2% improvement against C reversed direction and the control noise
was 29.2%. Keep both readings. No timing equality, speedup or tail
latency claim follows.

All 44 allocation measures and eight live-word counts agreed exactly
across every launch of each workload. All eight peak comparisons
stayed within the 5% minimum margin. The largest absolute paired
median peak change across either reference and order was 0.73% or
less. No metric passed the registered gain or adverse threshold.
These observations cannot rule out a cost outside the sampled cases.

## What to keep and where to stop

The numbers below come from the linked experiments. Each uses its
own comparison, workload and decision rule. They are separate from
the final measurements above.

| Workload | What survived review | Decision |
|---|---|---|
| [Recursive support](phase40-review.md) | The combined private changes through 40.6 sped up the complete path-8 pipeline 12.42–13.31× against 39.1. The extra tracking of newly arrived facts in 40.6 cleared the full-call target on zero of three follow-ups against 40.5. | Prefer the simpler 40.5 indexed join for a future test. Its speedup alone remains unknown. |
| [Signed answers](phase41-review.md) | Conflict-64 preparation used 73.33% of scan CPU. Sharing it cut scan allocation by 66.22%. In contrast, mutable reuse lost a lookup after a consistency check. | Keep the preparation experiment private. Discard the unsafe reuse strategy. Preserve both support directions. |
| [Evidence](phase41-review.md) | Verification took 96.59% of replay CPU on people-64. Reading proofs took 52.62% on conflict-128. The checker saved about 17% replay CPU on people-32 but raised 40 timing alerts elsewhere. The codec saved 29.91% allocation on conflict-256 with a higher peak. | Keep both release paths. A faster decoder alone cannot address repeated verification. |
| [Edits](history.md) and [projects](project.md) | Immediate repeats already hit the integrity cache. Support and evidence still cost work. [Reusing later rule passes](suffix.md) saved under 3% allocation. Retaining a compiled project saved 7.22–17.30% but exceeded the extra retained-memory limit on six of seven projects. | Keep the current cache and project lifetime. Avoid inferring replay cost from a cached answer. |
| [Counting and other profiles](phase43.md) | Eight private compilers changed project identity. Lazy columns saved 97.73% ask allocation at width 13 but regressed on tight-case checking. Successor reuse kept more state. Rank enumeration kept the visit cap. Cancellation saved 99.88% at length 16 but allocated more on small cases. | Keep all eight private. Saturation still visits every pair, count transitions hurt small cases, relevance saved little in replay and synthetic transfer depended strongly on premise order. |
| [Source traversal](traversal.md) and [recheck](editor-recheck.md) | Long documents benefited. With 128 replacements the private editor allocated 27.37% less per sequence but peaked 9.22% and 9.20% higher. In separate server sessions the increases were 0.16% and 0.24%. Small inspections remained noisy. | Keep the installed editor. The direct benchmark exceeded the peak margin. |
| [Startup and rendering](boundary.md) and [UTF-8](utf8.md) | Starting an engine cost about 6 ms in 44.2. A persistent process already avoids repeated launches. Both writers raised peaks. The smaller change saved 16.59% and 18.39% allocation on the tiny and large serializers but raised peak memory about 6% for two large engine requests and 19% for the JSON REPL. | Reuse the existing process for frequent requests. Keep the current writer, interrupt handling and bounds. |

### Capacity and contract decisions

The [private capacity experiment](capacity.md#where-capacity-runs-out)
separated actual visits from the work charged to callers. At a higher
allowance path 16 used 120 actual visits against 69,632 logical visits
and still cost 95,266,140 units. Under the public limit it refuses.
Dense 32 reached the million-node traversal cap before verification.
No record was exported or replayed there. Faster evaluation cannot by
itself make either request return checked evidence within those limits.

Stop here under strict v1. The [project fingerprint](README.md#compatibility-matrix)
covers compiler source. Every changed compiler must continue to report
its real identity and reject stale approvals. The smallest decision
for another kernel trial would be to permit a different accurate
compiler fingerprint across revisions, with the same encoding, proof
bytes, logical IDs and rejection behavior. Callers would need to
review and approve new builds. No such change is authorized here.
If that boundary changes, isolate 40.5 against both references on
real recursive workloads, including peak memory and replay, before
considering any incremental tracking. Repricing work or changing
proof traversal would each require a separate bounded contract,
failure tests and compatibility decision.

### Application scope

The [integration repeat](reintegration.md) remains the live comparison.
Both exports completed 7,750 stress exchanges each, including 750
timeouts, 500 rejected edits and 500 interrupts. All six dense
SQLite 256-node timeouts remain operational stops. Earlier 128-node
timeouts also stay on record. We reproduced the saved [44.3](integration.md),
[44.3a](editor-recheck.md), [44.3b](utf8.md) and [44.3c](reintegration.md)
reports byte for byte. The final check did not time competitors again.

On the restricted policy domain Python enumeration, Z3, Logibra and
ZEN each found all 37 violations in 62 edits. Python had lower median
search costs on both sets. For detection alone there is no demonstrated
reason to switch. In the [payment comparison](history.md),
twelve combinations of facts kept their answer across a rule change
while their reasons changed.
If a user needs to inspect those changes, the useful question is
whether replay tied to their intended request saves review work beyond
their current tools. A single derivation cannot enumerate all reasons.
These measurements establish neither unrestricted equivalence nor
commercial demand.

## Checking the comparison itself

[Project guidance](../../CLAUDE.md) says “Tests protect concrete
threats” and the [measurement rules](README.md) say “Compare exact
bytes before parsing.” The [offline tests](test_confirmation.py)
challenge the conclusions after collection. In particular a valid
positive proof for another relation must fail even when the verdict
agrees. Returning to the same version must restore its charges.
Replaying only against a record's own question cannot satisfy an
external request.

In isolated copies of the new reader we disabled the comparisons
of installed readers, release programs, archive choice, question
evidence, native requests, repeated-version observations, cross-replay,
exact outcomes, run membership and the archive digest one at a time.
We also compared D only against A and removed the mixed-clock check
separately. Each change failed its target test. After restoring each
function the test passed again. We did not mutate the release.

Independent review found one gap in these tests. A damaged clean-check
file remained in the temporary directory during the host comparison
test. Omitting the host comparison still passed because the earlier
file failed first. The helper now restores each file in a `finally`
block. Omitting either mode separately fails the corrected test.
The first repair still substituted only the parent. After four
role-specific omissions survived, we varied the archive for each
revision in each mode. The test caught all six individual omissions.

The mixed-clock case came from a concrete gap. Summing CPU and wall
time separately allowed a 100 ms process to contain a compile batch
using 64 ms wall time followed by a solve batch using 64 ms CPU.
The reader now applies the [Phase 41 check](phase41_records.py)
that adds the larger duration for each sequential stage. An independent
regrouping by role also reproduced all 312 comparison decisions.
Other collection paths were checked through execution and source review.

## Reproduction

From the repository root, use Python 3.12 for the saved comparison.
The reader verifies the byte digests of the eleven input files and
the generated cases, counts, measurements, order and controls.
The digest identifies this recording. It is not a cryptographic
attestation by an external party.

```sh
set -eo pipefail
b=bench/performance
python3 -IB "$b/test_confirmation.py"
python3 -IB "$b/confirmation_report.py" "$b/confirmation" | cmp - "$b/confirmation/report.json"
python3 -IB "$b/integration_report.py" | cmp - "$b/integration/report.json"
for study in editor-recheck utf8 reintegration
do
  script=$(printf '%s' "$study" | tr - _)
  python3 -IB "$b/${script}_report.py" "$b/$study" | cmp - "$b/$study/report.json"
done
```

For a new run use the [release environment](../../docs/test-audit-release.md),
the local Git history and tag, the pinned Ubuntu image already present
in Docker, GNU time and strip, Node and the locked OCaml switch with
test dependencies. Use a new scratch directory. The commands below
run the independent correctness groups serially for convenience.
The recorded groups overlapped. Run timing orders alone. The command
`--assemble` creates a new archive below the scratch directory and
computes a new signature. Expect new timings and hashes. It never
updates the checked-in archive.

```sh
set -e
b=bench/performance
scratch=$(mktemp -d)
mkdir "$scratch/confirmed"
opam exec -- python3 -IB "$b/confirmation_gates.py" "$scratch/gates"
for mode in prepare questions cumulative applications
do
  opam exec -- python3 -IB "$b/confirmation_review.py" "$mode" "$scratch/confirmed"
done
for mode in packages clean comparisons
do
  opam exec -- python3 -IB "$b/confirmation_install.py" "$mode" "$scratch"
done
for mode in prepare forward reverse
do
  opam exec -- python3 -IB "$b/confirmation_profile.py" "$mode" "$scratch"
done
python3 -IB "$b/confirmation_report.py" --assemble "$scratch" > "$scratch/report.json"
printf '%s\n' "$scratch/report.json"
```

Keep the JSON and the archive to inspect new results. The other scratch
trees and binaries serve only this local trial.
