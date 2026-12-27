# Term Logibra · Symbolic change search at Northstar

Step 45.9 · [Registration](symbolic-protocol.md) · [Results](symbolic_run/summary.json)
· [Attempts](symbolic_run/attempts.jsonl) · [Environment](symbolic_run/environment.json)

**Z3 found all eight development violations and finished all 16 checks
within budget.** Indexed Python did the same in less elapsed time on
these small grids. Direct Logibra found the same violations, but its
full proof replay exceeded the deadline on every discovery pair.

| Development method | Confirmed violations | Bounded preservation | Batches finished | Total elapsed |
|---|---:|---:|---:|---:|
| [Indexed Python](python.md) | 8/8 | 8/8 | 16/16 | 6.69 s |
| Z3 | 8/8 | 8/8 | 16/16 | 14.43 s |
| [Direct Logibra](logibra.md) | 8/8 partial | 0/8 | 0/16 | 192.05 s including stops |

The searches shared the assignments and contracts. Their evidence and
checking work differed. Python kept row receipts, Z3 kept existential
queries and models, and Logibra exported a native proof per version
and order. Z3 had 14 questions per pair. The exhaustive methods also
retained results for every candidate. This is one rehearsal on known
cases. For these grids I would keep indexed Python. Whether symbolic
search pays off when enumeration grows expensive remains open.

## What the models showed

* **Two edits with identical totals.** Both bond amendments gained nine
  permissions and changed 36 signed decisions. In the [permitted edit](symbolic_run/discovery-z3-ns-483a12ecc0378f8c.jsonl)
  the new coverage route required bond verification. In the
  [faulty edit](symbolic_run/discovery-z3-ns-ed787cc8417fd853.jsonl)
  Z3 found stock and a carrier contract on June 30 at 4,999 cents,
  without a verified bond. CO14 supplied coverage and SH13 supplied
  dispatch. The contract protected **new support**, including orders
  that remained blocked by opposition. All 36 changes breached it.
* **Equal gains and losses.** The [credit edit](symbolic_run/discovery-z3-ns-9bc47e8ceaaf3d63.jsonl)
  gained six permissions and lost six. A director signature at 6,501
  cents with the fixed waiver scope enabled MA02, FI02 and FI06.
  The previous graph gave neither sign. This single order disproves
  the required restriction.
* **Same decision, different reason.** In the [checklist edit](symbolic_run/discovery-z3-ns-8969f04d6f268d67.jsonl)
  both versions supported and opposed dispatch on June 30 at 4,999
  cents with report mask 55. Keeping just the cross-dock reservation
  and arrival confirmation from the variable reports gives mask 18.
  The original permits dispatch. The new SH02 also needs a carrier
  contract, leaving neither sign. This establishes a change in sufficient
  reasons for the larger order without enumerating them in Z3.
* **Public shipping control.** The [intended restriction](symbolic_run/shipping-z3-shipping-0.jsonl)
  admitted no new orders. The [exception](symbolic_run/shipping-z3-shipping-1.jsonl)
  admitted a zero-cent purchase with a promo code alone. The independent
  count was 10,000 newly permitted orders. Both edits removed 5,001
  old permissions.

## Coverage and verification

Each development family had one violating and one compliant edit.
The table shows counts from exhaustive grading of the violating edit
in each family. Z3 sought a single model per question. The grader
counted all orders meeting each condition independently.

| Edited requirement | Gained permission | Lost permission | Changed state | Reasons alone | Violating orders |
|---|---:|---:|---:|---:|---:|
| Checklist | 0 | 9 | 36 | 108 | 144 |
| Discount expansion | 9 | 18 | 108 | 36 | 18 |
| Credit restriction | 6 | 6 | 96 | 192 | 6 |
| Campaign scope | 9 | 0 | 36 | 0 | 12 |
| Freight threshold | 9 | 3 | 96 | 24 | 96 |
| Bond prerequisite | 9 | 0 | 36 | 108 | 36 |
| Invoice objection | 15 | 0 | 78 | 210 | 66 |
| Purchase approval | 0 | 27 | 108 | 108 | 72 |

Across **both** edits in each family, 450 of 9,216 orders violated
the contract. At least one permission was gained in 11 pairs and lost
in seven. Fifteen pairs changed state. Each of those pairs had an
entry or exit for every one of the four states. Two pairs changed
opposition, both by removal. Thirteen had a change to reasons alone.
The scope check found 12 campaign and 66 invoice changes outside the
allowed region. A wrong threshold can violate its contract inside
the region where changes are allowed.

| Z3 checks | Development | Shipping |
|---|---:|---:|
| Comparisons in the reference tables | 9,216 | 160,016 |
| Satisfiable queries with valid models | 135/135 | 19/19 |
| Unsatisfiable queries matching exhaustive absence | 89/89 | 9/9 |
| Distinguishing subsets | 13 | 2 |
| Distinct orders rechecked in both original versions | 63 | 8 |
| Total elapsed | 14.430 s | 1.356 s |
| Stored result bytes | 3,862,159 | 42,371 |

All 18 assigned pairs were supported, attempted and complete. No
incorrect answers, misses, invalid witnesses, false alarms, false
preservation, invalid inputs, unknowns, work refusals, partial runs,
timeouts, memory limits or process failures occurred. Identical orders
within one pair shared their source recheck. The 71 distinct confirmations
required 142 traced ZEN calls. No held-out or maintenance inputs were used.

