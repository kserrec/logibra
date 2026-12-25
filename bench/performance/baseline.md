# Term Logibra baseline at Step 40.1

[Protocol and compatibility matrix](README.md) · [First series](baseline.jsonl)
· [Reversed series](reverse.jsonl)

## Replication decision

The first nine pairs showed substantial same-build timing variation.
For example, the path-8 solve margin was 16.3% and path-2 was 77.0%.
Before comparing any changed code, repeat the complete protocol once
with the opposite initial order (candidate first). Keep both sets
separate. Require the same result and evidence identities, work, counts
and classification of every case. Compare the estimated allocation
attributed to discarded formatting. Use the first series for the
registered margins and flag any unstable timing metric. Neither run
can establish a speedup.

## Reproduction

From a Linux checkout with the locked opam switch selected, use a new
output directory per run. The benchmark builds the immutable reference,
a committed candidate and an instrumented reference in three temporary
trees. It needs the local Git history including the base. The default
candidate is HEAD. Uncommitted product changes are never included.
The benchmark scripts themselves run from this checkout. The input
generator, common utilities and frozen fixtures must match the base.

```sh
opam exec -- python3 -IB bench/performance/run.py /tmp/logibra-comparison
```

To reproduce these two calibration series and inspect a summary, run

```sh
opam exec -- python3 -IB bench/performance/run.py /tmp/logibra-first --candidate c40967762ce6521812d541b01451adf4bebf254a
opam exec -- python3 -IB bench/performance/run.py /tmp/logibra-reverse --candidate c40967762ce6521812d541b01451adf4bebf254a --reverse
python3 -IB bench/performance/report.py /tmp/logibra-first/raw.jsonl
python3 -IB bench/performance/report.py /tmp/logibra-reverse/raw.jsonl
python3 -IB bench/performance/test_baseline.py
```

The last command uses only the checked-in data and the Python standard
library. The OCaml client and instrumentation are outside the normal
Dune targets. The runner reuses the release builder's tracked source
selection and lock check and Dune's native release profile with three
jobs. It runs the unstripped binaries directly. To reproduce the
packaged archive separately, at the exact base checkout on Ubuntu
24.04 x86-64 use `opam exec -- python3 -ESB release/build.py /tmp/logibra-base-bundle`.
The base includes Step 39.1. It is three commits ahead of the published
1.0.0 source, not a new release.

The two summary arrays per metric give minimum, median and maximum
over nine fresh processes per side. `median_ratio` is the median of
candidate/reference within pairs. `margin` is the registered relative
threshold on same-commit runs. Each stage measures one timed batch
after an untimed call and major collection. The client retains the batch
for equality checks outside the timer. Short stages include clock and
allocation counter overhead. Wall uses the existing monotonic clock.
CPU uses `Sys.time`. Allocated bytes are cumulative OCaml allocations
per call, including garbage. Minor and major collections are per batch.
Peak is process VmHWM through the checks before printing. Live words
are sampled after collection with the result still available. Neither
metric isolates the solver or measures growth over a long session.

Solve uses a compiled program. Check includes semantic reconstruction.
Full measures an independent source compilation, solve, check, export
and replay with the expected request. It excludes fixture conversion
and transport. Separate stage medians need not sum to it. Process time
includes launch, warm-ups, batches, checks and reply transfer. It is
not a single request. Work refusal has no full pipeline. A partial
report still has checked evidence. JSON lines retain sample order,
fixture and evidence digests, compiler and tool versions, build flags,
machine and load. Actual wire strings were compared before recording
their digests. Only the same library in separate processes checked
proofs. The independent predicates check states and ordering.

## Strict v1

Both sides of both runs used `c40967762ce6521812d541b01451adf4bebf254a`.
The reference was rebuilt from that Git object each time. The benchmark
has no production edits. OCaml 4.14.5, Dune 3.25.0, Yojson 3.0.0,
Digestif 1.4.2, Python 3.12.3, Intel i5-8350U, eight allowed logical
CPUs, Linux 6.17.0-35-generic x86-64. The one-minute load averages
at measurement start and end were 4.79 and 2.57, then 2.65 and 1.40.
No CPU isolation. The series took 99.00 and 85.47 seconds after setup.

