# Step 43.6 · Pruning the optional cancellation search

Register against Step 39.1 and `391fa9e5616c7b8ff46da81ec7c8cd1a38eed1b7`
before building or timing a candidate. Follow the [matrix](README.md).
No random draws in the comparison. Use locked Linux release copies,
the original [client](profiles_probe.ml), and two further disposable
observers. Preserve all earlier recordings and the release tree.

## Hypothesis

[43.4](profiles.md) found that optional display took almost all the
CPU on chain-16. After the last occurrence of a term, a nonzero
coefficient cannot be repaired. Try omitting only such subtrees.
Count exactly the visits that the original depth-first traversal
would spend, including its stop **before** testing node 500,000.
Use saturated sizes, retaining the single shared budget across
particulars and wild readings. Preserve the first assignment of
multiplicities 0 through 3. Expect fewer executed calls and lower
time and allocation at 8, 16 and 32 links. Expect possible losses
on small inputs and early hits. Expect a changed compiler stamp,
rejection of the original approval and hence no integration.

## Correctness

* Test original, parent, candidate and both observers against the
  frozen 53 records and process controls. Check the inferred Decide
  interface. Run the maintained decision, safety, runtime and
  evidence checks on parent and candidate.
* Require matching legacy results, point and clash order, request,
  proof bytes, export, cross-replay and rejection of changed requests.
  Match all five 43.4 chains, including charges. Check distinct and
  repeated paths, disconnected terms, multiple particulars, repeated
  uses, wild readings at 1, 8 and 9 subjects and an invalid argument.
  Expect the later of two independent paths, the last duplicate of
  each repeated edge and a double use for +S+S with -S+T and -T-T.
  For ±Ada*+T and -S+Ada* the minus reading is required to close
  +S-T. With nine identical wild subjects expect all plus and
  no display. Verify damaged evidence, changed premises, work one
  below, at and above the required amount, and recovery.
* Compare actual ordinary work streams on ask, check and replay
  and count physical calls, skipped visits up to the cap, readings,
  attempts and stops separately. No timings from observers. The
  verification of legacy results reruns the same algorithm. Add an
  independent Cartesian product check of direct searches on every
  ordered list up to length four from a fixed six-proposition
  alphabet including repeated keys, a wild name and both signs.
  Use caps 1, 2, 5, 6, 21, 22 and 500,000 in the observers only.
  Require agreement on first display and logical node count.
* Test the real cutoff without changing the budget. Use -S+Ada*,
  ±Ada*+T, four disconnected universals and p particulars, of which
  k are unrelated before +S-T. All others are +U-V. Include the
  last via denial of -U+V. The first reading fails on p+1 trees
  of size 1,365. The second fails on k trees of size 5,461 before
  the path (1,1,0,0,0,0) at 7+1,365+341. For (p,k) of (120,61),
  (116,62), (112,63), predict hits at 499,999, 500,000, 500,001.
  Only the first may be shown. Also try adjacent limits on the
  observers to expose the two withheld hits.

## Cost

Time each original chain and the repeated, wild-one, disconnected,
several-particular and invalid controls individually. Use batches
of 256 on short cases, 16 at eight links and two on the two longer
chains and the disconnected case. Record legacy ask, evidence check,
export and replay separately with a warm-up per operation. Record
wall, CPU, allocation, peak resident memory, process duration, proof
size and three separate warmed live-heap probes per build per case.
Use two opposite starting orders of nine alternating fresh-process
pairs each for both calibration (39.1 versus parent) and trial
(parent versus candidate). Keep each case, metric and order separate.

Require gains in both wall time and allocation for ask, check and
replay on **each** of chains 8, 16 and 32. Use the original
`ground_report.decision` rule. Require at least eight improving
pairs per order and paired medians beating the larger of 5% and
the eighth absolute relative deviation of either calibration order.
Noise over 10% is inconclusive. Flag adverse medians beyond that
margin anywhere and reject any material regression, changed result,
budget, proof or identity. If primary calibration fails, run one
confirmation across **all three targets** with batches of 64, 6
and 6. No further retries or pooling. Keep negative results.
Limit each child to 12 s and 768 MiB, each build to 600 s and each
recording to 900 s. Keep incomplete runs separate.
