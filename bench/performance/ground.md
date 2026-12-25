# Term Logibra ground-key experiment

[Protocol](ground-protocol.md) · [Private implementation](bound.ml) ·
[Forward grid](ground/forward/raw.jsonl) · [Reverse grid](ground/reverse/raw.jsonl) ·
[Grouped trials and profiles](ground/path.jsonl)

## Compatibility decision

**Keep the prototype private.** On an eight-node path this removes
6,034,320 allocated bytes per compiled solve, exactly the earlier
[estimate](baseline.md#attribution-and-next-experiment). The compiled
solve still spends 6,166,650 work units and returns 64 ordered pairs,
43 proof steps and the same 38,704-byte record. The path of 16 nodes
still hits the work limit. Assignment enumeration and its scaling
are unchanged.

| Comparison | Result |
|---|---|
| Strict v1 | Ineligible. The compiler stamp and family project fingerprint changed. |
| Private, original work | Both launch orders completed all eight cases. Answers, work, proof bytes, errors and partial coverage matched. |
| Internal capacity | No budget change or capacity experiment. |

The reference is `c409677`. Every release input and the additional
frozen record matched parent `bd0e174`. The [runner](ground.py) builds
a temporary Git repository containing the parent's release inputs with
one replacement. Its local fixture commit `4b678e7` is reproducible
from those files. It is never a release or branch. The compiler stamp
became `59d34680…` and the family fingerprint changed from
`ba3643c9…` to `06346851…`. The unmodified strict comparison refused
the change. The private comparison independently predicted the new
identifiers, enforced rejection of foreign approvals for all three
commands and checked all remaining response bytes. A future decision
to allow accurate compiler-specific IDs while keeping old approvals
invalid is still required before integration.

## Why the shortcut is sufficient

[Support.instantiate](../../lib/tfl/support.ml) used the output of
[render](../../lib/tfl/rule_syntax.ml) only to validate its size. It
also charged work and could raise an error. The prototype still grounds
the slots in the same order inside the original location handler.
Only the three shapes accepted by `print_key` qualify.

For those shapes, weight is 64 plus the byte lengths of at most
three names. At level zero the [printer](../../lib/tfl/notation.ml)
adds at most two wild signs (four UTF-8 bytes), a negative sign
(three), two parentheses, two quotes on each of three names and two
singular markers. Total overhead is at most 17 bytes. Quoting copies
the original bytes. The printer does not expand the name into escapes.
The sum of three OCaml strings plus 64 fits an integer on the locked
64-bit build. The shortcut multiplies by four only after comparing
weight to 65,536.

If that bound fits and the budget covers the original charge, the
prototype checks UTF-8 over at most 65,472 name bytes in total, then
pays exactly four times the weight. The check uses constant scratch
space. There is no new scan before checking available work. In every
other case it calls the original renderer, including invalid shapes,
malformed encodings and keys whose exact length might fit despite the
bound. That preserves error order, including the printer's choice of
invalid offset. The fallback can repeat a short weight calculation or
scan part of an invalid name twice. This is a constant-factor change.
A change to quoting, levels, shapes, charges or the printer's validation
would require revisiting this argument.

## Correctness checks

- The inferred `Support` signature matched byte for byte. The
  [OCaml client](check_bound.ml) compared 27,660 observations per
  build against direct rendering. It compares full keys or exception
  payloads and the remaining mutable budget. It exercises every single
  byte after a Unicode prefix, malformed multibyte sequences, all
  arities through three, signs and reversals, missing and repeated
  bindings, long names and adjacent limits. Removing payment, checking
  only the later names, or dropping the size guard failed at observations
  3, 923 and 27,223 respectively. Each restoration passed.
- [Native selections](test_ground.py) covered disputed aliases, a
  quoted Unicode name, identity and a reversed relation. Both builds
  reported both signs for exactly two of nine bindings. With a
  32,761-byte participant in both roles, reversed negative keys of
  65,535 and 65,536 printed bytes yielded replayable evidence. At
  65,537 bytes both reported the size limit in selection condition 1,
  offsets 5–11, with no evidence.
- Each grid used the original and 52 frozen records per clean build.
  Across both grids there were 216 complete, 36 partial and 36 refused
  samples. All 252 records crossed between builds with the expected
  request, byte-identical re-export, wrong-request and low-budget
  rejection. See the [validation record](../../LOG.md#step-402).
  Both builds share the same semantic verifier. This tests preservation
  on the stated inputs. It cannot establish correctness of the calculus.

## Allocation and scope of the result

Each entry gives bytes per call in the original nine-pair grid.
Both launch orders gave the same medians. The pipeline compiles,
solves, checks, exports and replays. On the graph selections, checking
and replay each repeat the solve, so the pipeline saves three times
the discarded allocation. A refusal has no proof pipeline.

| Case | Solve before → after | Pipeline before → after | Pipeline reduction |
|---|---:|---:|---:|
| Path 2 | 105,788 → 75,164 | 594,556 → 502,684 | 15.45% |
| Path 4 | 863,640 → 455,784 | 3,436,648 → 2,213,080 | 35.60% |
| Path 8 | 11,676,520 → 5,642,200 | 38,041,352 → 19,938,392 | 47.59% |
| Cycle 8 | 12,944,008 → 6,336,648 | 43,475,824 → 23,653,744 | 45.59% |
| Dense 8 | 4,601,640 → 2,905,256 | 35,633,056 → 30,543,904 | 14.28% |
| Path 16, refused | 14,930,984 → 7,078,248 | — | — |
| People 32 | 41,044,712 → 41,044,712 | 132,024,832 → 132,024,832 | 0% |
| People 64, partial | 104,793,872 → 104,793,872 | 326,575,920 → 326,575,920 | 0% |

No stage had a higher paired median allocation. After collection,
live words matched and no paired median peak RSS increase exceeded
1.1%. Allocating fewer short-lived strings does not imply a similar
drop in resident memory. Dense output still costs 30.54 MB per
pipeline. No gain was demonstrated for signed scans.

Grid timings are exploratory. On the 64-person scan the pipeline
paired median rose 8.79% in the first order and fell 3.07% in reverse.
Only 22 people were checked in both. The native Runtime module had
identical metadata and no Support dependency. [Verification](../../lib/tfl/evidence_check.ml)
uses the signed scan for these requests. The direction also reversed
for several small compile stages. Path-8 export rose 0.60% then 13.53%
and cycle-8 export rose 2.68% then 16.15%. Neither order showed that
increase consistently across pairs. Keep those effects open. No
single-stage export or scan latency conclusion follows from this grid.
Some build and suite activity overlapped the exploratory grid. The
grouped run below began after the grid and suite finished.

## Path-8 decision

Two separate comparisons used the same release build of the reference.
The control compared it to a clean build of the identical parent
sources. The other used the private implementation. Each block contained
four pairs of fresh processes, six timed calls per stage in each process,
after warm-up. The two comparisons alternated which block came first.
Nine blocks per order gave 288 processes and 288 cross-replays.
Each build's block value is the mean of four per-call measurements.

The table shows median block values and, in parentheses, the median
percentage reduction **within pairs of block values**. That reduction
can differ from dividing the displayed medians. The margin is the
higher eighth-smallest absolute deviation from the two controls,
with a 5% minimum. All controls cleared the 10% noise ceiling.

| Measure per call | First order, before → after | Reverse order, before → after | Control noise | Margin |
|---|---:|---:|---:|---:|
| Solve elapsed, ms | 14.235 → 10.061 (29.33%) | 14.404 → 9.972 (30.65%) | 7.27% | 7.27% |
| Solve CPU, ms | 14.221 → 10.055 (29.29%) | 14.370 → 9.955 (30.73%) | 7.33% | 7.33% |
| Pipeline elapsed, ms | 44.955 → 31.194 (30.21%) | 44.900 → 31.606 (29.63%) | 3.54% | 5% |
| Pipeline CPU, ms | 44.870 → 31.152 (30.13%) | 44.687 → 31.532 (29.60%) | 3.57% | 5% |
| Solve allocation, MB | 11.676 → 5.642 (51.68%) | 11.676 → 5.642 (51.68%) | 0% | 5% |
| Pipeline allocation, MB | 38.041 → 19.938 (47.59%) | 38.041 → 19.938 (47.59%) | 0% | 5% |

Every metric improved in nine of nine blocks in each order. The
elapsed-time ratios correspond to 1.41–1.44 times the solve throughput
and 1.42–1.43 times the pipeline throughput on this repeated request.
Batched allocation includes less measurement overhead per call. The
absolute savings were identical to the grid. Three separate instrumented
runs per completed graph found zero discarded renders. Path 8 went
from 13,005 to zero with the same 8 rounds, 4,608 assignment visits,
8,473 parent lookups and 7,080 misses. Those visits remain the next
scaling problem. Before changing them, Step 40.3 will freeze additional
checks for order, parents, identities and work.

These are local warmed results on an Intel i5-8350U with eight available
logical CPUs, Linux 6.17.0-35, Python 3.12.3, OCaml 4.14.5 and Dune
3.25.0, native release profile. One-minute load moved from 7.24 to
5.48 and 5.37 to 3.40 for the grids, then 3.49 to 1.74 for grouped
measurements. No host tuning. The group run lasted 193.52 seconds after
setup. Timing confidence applies to this workload and host. Startup,
an entire application and tail latency have not been characterized here.

## Reproduce

With Python 3.12 at the project root, inspect the saved results without
building. The [report](ground_report.py) checks both grid recordings,
the comparison identities, grouped order and outcomes before computing
ratios. A plausible saved observation cannot establish authorship.

```sh
python3 -IB bench/performance/test_baseline.py
python3 -IB bench/performance/test_ground.py
python3 -IB bench/performance/ground_report.py bench/performance/ground
```

With the locked opam switch, rerun the two-build selection cases or
the differential and three mutation checks without timing.

```sh
opam exec -- python3 -IB bench/performance/test_ground.py --native
opam exec -- python3 -IB bench/performance/ground.py --checks-only
```

For a fresh full experiment, use a checkout with both pinned commits
and a new output directory. The runner creates and removes temporary
builds, including its own Git object directory. The raw observations
stay in the requested directory. The recorded run exercised these
functions in stages, with a separate repository suite in a clean
export. The full command runs the direct checks, grids, grouped
comparison and profiles in sequence.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/ground.py "$work/results"
python3 -IB bench/performance/ground_report.py "$work/results"
```