**Limits of the grader.** The offline checks stop on a contradictory
record or a false solver answer, preserving the raw files for inspection.
The zero error counts here follow a successful check of every pair.
Scoring future erroneous answers alongside valid ones remains work
for the withheld comparison. The original time limits and results stand.
After collection, synthetic interruptions exposed two cases worth keeping
in the [tests](test_symbolic_records.py).

* A later source-confirmed model can still expose a breach if a previous
  question stopped. Grading now considers every confirmed order in a
  saved prefix. An interrupted batch earns no preservation result.
* The pinned solver returned `canceled` for both a work stop and a
  two-second time limit. Keep the literal reason. Count that response
  as a solver timeout only if measured check time reached the configured
  limit. Earlier cancellation remains unknown. Explicit timeout messages
  and the outer 12-second stop remain separate. This classifies observed
  deadlines without claiming to know the cause of every cancellation.

## Meaning of an unsatisfiable answer

The [encoder](symbolic.py) reads only the [registered acyclic collect
graphs](python_model.py). A match requires all conditions on earlier
tables plus half-open date and price guards. The disjunction of all
matching producers supplies one sign. Support and opposition are
independent. Only support alone permits the action.

Each [record](symbolic_run/attempts.jsonl) names a JSON-lines file.
The first line binds the external assignment and stores the common
SMT-LIB assertions. Each following line gives the assumption name
without its `q_` prefix, status, elapsed nanoseconds and Z3 work counter
delta. A positive model gives the order ID, day, cents and report mask.
The first use of each order also carries its row IDs, signed state
and factored source traces. The [assignments](baseline_inputs.py)
give the bit order, fixed observations, question and source versions.

For every negative result the assumptions are the two translated
graphs, the named query, the [contract](challenge-ledger.md), and the
following exact bounds.

* Development uses three listed days and three prices per assignment,
  with all subsets of the six variable reports. Shipping uses July 1,
  2025, all 10,001 integer prices and all eight masks. Old and new
  versions receive identical inputs. Unlisted reports are absent.
* `gain` and `loss` test the two permission inclusions. `changed`
  tests the signed pair. Each state query tests a change of membership
  in that particular state. A negative membership result allows the
  possibility that the state never occurs. The sign queries test
  separate additions and removals.
* `outside_scope` protects the signed pair outside the registered
  calendar and the applicable campaign, freight or invoice region.
  `violation` checks the entire written obligation. Preserving an
  inclusion still allows changes in the other direction.
* `reasons_only` requires equal signs and a distinguishing report subset.
  At a fixed day, price and context the fragment is monotone in report
  presence. Each true sign therefore holds on exactly the supersets
  of its minimal sufficient sets. Equal answers on all subsets are
  equivalent to equal families of minimal sets. Presence negation or
  priority rules would invalidate this argument.

The [fresh checker](check_symbolic.py) scans the original tables for
each model, checks the ZEN traces, rebuilds the assertions, and uses
the same Z3 version to replay them. It pins the concrete inputs for
positive answers and repeats unrestricted searches within the declared
domain for negative answers. This shares the translator and solver.
It provides no independent proof of an unsatisfiable formula.
The [offline grader](grade_symbolic.py) uses the earlier business
predicates, signed tables and prior source executions to check all
252 answers, including the 98 negative ones. It checks the observable
questions on these finite inputs. This cannot establish unrestricted
equivalence of the source documents or validate arbitrary translations.

## Costs

The development batches took 0.722–0.995 s each, median 0.918 s.
Producer processes took 7.77 s in total, including 4.78 s preparing
the two engines and formulas, 0.070 s inside the 224 solver checks,
0.81 s extracting models and 0.49 s confirming them. The fresh
checkers took 6.59 s including 4.76 s rebuilding and replaying
the solver requests. The remaining elapsed time includes startup,
serialization and process handling. Offline grading was separate.
Peak child resident memory was 74,004 KiB. The common assertions used
305,808 bytes across development. Solver work units are specific to Z3.

## Reproduce

Run the stored-record controls and exhaustive grading offline without
either optional package.

```sh
opam exec -- dune build @bench/northstar/symbolic --sandbox=copy --force
```

For a fresh trial use CPython 3.12 on Linux x86-64. The registered
adapter was committed at `9faea4c` and the first attempts at `692f1f6`.
The current checker includes the interruption handling described above.
Keep later attempts separate. Models may differ when several orders
qualify. Check their validity and the counts. Timings vary.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: z3-solver==5.5.0.0 zen-engine==2.1.8
cd bench/northstar
prlimit --as=805306368 -- "$py" -EB test_symbolic.py
"$py" -EB collect_symbolic.py "$trial_dir/run"
timeout -k 1s 1800s prlimit --as=805306368 -- python3 -ESB grade_symbolic.py "$trial_dir/run" > "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```

To repeat just the solver checks of the archived answers from
`bench/northstar` using that temporary Python environment, run

```sh
prlimit --as=805306368 -- "$py" -EB - <<'PY'
from pathlib import Path
from check_symbolic import check, replay
from symbolic_cases import assignments, filename

total = 0
for job in assignments():
    path = Path('symbolic_run') / filename(job)
    smt, rows, _ = check(job, path)
    checks, stop = replay(job, smt, rows)
    if stop or len(checks) != 14:
        raise ValueError(path)
    total += len(checks)
print(total, 'solver answers replayed')
PY
```
