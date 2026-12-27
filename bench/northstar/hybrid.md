# Term Logibra · What did a second engine add to a ZEN review?

Step 45.15 · [Registration](hybrid-protocol.md) · [Scores](hybrid_run/summary.json)
· [Attempts](hybrid_run/attempts.jsonl) · [Evidence trials](hybrid_run/evidence.jsonl)
· [Host and versions](hybrid_run/environment.json)

**Keep the Python reviewer for these tables.** All three workflows
recovered every required result. Replacing indexed derivation with
Logibra took 2.19 times the total elapsed time. Adding a separate
Logibra check after the completed baseline cost another 20.502 seconds
and caught zero additional errors on the eleven public challenges.

Logibra supplied an explicit proof with signed applications, bindings
and parent links. The practical question is whether anyone needs that
artifact enough to pay for its construction, translation and replay.
These familiar synthetic cases cannot answer that. This is a rehearsal.
The two reserved sets and repeated timing comparisons remain unopened.

## A translation error that survives proof replay

The [director policy](zen_run/director.json) requires both a waiver and
a director's signature on credit route D02. We removed Director from
the imported condition, keeping the original graph, policy ID, order
tag, vocabulary and question fixed. We generated all 512 altered answers
with indexed Python and separately with Logibra.

| Reports in addition to sale, stock and positive insurance | Original ZEN | Altered translation | What exposes the error |
|---|---|---|---|
| Current, order 15 | Support alone, dispatch | Support alone, dispatch | Compare the unused rule body |
| Waiver, order 23 | Neither, withhold | Support alone, dispatch | D02 fired without Director, enabling D03 |

