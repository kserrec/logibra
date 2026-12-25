# Term Logibra Step 40.4 · Preparing repeated bindings

[Protocol](bindings-protocol.md) · [Slot code](binding_slots.ml) ·
[Runner](bindings.py) · [Measurements](bindings/samples.jsonl) ·
[Slot-only comparison](bindings/slots.jsonl) ·
[Combined comparison](bindings/combined.jsonl)

**Keep the slot plan for private evaluation.** On path 8 it removed
21.81% of solve allocation beyond the rendering bound. The complete
checked pipeline took 8.85% and 9.40% less elapsed time in two launch
orders. Solve-only timing was inconclusive. The changed project
fingerprint still precludes strict v1 use. No capacity increase.

The next constraint is the number of visits. A sparse path still
paid for 4,608 assignments to produce 28 applications. An indexed
join would have to preserve the reads and charges of the skipped
assignments, including those that fail.

## What changed in the private builds

The reference (`c409677`) and parent (`68dcb6f`) have identical
release inputs. Each call to `Support.fire` goes through
`Rule_engine.each`. Its assignment function creates a list of
variable and catalog entry pairs even if this instance has already
fired. Grounding later looks up each variable by name. The experiment
moves those searches out of the loop.

The runner injects a local module into `Support.saturate` in disposable
exports. One build keeps the original renderer. Another also uses the
[40.2 bound](ground.md). Both preserve the public `fire` function.
Only that function's use inside saturation changes. The classical rule
evaluator and final query traversal keep their existing implementations.

- Map variables to array positions in first-occurrence order. Resolve
  fixed atoms and role reversals once. Leave identity canonicalization
  to the original lookup, after constructing each signed key.
- A saturation shares one lazy catalog array. A rule visited in several
  rounds can reuse its immutable plan. A session reusing a whole pass
  need never invoke the callback. The cache uses rule ID and checks
  physical rule identity before reuse. No cross-request cache.
- Pay before testing whether the assignment has fired. Decode the same
  mixed-radix index with the last variable fastest. A fresh array per
  callback prevents one invocation from overwriting another. Read every
  condition in order and check the head even on a miss. Only an enabled
  rule materializes the list for the original charged proof binding.
  The round snapshot, commit loop and stopping condition stay intact.
- Leave admission to the original parser and `Binding_space.product`.
  A second guarded product inside the planner delegates overflow,
  unresolved variables and unsupported shapes to the original scan.
  Products below 16, more than eight variables and more than 32
  conditions also take that scan. A small rule in a larger program can
  still incur a plan check. A program below 16 total instances avoids
  the cache altogether.

The extra space grows with the catalog and visited rule fields.
The operand lookup during preparation scans at most eight variables
per slot. Temporary binding storage is at most eight catalog entries
per active prepared callback. Iteration still grows with the product
of catalog sizes and the number of rounds. Preparing a rule cannot
turn a work refusal into a completed result.

## What the counters show

Counts below are for one compiled selection. Each of the three profiles
per build matched the reference output and the same structural counts.
Both builds visited and grounded the same number of assignments and
rule fields. The queries themselves are excluded. The final column
counts temporary lists of variable and catalog entry pairs on the
combined build. The bound alone created one list per visit.

| Case | Visits | Grounded fields | Prepared rules | Lists |
|---|---:|---:|---:|---:|
| Path 2 | 24 | 62 | 0 | 24 |
| Path 4 | 320 | 863 | 2 | 6 |
| Path 8 | 4,608 | 12,941 | 2 | 28 |
| Cycle 8 | 5,184 | 14,176 | 2 | 72 |
| Dense 8 | 1,728 | 3,592 | 2 | 504 |

For a second check, subtract one reflexive step per object and the
written facts from the frozen step count. On path 8 this gives
43 − 8 − 7 = 28 applications. The earlier rendering count included
the final 64 query fields, giving 13,005 − 64 = 12,941 rule fields.
Dense 8 produces many more reasons. More of its work survives this
change.

## Preparation and break-even

