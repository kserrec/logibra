# Step 43.4 · Where the remaining procedures spend time

[Protocol](profiles-protocol.md) · [Preflight and display control](profiles-control.md)
· [Cases](profiles_cases.py) · [Observer](profiles_builds.py)
· [Raw profiles](profiles/profile.jsonl) · [Paired launches](profiles/cost.jsonl)
· [Reader](profiles_report.py) · [Log](../../LOG.md#step-434)

**Keep the release implementation.** Six procedures met the screen
on 18 individual cases. Start with the cost of building and checking
finite interpretations. Then investigate optional proof display and
forward chaining. The remaining three signals are smaller or more
sensitive to the workload. See [Steps 43.5–10](../../PLAN.md#phase-43--numerical-and-other-procedures).
These are experiments to run before Phase 44.

## Costs by operation

Each row shows one specified case. The two CPU columns are the parent
medians in milliseconds per primary call, in separate launch orders.
Allocation is MiB per call in the first order. The percentage is the
smallest share in three private profiles, for the indicated resource.
The operation counts come from a separate observer.

| Case | CPU 1 | CPU 2 | MiB | Procedure and minimum share | Observed operations |
|---|---:|---:|---:|---|---:|
| carrier-3 | 159.964 | 153.878 | 213.606 | Finite search and check, 99.97% CPU | 65,686 rank expansions |
| finite-3 | 22.528 | 20.851 | 26.178 | Finite search and check, 99.85% CPU | 9,238 rank expansions |
| chain-16 | 124.396 | 126.007 | 52.507 | Cancellation display, 99.94% CPU | 500,000 nodes |
| abstain-0 | 47.641 | 49.926 | 67.400 | Saturation, 99.91% CPU | 85,797 pairs |
| general-32 | 1.097 | 1.029 | 1.185 | Count expansion, 96.03% CPU | 2,282 child transitions |
| copies-8, partial | 3.857 | 3.473 | 1.690 | Proof replay, 53.04% allocation | 256 proofs |
| transfer-F-24 | 1.095 | 1.105 | 0.457 | Synthetic search, 88.91% CPU | 19,683 attempts |

A separate check can be as costly as the original call. The table
below gives parent medians for the first order. The client passes the
same evidence to each stage. Replay consumes the serialized record
and the expected request. These stages overlap in functionality.
Add only the calls an application actually makes.

| Case | Ask wall ms | Check CPU ms | Export CPU ms | Replay CPU ms | Record bytes |
|---|---:|---:|---:|---:|---:|
| carrier-3 | 159.934 | 84.114 | 0.016 | 83.004 | 1,957 |
| chain-16 | 124.587 | 123.385 | 0.003 | 123.979 | 512 |
| abstain-0 | 47.816 | 48.013 | 0.004 | 47.142 | 341 |
| general-32 | 1.139 | 0.454 | 0.018 | 0.506 | 2,671 |
| copies-8 | 3.845 | 4.885 | 1.451 | 8.852 | 118,903 |
| transfer-F-24 | 1.085 | 1.074 | 0.087 | 1.250 | 9,586 |

### Why these six

1. [Finite interpretations](../../lib/tfl/finite.ml) grow rapidly
   even on the question asking for the premise itself. With two
   classes and one binary relation the space has 2^(2n+n²) entries.
   At three people the search rebuilt 32,916 structures across three
   branches. The automatic check built another 32,770, all at previously
   seen ranks. In the first profile those two stages took 78.482 and
   74.790 ms. Total ordinary work was 6,399,127 units. The first series
   had a median process peak of 9,276 KiB despite 213.606 MiB of
   allocation per ask. Caching every structure could make peak memory
   worse. Try reducing temporary structure construction. Preserve
   independent replay and validate supplied structures in full.
2. [Cancellation display](../../lib/tfl/decide.ml) visited 117 nodes
   at length four, 29,133 at eight, and hit the 500,000 limit at 16
   and 32. The valid verdict survived both stops without a cancellation.
   On the first length-16 profile closure took 0.033 ms and display
   took 139.510 ms. Only 602 ordinary work units were debited overall.
   [Legacy verification](../../lib/tfl/evidence_check.ml) calls
   `Safe.check` again. Even a 512-byte record can repeat the full
   display search. Skipping impossible branches needs exact accounting
   for the display limit and first witness.
3. [Saturation](../../lib/tfl/derive.ml) made four passes on the bare
   relational miss, including 4,960 duplicate pushes. Adding eight
   irrelevant premises actually reduced pair attempts to 57,015.
   Bounded searches can reach different prefixes. The conformance
   ground-query case additionally checks completeness and totaled
   eight passes, 171,594 pairs and 12,878,144 units across calls.
   Its first median of 89.618 ms includes the complete assertion.
   Isolate unsuccessful rule applications before
   changing the order of any work.
4. [General counting](../../lib/tfl/counted_general.ml) expanded twice
   at both bounds 16 and 32. Doubling the bound raised child transitions
   from 650 to 2,282. Identical truth masks can conceal distinct residual
   counts. A valid optimization must keep the full termination test.
5. [Relevance](../../lib/tfl/relevance.ml) replayed each enumerated
   proof. At eight copies, 256 replays made 2,560 opposition tests.
   Allocation cleared the screen only on this partial case. The empty
   wrapper estimate reached 5.18% of allocation. CPU overhead reached
   19.89% at four copies and 14.36% at eight. Both fail the CPU rule.
   Use coarser spans before drawing a CPU conclusion.
6. [Synthetic transfer](../../lib/tfl/synthetic.ml) tried every ordered
   triple on a miss with 27 premises. A late success needed 18,198
   attempts and one additional replay. The repeated work is the major
   and minor pair across substitutions. The miss visits each full
   triple once. The success only just qualified at 1.011 and 1.026 ms.

Confidence is highest in the deterministic operation counts and
the large within-process shares on these inputs. Small costs near
the threshold may classify differently elsewhere. Same-code CPU noise
was 3.6% on chain-16, 21.5% on carrier-3 and 42.8% on transfer-F-24.
These measurements prioritize experiments. They demonstrate no speedup.

### What did not justify a separate rewrite

Both successful modal calls were below 0.027 ms in either order.
All completed generated binary decisions stayed below 0.302 ms.
The over-limit regrouping was different. It took 15,416 tableau
steps before refusing, with medians of 13.916 and 16.345 ms. Preserve
that diagnostic and work boundary as an adverse control. This refusal
does not establish the cost of a completed decision.

The mixed tour includes real costs outside the individual screen.
The organization section reached 41.883 ms in the first order.
It combines module loading, linked rules and evidence work.
The teachers section reached 135.639 ms with finite work dominant.
The relations section includes the expensive binary refusal.
Retain these for whole-application testing. None isolates a further
new procedure. The only completed individual CPU cases above the
floor without a qualifying attribution were the two relevance cases
with excessive observer overhead. The small conformance equivalence
and numerical controls and the successful modal and binary examples
provide no evidence here for additional rewrites.

## Which answers were checked

All four builds returned the same [102 results](profiles/check.jsonl).
A second set of four disposable builds reproduced them. Both strict
builds also matched on the human tour and its full record stream. The
22 sections produced 96 replayed records across 52 operations and
seven expected refusals. The 26 core cases ran the assertions from
[the conformance suite](../../test/test_conformance.ml), including
methods, proof shape and incomplete answers. A status of `checked`
means those assertions passed. The reader carries the original expected
result alongside that status.

Of 54 generated calls, 47 produced 318,104 bytes of canonical records
in total. Each build checked and replayed against the supplied request.
The three later builds consumed the original bytes, re-exported equal
bytes and rejected a substituted request. Equality of outputs also
ensures the original replayed exactly the bytes emitted by each later
build. All four use the same checker implementation. The
[separate Python controls](profiles_oracle.py) bind the original
request and evaluate selected consequences. They cover specific
witnesses and proof dependencies. They do not implement the entire
language or independently verify every proof.

* A finite model for the converse must include Ada visiting Ben.
  The opposing witness must omit Ben visiting Ada. The counted carrier
  needs an actual edge from A to B. For aligned unrestricted counts
  the witness must have enough children and the two layers must have
  exactly the reachable families of truth masks. With threshold one
  the premise and goal bits turn on together. With a higher threshold
  the goal bit can turn on first.
* A reader needs some book to read. The counterexample gives Ada a
  book distinct from herself. In the two-world example, the current
  world's M belongs to P. The same individual belongs to M in both
  worlds but lacks P in the second. Applying the local implication
  everywhere would incorrectly derive the conclusion.
* Copies of each of three links give two directions times the product
  of the copy counts. Four copies yielded all 128 proofs. With eight
  copies, the 256-proof ceiling left relevance unresolved. The
  one-proof example likewise leaves an unseen occurrence unknown.
  Check the flags of each path, including the conclusion, and the
  index of first use. The synthetic proof must name the actual major,
  minor and substitution premises. An unrelated target remains
  underived.
* Two finite size limits and the binary point limit produced resource
  refusals. Mixed verbs, mixed modal scope, a statement label in the
  relevance fragment and an explicit count outside the synthetic
  profile were rejected as outside the fragment. No refusal is a
  negative answer.

The [frozen JavaScript sweep](profiles/preflight.json) and recorded
comparison each returned 11 matching verdicts, one established
difference and two timeouts on 14 legacy requests. The first exploratory
call on chain 16 also timed out. On intersecting majorities a failed
sufficient numerical test is reported as invalid in JavaScript and
unknown in OCaml. The finite oracle excludes levels. For three chains
and the undistracted substitution it found no counterexample through
size two. On the first two relational abstentions it found one.
Each of the six model spaces fits the exhaustive ceiling at both
sizes. A bounded search cannot prove unrestricted validity.
The other requests would trigger sampling or use levels.

## Scope of the measurements

Use [the original thresholds](profiles-protocol.md#measurements-and-decisions).
The official baseline is Step 39.1. The immediate parent is Step 43.3.
Their release inputs match. The two series of nine pairs per case
measure same-code variation. Each launch starts a new native process,
warms once and times a fixed batch. A generated ask includes its own
automatic checks. The client times external check, export and replay
separately. Timings exclude client request construction, process start
and transport. Process wall time and peak resident memory include the
whole client. The original `live_words` fields sample the current
major heap via `Gc.stat` after timing. A full collection occurs before
each batch. Without a final collection the snapshot can count unreachable
objects and omit young objects. Use the separate full-collection
measurements below for retention.

The counting copy observes debits through `Derive.consume_work`,
including ordinary charges outside named spans. Display nodes have
their own allowance. The timed observer excludes event hooks. Each
profile attributes exclusive CPU and allocation during the primary
call only. A tour section also runs its checks and serialization.
The clock control uses 10,000 spans per trial. Retain the residual
for work outside named procedures, including parsing, setup, output
and instrumentation. An event count measures an executed operation.
A count of repeated ranks means the same index in the same interpretation
space, even when the acceptance test differs. Combining search and
verification in the report confers no permission to share trusted state.

### Follow-up measurements

Independent review identified the heap sampling limitation and a
combined observer slot for both calls to general count expansion.
The [supplement protocol](profiles-supplement.md) and
[640 additional observations](profiles/supplement.jsonl) address
both. The original recordings and the six priorities stand.

In 612 fresh processes the [supplemental client](profiles_supplement.py)
kept the prepared request live and forced full collections before
the call, with its result, and after releasing it. Both releases
showed the same deltas. Holding the three-person counted answer added
261 live words despite the large cumulative allocation during search.
Holding the eight-copy relevance answer added 28,522 words. The
post-release count returned to the warmed baseline in all 612 runs.
This observation covers a single additional call in each process.
It cannot establish long-running memory behavior. OCaml warning 5
on the ignored function value is expected here. The client deliberately
keeps the prepared closure reachable without invoking it again.

The other 28 observations split general count expansion across the
six successful questions and the mixed-verb refusal. The two fresh
observer builds reproduced the combined counts and work, with
distinct compiler identities and rejection of the original approval.
At bound 32 each expansion made 1,141 child transitions, charged
50,264 units and allocated 612,432 bytes. Median CPU across three
profiles was 0.502 ms for search expansion and 0.4845 ms for automatic
reconstruction. The refusal entered neither path. This isolates the
expansions inside the ask. The separate public evidence timings above
include additional work.

## Cumulative review

[Step 43.1](regions.md) separated the cost of building a matrix
for an early witness from the cost of closing a tight bound.
[Step 43.2](lazy.md) needed only two of 16,384 columns on one open
question. [Step 43.3](states.md) cut allocation by 59.3% on a
six-credential refutation without reducing the queue. Neither
prototype satisfied all timing and identity requirements. Keep both
private. Here the strict controls replayed all 53 frozen records.
Both observers changed the compiler fingerprint and rejected the old
project approval. Any future integration still needs an explicit
decision about accepting accurate compiler-specific IDs.

The [review recording](profiles/review.jsonl) compares the fixed
release and parent, including prior evidence and refusals. Its 763
historical rows comprise one summary of the 29 distinct grid and
signed cases plus the earlier session totals, 296 histories and 40
earlier holdout histories, 41 project and data cases, 58 numerical
questions, 257 signed patterns, 51 region allowances, 18 state
allowances and one group of four finite controls. Large responses are
bound by digests to the earlier recordings. The prior private capacity
experiment remains separate.

The [new holdout](profiles_cases.py) uses seed 8042331637391534964.
If at most three applicants miss one credential and at most two
miss a second, at most five miss either one. Distinct applicants can
realize all five exceptions. A limit of four then fails on that
population and succeeds on a population without exceptions. Varying
labels, order, widths and caps produced 12 entailed bounds and 12 open
queries, with no work refusals. The [independent checker](regions_oracle.py)
recomputed the column choices and closure conditions and evaluated the
models. These are variations of one construction. They give no evidence
of general customer demand.

The [long checks](profiles/gates.json) passed on clean parent exports.
All seven oracle groups reported zero failures. Of 3,912 indirect
refutations, 3,670 were exhaustive through size three and 242 sampled.
All 3,642 two-object refutations were exhaustive through size two.
The differential run passed 18 groups under the existing exceptions,
including numerical normalization and rendering exclusions. It checked
2,374 corpus comparisons without disagreement. That run has a different
scope from the individual JavaScript requests above.

## Reproduction

Use a checkout with the full history, Linux, the locked OCaml switch,
Python 3.12 and Node 22. The first two commands work offline from a
source export. The next two create a new recording and its supplement
in a fresh destination, then the last command validates both. Keep
other CPU-heavy work separate. Temporary build paths can appear in
the executables, so each run records its own binary hashes.

```sh
python3 -IB bench/performance/test_profiles.py
python3 -IB bench/performance/profiles_report.py bench/performance/profiles
opam exec -- python3 -IB bench/performance/profiles_trial.py /tmp/logibra-43-profiles
opam exec -- python3 -IB bench/performance/profiles_supplement.py /tmp/logibra-43-profiles
python3 -IB bench/performance/profiles_report.py /tmp/logibra-43-profiles
```

The [suite and long checks](profiles-gates.md) run separately. Reproduce
them on the stated parent, keeping the same seeds and the existing
comparison exceptions.

```sh
timeout 3600 opam exec -- dune runtest --root . -j 1 --force
opam exec -- dune build --root . -j 3 test/test_oracle.exe test/test_differential.exe
timeout 7200 _build/default/test/test_oracle.exe -n 20000
timeout 7200 _build/default/test/test_differential.exe -mass -seed 430434
```