On [order 15](hybrid_run/evidence.jsonl#L45), the action, applicable
rows, reasons and all five minimal edit lists remained identical.
A reviewer checking only the business receipt could accept the wrong
model. The extra Python comparison of eligible rows caught it. The
independently rebuilt logical request caught it too. On
[order 23](hybrid_run/evidence.jsonl#L19), the new derivation made
the difference between withholding and dispatch.

For both orders the native proof passed embedded replay. It proved
the altered rules faithfully. Supplying the original expected request
returned `different_request`. The separate source reader identified a
translation mismatch. The unmodified ZEN trace remained valid throughout.
The [altered proof archive](hybrid_run/director-drop-replace.jsonl) and
[altered indexed answers](hybrid_run/director-drop-index.jsonl) also
matched the earlier original policy, which had no Director condition.
These extra fixture builds took 0.978 s and 0.345 s respectively and
are excluded from the intact workflow costs.

## What was counted

Each comparison needs both versions, all applicable rows, the state
and action, all minimal reasons, withdrawals, additions and permission
reversals, plus successful external checks. The public original is
shared across two amendments. Activation controls stay separate.

| Workload | Assigned comparisons | ZEN with Python | ZEN with Logibra substituted | ZEN with both |
|---|---:|---:|---:|---:|
| Public dispatch | 1,024 | 1,024 | 1,024 | 1,024 |
| Development | 192 | 192 | 192 | 192 |
| Activation controls | 128 | 128 | 128 | 128 |

All 2,176 distinct versioned inputs matched the earlier direct
[Python](python.md#review-and-history-checks) and
[Logibra](logibra.md#what-finished) records and the independent business
answers. All 54 stages and 56 new evidence checks finished. No incorrect
decisions, unresolved reference labels, work refusals or timeouts here.
The earlier discovery timeouts stand.

Each of the five methods now has 11 accepted intact controls and 11
rejected challenged records. The first nine pairs for direct Python,
direct Logibra and ZEN with Python come from [Step 45.14](external.md).
The two hybrids received all eleven pairs. For the remaining two
pairs the workflows reuse their corresponding component's records.
The indexed controls include a new eligible-row list. The older
receipts alone lack that information. In the combined workflow both
components faced the corresponding change in their own format.
This tests the marginal detection of the same business problems.
It cannot measure how often two independent people make different
modeling errors. A Python row receipt cannot express a damaged native
proof link. Its corresponding challenge removes a necessary source row.

## Where the time went

One fresh ZEN execution per versioned order, with tracing enabled,
was charged to every workflow. Each sum includes preparation, process
startup, extraction, serialization, independent checking and applicable
replay. The extra check runs after the baseline. The last column includes
that baseline once. Times are seconds summed over version batches.

| Population | Shared ZEN stage | ZEN with Python | ZEN with Logibra substituted | Extra check alone | ZEN with both |
|---|---:|---:|---:|---:|---:|
| Dispatch | 2.435 | 5.271 | 10.907 | 5.590 | 10.861 |
| Development | 3.378 | 6.311 | 13.861 | 9.288 | 15.599 |
| Activation controls | 1.878 | 3.787 | 8.938 | 5.623 | 9.411 |
| All 13 batches | 7.692 | 15.369 | 33.706 | 20.502 | 35.871 |

The shared stage spent 2.739 s in ZEN calls. The rest includes startup,
reading graphs, request preparation, extracting results, packing and
checking the lossless trace representation and writing it out.
The review increments were 7.677 s for Python and 26.014 s for
substitution. The largest charged batch took 4.272 s of 12 s allowed.
The largest recorded worker peak was 36,896 KiB. These single runs
describe this machine and harness, including process overhead.

The indexed evaluation calls that substitution removed totaled **0.051 s**,
about 0.34% of baseline elapsed time. Index setup is included in broader
preparation. Substitution spent 0.202 s translating individual orders,
6.233 s in native derivation calls including transfer, 4.865 s checking
proofs against the expected translation and 4.986 s in expected replay.
These do not include every cost. Native calls include compilation,
asking, checking and exporting. Their separate CPU counters overlap
elapsed times. Even removing all native derivation time in this run
would leave the remaining substitution costs above the baseline.

The 13 separately supplied version assignments occupied 2,376,910
bytes, including repeated policy context. The common packed traces
occupied 8,140,706 bytes. Indexed review added 606,328 bytes. The
substitute added 4,236,478 bytes to the traces. The additional proof
check added 4,029,188 bytes to the baseline. Each native pass exported
57,515,810 bytes of canonical proof before factoring. The two passes
issued proofs separately. Their restored bytes matched on these inputs.

## Who checks what

* The [worker](hybrid_worker.py) reads whole policies and validates the
  registered collect grammar. The indexed evaluator propagates eligible
  matches. The substitute translates to named support and asks Logibra
  for every applicable signed instance, checking the row numbers,
  binding and sign. Both must agree with the same ZEN hits. The host
  handles date and price selection and uses [common code](python_model.py)
  for all reasons and edits. Substitution removes only the indexed
  derivation. ZEN execution, trace checks and host analysis remain.
* A [fresh process](hybrid_check.py) reconstructs original inputs and
  checks trace nodes, guards, references, signed outputs and handoffs.
  The [separate source reader](review_source.py) independently checks
  eligible rows, every reported hit and the complete families by
  enumerating masks. Python exposes its eligible rows directly.
  [Logibra's proof reader](review_native.py) checks the request, mapped
  rules, facts, applications and parent links. Expected replay reruns
  the native verifier, which shares the OCaml implementation.
* The add-on issues fresh proofs and compares their applications and
  signs with the already checked Python result. It checks the expected
  translation and replays the proofs. It reuses the accepted baseline's
  trace validation, explanation and edits. All methods require a trusted
  assignment and the same meaning for presence, guards, signs and
  edit rights. No check establishes that a business approved those rules.
* [Offline grading](grade_hybrid.py) rechecks the archived traces and
  proofs without running ZEN again. It compares both direct results
  and the separate business predicates, checks the altered model,
  reproduces each challenge, and reconciles shared costs and budgets.
  A timeout before launch counts zero processes for that worker.
  A worker killed before reporting its own children leaves only a
  lower bound on process count. Neither occurred in this run.
  It shares archive readers and verification code with the timed pass.
  A second process alone supplies no independent semantics.

## Reproduction

From the repository root, verify the saved results offline with Python's
standard library and the OCaml switch. This includes the earlier trials.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

For a fresh descriptive run on Linux x86-64 use a clean checkout,
OCaml 4.14.5, Dune 3.25.0 and the same optional wheel. The collection
code was frozen at `92d323a` and results sealed at `7a00752`.
Durations, byte counts with timings and process peaks can vary.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
revision=$(git rev-parse HEAD)
timeout 600 opam exec -- dune build bench/northstar/support_driver.exe bench/northstar/review_replay.exe
bin="$PWD/_build/default/bench/northstar"
opam exec -- "$py" -EB bench/northstar/collect_hybrid.py "$trial_dir/run" "$bin/support_driver.exe" "$bin/review_replay.exe"
python3 -ESB bench/northstar/grade_hybrid.py "$trial_dir/run" "$bin/review_replay.exe" "$revision" > "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
