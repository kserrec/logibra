# Step 43.10 · Rejecting synthetic premise pairs

[Protocol](triples-protocol.md) · [Collector](triples_trial.py)
· [Reader](triples_report.py) · [Log](../../LOG.md#step-4310)

**Keep the release solver.** The private prototype avoided over
96% of attempts on the two late transfers with 24 distractions.
On the repeat, finding the proof allocated 73.75% less and checking
it allocated 63.27% less. Serialized replay saved 40.95%. The miss
saved even more. With the same number of distractions after the
proof, finding it saved only 0.43%. The location of the useful
premises matters.

All measured pairs favored the prototype for the primary wall times.
Control noise exceeded the registered ceiling twice. The compiler
fingerprint change independently blocks strict integration.

## What changed in the experiment

For a relational goal, [the search](../../lib/tfl/synthetic.ml)
tries a major premise, a minor premise and a substitution rule in
source order. At the start of each attempt it pays the same sum
for the major, minor and goal. It then checks the first two
occurrences, signs, subjects, linking class and subject counts.
None of these tests reads the substitution. When one fails, the
other substitutions for this pair cannot reach modal alignment,
the rule payment or proof construction.

[The private build](triples_builds.py) extracts that condition
verbatim. [The loop](triples_guard.ml) pays for the first slot,
then handles a rejected pair with `k` remaining substitutions at
cost `c` each. For positive `k`, the test `c <= remaining / k`
guarantees the product fits before computing it. If it fails, the
ordinary loop reaches the same first unpaid attempt. An empty tail
costs nothing. Compatible pairs still try the first rule and then
the tail in order, including any failed world or quantity checks.
Class goals and direct proof replay use single instantiations.

This can reduce the search to a quadratic number of pair checks
when almost all pairs fail early. A large set of compatible pairs
can still require cubic work. The logical budget still charges all
slots. The experiment buys no additional search capacity.

## Correctness

The [94 requests](triples_cases.py) include all nine historical
synthetic cases from [43.4](profiles.md). On all eight profiles,
the [checks](triples_oracle.py) predict the first roles by source
position for six permutations, plus duplicate occurrences and
a wrong object. Additional controls separate a repeated goal
from an unused premise, two identical occurrences from one
occurrence asked to fill two roles, and a common possible world
from an actual-world substitution. Changing two counts to keep
the overall balance still fails the separate subject and object
requirements. A miss means no proof of the admitted forms.
General consequence stays open.

[The observers](triples_trace.ml) logged the roles, initial
rejections, payments, balances before payment and replay entry.
For every record, ask, evidence check and serialized replay had to
emit the same sequence within each build. [The comparison](triples_trace.py)
expanded every combined payment and required byte equality with
the parent stream, including the first failing attempt. The
[recording](triples/check.jsonl) keeps summaries and digests.
Rebuild to regenerate the full streams.

On three requests we set five additional limits each, at and just
after the first payment and immediately below, at and above the
end of the first rejected pair. The last two permit the combined
payment and then stop on the next pair. At the public ceiling, a
64-premise late proof attempt stopped on major 9, minor 57, rule 9
in both builds. A 64-premise early proof succeeded. The 65-premise
request and excluded numerical syntax have separate refusals.

### Search and evidence

Slots count attempted triples in the original search. Visited counts
the remaining individual attempts. A successful proof also gets
one direct replay, included in work and excluded from both counts.
E uses the available inclusion into E. F asks for an unavailable
inclusion into F. Suffixes count distracting premises. The stopped
case includes a partial pair that could not use a combined debit.

| Case | Slots | Rejected pairs | Skipped | Visited | Work | Record B |
|---|---:|---:|---:|---:|---:|---:|
| transfer-E-0 | 6 | 1 | 2 | 4 | 2,806 | 2,969 |
| transfer-F-0 | 27 | 8 | 16 | 11 | 7,024 | 1,893 |
| transfer-E-4 | 238 | 33 | 198 | 40 | 54,678 | 4,230 |
| transfer-F-4 | 343 | 48 | 288 | 55 | 76,936 | 3,154 |
| transfer-E-12 | 2,910 | 193 | 2,702 | 208 | 641,706 | 6,794 |
| transfer-F-12 | 3,375 | 224 | 3,136 | 239 | 741,444 | 5,697 |
| transfer-E-24 | 18,198 | 673 | 17,498 | 700 | 4,017,186 | 10,683 |
| transfer-F-24 | 19,683 | 728 | 18,928 | 755 | 4,337,556 | 9,586 |
| early | 30 | 1 | 26 | 4 | 14,054 | 10,660 |
| work-stop | 36,361 | 569 | 35,784 | 577 | 8,000,000 | — |

All five builds agreed on 67 proofs, 24 misses, one excluded
request and two resource refusals. All 91 successful responses
matched byte for byte through export and replay. The observers
also rejected 1,730 single-proof changes and 712 altered serialized
reports each. These include removed dependencies, altered roles,
counts, worlds, flags and claimed outcomes where applicable.

## Measurements

The archive marks every modified solver export as
`instrumented=true`, including the candidate (`guard`). Only
`before` and `after` contain tracing code. The timing and retention
series used `original` (39.1), `reviewed` (parent) and `guard`.

[Initial series](triples/cost.jsonl), 864 launches. Median wall
milliseconds per call by launch order on this Intel Core i5-8350U.
Noise comes from the same-code 39.1 versus parent comparison.
Decisions use paired ratios, so dividing the displayed medians
can give a different estimate.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| transfer-E-24 | ask | 1.2935 | 0.2067 | 1.1797 | 0.1953 | 26.26% | inconclusive |
| transfer-E-24 | check | 1.1602 | 0.2562 | 1.1534 | 0.2653 | 16.44% | inconclusive |
| transfer-E-24 | replay | 1.4243 | 0.5789 | 1.4458 | 0.5753 | 41.58% | inconclusive |
| transfer-F-24 | ask | 1.5433 | 0.1887 | 1.4087 | 0.1886 | 24.38% | inconclusive |
| transfer-F-24 | check | 1.3760 | 0.2501 | 1.4281 | 0.2551 | 26.10% | inconclusive |
| transfer-F-24 | replay | 1.6097 | 0.5115 | 1.6168 | 0.5722 | 41.41% | inconclusive |

[Repeat](triples/repeat.jsonl), 144 launches. Batching 32 calls
instead of eight left all primary wall measurements above the
10% noise limit. Every one of the 36 trial pairs per primary
metric across the two series favored the prototype. All six
allocation comparisons passed in both series.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| transfer-E-24 | ask | 1.2580 | 0.2106 | 1.2714 | 0.2216 | 20.56% | inconclusive |
| transfer-E-24 | check | 1.2969 | 0.2859 | 1.2095 | 0.2422 | 21.70% | inconclusive |
| transfer-E-24 | replay | 1.6633 | 0.6094 | 1.5854 | 0.5485 | 22.18% | inconclusive |
| transfer-F-24 | ask | 1.1859 | 0.1920 | 1.2062 | 0.1838 | 22.23% | inconclusive |
| transfer-F-24 | check | 1.1667 | 0.2263 | 1.2173 | 0.2060 | 19.76% | inconclusive |
| transfer-F-24 | replay | 1.4838 | 0.4642 | 1.5165 | 0.4467 | 12.94% | inconclusive |

Repeat CPU and allocation medians per call, first launch order.
The saved bytes are the same across search, report checking
and serialized replay for each case. Export still writes the
same record. It does no search.

| Case | Operation | Parent CPU ms | Candidate CPU ms | Parent allocated B | Candidate allocated B |
|---|---:|---:|---:|---:|---:|
| transfer-E-24 | ask | 1.2343 | 0.2117 | 458,580 | 120,380 |
| transfer-E-24 | check | 1.2607 | 0.2729 | 534,500 | 196,300 |
| transfer-E-24 | export | 0.0860 | 0.0912 | 85,028 | 85,028 |
| transfer-E-24 | replay | 1.6607 | 0.6067 | 825,876 | 487,676 |
| transfer-F-24 | ask | 1.1612 | 0.1942 | 478,980 | 113,540 |
| transfer-F-24 | check | 1.1616 | 0.2239 | 552,084 | 186,644 |
| transfer-F-24 | export | 0.0754 | 0.0834 | 80,020 | 80,020 |
| transfer-F-24 | replay | 1.4624 | 0.4560 | 783,260 | 417,820 |

Initial paired median percentage changes in elapsed search time
and allocated bytes. Negative values mean less time or allocation.
The two launch orders agree on the allocation ratios.

| Case | Result | Ask wall 1 | Ask wall 2 | Ask B | Check B | Export B | Replay B |
|---|---:|---:|---:|---:|---:|---:|---:|
| transfer-E-0 | derived | -2.20% | +11.68% | -0.36% | -0.21% | +0.00% | -0.06% |
| transfer-F-0 | not derived | -22.28% | -6.33% | -3.96% | -2.29% | +0.00% | -1.01% |
| transfer-E-4 | derived | -16.89% | -16.08% | -12.73% | -7.95% | +0.00% | -2.79% |
| transfer-F-4 | not derived | -22.50% | -6.05% | -19.19% | -12.27% | +0.00% | -5.82% |
| transfer-E-12 | derived | -65.21% | -67.51% | -45.23% | -33.35% | +0.00% | -15.81% |
| transfer-F-12 | not derived | -74.53% | -70.02% | -50.84% | -38.36% | +0.00% | -21.70% |
| transfer-E-24 | derived | -84.94% | -83.38% | -73.75% | -63.27% | +0.00% | -40.95% |
| transfer-F-24 | not derived | -88.12% | -87.00% | -76.29% | -66.19% | +0.00% | -46.66% |
| quantity | outside_fragment | -16.20% | +12.04% | +0.00% | — | — | — |
| roles-7-123 | derived | -10.65% | +13.37% | -0.28% | -0.18% | +0.00% | -0.05% |
| class | derived | +2.19% | -20.10% | +0.12% | +0.06% | +0.00% | +0.02% |
| early | derived | -18.95% | -6.94% | -0.43% | -0.25% | +0.00% | -0.10% |

The class control spent 16 more bytes per ask. Both orders showed
slower checking on the early proof (+12.10%, +5.91%) and slower
export on the class case and the two smallest misses. The latter
included +20.27% and +14.24% on F with four distractions. Noise
made these comparisons inconclusive. Neither series triggered an
`investigate` decision. That leaves small regressions possible.

The pre-collection heap snapshot was 7.05% larger on E with 12
distractions. [Separate retention probes](triples/live.jsonl)
matched across all three uninstrumented builds and three samples
per case after full collections. With 24 distractions the late
proof held 1,259 additional words and the miss 1,133. All released
deltas returned to zero. Repeat median peak resident memory across
the two targets and both orders ranged from 9,816 to 9,920 KiB
on the parent and 9,900 to 9,916 KiB on the candidate.

## Trust and reproduction

Each build passed the process controls and 53 frozen records.
The public synthetic interface matched. Parent and candidate each
passed 19 native synthetic and 79 evidence tests. This checks a
finite sample and source-derived expectations. Direct proof replay
uses the same instantiation rules as search, and report checking
reruns the search. [The separate controls](triples_checks.ml)
also bind replay to the expected request, reject changed premises,
goal and profile, exercise adjacent work limits and test recovery.

The example project fingerprint changed from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:05f585add5a63c3afcbb506339963d90d03cdef1a0042d3afa32f5c7a2d66b1e`.
Each build rejected the other's approval with `different_build`.
Integration would require a decision allowing accurate compiler-specific
identities while preserving encoding and rejection of stale approvals.
All prototype edits stay in temporary exports.

Run the [offline checks](test_triples.py) and print the machine-readable
report from the repository root. The reader checks source, request,
result and executable identities, schedules and archived digests.
These checks assume a trusted checkout.

```sh
python3 -IB bench/performance/test_triples.py
python3 -IB bench/performance/triples_report.py bench/performance/triples
```

For fresh measurements use the [locked Linux setup](README.md)
and Git history containing 39.1 and
`f749f57a3e88ee4a432a1f8843b366b83fd16253`. The collector
creates a new directory and builds five exports. Load and timings
will vary. It applies the registered repeat rule automatically.

```sh
opam exec -- python3 -IB bench/performance/triples_trial.py /tmp/logibra-43-triples
```
