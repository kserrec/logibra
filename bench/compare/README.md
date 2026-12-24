# Term Logibra competitive assessment

**Decision.** For the exact decision tables tested, start with a small
interval checker and execute each witness in the source engine. Use Z3
if constraints require symbolic reasoning that the simple partition
cannot handle. Do not choose Logibra for this application on the current
evidence. Its most interesting remaining candidate is review of disputed
derivations across several rule steps. No commercial demand has been tested.

**Follow-up on disputed approvals.** In the [payment experiment](dispute.md)
a rule amendment changed the decision in four cases and the reasons alone
in another twelve. Following a single proof path sometimes suggested
withdrawals that did nothing. All three implementations recovered the
complete reasons using every applicable rule. The [reviewer exercise](payment_review.md)
can test whether a human reviewer can do the same. The technical result
provides no evidence yet of a preference for one artifact.

This is a separate extension to the [original trials](../trials/README.md).
It preserves their raw results and [re-audits their scope](audit.md).
The [protocol](protocol.md), [policy design](policy_protocol.md),
[cost design](cost_protocol.md), [programming brief](brief.md) and
[review addendum](review_protocol.md) precede the corresponding measurements.
See the [machine-readable summary](results/summary.json).

## Evidence for the decision

Confidence applies within the measured domain. High means checked outcomes
with a direct independent calculation, moderate means repeated measurements
on this host or a limited implementation comparison, and low means an
untested extrapolation.

