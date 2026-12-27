# Term Logibra · Northstar change challenge

Step 45.6 · [Contracts](challenge-ledger.md) · [Activation controls](challenge-controls.md)
· [Summary](challenge_run/summary.json) · [Reference tables](challenge_run/answers.jsonl)

**One invoice change gained six approvals and lost six.** The total
stayed flat, yet the change violated the requirement that every newly
approved order must have been approved before. All six violations
occurred at 6,501 or 6,502 cents. No comparison of competing methods
has run yet.

## Discovery

The [16 assignments](challenge_run/discovery/inputs.jsonl) contain
the business obligation, varying reports, fixed context, amount and
day domains and both complete GoRules ZEN graphs. Each pair has
576 orders, from 64 report masks, three prices and three days. The
contracts and selection were registered in `28b9a01`. Each family had
one violation and one edit that satisfied its contract on the grid.

| Contract | Violating orders on the failing pair | What went wrong |
|---|---:|---|
| Preserve checklist behavior | 144 | A carrier condition removes a cross-dock route. Some orders have ordinary stock as well. |
| Expand discount eligibility | 18 | The widened case band loses its previous upper portion. |
| Restrict payment eligibility | 6 | The director route starts earlier as the manager route closes. |
| Limit the campaign exception | 12 | The new concession covers cases outside the framework. |
| Change the freight threshold | 96 | At 5,000 cents the ordinary route and the waiver both miss. |
| Retain a bond prerequisite | 36 | Carrier terms alone can supply coverage. |
| Alter a single objection | 66 | A disputed invoice supplies payment support and stops opposing release. |
| Require a director for delegation | 72 | A director becomes necessary even on the standing mandate route. |

The 450 violating orders are witnesses to **eight** failed contracts.
There are 9,216 comparisons in total. Of these, 186 changed permission,
978 changed at least one sign and another 1,242 kept both signs but
changed minimal reasons. A permitted change can affect a decision.
An unchanged permission can still conceal a contract violation.

* In the [credit pair](challenge_run/discovery/ns-9bc47e8ceaaf3d63.jsonl)
  on June 30 at 6,501 cents, mask 1 has the director signature alone
  among the six varying observations. The new MA02 supplies FI02 and
  then FI06. Mask 8 has the manager signature instead. It loses MA01,
  FI02 and FI06. Both orders have the same fixed scoped-waiver report.
* In the [approval pair](challenge_run/discovery/ns-504018de9571a1aa.jsonl)
  at 4,999 cents on June 30, mask 10 still satisfies PR05. Applying the
  new check to PR08 prevents the purchase and therefore PR11. There
  is no delegation on this order.
* The accepted-order condition added to one checklist was redundant
  for the queried dispatches. Its syntactic difference earned no
  violation. This says nothing about allocation outside the grid.

## Reviews

The [three initial assignments](challenge_run/review/inputs.jsonl)
exercise all four original states and multiple approval routes.
Their 192 paired orders stay separate from discovery.

| Decision | Changed permission | Changed state | Same state, changed reasons |
|---|---:|---:|---:|
| Dispatch | 1 | 4 | 12 |
| Replenishment | 2 | 8 | 8 |
| Discount | 1 | 4 | 4 |
| Total | 4 | 16 | 24 |

**A limitation of the original orders.** The graph for each family
shares intermediate decisions across departments. Only dispatch
exercised two such consumers together. The initial edited replenishment
and discount policies also left just one positive route on these orders.
All original inputs, calls and answers remain as recorded in `16aae58`.

We registered two [additional pairs](challenge_run/controls/inputs.jsonl)
in that commit and then ran them. Both versions of both pairs exercise
two minimal positive routes, all four states and a shared result used
by two departments. Finance and Shipping use the sale on a five-rule
replenishment path. Sales and Management use the quote on a three-rule
discount path. These [128 controls](challenge_run/controls/summary.json)
are outside the 192 reviews. The stricter check applies to future final
reviews. Its failure blocks the affected comparison.

## Verification and limits

* All 18,816 initial calls and 256 extra calls completed on whole
  graphs with 100–101 rules. The [collector](collect_challenge.py)
  started a fresh child per pair. The largest child used 32,804 KiB
  resident memory. See [discovery](challenge_run/discovery/environment.json),
  [review](challenge_run/review/environment.json) and
  [control](challenge_run/controls/environment.json) receipts. These
  are reference construction costs only.
* Each native result contains the original request and every table's
  ordered matching row IDs and conclusions. Each record stores its
  version, order, mask, amount, day, native timing and stage lists.
  The assignment supplies the report bindings and literal conclusions.
  Collection checked exact JSON reconstruction for every result. This
  run uses native collect outputs without the optional node debugger.
* The [checker](check_challenge.py) regenerates assignments and checks
  every matching and absent row against the source, including the
  intermediate dependencies. It compares the two final signs with
  [separate business predicates](challenge_reference.py) written for
  these domains. The checker shares the source generator and assignment
  definitions. No competitor supplies expected answers. Disagreement,
  missing calls and failed runs prevent complete grading.
* For discovery each answer line records one pair. Each cell encodes
  the masks supplying each sign and those violating the obligation as
  hexadecimal bit sets. Bit `m` describes order mask `m`. Review answers
  list every minimal reason and edit as masks in the assigned report
  order. A reason can use the sixth report. An edit can toggle only
  the first five. The [tests](test_challenge.py) independently recount
  native results, derive counterexamples by set operations and check
  all review subsets and editable destinations.
* All 21 pair fingerprints were distinct. The [generator](challenge_cases.py)
  normalizes incidental names and ordering. Distinct fingerprints
  do not imply distinct behavior. One author saw the generator, source
  edits and development labels. No isolated adapter or hidden-case
  author worked on this step. The assignment files exclude labels,
  recipe indices and counterexamples. Give discovery methods only their
  assigned inputs. Keep review orders, raw outputs and reference files
  separate. These public development cases cannot establish blindness.
* No held-out or confirmation cases have been drawn. Their generation
  depends on the first [implementation freeze](protocol.md#selection-and-independence).
  The maintenance request remains reserved until Step 45.18. These
  finite checks establish neither unrestricted equivalence nor the
  usefulness of Logibra versus another implementation.

## Reproduce

From the repository root, verify the original recordings and separate
controls offline with the Python standard library and Dune.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

For fresh source execution on Linux x86-64, use the existing
[optional ZEN pin](../compare/requirements.txt). Installation needs a
wheel. Execution is local. Keep the new directory and compare answers
and summaries, since elapsed times vary.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
cd bench/northstar
for task in discovery review controls
do
  timeout -k 1s 1800s prlimit --as=805306368 -- "$py" -EB collect_challenge.py "$task" "$trial_dir/run"
done
timeout -k 1s 1800s prlimit --as=805306368 -- python3 -ESB check_challenge.py "$trial_dir/run" "$trial_dir/answers.jsonl" > "$trial_dir/summary.json"
timeout -k 1s 1800s prlimit --as=805306368 -- python3 -ESB check_challenge.py --controls "$trial_dir/run" "$trial_dir/controls.jsonl" > "$trial_dir/controls.json"
diff -u challenge_run/answers.jsonl "$trial_dir/answers.jsonl"
diff -u challenge_run/summary.json "$trial_dir/summary.json"
diff -u challenge_run/controls/answers.jsonl "$trial_dir/controls.jsonl"
diff -u challenge_run/controls/summary.json "$trial_dir/controls.json"
printf '%s\n' "$trial_dir"
```
