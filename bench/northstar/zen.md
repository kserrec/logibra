# Term Logibra · Northstar source execution

Step 45.4 · [Registered checks](zen-controls.md) · [Summary](zen_run/summary.json)
· [Environment](zen_run/environment.json)

GoRules ZEN 2.1.8 completed all **1,598 public requests**. All 4,457
matching rows agreed with the expected IDs and signed conclusions.
There were no unexpected hits, missing routes, stops or disagreements
on the recorded questions.

| ZEN decision graph | Requests and native traces | Matching rows | Distinct rows hit |
|---|---:|---:|---:|
| [Original dispatch](zen_run/original.json) | [512](zen_run/original.jsonl) | 1,072 | 5 of 5 |
| [Director required](zen_run/director.json) | [512](zen_run/director.jsonl) | 936 | 5 of 5 |
| [Promotion bypass](zen_run/bypass.json) | [512](zen_run/bypass.jsonl) | 1,104 | 6 of 6 |
| [January](zen_run/2025-01.json) | [62](zen_run/2025-01.jsonl) | 1,345 | 100 of 100 |

The dispatch runs cover every assignment of the nine public reports.
The January runs cover selected orders. Exercising every row leaves
many combinations of reports untested. No Logibra comparison or
performance conclusion follows from these source checks.

## What the engine did

* **Dispatch order 31.** The original graph matched both credit rows,
  D01 and D02. The director version matched only D01. Both still
  matched D03 and permitted dispatch. For order 263 the faulty version
  matched D06 with an empty credit table, allowing the promotion to
  bypass credit. The [independent answers](dispatch.md) agreed on
  credit, both dispatch signs and permission across all three runs.
* **[January order NS-1042](policies/2025-01/README.md#hand-trace).**
  The six tables returned 13, 5, 4, 3, 4 and 1 matches respectively.
  FI01 and FI02 supported credit in separate tables. SH13 supported
  dispatch, SH14 opposed it and PR11 supported replenishment. Removing
  just the hold removed FI09, SH14, MA13 and MA15. Dispatch and
  payment then had support alone. Replenishment stayed authorized.
* **Boundaries.** On January 5 the manager waiver worked at 7,500
  cents and stopped at 7,501, where the large-order director route
  became available on the other order. At 4,000 cents the campaign
  matched on January 10 through 24 at the tested dates. It missed on
  the 9th and 25th. The temporary waiver stopped on the 21st and
  the delegated purchase on the 26th. The [case definitions](zen_cases.py)
  cover 54 price and date orders alongside the two hand cases, one
  empty order and five orders with every report present.

## Executed subset and trust boundary

The [builder](zen_graph.py) extends the [single collect table](../compare/policy_protocol.md)
and [two-table payment graph](../compare/payment.py) with a linear
sequence of two or six collect tables. One input node precedes the
tables and one output node follows them. All rows in a table see
the same input. Each table passes that input through and appends its
own list under `hits1`, `hits2` and so on. A match returns literal
`row` and `result` fields. Multiple rows with the same result remain
separate. Source locations for January are in the [dependency map](policies/2025-01/dependencies.csv).

The host checks the version, order ID, exact report roster and Boolean
types before execution. The January request adds integer cents from
0 to 10,000 and a valid ISO calendar day in January 2025. The host
preserves the day string and adds its Gregorian ordinal as `day_number`.
ZEN checks the actual intervals with inclusive lower and exclusive
upper comparisons on those integers. Bounds coinciding with the
request domain need no additional guard. Blank cells impose no test.

Row conditions are conjunctive. A report cell tests `true`. A derived
condition tests whether at least one earlier list contains the exact
signed result. For example, FI06 tests the following credit input
alongside its qualified sale input.

```text
some(hits1, #.result == 'credit.support') or some(hits2, #.result == 'credit.support')
```

The engine produces matches. The host groups their signed results
by question, retaining opposition independently of support. Only
support alone permits an action. A failed run supplies no decision.
The input boundary accepts only the registered graph structures and
contents. First-hit, priority, defaults, arbitrary expressions, implicit
conversions and recursive edges are outside this experiment. This
restriction describes the benchmark adapter.

The [offline checker](check_zen.py) requires the entire graph to match
the source reconstruction, including inactive rows. It matches each
assigned request, stage input and output, hit index, guard, reference
value, final engine result and state against the [registered cases](zen-controls.md).
It detects missing, repeated or substituted orders and preserves failures
in the recordings. The [negative tests](test_zen.py) include removal
of FI02 from every handoff while FI01 still justifies the approval.

This check shares the graph builder, January reader and input conversion
with collection. The expected hits come from separate hand calculations
and the dispatch fixture. Rechecking a saved trace cannot establish
authorship, prove the engine ran or certify the translation for every
input. The native timing fields are retained as telemetry.

## Reproduce

From the repository root, check the saved records and the earlier
Northstar controls offline. This uses Python's standard library.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

For a fresh source run on Linux x86-64, install only the existing
[optional ZEN pin](../compare/requirements.txt) into a temporary Python
3.12 environment. The installation requires a wheel or network access.
Execution uses local data only. Keep the new directory for inspection.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
timeout -k 1s 12s prlimit --as=805306368 -- "$py" -EB bench/northstar/collect_zen.py "$trial_dir/run"
python3 -ESB bench/northstar/check_zen.py "$trial_dir/run" > "$trial_dir/summary.json"
diff -u bench/northstar/zen_run/summary.json "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```

The [collector](collect_zen.py) requires a new directory and runs
each case once. The recorded batch fit inside a single 12-second
outer deadline and 768 MiB address space. Each JSON line stores
the original request, elapsed nanoseconds and the native response
with its complete trace, including the actual engine input. Timing
and machine details can differ on another run. Compare the checked
counts and decisions through the summary.
