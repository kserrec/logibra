# Term Logibra · Step 44.4c

[Protocol](adoption-protocol.md) · [Raw observations](adoption/samples.jsonl)
· [Report](adoption/report.json) · [Validation](adoption/gates.json)
· [Log](../../LOG.md#step-444c)

## What changed

A is `51e45c25c1274c8443bb2b97e082bcd30cc0ca86`. B adds the
[bounded writer](../../lib/tfl/search_keys.ml). C adds the
[grounding check](../../lib/tfl/support.ml) to B. This local step
allows accurate new compiler IDs with fresh project approvals.
The earlier strict comparisons and the published 1.0.0 stand.

- In B, the binary rules and canonicalization each have a single
  implementation. The ordinary entry points pass the original printer.
  Saturation passes a local printer for compound ordering in binary
  steps and uses it to form insertion keys. After 16 lines a search
  can use one 256-byte buffer and 128 slots for signed or unsigned
  atoms. A hit requires physical identity of an immutable atom in
  the right sign bank. A finished compound key owns its bytes.
  Nonzero levels, overflow and invalid encodings return to the
  ordinary printer. Retrying the whole spelling preserves which
  invalid term gets reported first. The new private modules and
  explicit `Rules` interface are compiler stamp inputs.
- In C, `Support.instantiate` can avoid printing text used only
  to check the source size. For a class, identity or binary edge
  with the right arity, the current printer copies name bytes.
  Signs, parentheses, quotes and stars add at most 17 bytes. The
  existing weight allows 64. Require the weight to fit, sufficient
  remaining work and valid UTF-8 in all names. Pay the same four
  times the weight. All other cases take the original render path.
  Review this bound if escaping, validation or shapes change.
  Changes to notation also need the [direct spelling test](short_direct.ml).
- Neither the rejected structural cache nor either incorrect private
  join from [44.4a](reliability.md) is included. No new dependencies.

## Correctness and approvals

[Build results](adoption/builds.json) include the four public signature
digests, independently calculated compiler identities and the family
project pins. Across all builds the ordered saturation trace was
identical over 1,655,816 bytes. It includes first hits, duplicates,
parents, extracted proofs and remaining work. B and C each matched
35,168 ordinary printer observations including 15,460 errors. All three
builds matched direct rendering in 27,660 cases each, including
malformed inputs, missing bindings, and adjacent size and work limits.

Across the [eight historical workloads](adoption/controls.json),
answers, work and proof bytes matched. Cross-replay checked the
external request, wrong requests, re-export and low budgets. Path 16
still stops at the work limit. The 64-person query still reports
partial coverage after 22 rows. Each build accepted all 53 frozen
records. Both pairings also passed the native selection checks.

The [61 rule batches](adoption/rules.jsonl) include 830 historical
cases and 72 additional repeated-variable cases. Compare C separately
to A and B, with the independent [rule model](rule_model.py).
Counting each case once gives 11,018 applications, 154,094 reads,
145,550,582 work units and 12,868,914 proof bytes. The complete
native observations matched in both pairings, including replay across
builds. The verifier itself remains shared. These checks cover
preservation on these inputs and do not establish general soundness.

All three compilers produced distinct fingerprints for each of two
manifests. One adds a declared data file that contributes no premise.
For the query, export and replay, 18 correct approvals succeeded,
36 approvals from another compiler failed, and 18 approvals from
the other manifest on the same compiler failed. All refusals returned
`different_build`. The approved proofs were identical over 41,322
bytes. The [installed consumer](adoption/installed.json) passed in a
temporary prefix. Upgrading requires [reviewing each new
fingerprint](../../docs/projects.md). No saved approval was replaced.

Two clean sets of builds reproduced the controls, rule records,
search traces and compiler IDs. Temporary build paths occur in the
release binaries. Their file hashes differed between directories.
For each of A, B and C the release probe's machine code section
matched across builds. The development search client does not use
support or project handling. Its B and C binaries matched byte for
byte, so these measurements repeat the same search implementation.

## Measurements and decision

**Keep both changes locally.** Both target improvements cleared the
[decision rule](README.md) in both orders. No measured target or
search control showed a slowdown beyond its margin. Keep the
one-second ceiling and previous failures on record.

Linux 6.17.0-35, Core i5-8350U, logical CPU 0, OCaml 4.14.5, Dune
3.25.0. No extra worker. The long checks ended before timing.
Each series contains nine groups of four launches. Two use the
same A executable to estimate noise. B and C each run once per
group. Reverse each group's launch order for the second series.
The percentages below are paired median changes against the
first A role. Each column with two numbers gives forward then
reverse order. Allocation changes repeated in both orders.

| Measurement | A median, forward | C median, forward | B CPU change | C CPU change | C allocated bytes change |
|---|---:|---:|---:|---:|---:|
| Search 1 | 113.06 ms | 65.92 ms | −40.69%, −43.99% | −42.29%, −45.21% | −20.35% |
| Search 2 | 66.96 ms | 48.60 ms | −25.81%, −28.45% | −24.01%, −29.23% | −10.83% |
| Search 3 | 310.51 ms | 216.59 ms | −29.69%, −31.28% | −29.36%, −30.11% | −37.68% |
| Search 4 | 310.50 ms | 215.69 ms | −30.42%, −29.18% | −30.09%, −29.84% | −37.68% |
| Path 8, full pipeline | 36.31 ms | 25.42 ms | −2.29%, −3.38% | −29.87%, −30.57% | −47.59% |

Searches use a fresh development process for each quartet in
[test order](../../test/test_safe.ml). Each of the 288 calls
returned the exact 8,000,000-unit argument refusal. The slowest
baseline took 505.19 ms CPU and the slowest C took 235.13 ms.
C reduced elapsed time for the quartet by 31.66% and 31.62%.
Peak residence was inconclusive (+0.36%, −0.47%). Allocated bytes
measure cumulative allocation. They do not indicate peak memory.

Path 8 uses six warmed release calls per stage and includes compiling,
solving, checking, exporting and replaying in the full pipeline.
The reported solve work stayed at 6,166,650 units and the evidence
at 38,704 bytes.
B alone added 840 allocated bytes per call and its CPU changes were
inside the margins. Comparing C directly with B isolates the second
change. CPU fell 27.55% and 28.14%, allocation fell 47.59% from
38.04 to 19.94 million bytes. Both improved in every pair.
This is evidence for a single repeated graph query. It says little
about cold startup, capacity or other production workloads.

CPU margins on the searches ranged from 5% to 14.43%. All nine
pairs improved on every search in each order against A for both
builds. The package throttle count rose by four during measured
quartets in the reverse series. No sample was removed. No baseline
or candidate exceeded one second here. This does not establish a
worst case or resolve the [earlier host-dependent failures](reliability.md).

## Reproduction

Use this step's checkout on Linux with its Git history, locked opam
switch, Python 3.12, GNU time, `taskset` and Node. The offline reader
checks the saved inputs, completeness, order, outcomes, process
bounds and gate counts. It trusts the local collector and the mapping
from binaries to samples. A digest detects changed files, and cannot
attest that somebody ran a benchmark.

```bash
python3 -IB bench/performance/test_adoption.py
python3 -IB bench/performance/adoption_report.py
```

For new measurements, allow a fresh directory on a quiet machine.
Run the following without concurrent tests. The collector exports A
from Git and overlays the named compiler files for B and C, builds
development and release clients, and checks all three before timing.
The last command reads the new timings. Only the archived report
includes the separate long test runs.

```bash
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/adoption.py "$work/study"
python3 -IB bench/performance/adoption_report.py "$work/study"
```

Run the [maintained checks](phase43-gates.md) separately from
the measurements. In a clean checkout of this step run the full
suite in one copy and the two long comparisons in a second copy.
These are the commands for those checks in order.

```bash
opam exec -- dune runtest --root . -j 1
```

```bash
opam exec -- dune build --root . -j 3 --profile dev test/test_oracle.exe test/test_differential.exe
opam exec -- _build/default/test/test_oracle.exe -n 20000
opam exec -- _build/default/test/test_differential.exe -mass -seed 431143
```

During the original run Dune truncated part of the standing
differential output. The full suite exited successfully. A separate
run of that same executable with its original seed, `-seed 205133555`
without `-mass`, recovered the complete 18-group summary for 88,200
inputs. Both records are retained separately in `gates.json`.
