# Step 43.1 · What makes exact counts expensive?

[Protocol](regions-protocol.md) · [Cases](regions_cases.py)
· [Independent checks](regions_oracle.py) · [Builds](regions_builds.py)
· [Client](regions_probe.ml) · [Collection](regions_trial.py)
· [Report](regions_report.py) · [Work log](../../LOG.md#step-431)

**Start Step 43.2 with the cost of building the region matrix.**
On one 13-credential question the solver built 16,384 columns before
it found a model on the second attempt. Matrix generation took 99.73%
of profiled CPU. On a different question about six credentials, it
took just 0.54%. Search and proof checking together took almost all
the time. Both measurements come from the same exact procedure.

This is a profile of the existing release. No change to the algorithm
or any allowance has been made. The two [instrumented builds](regions_meter.ml)
have distinct compiler fingerprints and reject the original project
approval. They are private measurement tools.

## Two questions about the same applicants

Each credential has at most one exception. A region describes everyone
with a particular combination of memberships, including whether they
are applicants. For n credentials that gives 2^(n+1) possible regions.

**Could anyone be missing something?** Ask whether at most zero
applicants lack at least one credential. The empty population meets
that bound. A single applicant missing every credential meets all
the premises and violates the bound. The answer is **open**.

The [decision procedure](../../lib/tfl/counting_decision.ml) accepts
the empty model immediately for the premises and for the question.
For the denial it generates the entire matrix before the
[single-region search](../../lib/tfl/region_automaton.ml). This search
tries the all-false pattern first and Applicant alone second. It never
reaches column reduction or general search on the completed width grid.

| Credentials | Columns reserved | Completed | Charged units | Answer | Ask ms, two orders |
|---:|---:|---:|---:|---|---:|
| 1 | 4 | 4 | 1,100 | open | 0.006 / 0.006 |
| 8 | 512 | 512 | 104,431 | open | 0.523 / 0.523 |
| 10 | 2,048 | 2,048 | 488,309 | open | 2.220 / 2.283 |
| 12 | 8,192 | 8,192 | 2,276,641 | open | 11.005 / 11.341 |
| 13 | 16,384 | 16,384 | 4,884,215 | open | 22.856 / 23.536 |
| 14 | 32,768 | 22,885 | 8,000,000 | work limit | 34.141 / 36.168 |
| 15 | 65,536 | 11,468 | 8,000,000 | work limit | 18.702 / 19.225 |
| 16 | 0 | 0 | 6,407 | matrix limit | 0.045 / 0.045 |
| 32 | 0 | 0 | 12,695 | matrix limit | 0.087 / 0.095 |

Charges on refused calls come from the observer's budget balance.
A failed debit sets the balance to zero. At 14 and 15 the next column
started but did not finish. The larger initial reservation at 15 left
less work to spend on individual coefficients. At 16 the reservation
alone would cost 131,072 × 80 = 10,485,760 units, over the 8,000,000
ceiling. The short time measures early refusal. No evidence was issued.

**Could more than n people be missing something?** Now ask if at most
n applicants lack one or more credentials. The sum of the individual
exception counts bounds their union, even when they overlap. A separate
applicant missing each credential attains n. The answer should be
**yes**, which requires ruling out the denial.

| Credentials | Retained columns | Digit sums | States found | Successors formed | Checked successors | Work | Answer |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1 | 2 | 3 | 6 | 6 | 1,726 | yes |
| 2 | 2 | 4 | 9 | 36 | 36 | 5,542 | yes |
| 3 | 3 | 8 | 18 | 144 | 144 | 18,416 | yes |
| 4 | 4 | 16 | 46 | 736 | 736 | 92,699 | yes |
| 5 | 5 | 32 | 99 | 3,168 | 3,168 | 461,898 | yes |
| 6 | 6 | 64 | 244 | 15,616 | 15,616 | 2,727,906 | yes |
| 8 | 8 | 256 | 811 | 59,977 | 0 | 8,000,000 | work limit |

A state lists the remaining bounds after reading some binary digits
of each population count. At six, 15,373 successor insertions found
an existing state. The solver already visits each distinct state once
per search. The checker must independently cover every successor of
every listed state. At eight the search stopped while processing the
235th state. The partial traversal establishes no verdict.

## Numerical size and repeated constraints

For the [original scale sweep](../compare/scale.md), at most 2n
applicants lack badges and at most 3n lack diplomas. At most 4n lack
one or both stays open. Increasing n from 1 to 256 kept eight masks,
two retained columns and four digit sums. Reconstruction grew from two
to ten bit steps. States increased from 7 to 48, work from 3,231 to
9,783 units and the record from 1,375 to 1,393 bytes. Asking instead
for the sharp 5n bound required 12 to 52 states in the corresponding
closures and 6,673 to 21,094 work units.

Repeating the original pair of premises 128 times at the sharp bound
of five kept the same 12 states and 48 transitions. Each state grew
from 3 to 257 integers. The premises also retain distinct source
occurrences. Work rose from 6,673 to 434,663 and the record grew from
1,402 to 81,816 bytes. Comparing just the number of states would
miss both costs.

With 10¹² A, one B and no overlap, some B must be outside A. The
largest observed magnitude needed 40 bits. Reconstructing two
witnesses took 80 bit steps in total and only 1.36% of profiled CPU.
Search took 84.59%. The separate count above the admitted maximum
was refused, as was a singular term outside the grammar for classes.
These failures have different causes.

## Where the time goes

Percentages are medians of three fresh [CPU profiles](regions/profile.jsonl).
They can differ slightly from 100% in total. The search column excludes
reduction, digit generation and reconstruction. Checking includes its
own matrix and digit rebuilds. Other includes input preparation,
answer assembly and instrumentation outside the named stages.

| Case | Matrix | Single | Reduce | Digits | Search | Reconstruct | Model | Check | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Width 8 | 93.82 | 0.35 | 0 | 0 | 0 | 0 | 0.19 | 0.80 | 4.88 |
| Width 13 | 99.73 | 0.01 | 0 | 0 | 0 | 0 | 0.01 | 0.03 | 0.22 |
| Tight width 6 | 0.54 | 0.11 | 0.36 | 0.22 | 50.94 | 0 | 0 | 47.44 | 0.31 |
| Tight width 8, stopped | 1.28 | 0.20 | 0.77 | 0.44 | 97.17 | 0 | 0 | 0 | 0.14 |
| Repeat 128 | 7.66 | 1.11 | 1.76 | 0.86 | 12.29 | 0 | 0 | 28.86 | 47.41 |
| Disjoint 10¹² and 1 | 0.59 | 0.87 | 0.38 | 0.44 | 84.59 | 1.36 | 0.16 | 9.32 | 2.24 |

At width 13 the matrix share ranged from 99.72% to 99.73% and
consumed 4,877,812 work units. At tight width 6 search ranged from
50.78% to 51.28% and checking from 47.21% to 47.64%. Only search
crosses the registered half-CPU threshold here. On the stopped
tight width 8 search the range was 96.87% to 97.21%.

The [strict timings](regions/cost.jsonl) use separate, uninstrumented
processes. Ask includes automatic checking. Verify checks the typed
certificate against the input. Check also prepares a record for
export. Replay decodes and checks serialized evidence against the
supplied request. Each is timed separately. The table uses the first
series of nine parent medians in milliseconds, bytes and KiB.

| Case | Ask | Verify | Check | Export | Replay | Ask allocated | Peak KiB | Certificate / record bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Width 13 | 22.856 | 0.036 | 0.068 | 0.026 | 0.113 | 3,472,752 | 13,100 | 3,324 / 4,441 |
| Tight width 6 | 13.419 | 6.194 | 6.260 | 0.214 | 6.373 | 2,645,984 | 9,552 | 6,472 / 7,128 |
| Repeat 128 | 1.824 | 1.213 | 2.061 | 0.849 | 3.232 | 1,216,016 | 10,764 | 64,640 / 81,816 |
| Disjoint 10¹² and 1 | 1.547 | 0.134 | 0.218 | 0.094 | 0.293 | 754,256 | 9,484 | 3,927 / 4,310 |

Peak covers the process through all timed batches. With one answer
held after collection the same four processes had median live heaps
of 15,524, 20,980, 38,417 and 17,257 words, including the driver.
Certificate size counts the compact JSON object inside the tagged
evidence. Integer widths describe the largest measured absolute
bound, coefficient, digit sum, transition numerator, state coordinate
or reconstructed region size. They exclude work counters, mask IDs
and source positions.

The [empty stage control](regions-clock.md) measured a median
2.295 µs extra CPU per wrapper, range 2.144–3.098 µs. Of that,
1.074 µs was inside the interval. The wrapper allocated 392 extra
bytes. Nothing was subtracted. Tiny shares and the residual cannot
identify small hotspots reliably. In the strict controls, 42 of 50
ask wall-time calibrations exceeded 10% noise. The numbers describe
this Linux i5-8350U host with OCaml 4.14.5. No speedup is claimed.

## Independent checks and scope

All 50 [cases](regions/check.jsonl) agreed across four builds. There
were 22 yes, 17 open, two no, two conflicts, six resource refusals and
one outside the fragment. These are 49 distinct requests. The first
two-bound question also opens the historical four-revision trial.

The [Phase 37 control](../trials/README.md#missing-credentials) counts
applicants missing only a badge, only a diploma or both. Rechecking
all 216 possible triples per revision gave the following results.

| Revision | Feasible triples | Missing at least one | At most four | Work | Record bytes |
|---:|---:|---:|---|---:|---:|
| 0 | 20 | 0–5 | open | 3,231 | 1,375 |
| 1 | 8 | 1–4 | yes | 27,382 | 2,016 |
| 2 | 6 | 5–7 | no | 19,277 | 1,998 |
| 3 | 0 | infeasible | conflict | 15,474 | 2,116 |

The saved optimizer assignments achieved both extremes on the first
three revisions. Both recorded solves reported infeasibility on the
last. Each triple corresponds to disjoint groups and everyone else
can be ignored for these inputs. This argument does not cover other
predicates or additional constraints. No external solver was rerun.
The 15 historical scale rows also matched the prior charges and wire
lengths or the original refusal reason.

For 24 cases the Python checker enumerated small populations directly
as multisets of full membership patterns, including the empty multiset.
It checked 600,022 populations summed over 16 distinct problems after
sharing identical and repeated-premise controls. This includes
435,897 populations for tight width four. For these constant bounds,
each conjunctive branch needs at most the sum of its lower-bound
witnesses. Retaining them preserves membership and cannot violate
an upper bound. Take the maximum across base, query and the alternatives
of its denial. This justifies the finite enumeration here, including
for the unrestricted domain. The argument does not apply to arbitrary
comparisons between counts.

For every completed case, the checker bound the record to the original
source occurrences and checked the models by direct predicates. It
computed the minimal columns as a set, enumerated bit selections and
recomputed the exact reachable states for every emitted refutation.
It also compared the resulting state and transition totals with the
native automatic checker. The Python checks use a restricted fixture
vocabulary and share the mathematical reduction with the native code.
They provide a second implementation, with independent population
checks on the smaller cases. Native replay alone shares the solver's
translation and arithmetic.

Exactly one A and one B cannot have exactly one individual in their
symmetric difference. The population is two minus twice the overlap.
This gave no as a question and conflict as an added premise. The exact
equality control required two separate five-state refutations. The
outside-both example required a model in the all-false region.
The client also exercised exact and adjacent budgets, recovery,
changed requests, damaged models and missing proof states.

## Engineering priorities

1. For 43.2 test whether the single-region path can avoid materializing
   every column. At width 13 it would need only two columns to choose
   the witness, but it must still reproduce every work charge and the
   first failure on short budgets. Skipping all charges would change
   the public operation. Keep the 14–16 refusal controls. A successful
   16-credential experiment would require a separate capacity policy.
2. For 43.3 measure repeated transitions and state comparisons. At
   tight width six, faster matrix generation alone would affect less
   than 1% of observed CPU. Reusing search state in a verifier would
   compromise the independent check. Any candidate must preserve the
   ordered evidence, full coverage and exact work in both paths.
3. Preserve repeated premises and their locations even if internal
   coefficients can be shared. On repeated constraints the growing
   proof and replay cost deserve separate consideration from search.

## Reproduction

The first two commands are offline. The report includes stage medians
and ranges, both strict orders, calibration, live words, counters and
failure stages. For a fresh run use a new directory, a full checkout
with both revisions, Python 3.12, Linux and the locked opam switch.
The additional clock control uses the new check header.

```sh
python3 -IB bench/performance/test_regions.py
python3 -IB bench/performance/regions_report.py bench/performance/regions
opam exec -- python3 -IB bench/performance/regions_trial.py /tmp/logibra-431
opam exec -- python3 -IB bench/performance/regions_clock.py /tmp/logibra-431
python3 -IB bench/performance/regions_report.py /tmp/logibra-431
```

The [tests](test_regions.py) validate digests, fixture association,
work, instrument and release roles, schedule, outcomes and negative
controls. Hashes bind these observations to the archived data.
They cannot authenticate the origin of a new executable.
