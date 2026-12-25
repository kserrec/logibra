# Term Logibra Step 40.7 protocol

Freeze this design before measuring. Use the Linux, Python 3.12 and
locked OCaml 4.14.5 [comparison rules](README.md) and the original
[scale generator](../compare/scale.py). Parent
`996326df67ce412d0362929448f5bc041df0a68e` must agree with fixed
reference `c40967762ce6521812d541b01451adf4bebf254a` on the release
inputs. The official tag remains a separate compatibility client.
No edits to production, integration, deployment, dependencies, historical
records or published limits. Never mask a different compiler fingerprint.

## Phase review at existing limits

- Rebuild the reference, independent same-source control, 40.5 index
  and [40.6 propagation](delta.md). Compare real project pins, CLI,
  engine, signatures, all 53 frozen records, 830 frozen rule cases,
  272 signed and alias cases and 64 arrival cases as in 40.6. The
  development seed set remains 40031–40038. Use a fresh holdout only
  after fixing the prototype. Derive seed 9242377688007509663 from
  the first eight digest bytes of ASCII `logibra-holdout-40` followed
  by the full parent commit. Run the five seeded rule families and
  16 additional four-name signed cases with simultaneous dependencies,
  repeated reasons and aliases. Require agreement with the independent
  rule model on every row, parent, pass, charge and negative read,
  and cross-replay. No tuning on these results.
- Repeat the eight-case grid in three rotating orders, the instrumented
  graph profiles and the [grouped path-8 test](ground-protocol.md#measurements-and-decision).
  Compare **40.6 against the original reference** with a separately
  built copy of the reference as the grouped control. Six calls per
  batch, nine blocks of four pairs per order, two orders, interleaved
  calibration. Apply the 5% floor, larger eighth absolute control
  deviation, 10% noise ceiling and eight-of-nine direction rule
  separately to solve and pipeline elapsed, CPU and allocated bytes.
  Expect fewer physical operations and lower allocation. No timing
  decision elsewhere. Investigate median allocation, retained heap
  or peak memory increases over 5%. Reject observable drift or an
  unresolved material regression. Keep partial answers and refusals.
- Use an archived 40.6 build for the full suite, offline/copy gates,
  the 20,000-iteration oracle (its fixed seed) and mass differential
  (seed 400707). Compare cumulative outcomes with 40.1. Obtain a fresh
  independent review. Distinguish the phase review from remote CI.

## Bounded internal capacity

Change only the upper clamp on **explicit** rule and evidence verification
work requests to 2,000,000,000 in disposable copies. Defaults remain
8,000,000. Keep the same charges, admission, safety and evidence limits,
including 1,024 entries, 1,024 rule fields, 16 MiB of evidence, one
million traversal nodes and 4,096 levels. All goal and proof costs
are per operation. Even a correct larger record is outside strict v1.

- Start with path, cycle and dense 16 and chain 128. Include the chain
  with its final condition replaced by Absent. Warm up the checker on
  small successful examples first. At each size compare the reference
  and the 40.6 build at 8 million. Expect deterministic work refusals
  at the starting sizes and above. At the higher allowance test 40.6
  and, for the starting sizes, an equally funded original traversal.
  Require identical canonical records wherever both complete.
- Double each fully checked series independently. Stop before the next
  input would exceed source or rule limits, the visit-only work lower
  bound would exceed the private allowance, or the fixture would exceed
  32,768 rule applications or 1,024 rows. Record each stop, including
  the prospective size and reason. At 64 names even the visit charges
  alone for path and cycle exceed two billion. Dense 64 exceeds source
  entries. Chain 1,024 exceeds rule fields. No assumption of completion
  at the preceding size. Stop on inability to check or export. Retain
  operational failures separately. No retries to select a better time.
- Expect every ordered pair in catalog order. Path support is exactly
  i < j. Nonempty cycle and dense reachability include all pairs.
  Expect one supported chain row and one open row when broken. Use
  separate shortest-path and proof calculations. Check every binding,
  application, round, ID, alternative, parent, group, source, request
  and byte. Compute exact work after initial indexing independently.
  Count physical operations in a separate instrumented build. Compare
  row, proof and wire growth. Check completion at ±1, wrong requests,
  old allowances and recovery. Mutate plausible parents, alternative
  reasons, ordering and work to challenge the checker.
- Use three rotated fresh processes per build and case with compilation,
  solve, check, export and expected-request replay measured separately.
  Keep the first-call stages and total, CPU, allocation, collections,
  live words, peak RSS, work and exact record sizes. Cross-check graph
  answers with the original live SQLite projection. No like-for-like
  evidence or speed claim from that projection. Expect work to dominate
  sparse admission, alternate reasons to dominate dense output and the
  one-object chain to retain exhaustive scans.

Use 600 s per build, 12 s and 768 MiB address space per native or SQLite
measurement child, and 900 s each after setup for rule comparisons,
capacity, rotating grid and grouped comparison. Bound fixture construction
and the external checker by the explicit shape limits above. Keep
incomplete records. The long repository regression gates are separate.
Do not run timed comparison series concurrently with other trials.
