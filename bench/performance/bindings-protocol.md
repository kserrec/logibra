# Term Logibra Step 40.4 protocol

Freeze before changing or measuring traversal. Use the [compatibility
matrix](README.md), the [830 requests](rule-protocol.md) and Linux
release setup from Step 40.3. Compare release inputs of `c409677`
and parent `68dcb6f` before building. Reuse the reference, the private
[render bound](ground.md), a second independent build of that bound,
a slot-only build and a combined build. Reject all altered compiler
identities under strict v1. No product edit, extra dependency, new
work allowance, changed eligibility or holdout use.

## Prediction and design

`Rule_engine.each` materializes a list per assignment, even when
`Support.fire` skips a fired instance. Every variable occurrence
then incurs a name search. Try resolving variable positions and role
order once per visited rule per saturation. Share a catalog array.
Use a private array per evaluation, last variable fastest. Materialize
the original binding only for an enabled proof. Keep the public fire
function as a reference. Preserve every charge, missing read, duplicate
reason, field diagnostic, stable pass and session observation. Expect
the same number of instantiations and fewer lists, especially on
sparse paths. No claim of an improved asymptotic scan count.

Measure the raw plan even on tiny products. For the integrated
experiment use the existing scan below 16 assignments (a small
allocation amortization allowance), with no variables, above eight
variables or above 32 conditions. Delegate overflow and unsupported
shapes. Bound preparation by visited rule fields and catalog length,
never by the product. Do not prepare a rule skipped by a session.
No persistent state or shared mutable binding buffer across callbacks.

## Gates before timing

- Require the same inferred Support signature, process controls, frozen
  proofs, exact generated observations and two-way replay for each new
  build against the fixed release. Check a real changed pin. Exercise
  the combined build in the full suite and recorded offline checks.
- Differentially compare actual saturation with the public fire path
  over fixed, reversed, repeated, signed, alias and class patterns.
  Include a malformed plan, empty and single-entry catalogs, oversized
  ground output, widths around the threshold, tiny budgets, internal
  payment boundaries and recovery. Compare observed prefixes, partial
  database state, complete failures and actual work. Check both product
  and cumulative overflow with the normal admission path.
- Probe a product of at least 2^48 assignments without materializing
  it. Expect no observations when even the first visit is unaffordable.
  Exercise high arity fallback. Require detection of reversed slot
  order, skipped work and a wrong fixed or repeated participant in
  separate disposable edits, with clean restoration after each.

## Measurements and rejection

Use OCaml 4.14.5, Python 3.12, existing locked dependencies, 600 s
per build, 768 MiB and 12 s per measured child, 900 s per comparison
after setup, 8,000,000 default work. Keep failures and inconclusive
results. Exclude counters from timing builds.

- On one disabled binary rule sweep widths 1, 2, 3, 4, 6, 8, 12, 16
  (1–256 assignments). Compare the original fire with unthresholded
  setup plus one pass including scratch and the full catalog conversion.
  Use repeated warmed batches in opposite orders. Report the first
  sustained allocation crossing and descriptive CPU and wall crossings
  separately. Measure preparation alone, extra reachable bytes excluding
  shared inputs, and retained plan sizes at fixed width with increasing
  arity. Drop product-sized setup or an allocation loss across the
  large end of the sweep. Investigate losses at the dispatch boundary.
- Compare all four variants on the eight [baseline](baseline.md)
  cases in three rounds rotating the first build. Check byte-for-byte
  results, work, partial coverage, limits, failure order, cross replay
  and a separate instrumented count of assignments and instantiated
  fields on complete graph solves. Keep stage times, allocations,
  live heap and process peaks. Investigate median allocation or memory
  increases above 5% against the corresponding build without slots.
  Treat ungrouped times as descriptive.
- Isolate the incremental effect over the bound for path 8 using
  [40.2's grouped method](ground-protocol.md), six calls per child,
  two orders of nine four-pair blocks, with concurrent calibration
  in the schedule. Keep the same 5% floor, 10% noise ceiling and
  eight of nine direction requirement in both orders per metric.
  Include solve and the whole checked pipeline. Retain a private
  candidate for further study only with a confirmed allocation or
  time gain, no unresolved material regression and all correctness
  controls. An inconclusive timing cannot support a speed claim.
