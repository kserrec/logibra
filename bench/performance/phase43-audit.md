# Term Logibra Phase 43 follow-up review

[Protocol](phase43-audit-protocol.md) · [Original review](phase43.md)
· [New results](phase43-audit/comparison.jsonl)
· [Log](../../LOG.md#step-4311a)

**Keep the release solver and public limits.** The eight private
changes each matched the reference on the additional comparison.
Each still invalidated the example project's prior approval. The
earlier adverse and inconclusive measurements stand. All eleven
original JSON reports reproduced byte for byte after the reader
corrections.

## Scope

We traced the 43.11 collectors, validators, proof checks and tests,
the ten earlier studies' build assignments, cost pairings, profiling
rules and the shared calibration and timing checks. We reviewed the
protocols and prior findings, sampled the private OCaml code,
build patches, oracle helpers and their tests, and ran the readers
over the recordings. We did not repeat a line-by-line review of
every private implementation or of the whole language kernel.
The release inputs and full test tree matched the commit tested in
43.11. We reused that step's Dune, oracle and differential runs.

Two rules guided this review. [Project instructions](../../CLAUDE.md)
say “Tests protect concrete threats” and the [comparison rules](README.md)
say “Compare exact bytes before parsing.” We checked actual output
and used isolated test mutations for the failure modes below.

## Comparing the implementations

The [collector](phase43_audit.py) built 39.1, 43.11 and each original
candidate separately from its own parent. Each build passed the
process checks and 53 frozen records. The two strict releases kept
the same project identity. Every prototype matched its own historical
compiler and project identity and rejected the reference approval.
No profiling, capacity increase, forced hash collisions or combined
changes were present.

Three passes ran the 144 earlier questions and 72 new ones on all
ten builds. All 6,480 responses matched the corresponding reference
bytes. For each input the clients ran their own checks, including
replay against the expected request and refusal of a different
request. The nine other builds received the reference record.
Numerical clients also tested adjacent work limits and altered
certificates. The pass times were 43.07, 47.02 and 51.23 seconds.
These include process launches and verification and carry no
decision about latency.

Each set produced 18 yes, 18 open, two no, two conflicts, 16 valid
arguments, four complete irrelevant and four unresolved partial
relevance reports, four successful synthetic derivations and four
underived goals. Records for the new set occupied 187,762 bytes.
The original two sets came from the [earlier recordings](phase43.md).
The new recording stores the third set in full and a request and
response digest per comparison. A successful row requires all ten
builds to agree. The [offline reader](phase43_audit_report.py)
checks the exact order, results and repeated digests.

These 216 distinct requests use related patterns, including renamed
terms and shuffled premises. The builds share much of their code.
The independent expectations and the [fixture checks](phase43_cases.py)
cover specific models, proofs and verdicts. Full verification of
some evidence, including general counting closure layers, still
relies on the library. This is a bounded comparison.

## Recount of original observations

The [recalculation](phase43_recount.py) groups measurements by build
name and pair index. It checks launch order, compares inputs and
outputs, and reconstructs the two series of nine pairs. It computes
the medians of ratios, improvement counts, control deviations, noise
veto and decisions without calling the original pairing or decision
functions. The historical readers still check archives, inputs and
schedules. We compared their full paired statistics to the new
calculations on 14,724 recorded processes.

| Study | Initial metrics | Repeat metrics | Adverse initial | Adverse repeat |
|---|---:|---:|---:|---:|
| [Lazy columns](lazy.md) | 150 | 66 | 3 | 4 |
| [Successors](states.md) | 168 | 90 | 0 | 0 |
| [Finite ranks](ranks.md) | 108 | 108 | 0 | 0 |
| [Cancellation](cancel.md) | 140 | 42 | 3 | 0 |
| [Saturation](pairs.md) | 246 | 33 | 1 | 0 |
| [Count transitions](transitions.md) | 159 | 28 | 3 | 3 |
| [Relevance](flags.md) | 117 | 28 | 0 | 0 |
| [Synthetic](triples.md) | 159 | 28 | 0 | 0 |

Of 1,670 prototype decisions, 203 showed a gain on that metric,
460 had no confirmed gain, 990 were inconclusive and 17 flagged
a possible regression. The counts include related metrics, small
controls and selected repeats. They cannot estimate the likelihood
of a benefit for a user. The additional 18 wider-capacity comparisons
and 1,851 control comparisons were counted separately.

The [region](regions.md) timings reproduce median CPU shares for
matrix generation of 99.73% at width 13 and 0.54% at tight width six.
We reapplied the [other profile](profiles.md) thresholds to the raw
events, costs, empty spans and three profile runs, keeping its
original operation grouping. The same 18 cases qualified across
six procedures. Rebuilding the calibration confirmed that one
outlier can leave the eighth of nine deviations unchanged. A
second outlier in the same series changed the test result.

## Findings and repairs

1. **Missing exclusions could pass on a rerun.** The [gate reader](phase43_gates.py)
   previously counted successful groups and checked the opening
   assertions. A transcript ending at QCheck success, an altered
   skip count and duplicated exemptions all passed. Removing a
   whole QCheck summary from Dune output also passed. The reader
   now compares both fixed-seed outputs against the pinned run
   including the exception counts, allows clocks to vary and checks
   each group's minimum possible duration given the printed precision.
   A group printed as zero contributes zero to that sum. The sum must
   fit both the oracle total where applicable and the enclosing process.
   We allow equality at a half-unit boundary. This is a consistency
   check across separately sampled clocks. It does not reconstruct
   the original unrounded times or enforce tie-breaking by a formatter.
   It checks Dune's five QCheck success summaries alongside the 102
   maintained summaries. Dune can truncate progress output and its
   quick random seeds vary, so this does not claim exact equality
   for every Dune output line.
2. **Known binaries could be reassigned.** The readers checked
   duplicate assignments and earlier Phase 41 roles. A swap of
   two distinct Phase 43 binaries could still pass. A copy of all
   four cumulative recordings with fresh checksums even accepted
   the wider-capacity numerical client as a release client.
   [Shared role checks](phase43_roles.py) bind known images to
   executable path and compiler across studies, including cumulative
   and supplemental clients. Tests reject all 57 original reassignment
   examples. Independent review found that the region timing program
   also needed registration. It now participates alongside the other
   344 distinct Phase 43 images. The checks reject conflicting uses
   of previously unseen hashes within related files. Each assignment
   is checked before processing extra client data, which could
   otherwise conceal a conflict. The historical source lists remain intact. Readers
   accept the original or current sets of reader hashes and reject
   mixed sets. An unseen image cannot be authenticated by hashes
   alone. The evidence assumes a trusted checkout.
3. **Tests reached the wrong guard.** Whitespace in a record failed
   envelope validation before the exact answer digest was checked.
   The overall duration bound also masked loss of the individual
   process limit. Isolated removal of those two checks left the old
   tests green. The [revised tests](test_phase43_review.py) change
   plausible work counters and give a single overrun enough total
   time. Both mutations now fail. Test mutations also caught loss
   of the exit-status, proof-parent, retention-word, exception
   transcript and timing consistency checks. The tests now also
   accept a valid run with different printed times. Other tests
   were exercised without exhaustive mutation.
4. **The first follow-up reader compared literal header bytes.**
   A copied recording with an edited duration and a new checksum
   could appear to be a fresh run after reformatting its header.
   We now compare the decoded headers, including tests for reordered
   keys and extra whitespace. An actual new build or environment
   can still produce different metadata. Its deterministic answers
   must match. These local checks cannot establish who ran a trial.

The [cross-study tests](test_phase43_audit.py) check the comparison,
incomplete passes, source revisions, image roles and recalculation.
The original checksums, samples, protocols and adverse results
were preserved. No new dependency or change to installed behavior.

## Reproduce

From the repository root, run the offline checks and print the two
JSON summaries. Use the full performance directory so the readers
have the earlier recordings that establish executable roles.

```sh
python3 -IB bench/performance/test_phase43_review.py
python3 -IB bench/performance/test_phase43_audit.py
python3 -IB bench/performance/phase43_audit_report.py
python3 -IB bench/performance/phase43_recount.py
```

To repeat the native comparison, use the [locked Linux setup](README.md),
Git history through 43.11 and an unused destination. The full
comparison takes several minutes. The machines, paths, build
hashes and elapsed times can differ. Require the same answer digest.
Keep the transcript alongside the results because preparation
errors can occur before the collector opens the recording. The
subshell refuses to overwrite an existing log.

```sh
(set -C && opam exec -- python3 -IB bench/performance/phase43_audit.py /tmp/logibra-43-audit > /tmp/logibra-43-audit.log 2>&1)
python3 -IB bench/performance/phase43_audit_report.py /tmp/logibra-43-audit/comparison.jsonl
```
