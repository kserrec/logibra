# Term Logibra Step 40.5 · Indexed support joins

> **Later finding in [44.4a](reliability.md#a-rule-the-index-cannot-evaluate).**
> The fallback described below misses a repeated first variable
> followed by two new variables. Retire this private version.
> The original measurements follow.

[Protocol](join-protocol.md) · [Index](join_index.ml) ·
[Driver](joins.py) · [Raw measurements and counters](joins/samples.jsonl) ·
[Frozen comparisons](joins/rules.jsonl) · [Additional comparisons](joins/extra.jsonl)

**Keep the index for private evaluation.** On path 8 the index cut
solve time by about 90% relative to Step 40.4 with the same 6,166,650
work units and 38,704 evidence bytes. The full pipeline used 74.60%
less allocation. Its timing was inconclusive. The changed compiler
fingerprint still prevents strict v1 integration. No increase in
admitted work or shipping capacity.

## Where the index applies

A session retains the result of every condition read, including a miss.
An edit can turn a miss into the first available parent. Public
`Support.saturate` and its session callers still run the observed
[Step 40.4 traversal](bindings.md). Only `Support.close`, which
previously supplied an empty observer, can select the new path.
That includes ordinary support questions, selections, fresh integrity
checks and their native verification.

The private build uses the existing parser, admission checks, catalog,
identity forest and commit loop. It supports a signed binary condition
on two distinct variables, optionally followed by a second signed
edge joining either variable to a fresh third. The new variable may
occupy either end. The two predicates and signs need not match.
A role suffix can reverse the underlying edge. Other shapes, including
repeated variables in the first edge and explicit identity filters,
use the existing traversal. The head may contain constants.

### Order and identity

For each eligible round, traverse the unique keys already in the
database once. For each supported edge store both orientations,
indexed by predicate, sign, direction and canonical bound name.
The value is a bit mask of **all original catalog positions** for the
other endpoint. Alias spelling and assignment numbers remain distinct.
Iterate first variables in catalog order. Split each nonempty mask
into lower and upper halves, visiting the lower half first. Probe the
second row using the shared variable if present.

For width `n` the resulting indices are `i*n+j` and `(i*n+j)*n+k`.
They form an increasing subsequence of the original scan. A bit is
set exactly when that signed canonical key has a parent. Every
enabled assignment appears once, regardless of the number of reasons
for the key. The ordinary fired table filters earlier applications.
The original lookup chooses the newest eligible parent separately
for every condition, in written order. Pending batches stay invisible
until the round commits. New reasons for known keys survive. A round
creating no new key still stops the loop.

### Why the charge matches

Let `W` be the key weight and `C` the canonical key weight. With
`v` variables, every assignment costs `128 + 32*v` to visit, even
after it has fired. For each unfired assignment each condition costs
`5*W + C` and the head costs `4*W`, even when a premise is absent.
An enabled proof also pays its original binding charge.

1. Assign the same catalog entry to every variable in turn. Sum the
   field costs across these `n` diagonal assignments and multiply by
   `n^(v-1)`. This is the exact full field sum. Each variable position
   contributes the lengths of its own name and representative, each
   equally often. Constants contribute equally on all assignments.
   Reversing roles leaves the sum intact. The same argument gives
   the sum of all potential binding charges.
2. Initially the amount due contains the full field sum plus every
   visit. Before a fast pass require enough remaining work for that
   initial amount **plus every possible binding**. Ordinary lookups
   and head instantiation pay the actual field costs for new proofs.
   Subtract those exact debits from the amount due, then charge each
   binding normally. Pay the remaining amount once after traversal.
   It is positive because it includes every visit.
3. On the next round the amount due still contains every visit and
   only the field costs for unfired instances. Every subtracted
   instance has committed if a following round exists. The ordinary
   commit charges run in their original order outside this calculation.
   Funding is conservative. If the pass might stop, the original
   traversal runs from its beginning with the untouched budget.
   The funding, key-count and remaining-work guards can only tighten
   across rounds. A rule that switches to fallback cannot later use
   an outdated subtotal.

The fast path requires a 63-bit OCaml integer, 4–60 names, at most
16 rules and at most 1,024 indexed keys. Catalog names, canonical
names and complete rule fields must each be valid UTF-8 of at most
128 bytes. A ground key then weighs at most 448, safely within the
[render bound](ground.md). A three-variable pass has at most 216,000
assignments. Even 16 times 448 for fields, 224 for visits and three
bindings at 1,088 each per assignment sum to less than 2.4 billion.
These checks cover the admitted fragment. The original product and
cumulative overflow checks still run first.

With less than 2,048 units or fewer than 128 per existing database
step, dispatch falls back before constructing the snapshot. Preparation
is at most one catalog sweep per eligible rule. A snapshot is created
lazily and shared within the round. Its two row updates per binary
key and one word per neighbor mask bound storage independently of
the assignment product. The index is rebuilt next round. Dense joins
can still visit a cubic number of assignments. This step does not
change the work allowance.

## Actual traversal

Three instrumented repetitions per complete graph matched the reference
answer and proof. Counts are per compiled selection before recording or
replay. A visit includes a matching assignment already fired. Parent
lookups exclude commit checks and final query fields.

| Case | 40.4 visits | Indexed visits | 40.4 parent lookups | Indexed parent lookups | Row probes | Keys scanned | Row updates |
|---|---:|---:|---:|---:|---:|---:|---:|
| Path 2 | 24 | 24 | 39 | 39 | 0 | 0 | 0 |
| Path 4 | 320 | 20 | 557 | 9 | 46 | 42 | 52 |
| Path 8 | 4,608 | 168 | 8,473 | 49 | 268 | 260 | 392 |
| Cycle 8 | 5,184 | 360 | 9,280 | 136 | 432 | 432 | 720 |
| Dense 8 | 1,728 | 1,008 | 2,368 | 952 | 168 | 312 | 576 |

The [reader](joins_report.py) separately constructs the edge sets and
their joins, counts unique reasons and predicts the mask traversal
from occupied bit ranges. On path 8 the 49 parent reads are seven
direct applications and two reads for each of 21 recursive
applications. The 168 visits include 140 previously fired instances.
Path 8 also used 16 diagonal assignments and 2,984 mask tree calls,
including empty branches. Dense 8 used 3,368 such calls. These operations
have different costs. Counting only candidate visits would hide setup
and repeated probing.

The largest single row table measured 1,168 bytes for path 4,
2,320 bytes for path 8 and 2,608 bytes for cycle and dense 8.
These are differences in `Obj.reachable_words` with and without the
table while keeping the database keys and catalog masks reachable.
They exclude shared objects, the domain, rule plans, scratch,
temporary overlap during rebuild and proofs. They do not estimate
peak process memory.

A separate native `Hashtbl.create 32` probe on the locked 64-bit
compiler measured 38 words empty and nine more per inserted row
through 32 rows. Each row adds a four-field key and a three-field
bucket with one header each. The reader checks those exact sizes
for these workloads. A different representation or a grid that forces
a resize would require a fresh layout measurement.

## Rotating grid

Median allocated bytes across three launch orders. The indexed build
combines the earlier rendering and binding changes with this index.

| Case | Reference solve | 40.4 solve | Indexed solve | 40.4 pipeline | Indexed pipeline |
|---|---:|---:|---:|---:|---:|
| Path 2 | 105,788 | 75,228 | 75,244 | 502,876 | 502,924 |
| Path 4 | 863,640 | 371,384 | 119,664 | 1,959,880 | 1,204,720 |
| Path 8 | 11,676,520 | 4,411,496 | 371,760 | 16,246,280 | 4,127,072 |
| Cycle 8 | 12,944,008 | 4,955,832 | 548,768 | 19,511,296 | 6,290,104 |
| Dense 8 | 4,601,640 | 2,508,392 | 1,850,944 | 29,353,312 | 27,380,968 |
| Path 16, refused | 14,930,984 | 5,521,224 | 1,396,048 | — | — |
| People 32 | 41,044,712 | 41,044,712 | 41,044,712 | 132,024,832 | 132,024,832 |
| People 64, partial | 104,793,872 | 104,793,872 | 104,793,872 | 326,575,920 | 326,575,920 |

Path 2 incurred 16 extra solve bytes and 48 extra pipeline bytes on
fallback. Median collected live heap grew by 35–39 words across these
cases. No median stage allocation, live heap or peak process memory
increase exceeded 5%. The dense case still emits 255,531 proof
bytes. Catalog queries do not use the join. Path 16 still refused
and People 64 still left 42 names unchecked. Grid times are descriptive.

## Paired path-8 measurements

The measured comparison is the private rendering and binding prototype
from 40.4 against that same prototype plus the join. Calibration
compares independently built copies of 40.4. The run used 288 fresh
client processes with warmed six-call batches on Linux, Intel i5-8350U,
Python 3.12.3 and OCaml 4.14.5. Each comparison has nine blocks of
four pairs per launch order. The reported reductions are medians of
paired block reductions. All 18 candidate blocks had lower means for
each metric.

| Metric | Control noise | First order | Reverse order | Decision |
|---|---:|---:|---:|---|
| Solve elapsed | 9.22% | 90.44% | 90.45% | Gain |
| Solve CPU | 9.19% | 90.56% | 90.41% | Gain |
| Solve allocated | 0% | 91.58% | 91.58% | Gain |
| Pipeline elapsed | 10.96% | 85.82% | 85.50% | Inconclusive |
| Pipeline CPU | 10.81% | 85.81% | 85.51% | Inconclusive |
| Pipeline allocated | 0% | 74.60% | 74.60% | Gain |

Median solve block times went from 12.97 to 1.27 ms and from 13.47
to 1.31 ms. The pipeline covers compile, solve, check, export and
expected-request replay. Its observed medians went from 42.68 to
6.13 ms and from 42.81 to 6.08 ms. Both pipeline timing controls
exceeded the predeclared 10% ceiling. The measurements remain in
the record but cannot support a pipeline timing claim. The grouped
allocation figures amortize timer overhead across six calls, while
the grid uses one call at this size.

The remaining sparse work includes rebuilding snapshots, rediscovering
old matches and repeated verification. On dense 8 the smaller
reduction in pipeline allocation reflects the cost of producing and
checking many reasons. A later experiment can compare propagating
only new support against this synchronous baseline.

## Correctness and limits

Parent `73beb22` and reference `c409677` had identical release inputs.
Two independent copies of the private 40.4 build supplied the control.
All four linked builds exposed the same inferred Support signature.
The private indexed build retained its actual compiler identity. The
family project fingerprint changed to
`sha256:13321afc9f71abb7f2c21443ebb579cd9198a2457175b39358a3baef8cacf0ec`.
The reference pin failed with `different_build`. Any integration
would still need a decision allowing accurate compiler-specific IDs
and keeping the existing behavior on a pin mismatch.

- The [830-case comparison](rule-oracle.md) matched the frozen results,
  observations, exact charges and canonical bytes. Both builds checked
  53 frozen records. Bidirectional replay rejected requests with
  different columns and a one-unit replay allowance.
- The small signed series uses two names and therefore falls back.
  To test indexed signed traversal, the additional series varies
  both signs of four directed edges over two of four declared names,
  leaving two isolated. Sixteen more masks use aliases with unequal
  spelling lengths, disputed identity, duplicate reasons and joins in
  either direction. These 272 cases gave 324 support-only, 314
  opposition-only, 390 conflicting and 3,324 open bindings. The model
  predicted 3,136 applications. The driver compared 4,859,359 bytes
  of evidence across builds. The native checkers share code. The model checks the signed
  fragment and charges after initial indexing. It is not an independent
  implementation of the whole language or evidence format.
- The [direct client](join_probe.ml) compared unobserved closure with
  the parent loop at internal payment boundaries, around completion,
  after refusal and on long fields, huge products and overflow.
  Each build matched on 8,753 runs including 8,691 refusals. In 4,893
  of these the partial database already contained new applications.
  The checked state includes the ordered steps, key map, remaining
  budget and complete diagnostic. The 4,427 earlier observer checks
  and two overflow cases passed separately per build.
- Five single changes to disposable builds failed as predicted.
  Ignoring sign, reversing mask order or dropping an alias changed
  proofs. A one-unit overcharge changed work. Removing the reserve
  check changed the first failure at 2,890 units. Each restored
  build passed. These examples exercise the actual dispatch path.

The [reader](joins_report.py) checks frozen observations, supplemental
request and result digests, comparison identities, profiles, stage
bounds and sample order. It cannot authenticate measurements. The
[validation record](../../LOG.md#step-405) records checks and limits.

## Reproduce

Use Linux with procfs, Python 3.12 and the locked OCaml 4.14.5 switch.
The offline checks need no native rebuild.

```sh
python3 -IB bench/performance/test_joins.py
python3 -IB bench/performance/joins_report.py bench/performance/joins
```

For the live comparison use a checkout with local history and a fresh
destination. The runner creates the private sources and binaries in
temporary directories.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/joins.py "$work/experiment"
python3 -IB bench/performance/joins_report.py "$work/experiment"
```
