# Term Logibra · Northstar withheld results

Step 45.16 · [Registration](reserved-protocol.md) · [Matrix](tasks.csv)
· [Decision rule](protocol.md#timing-and-decision-rule)

**Keep the indexed Python reviewer for these policies.** It recovered
the same correct explanations and edits as Logibra in both sets, on
its own and alongside GoRules ZEN. Neither replacing derivation with
Logibra nor adding its proof check recovered one more complete review.
The registered coverage criterion required at least one more success
on each of two pairs per family in each set. All methods reached the
ceiling. Step 45.17 will test the separate timing criterion.

## What changed underneath a correct decision

A distributor can approve the very same order before and after a rule
change and still owe a different explanation. **170 of 768 reviews**
kept both signs but changed the minimal reasons. Only 28 changed the
permission to act. A test checking just permission misses both the
170 and another 34 where the signs changed without changing permission.

For example, [dispatch pair five](reserved_run/review/heldout/inputs.jsonl#L5)
has stock reserved, a current account and director approval at mask
14 on July 1, 2025 at 5,000 cents, in addition to the fixed background.
Both versions permit dispatch. The [old receipt](reserved_run/review/heldout/ns-b9050741366c42f3-old-python.jsonl#L16)
has minimal reason 6, stock and a current account. In the
[new receipt](reserved_run/review/heldout/ns-b9050741366c42f3-new-python.jsonl#L16)
FI01 also requires the director, giving minimal reason 14.
Withdrawing director approval alone now prevents dispatch.
All five reviewers recovered this change.

| Set and family | Reviews | Gained permission | Lost permission | Changed state | Same state, new reasons |
|---|---:|---:|---:|---:|---:|
| Held-out dispatch | 128 | 0 | 5 | 12 | 36 |
| Held-out replenishment | 128 | 0 | 5 | 12 | 36 |
| Held-out discount | 128 | 0 | 5 | 16 | 32 |
| Confirmation dispatch | 128 | 1 | 4 | 8 | 24 |
| Confirmation replenishment | 128 | 1 | 4 | 8 | 24 |
| Confirmation discount | 128 | 1 | 2 | 6 | 18 |

Each method got 128/128 in **every** row above, separately for
answers, grounded derivations per present sign, all applications,
all reasons, withdrawals, additions, permission reversals and complete
checked reviews. No incomplete explanations, incorrect results,
unresolved labels, unsupported assignments or stops. The common
supported and full populations coincide. A single order with two
versions counts once. The three ZEN workflows share one trace.

| Review workflow | [Held-out](reserved_run/review-heldout.json) | [Confirmation](reserved_run/review-confirmation.json) | Held-out seconds | Confirmation seconds |
|---|---:|---:|---:|---:|
| Python | 384/384 | 384/384 | 3.996 | 4.487 |
| Logibra | 384/384 | 384/384 | 18.463 | 20.880 |
| ZEN with Python | 384/384 | 384/384 | 13.679 | 13.861 |
| ZEN with Logibra | 384/384 | 384/384 | 27.716 | 30.379 |
| ZEN with both | 384/384 | 384/384 | 32.147 | 32.840 |

The largest charged pair was 6.047 seconds of 12 allowed.
These single passes include startup, production and checking. Timing
here is descriptive. The matched ZEN workflows use the same host
explanation and edit routines. This comparison isolates the value of
the different derivations within that design. It cannot say whether a
reviewer or regulator would value an additional explicit proof.

## Discovery without a supplied failing order

**Exhaustive Python and Z3 each settled all 64 contracts.** Each found
every violation and correctly established preservation on the other
32 finite grids. Direct Logibra found the same violations. It exhausted
all 64 deadlines during the fresh check and established no preservation
results. Its evidence was larger and its host searched the same orders
as exhaustive Python. Fixed examples caught 3/32 and property tests
23/32. A miss here is an abstention on a violating contract.

| Method | [Held-out](reserved_run/discovery-heldout.json) detections | [Confirmation](reserved_run/discovery-confirmation.json) detections | Misses across both | Compliant grids settled | Inconclusive across both | Seconds across both |
|---|---:|---:|---:|---:|---:|---:|
| Fixed examples | 2/16 | 1/16 | 29 | 0/32 | 61/64 | 17.619 |
| Hypothesis | 11/16 | 12/16 | 9 | 0/32 | 41/64 | 73.421 |
| Indexed Python | 16/16 | 16/16 | 0 | 32/32 | 0/64 | 30.231 |
| Logibra | 16/16 partial | 16/16 partial | 0 | 0/32 | 32/64 | 768.197 |
| Z3 | 16/16 | 16/16 | 0 | 32/32 | 0/64 | 72.956 |

There were no false alarms, false preservation claims, unresolved
reference labels or invalid witnesses. All methods attempted every
assigned pair. All supported these inputs, so the common subset and full
population have identical scores. Every sampled run finished its sample.
Only Logibra had timeouts. There were no other stops. The comparisons
cover 576 orders per pair, 36,864 in total. No result certifies
preservation beyond its assigned grid.

### Where sampling missed an error

In [held-out payment pair nine](reserved_run/discovery/heldout/inputs.jsonl#L9),
the proposed restriction gained four approvals and lost four.
The approval count alone suggests no change. On July 1 at 6,501 cents,
[mask 8](reserved_run/reference-discovery/heldout/ns-206dcb1effd99634.jsonl#L529)
adds only the director's approval to the fixed background. New rule
MA02 supplies FI02 and FI06. The order goes from neither sign to support
alone, violating the prohibition on new permissions. At the same price
[mask 2](reserved_run/reference-discovery/heldout/ns-206dcb1effd99634.jsonl#L517)
loses the MA01 route. Neither sample found any of the four forbidden
gains. [All 32 violating pairs](reserved-examples.md) have a linked
first counterexample and the sample and replay outcomes.

Each family has four pairs in **each** set, two violating and two
compliant. The table shows held-out / confirmation detection counts
out of two per set. The last three columns count orders **per set**
across that family's four grids. These counts happen to match between
sets. Each crosses both edits with complementary schedules covering
three days in total per edit. Different assignments share the same
brief and should not be treated as independent customer samples.

| Contract | Fixed | Property | Python | Logibra, partial | Z3 | Violating orders | Changed state | Reasons alone |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rewrite | 2 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 144 | 36 | 108 |
| Expansion | 0 / 0 | 0 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 18 | 144 | 48 |
| Restriction | 0 / 0 | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 6 | 192 | 288 |
| Scoped | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 12 | 60 | 0 |
| Threshold | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 96 | 240 | 72 |
| Prerequisite | 0 / 0 | 1 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 36 | 72 | 216 |
| Objection | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 66 | 90 | 294 |
| Approval | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 72 | 144 | 216 |
| All families | 2 / 1 | 11 / 12 | 16 / 16 | 16 / 16 | 16 / 16 | 450 | 978 | 1,242 |

Each set gained 102 permissions and lost 84. Each method had the same
preservation outcome across all eight families. Python and Z3 settled
both compliant pairs per family per set. The other three settled none.
The machine-readable results include every family, split, method,
status and denominator.

### How much of the native proof was checked in time?

All 32 breaches qualify under the [source confirmation rule](protocol.md#scoring).
Only **24/32** had both native proofs for the first violating order
replayed before the deadline, 12 per set. For example, in the
[confirmation payment change](reserved_run/reference-discovery/confirmation/ns-e31b99e20871ad7c.jsonl#L529),
mask 8 needs replays 529 and 530. The checker stopped after 460.
Offline checking cannot supply the missing time.

| Search evidence | Held-out | Confirmation |
|---|---:|---:|
| Native calls | 36,864 | 36,864 |
| Within-deadline native replays | 17,167 | 15,999 |
| Offline native witness replays | 152 | 146 |
| Native bytes before factoring | 2,495,276,070 | 2,509,489,893 |
| Stored Logibra search artifacts, bytes | 41,508,498 | 41,959,299 |
| Stored Python search artifacts, bytes | 10,238,958 | 10,386,055 |
| Z3 models checked across all 14 questions | 270 | 270 |

The 64 Logibra producers took 577.806 seconds of the 768 seconds
available before allowing for checker startup and replay. Production
alone exceeded the total cost of either completed exact alternative.
Moving a breach to the front of the replay queue could help deliver
a checked example sooner. It would leave the cost of checking a
preservation claim unresolved. That possible change was never applied
in this trial.

Across both sets, confirmed orders over proposed orders were 45/45
for fixed examples, 124/124 for property tests, 149/149 for Python,
149/149 for Logibra and 246/246 for Z3. These include separate change
categories and distinguishing subsets, sharing repeated confirmations
within an assignment. They do not increase the contract denominator.
The frozen grader flags a failed search record for manual recount
before reporting witness validity. No record needed that recount.

## Limits and records

High confidence in the observed coverage and witness checks on these
specific grids. Lower confidence in generalizing the timing order
or the sampled detection rates. There was one seed per pair, the
reserved changes use related recipes, and the real distribution of
changes and review needs is unknown. A commercial advantage remains
unestablished.

* The original discovery attempts were sealed at `c2bfa2c`
  ([held-out](reserved_run/discovery/heldout/attempts.jsonl),
  [confirmation](reserved_run/discovery/confirmation/attempts.jsonl)).
  The [host record](reserved_run/discovery/heldout/environment.json)
  includes optional versions, compiler, executable digests and limits.
* The reviews were sealed at `6049da3`
  ([held-out](reserved_run/review/heldout/attempts.jsonl),
  [confirmation](reserved_run/review/confirmation/attempts.jsonl)).
  The [original graph executions](reserved_run/reference-discovery/heldout/attempts.jsonl)
  were sealed at `55d6ade`. Every set and reference directory has its
  own inputs, host record and ordered attempts. Hashes bind the
  recordings to these files. They cannot establish the correct
  interpretation of a policy.
* All 97 normalized assignments were distinct, including development
  and activation controls. The stricter activation checks passed for
  both versions of all twelve reserved review pairs. No retries,
  substitutions of cases or revisions to the scored implementations.

## What was verified

The [first freeze](reserved_run/freeze.txt) fixes the code, versions,
order and seeds. The [runner](collect_reserved.py) used all original
rows, including inactive ones. It rotated search order by seed. The
[property schedule](replay_samples.py) was reconstructed independently
from graph guards before the search, without answers. The property
worker generated its own sample. Both schedules retain repetitions.

[Reference execution](collect_challenge.py) was separate. For each
version, day, price and order the [grader](check_challenge.py) checked
the native stage outputs against the original cells and compared both
final signs with the [business predicates](challenge_reference.py).
It tried every subset for reasons. For review edits it held the sixth
report fixed and examined every allowed destination. This checks the
registered business brief on the finite domains. The same author knew
the generator and prior results. A public recipe and a new seed cannot
establish independence of authorship or protect against a shared
misunderstanding of the brief.

[Search grading](reserved_search.py) compared observed events to the
grids. For every proposed order it required original ZEN traces on
both versions and checked those against source and reference. Z3 also
confirmed distinguishing subsets and replayed its assertions against
the same solver. The complete grids check the result separately.
A clean sample earns no preservation credit. A timed-out search can
still report a confirmed violation. Native production records include
per-call work, packed proofs and the measured replay prefix. On sealed
complete exports the offline reader compared every translated
request, binding and proof dependency to the source. It additionally
ran the native verifier on the confirmed orders. These offline checks
cannot turn an interrupted run into a completed one.

[Review grading](reserved_review.py) compared both answers, grounded
applications, minimal reasons, sign withdrawals and additions and
minimal permission reversals. Each ZEN workflow paid for the same
fresh trace on both versions. Substitution replaced indexed derivation.
Addition ran a new derivation after the checked baseline. Both kept the
shared Python explanation and edit analysis. A separate source reader
checked the eligible bodies or the corresponding translated requests
and proofs. Native replay shares the original OCaml implementation.
The reference and external checks also share assumptions about the
collect language and report presence. See [the trust boundaries](hybrid.md#who-checks-what).

## Reproduction

From the repository root, rebuild the four scores from the saved
records. The first command checks the new controls and records. The
second includes all earlier Northstar checks. These use the Python
standard library, Dune and OCaml, with no optional engine packages.

```sh
opam exec -- dune build @bench/northstar/reserved-controls @bench/northstar/reserved-records --sandbox=copy
opam exec -- dune build @bench/northstar/verify --sandbox=copy
```

For a separate run use a checkout containing the first freeze in its
history, OCaml 4.14.5, Dune 3.25.0 and Linux x86-64. Allow time for
the serial searches and replay. These commands create a new directory.
Complete and preserve both discovery sets before the reviews, and
both review sets before references. Timings, stops, solver models
and the resulting scores can vary. Keep new results separate.

```sh
set -e
trial=$(mktemp -d)
uv venv --python 3.12 "$trial/venv"
py="$trial/venv/bin/python"
uv pip install --python "$py" --only-binary :all: -r bench/compare/requirements.txt
timeout 600 opam exec -- dune build bench/northstar/support_driver.exe bench/northstar/review_replay.exe
bin="$PWD/_build/default/bench/northstar"
ns="$PWD/bench/northstar"
mkdir "$trial/run"
(cd "$ns" && python3 -ESB -c 'from challenge_cases import first_freeze; print(first_freeze())') > "$trial/run/freeze.txt"
cmp "$ns/reserved_run/freeze.txt" "$trial/run/freeze.txt"
for phase in discovery review reference
do
  opam exec -- "$py" -EB "$ns/collect_reserved.py" "$phase" "$trial/run" "$bin/support_driver.exe" "$bin/review_replay.exe"
done
for task in discovery review
do
  for split in heldout confirmation
  do
    python3 -ESB "$ns/grade_reserved.py" "$trial/run" "$task" "$split" "$bin/review_replay.exe" > "$trial/$task-$split.json"
  done
done
printf '%s\n' "$trial"
```