| Claim | Evidence | Confidence and boundary |
|---|---|---|
| A complete change search adds value over our sampled tests. Logibra has no unique detection advantage. | [Policies](policy.md). All four complete arms found 17/17 violations. The examples found 7 and Hypothesis 12. On 24 fresh pairs the corresponding counts were 20/20, 11 and 16. All 453 original and 308 fresh witness entries replayed in ZEN. | High on these two finite sets. Synthetic mutations and intent. One seeded property run per pair. |
| Existing tools are sufficient for this subset. | [Effort](effort.md). Two isolated Python implementations passed 134/134 hidden pairs before and after the extra requirement. Direct partition search took 0.26 ms median versus 9.23 ms with the Logibra worker. | High for finite correctness, moderate for engineering effort. Agents shared a model. Time includes different setup. |
| Checked provenance has a real interface benefit. | [Trust](trust.md) and [substitutions](audit.md). Logibra kept parent IDs and alternative derivations, rejected changed requests and checked evidence after serialization. | High for these operations. Verification uses the same library. An external checker sees only the row projection. No exclusivity or preference claim. |
| A small independent receipt can be better for simple policies. | [Trust](trust.md). 91–99 bytes versus 3,832–4,458 for a translated Logibra record. ZEN supplies native row traces. | Moderate. Receipts require separately held documents and a small trusted interpreter. They do not verify recursive proofs. |
| The apparent route timing win in the original Racket comparison disappears. | [Baselines](baselines.md) and [scaling](scale.md). Indexed SQL and traversal were faster at four teams. SQLite completed full path and cycle answers through 256. Logibra refused at 16. | High on completion, moderate on speed. SQL returns fewer proof details. SQLite also hit a dense-graph timeout. |
| Direct numerical terms can avoid manually encoding exception regions. | [Counts](../trials/README.md#missing-credentials) and [scaling](scale.md). Logibra answered the largest two-bound case in 0.116 ms warm versus 0.309 for a Z3 projection. | Moderate. Only open results on that sweep. At 16 credentials Logibra refused. Z3 and lp_solve provide sharp bounds on the original task. |
| Production readiness and demand remain unestablished. | None of these experiments exercises a production deployment, a customer workflow or purchasing behavior. | Low confidence in adoption predictions. No estimate of revenue or willingness to pay. |

**Where to use alternatives now.** A Python check is enough for this
restricted binary benefit. ZEN should remain the source of actual JDM
execution. Use SQL or traversal for the tested graph workloads, and
integer optimization to get intervals. A proof object is commercially
weak when a reviewer only wants a single reproducible exception. A
faster solver alone cannot validate an incorrect translation, elicit
intent or make somebody trust a proof.

## Smallest engineering bets

1. **First validate the need for a source-bound review record.** Keep the
   original document, version, point, requested change, row mapping and
   independent check together. A proposed review tool must reproduce
   all 761 witness entries and reject the six substitutions before
   expanding the language. Preserve uncertainty on unsupported rules.
   Pilot the direct receipt first. Stop if users find the source trace
   sufficient. This trial built no production adapter.
2. **If disputed paths matter, address closure before serialization.**
   Preserve proof parents and explicit opposition while avoiding scans of
   unaffected rule instances each round. First target completion of all
   16-node graphs within the existing work budget. At eight nodes the path
   spent 13.025 ms in a warm query versus 0.347 exporting. SQLite's
   0.081 ms answer is a useful comparison point. Checked evidence has
   additional costs. Avoid changing work accounting to manufacture a pass.
3. **If catalogs matter, measure shared classification work.** Complete
   all 64 alternating names with the default budget, versus 22 today.
   Then measure whether sharing checked base work or proof references
   cuts the 226,160-byte record and 94.4 ms replay at 32. Check the same
   obligation and failure behavior after any change. Defer general count
   optimization unless real inputs show a need for many interacting sets.
4. **Defer broad integration and packaging changes.** First-match priority,
   missing data, decimal arithmetic, dynamic functions, identity and
   version migration need separate semantics and agreement checks.
   Reaching 0.26 ms on these tables alone would leave the independent
   cell checker and maintenance questions intact.

## External validation hypotheses

Start with reviewers of disputed eligibility and approval chains. Give
them a redacted historical rule change with both a supporting and an
opposing path. Randomize which explanation they see first. Compare a
native trace, a point receipt and full parent provenance. Measure correct
identification of responsible rows, missed conflicts, review time and
whether a second reviewer can verify a saved decision after a version
change. If traces do equally well, drop the richer artifact hypothesis.

For change detection, ask a team to declare the authorized subset before
showing the inferred changes. Compare a threshold-aware test suite and
interval cover on unseen historical edits. Record true defects, missing
intent, unsupported cases, false alarms and effort to maintain mappings.
Do not claim product fit without evidence that teams encounter these
errors, accept the operational burden and will fund a trial. The value
of change review and the value of adding Logibra are separate decisions.

## Reproduction

Run from the source root on Linux with the locked OCaml toolchain,
Python 3.12 and SQLite. This check needs no optional solver packages.

```sh
opam exec -- dune build @bench/trials/recorded @bench/compare/verify --sandbox=copy --force
```

It reruns the original Logibra cases, all 73 integrity controls and
external replay on the six policy records. It checks baseline outputs,
source row signs and witness effects. It runs all four implementations
on the hidden cases, checks the scale grid and reconciles the summary.
The grid check validates sample structure and coverage. Only the live
scale run compares actual answer sets to expectations. The [payment check](dispute.md#reproduce)
also reruns all 512 native decisions and verifies the saved explanations.
New timings and live runs of optional engines require the separate commands
below. The recorded times describe one shared host. Environment details
and observations are in
[baselines](results/baselines.json), [policies](results/policies.json),
[trust](results/trust.json), [scale](results/scale.json) and
[attempts](results/attempts.json). The review added [setup times and
query plans](results/preparation.json) and [fresh comparisons](results/holdout.json).
The [inventory](results/inventory.json)
describes the implementation at scoring time.

For the original live comparison install Racket's Datalog collection and
lp_solve as described in the [original guide](../trials/README.md).
The extension uses an isolated environment. Only package installation
needs network access. These commands create a new directory and never
replace the published data. Allow several minutes for scaling.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: -r bench/compare/requirements.txt
export HYPOTHESIS_STORAGE_DIRECTORY="$trial_dir/hypothesis"
opam exec -- dune build bench/trials/trial.exe bench/compare/native.exe bin/tfl_command.exe
python3 -ESB bench/trials/run.py
python3 -ESB bench/compare/audit.py _build/default/bench/compare/native.exe _build/default/bench/trials/trial.exe
"$py" -EB bench/compare/baselines.py "$trial_dir"
"$py" -EB bench/compare/test_policy.py
"$py" -EB bench/compare/policy.py "$trial_dir"
"$py" -EB bench/compare/trust.py "$trial_dir"
"$py" -EB bench/compare/scale.py "$trial_dir"
"$py" -EB bench/compare/withheld.py "$trial_dir"
"$py" -EB bench/compare/inventory.py "$trial_dir"
"$py" -EB bench/compare/preparation.py "$trial_dir"
"$py" -EB bench/compare/holdout.py "$trial_dir"
timeout 180s "$py" -EB bench/compare/dispute.py "$trial_dir"
printf '%s\n' "$trial_dir"
```

To reconstruct the source documents from the deterministic generator
without any optional tools, run the following command from the same root.

```sh
(cd bench/compare && python3 -ESB -c 'from fixtures import fixtures; from holdout import cases; import json; print(json.dumps(list(fixtures()) + [c for c, _ in cases()], indent=2))')
```

See the [driver](rules.py) for the restricted grammar. The experiments
do not load user graphs, call hosted services or change the core package.
