# Term Logibra · Maintaining a director waiver across departments

Step 45.18 · [Registered brief](maintenance-protocol.md) ·
[Amendment](maintenance/pilot.csv) · [Results](maintenance_run/summary.json)

**All five workflows took the same policy edit.** The indexed Python
reviewer, Logibra and their three combinations with GoRules ZEN each
checked 640 of 640 comparisons. No evaluator, translator, native driver
or checker needed a rule-specific edit. The [shared source loader](maintenance_policy.py)
took 21 new lines. Logibra supplied an additional proof, without reducing
the number of places where the policy had to be maintained.

The [ledger](challenge-ledger.md) reserved one requirement. It did not
specify a concrete change or draw. The author designed this July pilot
after seeing the earlier results and committed the brief at `9105340`
before implementing it. This is one synthetic maintenance exercise,
with a shared author and shared infrastructure. It establishes neither
a blind comparison nor relative developer productivity.

## What changed for an order

Fork the 100-rule April snapshot for explicit evaluation on the same day.
During July, on orders from $50 through $75, [Management](maintenance/pilot.csv#L2)
can issue an early director authorization scoped to that order.
[Finance](maintenance/pilot.csv#L3) accepts it only with positive coverage
from Compliance. A current account and the ordinary waivers are still
valid. A hold or adverse report can still block dispatch.

Take the July 1 dispatch review at $50. The sale, mainland route,
insurance and waiver scope are given. The following are changes to
the six variable reports. The saved [old](maintenance_run/review/reserved/ns-de9b82065138aab8-old-index.jsonl)
and [new](maintenance_run/review/reserved/ns-de9b82065138aab8-new-index.jsonl)
receipts store the minimal edits in their final line.

* With **stock only**, both versions withhold dispatch. The old
  reviewer suggests adding a current account report or a signed
  manager waiver. The new reviewer can also suggest a director
  signature. The decision and its current reasons agree while the
  ways to reverse it change.
* With **stock and the director signature** (mask 10), the
  [old receipt](maintenance_run/review/reserved/ns-de9b82065138aab8-old-index.jsonl#L12)
  has neither sign. The [new receipt](maintenance_run/review/reserved/ns-de9b82065138aab8-new-index.jsonl#L12)
  permits dispatch. MA19 supplies the authorization, FI17 clears
  credit, FI06 supports payment and SH13 supports dispatch.
* Add **a manual hold** (mask 11). The pilot now supplies support
  alongside opposition. Both versions still withhold dispatch.
  Add a current account to mask 10 instead (mask 14) and both permit
  dispatch, but now there are two sufficient routes instead of one.

## Regression results

Each comparison covers a single order in both versions, with all source
rows, both signs, action, minimal reasons, additions, withdrawals and
permission reversals. There were 512 payment comparisons and 128 dispatch
comparisons. The two graphs were also executed separately for all 1,280
versioned inputs. No unresolved labels, incorrect results, partial
reviews, unsupported cases, missing tools, work refusals or timeouts.

| Question and boundary | Orders | New support | Newly permitted | Same signs, new reasons | Changed edit lists |
|---|---:|---:|---:|---:|---:|
| Payment on July 1 at $50 and July 31 at $75 | 128 | 4 | 2 | 12 | 28 |
| Payment on July 15 at $50 and $75 | 128 | 4 | 2 | 12 | 28 |
| Payment on June 30 at $50 and August 1 at $75 | 128 | 0 | 0 | 0 | 0 |
| Payment on July 15 at $49.99 and $75.01 | 128 | 0 | 0 | 0 | 0 |
| Dispatch on July 1 at $50 | 64 | 4 | 1 | 12 | 28 |
| Dispatch on August 1 at $50 | 64 | 0 | 0 | 0 | 0 |
| **All** | **640** | **12** | **5** | **36** | **84** |

The columns overlap. No permission or support was lost. Opposition
never changed. Of the 84 orders with different minimal edits, 55 had
different ways to reverse permission. Counting only the first difference
in the order below gives disjoint groups.

| First difference | Orders |
|---|---:|
| Permission | 5 |
| Sign with the same permission | 7 |
| Reasons with the same signs | 36 |
| Edits with the same signs and reasons | 36 |
| Applied rows alone | 44 |
| No difference in the checked content | 512 |

MA19 fired 96 times and FI17 fired 64 times. This is why testing an
authorization separately from its use matters. In the payment domain
coverage can be absent. An authorization can exist without clearing
credit. All five workflows exposed the same distinctions.

## Maintenance accounting

Compare to the [45.16 freeze](reserved_run/freeze.txt). The authored
policy is one new CSV file with two rows and a header. The historical sources
and the existing rule definitions stayed intact. The loader validates an additive version,
uses the existing row parser and rebuilds the dependency order. Count
both files, **24 lines added, zero deleted**, for each workflow.
They are shared files, so adding those costs across methods would
count the same work five times.

| Work shared by all methods | New files | Added lines | Role |
|---|---:|---:|---|
| Pilot amendment | 1 | 3 | Policy-specific source |
| Additive source loader | 1 | 21 | Reusable within the Northstar row format |
| Assignment construction | 1 | 74 | Regression domains, ordering and original control |
| Independent brief | 1 | 42 | Separate expression of the policy for testing |
| Collection and replay | 2 | 131 | Frozen runner orchestration and stale-record challenges |
| Offline grading | 1 | 231 | Study-specific validation and measurement |
| Tests | 2 | 168 | Boundary, source and evidence controls |

Physical lines include comments and blanks. The last five categories
are research and regression support. They add 646 lines in seven files.
Dune integration changed one existing file with 36 lines added and
one removed relative to Step 45.17. Keep generated recordings, reports
and the code graph separate. The [summary](maintenance_run/summary.json)
records the per-file counts. No engineer hours or financial costs were
measured.

There is one handwritten operational expression of the change. A second,
independent [business predicate](maintenance_reference.py) restates it
for regression checks. The tests also contain explicit expected examples.
No method needs a second manually maintained operational waiver rule.
The graph emitter produced two distinct documents, repeated across ten
assignment cells. The amendment expanded the canonical graph from
111,894 to 116,037 bytes. Two rows were added to the first two tables.
New columns changed the serialization of 73 existing rows. No existing
row moved or changed its authored conditions. The Logibra paths generate
another representation of each eligible rule for each request. They
still need to verify that translation.

| Workflow | Newly required packages | Existing execution dependencies beyond Python | Checked reviews | Charged seconds | Stored evidence bytes |
|---|---:|---|---:|---:|---:|
| Indexed Python | 0 | None | 640 | 5.635 | 522,008 |
| Logibra | 0 | Native support and replay programs | 640 | 25.867 | 5,992,654 |
| ZEN with Python | 0 | ZEN | 640 | 17.164 | 14,515,851 |
| ZEN with Logibra | 0 | ZEN and both native programs | 640 | 38.009 | 19,986,607 |
| ZEN with both | 0 | ZEN and both native programs | 640 | 43.160 | 20,391,952 |

The native programs use the existing TFL library and Yojson. The driver
also uses Unix. The shared experiment launcher checks the complete
[benchmark environment](../compare/requirements.txt) including Z3,
Hypothesis and sortedcontainers. Those three are unused in the review
algorithms. These are single-pass execution costs including checking.
The hybrid workflows share ZEN work and the combined method also
uses the completed Python review. Each applicable total includes its
prerequisites once. Evidence sizes are stored artifacts after factoring,
excluding separately retained sources. Use [Step 45.17](timing.md)
for paired timing comparisons.

## Replaying earlier evidence

The [saved July control](reserved_run/review/heldout/inputs.jsonl#L5)
uses the April graph on side zero. We used the original identifiers,
policy, order, date, amount, other version and observation assignment
to review the old bytes. Then we compared the newly generated old-side
claims under the separate maintenance assignment. All 64 originals
passed per workflow. All 64 regenerated claims matched per workflow.
The added proof in the combined method supplies rows and signs. Its
complete reasons and edits come from the checked baseline.

| Workflow | Accepted original records | Elapsed seconds for the 64 checks |
|---|---:|---:|
| Indexed Python | 64 | 0.126 |
| Logibra | 64 | 0.722 |
| ZEN with Python | 64 | 0.270 |
| ZEN with Logibra | 64 | 0.869 |
| ZEN with both | 64 | 1.048 |

For the [stale controls](maintenance_run/replay.json), we changed
only the policy content on side zero while retaining the old version
label and original requests. We tested masks 0 and 10, one with an
unchanged decision and one with a new permission. All ten component
checks rejected the old assignment. All six native proof checks accepted
the embedded argument but rejected replay against the amended request.
The separate source comparison rejected the stale mapping as well.

The assignment digest relies on the reviewer supplying the intended
source and request. It does not authenticate their origin. Native
replay uses the same Logibra engine. The external checker independently
rebuilds rule meaning within the restricted collect grammar. The
[reference calculation](maintenance_reference.py) uses the written
brief plus the existing subset routine. Sharing a policy reader, author,
input domain or assumptions limits independence.

## What this shows

Confidence is high in the observed edits, outcomes and replay behavior
within the selected domains. This example favors maintaining one source
of truth. All reviewers consume that same representation. A straightforward
Python reviewer already exposes the changed reasons and remedial actions
here. There is no demonstrated maintenance advantage for adding Logibra.
An organization might separately require native proof records. Whether
reviewers benefit enough from them remains an external question.

The amendment is additive, acyclic and expressible in the existing
language. It exercises two departments and a dependency on a third.
It introduces no new input type, action semantics or engine feature.
A requirement that changes the grammar, how conflicts are resolved or
the evidence format could impose different costs. One shared change
cannot establish comparative productivity. The ten cells cover selected
boundaries. Other calendar days, amounts and orders remain untested.

## Verify or reproduce

The [collector](collect_maintenance.py) ran once at `c4ecf0c` using
the [45.16 methods](reserved-protocol.md). All old source files and
policy rows were retained. Native executable digests matched 45.16.
The [review inputs](maintenance_run/review/reserved/inputs.jsonl),
[attempts](maintenance_run/review/reserved/attempts.jsonl),
[host record](maintenance_run/review/reserved/environment.json),
[archived checks](maintenance_run/replay.json) and
[separate ZEN runs](maintenance_run/reference-review/reserved/attempts.jsonl)
were committed at `6c0afa0` before scoring. The longest charged
two-version review batch was 4.576 s of 12 s. The 768 MiB process
limit, native work limit and per-method row caps remained in force.

From the repository root, rebuild the [summary](maintenance_run/summary.json)
and verify the original assignments, records, challenges and expected
native replays offline. The second command also checks previous steps.
Neither requires the optional review engines to be installed in Python.

```sh
opam exec -- dune build @bench/northstar/maintenance --sandbox=copy
opam exec -- dune build @bench/northstar/verify --sandbox=copy
```

For a separate measurement, use the Step 45.18 checkout with its Git
history on Linux x86-64. The collector requires CPython 3.12,
OCaml 4.14.5, Dune 3.25.0, the earlier executable hashes and the
[pinned benchmark packages](../compare/requirements.txt). Installing
wheels requires a local cache or network access. Run the trial offline.
Preserve the new raw directory before grading. Load, elapsed time and
stops can vary.

```sh
set -e
trial=$(mktemp -d)
ns="$PWD/bench/northstar"
bin="$PWD/_build/default/bench/northstar"
revision=$(git rev-parse HEAD)
uv venv --python 3.12 "$trial/venv"
py="$trial/venv/bin/python"
uv pip install --python "$py" --only-binary :all: -r bench/compare/requirements.txt
timeout 600 opam exec -- dune build bench/northstar/support_driver.exe bench/northstar/review_replay.exe
opam exec -- "$py" -EB "$ns/collect_maintenance.py" "$trial/run" "$bin/support_driver.exe" "$bin/review_replay.exe"
```

Grade that recording separately in the same shell.

```sh
python3 -ESB "$ns/grade_maintenance.py" "$trial/run" "$bin/review_replay.exe" "$revision" > "$trial/summary.json"
```
