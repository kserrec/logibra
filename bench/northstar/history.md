# Northstar Supply through December 2025

Step 45.5 · [Ledger](history-ledger.md) · [Summary](history_run/summary.json)
· [Source graphs](history_run/graphs.jsonl) · [Traces](history_run/records.jsonl)
· [Environment](history_run/environment.json)

**All 176 sampled comparisons kept the same decisions. Eleven of 13
targeted orders changed permissions on the effective day.** Both sets
were registered in `8ca0472` before running GoRules ZEN 2.1.8. A review
that looked only at decisions on the first set would have missed every
one of those effects.

## Same order, same day, different policy

Each of the 11 transitions has 16 orders. Both versions received the
same order ID, day, amount and 71 report flags. We checked the first
affected question and also retained all seven decisions. A state
change means gaining or losing support, opposition or both. Only
support alone authorizes an action.

| Orders | Pairs | Different matching row IDs | Any state changed | Any permission changed |
|---|---:|---:|---:|---:|
| All reports absent | 54 | 0 | 0 | 0 |
| All present | 54 | 18 | 0 | 0 |
| Seeded draws | 68 | 7 | 0 | 0 |
| Separate effective-day controls | 13 | 12 | 11 | 11 |

Empty orders cannot start a chain. With every report present, other
routes can supply the same conclusion. Some changes on the seeded
orders never reached a decision. For example, `history-06-12` lost
MA01 and FI02. FI01 still supported credit, and payment still had
opposition alone.
The controls deliberately exercise the relevant conditions. Their
success rate says nothing about the frequency of these orders in use.

* **March, 5,200 cents.** The higher freight threshold took free
  shipping away from `control-03-0`. On `control-03-1` the signed
  exception for this order kept free shipping. SH08 stopped matching,
  and MA06 and SH09 started matching. An action-only review misses
  the switch to needing a waiver.
* **June, 6,501 cents.** The manager-only waiver lost payment and
  dispatch approval. The director-only waiver gained both on a
  separate order. Counting total approvals across those two orders
  would hide the swap.
* **October, 8,500 cents.** The island pallet restriction added
  opposition to free shipping and dispatch. Both retained support,
  so both were withheld and referred to management.
* **November.** Reordering the two cross-dock conditions preserved
  the matching rows and decisions on the control. Its conjunction
  still requires both reports.

For each control, we also evaluated both versions on the day before
and the day after the boundary. Holding version and order fixed, only
February's new policy changed across the three dates. The renewed
waiver, campaign and delegated purchase started on February 1. All
39 separate calendar selections agreed with the explicit version for
that day. These additional executions stay outside the 176 pairs.

## Whole policies

The [builder](history.py) applies [15 amendments](policies/changes.csv)
to [January](policies/2025-01/README.md). Each graph carries one month
of policy. Choosing the version explicitly allows comparison throughout
2025. Undated rules remain available, while an explicit expiry still
applies. Each row retains its ID and the file and line of its latest
definition. The prefix identifies the department. Replacements keep
their slot. SA19, CO14 and MA18 are additions.

| Month | Rules | Fields | Dependency links | Reachable in month | Distinct rows seen in this recording |
|---|---:|---:|---:|---:|---:|
| Jan | 100 | 253 | 128 | 100 | 92 |
| Feb | 100 | 252 | 128 | 100 | 97 |
| Mar | 100 | 252 | 128 | 100 | 98 |
| Apr | 100 | 252 | 128 | 100 | 99 |
| May | 100 | 253 | 128 | 100 | 98 |
| Jun | 100 | 253 | 128 | 100 | 99 |
| Jul | 101 | 259 | 131 | 101 | 100 |
| Aug | 101 | 259 | 131 | 101 | 100 |
| Sep | 101 | 260 | 131 | 101 | 100 |
| Oct | 102 | 263 | 132 | 102 | 101 |
| Nov | 102 | 263 | 132 | 102 | 101 |
| Dec | 103 | 267 | 133 | 103 | 102 |

All 103 distinct IDs can participate in a path to a question in each
month where they exist. The [dependency check](policy_map.py) requires
one feasible day and price along the path. The longest chain has six
rules in each graph, for example SA01 → SA04 → SA09 → FI06 → SH13 →
MA15. Reachability does not establish that a rule is necessary for a
decision. Observed counts include explicit comparisons outside the
effective month.

For one order each rule has one possible binding, hence 100–103 per
snapshot. Fields count one logical head per rule, each prerequisite
and each active comparison. All 12 graphs ran whole. No partitioning
or oversized source case occurred. These counts precede translation.
Step 45.8 must still check Logibra's [field limit](../../lib/tfl/rule_syntax.ml)
and execution budgets on the actual translated policies.

## What the recording establishes

The [collector](collect_history.py) made 352 sample calls, 78 paired
control calls and 39 calendar calls under a single 12-second deadline
with 768 MiB virtual memory. All completed. Peak resident memory was
48,480 KiB. The [offline checker](check_history.py) matched all 16,964
row hits, all non-hits, table handoffs and signed decisions against
the [assigned requests](history_cases.py) and [reference](history_reference.py).
The latter starts with January, uses separately written predicates
for each change and applies rules until no new fact follows. It shares
the January reader with the graph builder.

Each record retains the request, elapsed nanoseconds and native result.
The [trace reader](history_trace.py) expands shared table inputs,
outputs and references. A native guard is stored at first use per
version. Collection compared the expanded JSON with the full original
response on every call. Rechecking can detect a different request or
trace. It cannot authenticate the run, establish all minimal reasons,
prove preservation on untested orders or rank competing systems.

## Reproduce

From the repository root, verify the saved study using the Python
standard library and Dune. This includes the [negative tests](test_history.py)
and a separate recount directly from final native outputs.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

For a fresh run on Linux x86-64, install the [optional engine](../compare/requirements.txt)
in a temporary environment. Installation needs an available wheel.
The run itself is offline. Compare summaries since native timings vary.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
timeout -k 1s 12s prlimit --as=805306368 -- "$py" -EB bench/northstar/collect_history.py "$trial_dir/run"
python3 -ESB bench/northstar/check_history.py "$trial_dir/run" > "$trial_dir/summary.json"
diff -u bench/northstar/history_run/summary.json "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