These are medians of six warmed batches on the reference renderer,
three in each order. A single disabled rule reads two classes and
checks a head. Each pass includes catalog conversion, setup and
scratch. This direct comparison bypasses the dispatch threshold and
cache, which are measured in the integrated grid below. Setup alone
uses 16,384 calls per batch. Scan batches target 16,384 assignment
visits. The raw data gives the exact denominators.

| Assignments | Setup bytes | Setup CPU ns | Plan bytes | Original pass bytes | Prepared pass bytes | Original CPU ns | Prepared CPU ns |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 560 | 194 | 256 | 2,184 | 2,168 | 1,719 | 1,453 |
| 4 | 568 | 203 | 264 | 7,064 | 6,376 | 6,810 | 6,094 |
| 9 | 576 | 199 | 272 | 15,192 | 13,384 | 16,985 | 14,710 |
| 16 | 584 | 267 | 280 | 26,568 | 23,192 | 28,604 | 25,337 |
| 36 | 600 | 238 | 296 | 59,064 | 51,208 | 79,735 | 65,289 |
| 64 | 616 | 232 | 312 | 104,552 | 90,424 | 121,961 | 120,410 |
| 144 | 648 | 304 | 344 | 235,081 | 203,033 | 298,810 | 294,075 |
| 256 | 680 | 382 | 376 | 418,730 | 361,594 | 541,828 | 516,023 |

The first sustained median crossing was one assignment for allocation,
CPU and wall time. The allocation difference there was only 16 bytes.
Timing in this sweep is descriptive. The exercise leaves open the
break-even point for productive rules, session hits and mixed sizes.
Keep the original 16-assignment cutoff for the experiment.

Plan bytes measure the difference in `Obj.reachable_words` with and
without the plan, holding the input rule and source catalog reachable.
This includes the new catalog array. The measurement excludes the
dispatch table, shared inputs, transient scratch and proof outputs.
It measures the plan while reachable, not a memory leak.

| Variables over 64 names | Assignments | Plan bytes | Setup bytes |
|---:|---:|---:|---:|
| 1 | 64 | 688 | 952 |
| 2 | 4,096 | 760 | 1,064 |
| 4 | 16,777,216 | 904 | 1,288 |
| 6 | 68,719,476,736 | 1,048 | 1,512 |
| 8 | 281,474,976,710,656 | 1,192 | 1,736 |

Each larger rule also adds one condition per new variable. All five
admitted products stopped with a one-unit traversal allowance before
any observer read. The driver never scanned those products to measure
setup.

## Integrated grid

Median allocated bytes for one compiled solve across three rounds
with rotating launch order. The four builds were measured on the
same host with the same requests and budgets.

| Workload | Reference | Slots only | Bound only | Both |
|---|---:|---:|---:|---:|
| Path 2 | 105,788 | 105,852 | 75,164 | 75,228 |
| Path 4 | 863,640 | 779,240 | 455,784 | 371,384 |
| Path 8 | 11,676,520 | 10,445,816 | 5,642,200 | 4,411,496 |
| Cycle 8 | 12,944,008 | 11,563,192 | 6,336,648 | 4,955,832 |
| Dense 8 | 4,601,640 | 4,204,776 | 2,905,256 | 2,508,392 |
| Path 16, refused | 14,930,984 | 13,373,960 | 7,078,248 | 5,521,224 |
| People 32 | 41,044,712 | 41,044,712 | 41,044,712 | 41,044,712 |
| People 64, partial | 104,793,872 | 104,793,872 | 104,793,872 | 104,793,872 |

Slots saved 1,230,704 bytes on path 8 with either rendering choice.
The smallest path incurred **64 extra bytes** per solve despite taking
the old scan. Its checked pipeline grew from 502,684 to 502,876 bytes
over the bound. No stage allocation, collected live heap or process
memory median increased beyond the 5% investigation threshold in either
matched comparison. Retention and VmHWM include other client work.
No grid timing claim.

