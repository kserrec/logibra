# Term Logibra · Step 44.4d

[Protocol](rollout-protocol.md) · [Report](rollout/report.json)
· [Collector](rollout.py) · [Reader](rollout_report.py)
· [Log](../../LOG.md#step-444d)

## Which build did we check?

Two disposable exports of `fcdbdfc71dd35d83cab57080c182373105597370`
produced identical archives, including all six stripped executables.
This is a local check of the [integrated code](adoption.md). Packaging
uses the repository's existing version label. Nothing was published
or substituted for the v1.0.0 download. The hashes in
[packages.jsonl](rollout/packages.jsonl) identify these local files only.

The external OCaml client linked against a temporary installation.
The distribution passed the install guide, tutorial, editor startup,
project checks, 96 tour records, 52 saved records and uninstall both
[in an offline Ubuntu container](rollout/clean.jsonl) and with the
recorded comparisons on the host. The exact stripped command in the
bundle reproduced the 41,322-byte project proof, accepted the current
approval, refused the old one with `different_build` and rejected the
wrong question with `different_request`. Existing saved fingerprints
still require [explicit review](../../docs/projects.md).

## Application comparison

A and B use one pre-integration executable per workload from
`51e45c25c1274c8443bb2b97e082bcd30cc0ca86`. C uses the corresponding
integrated executable. The two [release builds](rollout/builds.jsonl)
also repeated the 53-record frozen check, signed engine stream,
CLI exit codes and project controls in both directions.
The [previous long gates](adoption/gates.json) apply to C. This
step changes only the local review, documentation and code graph.

The [application recording](rollout/applications.jsonl) uses the
order of [44.4](confirmation/applications.jsonl), excluding the
header and footer. The collector runs both builds, compares outputs
and checks each observation against the previous one before saving
its index and digest. It excludes `costs`, which holds timing,
allocation and memory readings and, for the ten editor and engine
sessions, a duplicate output digest per build. The exact session
outputs remain in the comparison. All 20 historical digests matched
the retained outputs. Work charged by the language still has to match.
The [application driver](confirmation_review.py) checks the earlier
histories in full before reducing them to their saved digests.
The reader can detect changes to the observations. It trusts the
collector, binaries and local machine. Replay uses the same Logibra
checker in both builds.

All 800 observations matched, including five language server sessions,
five engine sessions, 254 native cases and 536 edit histories
(8,448 individual observations). The native cases included 240
completions, four partial answers and ten work-limit refusals. There
was no discrepancy in the checked states, answers, work or evidence.
These checks reuse known examples. They do not extend the tested
language or establish correctness on unseen input families.

## Which gains repeated?

**Keep the integrated code.** The clearest gains beyond the original
cases were on an eight-node cycle and on the two demanding searches
with a worker sharing their physical core. Keep the CPU ceiling,
work limits and historical failures. No measured paired median
regressed beyond its margin. Several comparisons were too noisy
to establish either direction.

The [grid](rollout/grid.jsonl) ran on an Intel Core i5-8350U, logical
CPU 6, Ubuntu 24.04, OCaml 4.14.5 and Dune 3.25.0. Each row uses
nine groups of three launches with rotating order, repeated with
each order reversed. The two CPU columns are paired median changes
for C relative to A. The margin is the larger of 5% and the eighth
smallest absolute B/A change per series and metric. A gain requires
a decrease beyond the margin with at least eight of nine improvements
in **each** order. The last column applies this rule to CPU only.
Allocation changes repeated across orders. Values cover a warmed
compile, solve, check, export and replay, except where indicated.

| Workload | CPU forward | CPU reverse | Allocated bytes | CPU finding |
|---|---:|---:|---:|---|
| Path 2 | −18.64% | −20.20% | −15.43% | Gain, narrowly above both margins |
| Path 4 | −24.32% | −26.55% | −35.59% | Inconclusive, reverse margin 41.7% |
| Path 8 | −30.37% | −39.31% | −47.59% | Gain |
| Path 16, refused solve | −29.82% | −32.51% | −52.59% | Faster refusal |
| Cycle 8 | −30.78% | −37.86% | −45.59% | Gain |
| Dense 8 | −9.45% | −19.07% | −14.26% | Inconclusive, seven forward wins |
| 32 people | −4.99% | +1.66% | 0% | Inconclusive |
| 64 people, partial | +5.92% | +1.00% | 0% | Inconclusive, both increases inside noise |

Cycle 8 forward medians were 75.10 ms for A and 51.49 ms for C.
Path 2 was only 0.63 ms and 0.51 ms respectively. Percent changes
use within-group ratios, so they can differ from a ratio of medians.
Whole-child elapsed time cleared the rule for path 8, cycle 8
and the path 16 refusal. It includes setup, warmup, checks and
separate stage measurements. Peak residence was inconclusive
throughout. The [report](rollout/report.json) includes ranges,
noise and win counts.

Of 432 grid samples, 324 completed, 54 returned the same partial
22-row prefix and 54 stopped at the work limit. All 378 available
records passed cross-replay with the expected request, wrong-request
rejection and low-budget refusal. The eight-node path still charged
6,166,650 units. Faster refusal does not expand query capacity.

## One-second check under contention

The [unmodified safety and resource tests](rollout/tests.jsonl)
passed three times each, including 306,000 generated safety inputs
across the three runs. The [fixed quartet](rollout/search.jsonl)
returned the precise argument refusal on all 648 calls. There
were 216 calls per role and zero at or above one second of CPU
in any role. The table shows maximum observed CPU per call and
paired median CPU changes on inputs 3 and 4 in forward and reverse
order. A and B share the same binary. Ambient means we added no
worker. During the three-second placement check CPU 6 recorded 293
idle ticks out of 298. Its sibling CPU 2 recorded zero out of 300.
The sibling condition measures adding a worker on an active host.
The placement readings cannot establish background load during
individual searches.

| Condition | Max A or B | Max C | Search 3 | Search 4 |
|---|---:|---:|---:|---:|
| Ambient | 926 ms | 614 ms | −24.48%, −35.99% | −25.45%, −30.47% |
| Worker also on CPU 6 | 861 ms | 565 ms | −16.73%, −30.02% | −22.54%, −33.97% |
| Worker on sibling CPU 2 | 968 ms | 665 ms | −34.55%, −32.20% | −34.21%, −29.89% |

Only the sibling condition cleared the CPU rule for both hard
inputs in both orders. Input 1 cleared it in all three conditions,
input 2 only under sibling load. Allocation fell 20.35%, 10.83%,
37.68% and 37.68% respectively in all conditions. Elapsed time for
the quartet cleared the rule under ambient and sibling load.
Peak residence was inconclusive. The package throttle counter rose
by 453 during forward sibling quartets and 14 during forward
same-CPU quartets. The readings cannot isolate the cause of any
timing change. The earlier [CPU overruns](reliability.md) remain
unexplained. These observations are neither a worst-case guarantee
nor a production latency target.

## Reproduction

Use this checkout with its Git history, the locked opam switch, Node,
Python 3.12, GNU time, `taskset` and the pinned offline Ubuntu image
from [44.4](confirmation_install.py). The installation checks run in
new temporary homes. The collector leaves the disposable builds under
the new directory for inspection. Run one command at a time on a Linux
host with both hardware threads of the chosen core available. The
`clean` command requires access to the local Docker engine and uses
`--pull=never` and `--network none`.

```bash
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/rollout.py check "$work/study"
opam exec -- python3 -IB bench/performance/rollout.py clean "$work/study"
opam exec -- python3 -IB bench/performance/rollout.py measure "$work/study"
python3 -IB bench/performance/rollout_report.py "$work/study"
```

To check the saved files offline without timing or building anything,
run the following commands.

```bash
python3 -IB bench/performance/test_rollout.py
python3 -IB bench/performance/rollout_report.py
```