Of 288 measured process samples, 216 returned complete answers,
36 returned a partial scan and 36 refused. No process timed out.
All 252 generated sample records passed cross-replay and exact
re-export with the intended request and failed with the altered
request and with a one-unit budget. Each clean build also replayed
and re-exported the original record and all 52 frozen records.
The graph probes refused one below completion and matched the original
report exactly at completion and one above. The command and engine
controls matched including the work refusal, partial result and
subsequent complete result. No optimization is being compared.

The two solve columns are reference medians in ms with observed ranges
in parentheses, nine fresh processes per series. The ratio is the first
series' median paired candidate/reference solve time with identical code.
The margin applies to this metric only.

| Case | Result | Work | Proof bytes | First solve | Reversed solve | Ratio | Margin |
|---|---|---:|---:|---:|---:|---:|---:|
| Path 2 | 4/4 | 39,139 | 3,619 | 0.162 (0.143–0.253) | 0.110 (0.108–0.123) | 1.015 | 77.0% |
| Path 4 | 16/16 | 436,284 | 10,864 | 1.662 (1.346–2.714) | 1.044 (1.030–1.085) | 0.982 | 30.3% |
| Path 8 | 64/64 | 6,166,650 | 38,704 | 18.313 (17.144–27.450) | 13.343 (12.212–13.968) | 1.076 | 16.3% |
| Cycle 8 | 64/64 | 6,801,464 | 58,021 | 22.111 (20.128–27.517) | 14.728 (13.793–16.013) | 1.017 | 21.5% |
| Dense 8 | 64/64 | 2,259,848 | 255,531 | 9.818 (8.972–14.018) | 6.844 (6.641–7.309) | 1.018 | 45.3% |
| People 32 | 32/32 | 3,649,376 | 226,160 | 76.862 (67.736–130.166) | 70.010 (68.511–77.338) | 1.006 | 17.9% |
| People 64 | partial 22/64 | 8,000,000 | 303,522 | 206.985 (204.343–224.235) | 206.461 (205.032–210.689) | 0.995 | 6.3% |
| Path 16 | refused | — | — | 26.105 (24.280–28.599) | 17.281 (16.383–18.402) | 0.987 | 12.0% |

First series reference medians. Times in ms, allocations in decimal MB
and peak resident memory in KiB. The last row times only the refusal.

| Case | Compile | Solve CPU | Check | Export | Replay | Full wall | Solve MB | Full MB | Peak KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Path 2 | 0.023 | 0.162 | 0.195 | 0.037 | 0.286 | 0.699 | 0.106 | 0.595 | 9,404 |
| Path 4 | 0.042 | 1.664 | 1.399 | 0.114 | 1.756 | 4.670 | 0.864 | 3.437 | 9,352 |
| Path 8 | 0.108 | 18.319 | 19.571 | 0.413 | 21.467 | 61.143 | 11.677 | 38.041 | 9,764 |
| Cycle 8 | 0.120 | 22.119 | 27.834 | 0.699 | 26.153 | 80.470 | 12.944 | 43.476 | 10,012 |
| Dense 8 | 0.539 | 9.826 | 13.653 | 3.540 | 23.966 | 50.514 | 4.602 | 35.633 | 13,572 |
| People 32 | 0.200 | 76.855 | 77.274 | 1.999 | 78.574 | 221.750 | 41.045 | 132.025 | 12,240 |
| People 64 | 0.394 | 206.249 | 212.504 | 2.670 | 216.539 | 636.604 | 104.794 | 326.576 | 14,240 |
| Path 16 | 0.209 | 26.117 | — | — | — | — | 14.931 | — | 8,940 |

