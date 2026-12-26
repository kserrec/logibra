# Step 44.4a · Term Logibra reliability review

[Protocol](reliability-protocol.md) · [Follow-up](reliability-stacks.md)
· [Results](reliability/report.json) · [Tests](test_reliability.py)
· [Log](../../LOG.md#step-444a)

**Keep the installed implementation. Withdraw the recommendation
to start with the private 40.5 join.** It and 40.6 can lose a
derivation on a legal rule. The release passed that comparison.
Separately, the existing release source failed the one-second test
on all three new runs. Prioritize that failure before any more
throughput experiments. The earlier [passing suite](confirmation.md)
and timings remain on record.

## A rule the index cannot evaluate

Consider four names and this rule over positive facts.

```text
Direct(x,x) and Spare(y,z) imply Reach(x,z)
```

With `Direct(u0,u0)` and `Spare(u1,u2)` the binding
`x=u0, y=u1, z=u2` satisfies the body. The two conditions share no
variable. The [independent model](rule_model.py) enumerates the
ordered assignments and separately computes a closure by matching
facts. Both predict support for `Reach(u0,u2)`. The release produces
assignment 6 and step 7, charging 210,752 units including indexing.
The private 40.5 and 40.6 builds report neither sign supported,
six steps and 121,891 units. Replace the first fact with
`Direct(u0,u1)` and the release finds neither sign. Both private
versions return an internal error while trying to find a parent
for a candidate that does not satisfy the first condition.

The [index](join_index.ml) uses the three variables across both
conditions as evidence that the first edge binds two distinct names.
It discards that edge's variable names. In the example it uses the
second endpoint of the first edge as the key for the second edge,
implicitly requiring `y=u0`. The [incremental version](delta.py)
reuses the same admission check. The earlier claim that repeated
variables always fall back was too broad. None of the 830 frozen
rule fixtures has this combination of a repeated first variable
and two new variables in the second edge.

The new [72 cases](reliability_joins.py) cross three catalog sizes,
two signs, loop or non-loop, same or different starting name and
three body shapes. Width three is below the index cutoff. The
other controls connect the edges or reverse the two conditions.
The two builds that failed did so on the same eight requests,
all at widths four and five. Counts below are per build.

| Implementation | Exact matches | Wrong answer | Internal error |
|---|---:|---:|---:|
| Release | 72 | 0 | 0 |
| 40.4 combined before indexing | 72 | 0 | 0 |
| 40.5 original index | 64 | 4 | 4 |
| 40.6 incremental index | 64 | 4 | 4 |
| 40.5 with fallback | 72 | 0 | 0 |
| 40.6 with fallback | 72 | 0 | 0 |

[Original builds](reliability/joins.jsonl) · [Diagnostic copies](reliability/fallback.jsonl)

In disposable copies only, the two-edge case declines indexing
when the first edge repeats a variable. The existing traversal then
handles the entire rule. For matching answers the observer checked
steps, parents, work and adjacent budgets against the model. Native
records were checked, exported, replayed against the request on the
release, re-exported and subjected to wrong-request and work controls.
Saved proof hashes and lengths matched. Wrong answers and failures
were captured before verification. They supply no evidence of an
accepted wrong proof. The guard resolved this grid only. We did
not time it or rerun the entire private integration matrix.

## The CPU limit is a real outstanding failure

[Collector](reliability_clock.py) · [Raw checks and telemetry](reliability/clock.jsonl)

Three runs of the unmodified [safety executable](../../test/test_safe.ml)
from one clean development build exited 1. The fixed short
comparisons exceeded one CPU second at 1.051, 1.118 and 1.169 s.
That assertion stops the list at the first overrun. It does not
identify the input or check the refusal after the failure.
All other 15 fixed checks and all six generated groups passed in
each run, including 102,000 generated cases per run. The random
seeds identify those generated cases only. The three independent
[resource-limit tests](../../test/test_resource_limits.ml) passed
eight checks each, including the two-second owner scan.

Separate diagnostic clients ran all four fixed inputs and checked
the work refusal even when slow. All 72 returned the exact expected
eight-million-unit refusal. The first two stayed below one CPU second
in all 36 observations. The last two exceeded the threshold in
26 of 36. Times are medians in seconds, six observations per cell,
with CPU minimum and maximum in brackets.

| Added load | Input | CPU [range] | Elapsed | CPU ≥ 1 s |
|---|---:|---:|---:|---:|
| None | 3 | 1.083 [0.939–1.168] | 1.118 | 5/6 |
| None | 4 | 1.063 [0.935–1.195] | 1.162 | 5/6 |
| Same logical CPU | 3 | 0.942 [0.860–1.106] | 1.959 | 2/6 |
| Same logical CPU | 4 | 0.990 [0.888–1.093] | 2.159 | 2/6 |
| Sibling thread | 3 | 1.141 [1.100–1.187] | 1.226 | 6/6 |
| Sibling thread | 4 | 1.130 [1.118–1.192] | 1.230 | 6/6 |

The pinned process ran on logical CPU 6. Sharing that CPU with
another runnable process almost doubled elapsed time on the hard
inputs. CPU medians fell slightly. Putting the worker on CPU 2,
the other hardware thread on the same core, coincided with higher
CPU medians. The test measures time executing, excluding scheduler
wait. A slower elapsed run can therefore pass. The extra worker is
not a remedy.

Across the diagnostic blocks, one-minute load readings were about
11.9–13.0 on eight logical CPUs, even without our worker. CPU frequency
readings were near 2.3–2.4 GHz. Package temperatures were 72–76 °C.
Observed package and core throttle counts and package throttle time
did not increase within blocks. These endpoint readings give no
positive evidence of thermal throttling here. Other activity, clock
variation between readings and shared resources remain possible.
We had no dedicated idle host. This does not establish the cause
of the historical 44.4 noise or guarantee success under isolation.

### What to profile next

After observing the failures we [registered](reliability-stacks.md)
three [separate instrumented launches](reliability_stacks.ml).
In the [stack samples](reliability/stacks.jsonl) the nearest named
kernel frame was `Notation.print_term` in 858/1,444 samples on input
3 and 855/1,440 on input 4. It accounted for 58.6–60.7% across the
six individual runs, versus 30.1–42.4% on the first two inputs.

Review found that matching exact function names missed nested OCaml
functions such as `Tfl__Rules.donate.(fun).replace`. At least 80
of 3,661 samples had a nearest frame that revealed the problem.
The bins cannot reconstruct deeper frames. We kept the original data,
[registered the correction](reliability-closures.md) and repeated
all three launches with [nested names included](reliability/closures.jsonl).
Donation occurred first among the two rule paths in 43.3–53.0% of
input 3 samples and 47.9–48.3% on input 4. Introduction ranged from
6.2% to 11.1% across both. Neither cleared the requirement of a
majority on both inputs in all three launches. Term printing remained
the nearest named kernel frame in 56.3–64.2%. The nearest frame and
the rule path can describe the same sample.

This makes [term printing](../../lib/tfl/notation.ml) a lead.
[Canonical comparisons](../../lib/tfl/infer.ml) print terms for
ordering and keys. A follow-up could count repeat prints by call
site and distinguish rules, canonicalization and candidate insertion.
Signal delivery at safe points, tail calls and inlining can distort
these counts. The samples do not give exact CPU shares, prove that
printing is redundant or support changing a work charge.

## Can the timing rule detect a known difference?

The [44.4 reader](confirmation_report.py) compares identical controls
first. If their eighth absolute paired deviation in either order
exceeds 10%, it will withhold a timing decision regardless of the
candidate. We varied the recorded candidate costs by factors 0.75,
0.90, 1, 1.10, 1.25 and 2. All 192 timing comparisons across the
two references remained inconclusive at every factor. The same rule
with identical ideal control costs classified both reductions, the
neutral control and all three increases correctly.

Separately we varied the actual call count in the original warmed
path-4 probe, keeping the answer, work and proof fixed per call.
Two orders of nine rotated groups gave 90 fresh children. Each
group included two 16-call calibration roles, another 16-call
control and batches of 12 and 20 calls. The table gives paired
median ratios of total full-stage costs to the first 16-call role
in forward / reverse order.

| Measure | Control noise | 12 calls | 16 calls | 20 calls |
|---|---:|---:|---:|---:|
| Allocated bytes | 0% | 0.750 / 0.750 | 1.000 / 1.000 | 1.250 / 1.250 |
| Elapsed time | 41.26% | 0.771 / 0.727 | 1.076 / 0.957 | 1.241 / 1.176 |
| CPU time | 33.55% | 0.772 / 0.728 | 1.058 / 0.953 | 1.300 / 1.157 |

Both clocks moved in the expected direction at both changed sizes
in both orders. Neither qualified for a decision. Allocation detected
the decrease and the increase with no alert on the neutral role.
There were no recorded throttle counter increments in these launches.
The known change is the number of calls. It need not cause a
proportional change in time. No significance or tail claim follows.

Keep the control rule. For a new timing study, establish quiet
conditions on a dedicated machine, check sibling activity and run
a separately registered calibration before comparing alternatives.
The [earlier grouped trials](ground.md) show that informative
measurements are possible. A control that fails the noise ceiling
cannot certify absence of a regression.

## Comparing the milestone decisions

A fresh reviewer examined the constraints and results across all
five phases, independently regrouped 1,152 observations from
four comparisons and reproduced the 312 final decisions from 576
launches. The private join finding changes the engineering priority.
It does not change the measured costs for the earlier inputs.

| Phase | Disposition after review |
|---|---|
| [40](phase40-review.md) | Retire the original 40.5 and 40.6 candidates. The 12.42–13.31× path-8 improvement was cumulative through 40.6. No estimate for the corrected variants follows. [40.2 alone](ground.md) removed discarded rendering when a byte bound sufficed. Full time fell 30.21% and 29.63%, full allocation 47.59%, with 3.54% control noise. It retains the old assignment enumeration. |
| [41](phase41-review.md) | Shared preparation remains worth considering specifically for repeated conflict queries. [Conflict 64](shared.md) improved 41.28% and 45.09% in full elapsed time on grouped runs. Small-case risks still matter. Lost lookups disqualify the mutable alternative. The previous replay alerts remain unresolved. |
| [42](project.md) | Cache hits on integrity checks do not remove proof work. New rule-pass reuse saved under 3% allocation and retained project state exceeded the memory allowance on six of seven projects. Keep current lifetimes. |
| [43](phase43.md) | Large savings were often specific to witness order, shape or one stage. The cancellation result on long chains merits another look only if proof display is a measured need. Keep the adverse small examples and the original work caps. |
| [44](confirmation.md) | The direct editor and REPL peak increases of about 9.2% and 18.8% independently justify rejection. The actual language-server peak stayed within its margin. No clock result here overrules those observations. |

[Compiler identity](../../docs/projects.md#fingerprint-encoding)
includes declared source bytes. Recomputing it and rejecting stale
approvals protect callers. The [milestone](../../PLAN.md#milestone-xi--post-v1-performance-at-unchanged-results)
additionally demanded the same identity across revisions. That
prevents even an otherwise compatible edit to those sources.
A future decision could allow genuinely new compiler identities
and require explicit fresh approval, retaining evidence bytes,
logical IDs, exact work, limits and first failures. No approval
rule was relaxed here.

**Next decision.** Address the one-second failure first. Profile
the repeated construction of printed keys under a controlled host
load before proposing a fix. The earlier 40.2 experiment concerns
a different code path. If a later project permits new compiler IDs,
isolate 40.2 before any change to joining. Require a successful
calibration and a workload that actually uses recursive support.
The evidence does not justify a broad new optimization phase or
a claim about customer demand.

## What the tests protect

The [project rules](../../CLAUDE.md) say “Tests protect concrete
threats” and the [performance rules](README.md) say “Compare exact
bytes before parsing.” Sealed archives verify recorded bytes. Fresh
assembly must also detect internally impossible data before a digest
has been fixed. Neither mechanism authenticates an unknown producer.

* The original [44.4 reader](confirmation_report.py) accepted reversed
  CPU snapshots because the ratio of two reversed differences stayed
  the same. It checked digest shape without checking executable roles,
  and bounded individual application wall times without bounding CPU
  or the sum of sequential client times. A 1 ms series passed despite
  over 30 seconds of measured subprocesses. The new checks reject all
  four cases and leave the archived report byte-identical.
* Review of the new [reader](reliability_report.py) caught swapped
  build metadata and executable roles, a reported pass retaining a
  failure and a 50-second observation in a 30-second block. It now
  checks the six generated support source hashes, image roles, exit
  and failure records, and the sum of sequential durations. Thermal
  discovery runs only in the live collector.
* Eight targeted in-memory changes to reader checks each failed the
  corresponding test. Independent review then found four omissions
  that could still pass. The [revised tests](test_reliability.py)
  catch checking the selected CPU alone, accepting a changed proof
  with the same answer, omitting cost scaling and using the same
  reference twice. These last two need distinct, clean controls.
  The real data veto all the timing decisions. The focused tests
  passed again after restoration. We did not mutate the kernel.

## Reproduction

From the repository root, with Python 3.12 the saved checks need
neither a compiler nor a sensor.

```sh
set -eo pipefail
b=bench/performance
python3 -IB "$b/test_reliability.py"
python3 -IB "$b/test_confirmation.py"
python3 -IB "$b/reliability_report.py" | cmp - "$b/reliability/report.json"
python3 -IB "$b/confirmation_report.py" "$b/confirmation" | cmp - "$b/confirmation/report.json"
```

New runs require full Git history, the locked OCaml switch and test
dependencies, and Linux with `taskset` and both hardware threads of
a core available. The [comparison](reliability_joins.py) uses disposable
copies of the exact committed sources. Run from an otherwise quiet
machine. The commands produce a separate raw archive and summary.
Check the six executable exits inside `observations.suites` and the
overrun counts under `observations.costs`. A successfully reconstructed
report can contain failed checks.

```sh
set -e
b=bench/performance
scratch=$(mktemp -d)
opam exec -- python3 -IB "$b/reliability_joins.py" "$scratch"
for mode in collect stacks closures
do
  opam exec -- python3 -IB "$b/reliability_clock.py" "$mode" "$scratch"
done
python3 -IB "$b/reliability_report.py" --fresh "$scratch" > "$scratch/report.json"
printf '%s\n' "$scratch/report.json"
```

The CPU run deliberately adds one temporary local worker for the
two contention conditions. The readings, random seeds and binary
digests can differ. The received data and [stack classifier](reliability_stacks.ml)
refer to this machine and build only. This was a focused review.
It did not repeat the inference gates or audit unrelated product code.