Path 8 still cost 6,166,650 units and exported 38,704 bytes. Path 16
still refused with no proof. People 64 still checked 22 names, returned
a partial record and left 42 unchecked at 8,000,000 units. The two
catalog cases do not invoke this rule optimization.

## Incremental effect on path 8

Two independent builds of the bound supplied the control. The
experimental pair compares that bound with the combined build.
Measurements used Linux on an Intel i5-8350U with the same locked
switch. The 288 warmed client processes each measured six calls per
stage. Each comparison has nine blocks of four pairs in each launch
order. All 18 candidate blocks improved on all six metrics.

The noise column is the worse eighth absolute relative deviation
among nine same-source blocks in either order. Each reduction is the
median of the paired reductions within one order. A time above the
10% noise ceiling is inconclusive even if every block improved.

| Metric | Control noise | First order | Reverse order | Decision |
|---|---:|---:|---:|---|
| Solve elapsed | 13.42% | 12.05% | 12.45% | Inconclusive |
| Solve CPU | 13.37% | 11.90% | 12.91% | Inconclusive |
| Solve allocated | 0% | 21.81% | 21.81% | Gain |
| Pipeline elapsed | 7.64% | 8.85% | 9.40% | Gain |
| Pipeline CPU | 7.53% | 8.99% | 9.34% | Gain |
| Pipeline allocated | 0% | 18.52% | 18.52% | Gain |

The pipeline includes compilation, selection, evidence check, export
and replay against the expected request. Its median block times
went from 42.87 to 39.69 ms and 42.96 to 39.74 ms. Ratios of those
separate medians differ from the paired estimates. Pipeline allocation
fell from 19,938,285 to 16,246,173 bytes per request. The smaller
one-call grid uses a different denominator for timer overhead.
These numbers cover this fixture and host. The grouped measurements
do not isolate the slot-only build against the original renderer.

## Correctness and limits of the evidence

The fixed reference and both new builds had the same inferred Support
signature. Each new comparison matched the [frozen digest](rule-oracle.md)
on 830 selections with 6,705 ordered bindings and 12,008,884 proof
bytes. The two-way replay, wrong-request, one-unit replay refusal,
process and 53 frozen evidence controls passed. Each prototype had
the independently predicted project fingerprint, and the other
build's pin failed. Their logical results do not authorize replacing
the user's approved build.

The [direct client](binding_probe.ml) embeds the parent saturation loop
using public `Support.fire`. For each build it compared 4,427
executions, including 4,388 error returns, and separately checked two
admission overflows. It compared result, remaining budget, observer
prefix and database state, including cases with a malformed plan,
reversed roles, contradictory identity, duplicate terms, a long
render and three versus four catalog entries. The client uses a fresh
index copy on each attempt. The same compiled program also recovered
after a refusal in the 830-case check.

The reference loop shares parsing, lookup, admission, recording and
the corresponding build's renderer. The independent Step 40.3 model
checks the finite signed fragment. This combination cannot establish
equivalence on every legal input. Three isolated changes in the
combined library produced distinct failures at the default limit.

| Deliberate change | First failing direct case |
|---|---|
| Leave reversed slots in written order | Reversed binary relation |
| Add one unit per assignment | First eligible catalog product |
| Substitute the first variable for a constant | Fixed object in a binary rule |

Each restored build passed before the next change. The raw header
contains the discrepancies. The offline reader checks the named builds,
frozen rule summaries, profile counts, workloads, resource bounds and
sample order. It cannot authenticate timings or replace a live replay.
See the [validation record](../../LOG.md#step-404).

## Reproduce

Use a Linux checkout with local Git history, procfs, Python 3.12 and
the locked OCaml 4.14.5 switch. The [reader](bindings_report.py)
checks the saved data without building. The live experiment builds in
temporary directories and requires a new output directory.

```sh
python3 -IB bench/performance/test_bindings.py
python3 -IB bench/performance/bindings_report.py bench/performance/bindings
```

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/bindings.py "$work/experiment"
python3 -IB bench/performance/bindings_report.py "$work/experiment"
```