**Noise.** The two path-8 ranges do not even overlap. The full medians
were 61.143 and 35.908 ms. The change in load coincided with the change
in order, so neither is an established cause. Some short stage margins
exceed 100%. Use the registered margins as a warning. Recalibrate with
larger batches on a quieter host before evaluating modest time effects.
Solve allocations and visit counts reproduced across both series.
No inference from historical timings or claims about tail latency.

## Attribution and next experiment

`perf stat -e task-clock true` was unavailable with
`perf_event_paranoid=4`. Kept that setting. The separate
[probe](counters.ml) counts assignments at entry to `Support.fire`'s
visitor, before duplicate filtering. It counts successful and missing
condition lookups, plus `Support.instantiate` calls that render
conditions, conclusions and final query keys. The closure timer encloses
the synchronous rounds. The render timer includes validation and its
work charge. Three profiles per graph per series reproduced the clean
answers and canonical records. These probes are absent from both timed
comparison builds.

| Graph | Rounds | Visits | Parent lookups | Missing | Renders | Text bytes | Estimated render allocation |
|---|---:|---:|---:|---:|---:|---:|---:|
| Path 2 | 2 | 24 | 39 | 32 | 66 | 1,211 | 30,624 |
| Path 4 | 4 | 320 | 557 | 460 | 879 | 16,128 | 407,856 |
| Path 8 | 8 | 4,608 | 8,473 | 7,080 | 13,005 | 238,558 | 6,034,320 |
| Cycle 8 | 9 | 5,184 | 9,280 | 6,840 | 14,240 | 261,216 | 6,607,360 |
| Dense 8 | 3 | 1,728 | 2,368 | 792 | 3,656 | 67,032 | 1,696,384 |

1. **Ground-key rendering.** High confidence in repeated allocation.
   Subtracting the same number of blank measurements gives 464 bytes per
   render here. Path 8 allocated 11,676,520 bytes per clean solve.
   Rendering accounts for an estimated 51.7%. Both check and replay
   [repeat the selection](../../lib/tfl/evidence_check.ml). Removing
   all three sets of render allocations at zero cost would save about
   47.6% of the full 38,041,352 bytes. This is an optimistic estimate.
   The CPU estimate is less certain. The blank-adjusted medians were
   9.34 and 7.13 ms per solve. Per-call clock reads themselves inflated
   the first instrumented solve median to 53.96 ms. Do not treat the
   difference as measured savings. Try a conservative byte bound with
   unchanged charging and a direct fallback in Step 40.2.
2. **Repeated assignment scans.** High confidence for these rules.
   [Each round](../../lib/tfl/rule_engine.ml) visits n² + n³ assignments.
   The path needs n rounds including the final stable scan, giving
   fourth-power visit growth for this implementation and quadratic
   output. Only 28 new applications support the 28 reachable pairs
   at eight nodes. Avoiding formatting alone cannot change the growth
   or the refusal. Prove order and accounting before skipping scans.
   The [Phase 32 index](../../docs/database-planning.md) serves a
   different classical model checker.
3. **Signed scans and proof checking.** High confidence in total cost,
   lower confidence in cause. People 32 has the highest full cost of
   the completed fixtures. `Signed.find` reserves the catalog, checks
   the base and calls `ask` per candidate. Verification recomputes the
   scan. Measure those obligations separately in Phase 41. Dense 8
   has 568 proof steps against the path's 43. Export and replay matter
   more there. Do not extrapolate a path improvement to a dense graph.

## Internal capacity

| Experiment | Status | Reason |
|---|---|---|
| Changed accounting or larger ceilings | Unmeasured | No algorithm change in 40.1. Preserve path-16 refusal and the partial scan above. Private capacity trials start at 40.7. |

**Compatibility observation.** In a separate control the profiled
compiler changed the example project fingerprint from `ba3643c9…` to
`7ec8af1b…` (full values in both raw files). The same family question
returned yes and the same logical source ID `c88d7ad8…` when each build
used its own fingerprint. Supplying the original to the profiled command
gave `different_build` and exit 2. This is the documented behavior of
the compiler stamp. A kernel prototype with this difference stays private
under the [strict rule](README.md#compatibility-matrix).
