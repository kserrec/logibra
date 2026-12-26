# Step 43.11 · Cumulative Phase 43 review

[Protocol](phase43-protocol.md) · [Long checks](phase43-gates.md)
· [Reconfirmation](phase43-recheck.md) · [Collector](phase43_review.py)
· [Reader](phase43_report.py) · [Log](../../LOG.md#step-4311)

**Keep the release solver.** Eight private prototypes saved allocation
on specific requests. None met the strict integration requirements.
The [source checks](phase43_builds.py) compared all ten Phase 43
commits in order against Step 39.1, including release inputs, the
frozen JavaScript reference, oracle and differential sources.
Every comparison matched. The integrated solver therefore gained
no new speed or capacity from Phase 43.

## Where the time and memory went

[43.1](regions.md) found two different costs in exact counting. For
an open question with 13 credentials, building the region matrix
accounted for 99.73% of profiled CPU. For the tight six-credential
question it accounted for 0.54%. The solver has to prove the bound
in the second case. [43.4](profiles.md) found six other costs on
18 individual cases. Steps 43.5–10 each followed one of those leads.

These examples illustrate the scope of each result. Each row uses
one case from the original study, selected retrospectively. Savings
are paired median reductions in bytes allocated per checked ask
in the repeat. Noise is the same-code control deviation for elapsed
ask time in the first and repeat series. Above 10%, the registered
rule calls that comparison inconclusive. Follow each link for the
full grid, including controls, verification, evidence costs and
the decisions for other metrics. Cases differ in scale and purpose.

| Trial | Example | Allocation saved | Initial noise | Repeat noise | Limitation |
|---|---|---:|---:|---:|---|
| [43.2 Lazy columns](lazy.md) | width-13 | 97.73% | 8.06% | 10.76% | A single early witness suffices here. Checking and replay regressed on the tight six case in the repeat. |
| [43.3 Successors](states.md) | tight-width-6 | 59.29% | 16.99% | 14.91% | Reuses lookups on the same frontier. Keeps an extra table and reaches the same states. |
| [43.5 Finite ranks](ranks.md) | finite-3 | 63.72% | 16.47% | 15.21% | Fewer temporary structures. The interpretation cap and worst-case visit count remain. |
| [43.6 Cancellation](cancel.md) | chain-16 | 99.88% | 15.97% | 16.24% | Optional proof display still stops at the same cap. One-link and repeated inputs allocated more. |
| [43.7 Saturation](pairs.md) | abstain-8 | 38.92% | 27.33% | 15.22% | Still visits every pair. Process time crossed the adverse threshold at two distractions. |
| [43.8 Count transitions](transitions.md) | general-32 | 5.37% | 22.84% | 13.16% | Smaller controls allocated more. Replay slowed in the repeat. |
| [43.9 Occurrences](flags.md) | copies-8 | 9.29% | 25.31% | 25.95% | Serialized replay saved only 1.63%. |
| [43.10 Synthetic pairs](triples.md) | transfer-E-24 | 73.75% | 26.26% | 20.56% | Putting the supporting premises first cut the initial saving to 0.43%. |

Every private compiler changed the example project's fingerprint
and rejected the old approval. Both strict releases kept
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`.
To consider any prototype for integration, the project would have
to permit accurate compiler-specific identities while preserving
the encoding and rejection of stale approvals. That decision alone
would leave timing and adverse cases unresolved. No allowance
changed. The separate wider experiment in 43.2 remains private.

## What the releases reproduced

[Raw comparison](phase43/review.jsonl) · [Earlier review](profiles/review.jsonl)

The integrated parent `2071ef3e46422fec601557df37210891c905f988` and
[39.1](README.md) passed the process controls and 53 frozen
records each. Their new clients run outside the package. The review
has 1,108 rows. A row can cover a batch. Several cases deliberately
appear again under different controls.

* Matched all 787 earlier rows, including the earlier 24 credentials,
  signed and support controls, session histories, project checks,
  numerical cases and budget boundaries. The prior suffix result
  was revalidated from its archive.
* Matched 317 named jobs covering 241 distinct inputs. These include
  102 profile jobs, 12 rank and tour cases, 17 cancellation cases,
  42 saturation cases, 19 general counting cases, 31 relevance
  cases and 94 synthetic cases. The standalone human and record
  tour outputs match in one additional row. Tour sections supplied
  96 records from 52 operations and seven refusals. All 26 core
  conformance cases ran.
* The named jobs include 218 standalone records, 78 section or
  conformance checks, 13 resource refusals and eight excluded
  requests. The clients compared original bytes, crossed records
  and re-exported them. The 171 records in 43.5–10 also underwent
  the applicable controls, including 1,213 rejected serialized
  edits per build. A record's internal checks and matching an
  externally supplied request remain separate. The CLI cancellation
  edit checks use the embedded request.
* The last three rows compare direct cancellation displays at
  the public cap on 1,558 inputs, 47 restricted saturation boards
  with ordered lines and work, and 324 small counted relation
  verdicts with work. Observer-only details such as intermediate
  layers, alternative caps and internal debit streams come from
  earlier studies. The reader runs all ten original validators.
  Private profiles and earlier JavaScript timeouts stay on record.

## Two fresh sets

[Initial attempt](phase43/stopped.jsonl) · [Original set](phase43/holdout.jsonl)
· [Reconfirmation](phase43/recheck.jsonl) · [Generator](phase43_cases.py)

The first attempt stopped on question 42. The checker assumed that
proof parents used input positions. With an unrelated premise in
position two, the used premises at positions one and three became
proof lines one and two. Both builds had returned identical proof
bytes. We corrected the checker to verify source order, canonical
statements and the directed links between the renumbered lines.
The original predictions were frozen separately from the checker.
All 42 saved outputs matched the rerun byte for byte.

The two sets contain 144 distinct requests with no overlap with
the earlier numerical and named requests. Each set yielded
18 yes, 18 open, two no and two conflicting results, 16 valid
arguments, four complete irrelevant and four unresolved partial
relevance reports, four synthetic proofs and four underived goals.
The latter leave general consequence open. All predictions matched.
The records totalled 188,620 and 186,901 bytes respectively.

These are new inputs to existing families. Several vary names or
premise order within one logical pattern. To check the first witnesses
for each two-person visit case, the reader enumerates all 64
interpretations. It checks credential models and closures, enumerates
paths through repeated relevance premises and checks cancellation,
proof dependencies and synthetic roles. For general counts it checks
the expected verdict, supplied witness bounds and presence of closure
layers. Checking those layers in full relies on Logibra's replay,
which shares code with the producer. These checks cover the fixtures
and make no general proof of equivalence.

## Diagnostic observations

[Measurements](phase43/cost.jsonl) cover the first 72 questions.
The client warmed each case and ran one batch of four on each
build, alternating which build went first. Each entry below gives
the range of per-operation batch means across both builds.
The process times of 12.21–93.77 ms include startup and the
whole client run. Peak resident memory ranged from 7,184 to
9,408 KiB. The full collection took 5.78 s.

| Stage | Batches | Elapsed ms | CPU ms | Bytes allocated |
|---|---:|---:|---:|---:|
| Ask | 144 | 0.016–5.416 | 0.021–5.271 | 13,512–780,912 |
| Verify numerical result | 48 | 0.011–2.463 | 0.011–2.429 | 13,184–390,992 |
| Check | 144 | 0.020–2.493 | 0.020–2.469 | 21,576–430,736 |
| Export | 144 | 0.007–0.166 | 0.007–0.166 | 7,480–39,744 |
| Replay | 144 | 0.044–4.202 | 0.044–4.155 | 50,104–660,416 |

Allocation matched exactly by case and stage. Evidence ranged from
1,003 to 8,740 bytes. Reported work ranged from 2,873 to 607,234
for credentials, 1,733 to 268,202 for their verification, 4,003 to
18,955 for relevance and 12,272 to 119,195 for synthetic queries.
Work units belong to each procedure. Other responses here do not
expose that counter. Single batches give no speed decision.

For the 96 non-credential observations a separate client measured
live words after full collections before, during and after holding
the result. The middle readings increased by 116–1,266 words and
matched between builds by case. All final readings returned to
baseline. The timed client's `live_words` is a separate snapshot.
For credentials the 48 readings of 14,936–17,745 live words are
post-collection totals with the result held. They cannot tell us
how much remained after release.

## Release checks and limits

[Recorded checks](phase43/gates.json) include the completed output,
durations and hashes of the original logs, including progress updates
in those hashes. The full Dune suite passed with 102 summaries.
The seven oracle groups passed at 20,000 iterations each. Categorical
checks covered size four for every case and the full bound for
19,044. Of 3,912 indirect refutations, 3,670 were checked exhaustively
through size three and 242 by sampling. All 3,642 two-object
refutations were checked exhaustively through size two. Neither
group had a refusal. The oracle also checked 85,731 rule steps,
1,805 relational proofs, 21,127 passive equivalences with 8,832
guarded off and 20,000 statement-model equivalences.

The differential run passed 18 groups with 884,000 generated cases.
The corpus had 2,374 checks on 604 distinct strings with zero
disagreements. Existing exceptions apply. For example, the program
parser skipped 45 quoted-comment sources. Rendering exempted eight
corpus comparisons and counts random exemptions separately. The
log retains known differences and normalizations, including 63,087
numerical abstentions. Passing these checks does not establish
byte identity with JavaScript on arbitrary input.

A second pair of clean builds reproduced all 1,108 rows and both
72-question sets byte for byte, excluding headers and completion
times. No private change qualifies for integration. Keep the limits,
identity and implementation in place. The next planned investigation
is source traversal in Step 44.1.

## Reproduce locally

From a trusted checkout, run the offline tests and print the
machine-readable decisions, process controls and case observations.
Checksums bind the saved recordings and the deterministic results.
A digest identifies recorded bytes. It does not authenticate who
made the measurement or prove an unseen binary was built correctly.

```sh
python3 -IB bench/performance/test_phase43_review.py
python3 -IB bench/performance/phase43_report.py bench/performance/phase43
```

For a fresh run use the [locked Linux setup](README.md), Node and
full Git history through `2071ef3e46422fec601557df37210891c905f988`.
Use new destination directories. The [gate runner](phase43_gates.py)
exports the committed parent twice and runs the suite and both
long checks. Wait for it to finish before collecting measurements.
The collector makes separate clean 39.1 and parent builds. To test
deterministic reproduction again, rerun the collector in another
new directory and compare the interior rows of the three correctness
recordings. Timing, machine-specific build hashes and load can differ.

```sh
opam exec -- python3 -IB bench/performance/phase43_gates.py /tmp/logibra-43-gates
opam exec -- python3 -IB bench/performance/phase43_review.py /tmp/logibra-43-review
```

The JSON summary identifies archived gates separately from fresh
comparisons. No additional dependencies or services. This review
is local. There was no publication, push or remote CI run.
