# Term Logibra Phase 41 review

[Protocol](phase41-review-protocol.md) · [Review tests](test_phase41_review.py)
· [New native comparison](phase41_review.py) · [Work log](../../LOG.md#step-416a)

**Keep all six original decisions.** The new comparison found no
changed verdict, work charge, completed prefix or evidence byte.
Step 41.3 still changes how clients can use a compiled object as a
hash-table key. The private implementations still change compiler
identity. No variant qualifies for strict integration.

The [project rules](../../CLAUDE.md) say “New features require their
own independent semantics and tests.” The [performance rules](README.md)
say “Compare exact bytes before parsing.” This review uses a separate
Boolean model for verdicts and direct byte comparisons for the native
clients. It also checks the data behind earlier conclusions. No
historical protocol, recording or result was replaced.

## What held up

| Step | Independent check | Disposition |
|---|---|---|
| [41.1](signed.md) | Recomputed preparation and base CPU shares from three scans per workload. Preparation was 73.33% on conflict 64 and 1.32% on people 64. | Keep separate cost explanations for these workloads. |
| [41.2](shared.md) | Rebuilt both sets of paired ratios. Conflict 64 saved 66.22% scan allocation. Initial full elapsed results were inconclusive. The grouped follow-up cleared the margin in both orders. | Keep as a private preparation comparison. |
| [41.3](base.md) | Reproduced the lost lookup in the model case after the first consistency check. The other five builds retained their entries. | Reject the mutable implementation despite 22.17% less full allocation on people 32. |
| [41.4](replay.md) | Recomputed verification and proof-read shares. Verification used 96.59% of replay CPU on people 64. Proof reading used 52.62% on conflict 128. | Keep the attribution. These are different bottlenecks. |
| [41.5](checker.md) | Recomputed the 17.52% and 17.17% replay CPU reductions on people 32 and retained 40 timing alerts across 15 secondary workloads. Edited work failed replay. | Keep private. The warnings and fallback remain unresolved. |
| [41.6](codec.md) | Recomputed 29.91% less replay allocation and slightly higher peak on conflict 256. Repeated token, limit and malformed-record checks. | Keep private. The timings remain inconclusive. |

The tests regrouped raw observations by build name instead of using
the recorded side flag. They recomputed block means, medians of
ratios, the worse eighth calibration deviation, improving pair counts
and decision for **53 metrics** across five comparisons. The earlier
readers and the revised ones produced byte-identical sorted JSON
summaries for all seven reports. These are checks of the saved
observations. No new speed measurements entered those summaries.

## New cross-build comparison

We built 39.1, the reviewed release and the four private variants in
separate trees. The 41.3 variant includes its 41.2 prerequisite.
The others are separate. We checked compiler stamps, process controls,
project approvals, the [compiled key experiment](base_identity.ml),
53 frozen records, the 41.4 limits, the 41.6 token checks and the
33 additional record checks on every build. A changed compiler
correctly rejected the reference project approval.

Each of two people has four possible evidence states for Reader
and four for Staff. The 256 combinations, with and without explicit
aliasing, give 512 catalogs. Both names need quoting and include
non-ASCII characters. The [independent model](phase41_review.py)
enumerates the 16 assignments of the four membership bits. An alias
requires equal assignments. Without it every assignment is realizable
on two points. A contradiction leaves no model. Otherwise the set of
possible truth values determines yes, no or open. This argument is
specific to these ground facts and the question about being a Reader
and not Staff.

For both signs, the [client](phase41_probe.ml) compares the full
answer with individual ground calls. It checks the completion cost
and both adjacent limits, repeats after an interruption and asks
the opposite question. Every build returned the predicted **192 yes,
192 no, 136 open and 1,528 conflict** rows. All 1,024 one-unit
shortfalls retained the first row and marked the second unchecked.
The complete and partial records agreed byte for byte. Python checked
the embedded request and source ID. Each verifier in a separate
process checked the reference bytes against an external request,
refused a different query and limit, an insufficient allowance and a
changed charge, then accepted the original again. Since all producers
returned identical bytes, every verifier received the same artifacts.

All three passes agreed on the 32 batch digests.
[First](phase41/pass-1.jsonl) · [Second](phase41/pass-2.jsonl) ·
[Third](phase41/pass-3.jsonl) · [Checksums](phase41/SHA256SUMS).
The batches retain hashes of exact requests and responses, including
proofs. Reproduction regenerates the bytes. The reference implementations
share the OCaml checker. Cross-replay alone cannot expose a mistake they
all share. The independent model establishes verdicts only for this
finite family.

## Reporting defects and checks

The findings below concern new or copied data. The committed records
validated without edits.

- The earlier readers checked executable hash syntax or compiler
  identity without consistently checking the role of each executable.
  In copies we could assign a diagnostic client to an ordinary run,
  a capacity probe to a strict run or a command binary to a checker
  probe. [Shared validation](phase41_records.py) now binds known hashes
  to role and compiler across the phase, including separate observers.
  It also checks for inconsistent assignments of fresh hashes within
  a header. It cannot authenticate an unseen executable. Equal roles
  under the same compiler remain interchangeable for this check.
- The 41.1 reader accepted more live heap than process peak. The 41.4
  reader accepted an above-cap peak, a Boolean batch count, or a
  duration impossible under the 12-second child limit. In 41.1, 41.4
  and 41.6, reported CPU or wall times could also exceed the recorded
  lifetime of a child or series. In one altered 41.4 copy, measured
  CPU alone would have required 3,792 seconds in a 106-second run.
  The revised checks take the larger clock reading for each sequential
  operation before adding the stages. They distinguish per-call averages
  from batch totals. Total allocation may legitimately exceed peak memory.
- Several readers reported a missing checksum or a parser exception
  for an interrupted run. They now diagnose incomplete output first.
  A reformatted 41.1 copy with its original header and a recomputed
  checksum was accepted. The original header now identifies the
  archived bytes even at another path.
- Some recordings include the earlier readers as measured source
  metadata. We preserved the exact original values and also permit
  the complete current set for new runs. The first implementation
  could mix both versions across files in 41.3 and 41.6. The readers
  now require consistent versions throughout each comparison.

In disposable copies, the new tests failed as intended when any
one of the six executable checks was removed, when the known hashes
were ignored, when the 41.1 heap or archive check was removed and
when the 41.4 batch multiplier was omitted. Ignoring the alias
requirement also failed. Changing a pinned timing helper on disk
was caught by the source check first. Separate in-memory changes to
the decision and preparation accounting then failed the independent
arithmetic tests. We checked other controls by editing input records
and rerunning the existing suites. We did not mutate every assertion.

Independent review found weaknesses in the first review tests.
Counting verdicts alone missed a reversal of Reader and Staff that
changed 102 answer vectors. Swapping the generated fact labels also
passed despite 510 changed inputs. An asymmetric example and checks
of the 32 request hashes now catch those changes. Dropping an entire
metric table in 41.3, 41.5 or 41.6 silently skipped the calculation.
The tests now require all five sets of metric names. Comparing two
headers alone missed removal of the comparison in each of three
readers. We now exercise the full validation path with mixed and
consistent versions. Each omission failed its revised test. We also
removed CPU accounting and the rule duration check separately and
observed the corresponding test failures.

Taking the larger of two clock totals still admitted a seven-second
check and a seven-second export under a twelve-second limit when
different clocks dominated the two stages. The mixed-clock test
failed in both orders. Independently summing the measured operations
gave lower bounds of 165.024 s for 41.1 and 16.171 s for 41.4.
Tests immediately above and below these bounds caught the omission
of process lifetimes, non-solve stages, diagnostic samples and batch
multipliers in separate copies. We also checked raw measurements
separately from diagnostic profiles. Six altered series in 41.1,
41.2, 41.3 and 41.5 had sequential stages that exceeded the process
lifetime. Each clock total alone fit. The additional test caught
removal of the check in each reader and omission of the batch factor.

## The one-second CPU check remains open

[The existing test](../../test/test_safe.ml) requires each of four
short compound searches to take less than one process-CPU second.
The [diagnostic](phase41/costs.ml) repeated exactly those searches
in order 12 times in each condition. The four inputs are numbered
in source order. Times are median seconds with maximum in parentheses.

| Input | [Alone](phase41/alone.txt) | [Alongside suite and builds](phase41/concurrent.txt) | At least one second, alone / concurrent |
|---|---:|---:|---:|
| 1 | 0.188 (0.215) | 0.325 (0.343) | 0 / 0 |
| 2 | 0.123 (0.237) | 0.205 (0.234) | 0 / 0 |
| 3 | 0.540 (0.614) | 0.961 (1.008) | 0 / 1 |
| 4 | 0.539 (0.681) | 0.960 (1.045) | 0 / 5 |

All 96 searches returned the specified work refusal. The full suite
passed in this review. The earlier two failures remain genuine CPU
overruns. The two conditions ran in one order on one host. Time spent
waiting for a CPU is excluded by the process clock. These observations
do not isolate the cause or establish that serial execution guarantees
success. Keep the assertion and work limit intact. Follow up by
profiling the last two comparisons on isolated and busy hosts before
considering a kernel change.

## Reproduction

From a full checkout with the recorded archives, use Python 3.12.

```sh
python3 -IB bench/performance/test_phase41_review.py
```

The native comparison needs local Git history, Linux and the project's
locked OCaml 4.14.5 switch. Choose an unused destination.

```sh
opam exec -- python3 -IB bench/performance/phase41_review.py /tmp/logibra-phase41-review
```

For the CPU diagnostic in a disposable clean export, place the probe
in its own Dune directory. Each line reports round, input, CPU seconds
and whether the exact work refusal matched. Run once alone and again
alongside a forced suite and release builds to compare local conditions.

```sh
mkdir diagnosis
cp -- bench/performance/phase41/costs.ml diagnosis/costs.ml
printf '%s\n' '(executable (name costs) (libraries tfl unix))' > diagnosis/dune
opam exec -- dune build --root . -j 2 diagnosis/costs.exe
_build/default/diagnosis/costs.exe
```
