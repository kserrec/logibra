# Term Logibra · What would change the decision?

Step 45.13 · [Registration](edits-protocol.md) · [Scores](edit_run/summary.json)
· [Source runs](edit_run/attempts.jsonl) · [Host and revisions](edit_run/environment.json)

**A proof can explain why an order qualifies and still give poor
guidance on what would change that decision.** In 40 of the 144 public
inputs with support, a reviewer using every cited Logibra proof could
pick a withdrawal that left support intact. Reconstructing every route
from the applications gave the exact withdrawals on all tested inputs.

The three saved workflows agreed on every complete list with fresh
GoRules ZEN execution and the independent business answers. Indexed
Python, ZEN with Python and Logibra all used the same earlier
[host search](python_model.py). These cases show no coverage advantage
for Logibra. They also show why review tools should check suggested
changes against the source policy.

## Three different questions

On [director order 87](edit_run/director.jsonl#L600) the sale, stock,
positive insurance, waiver and hold are present. The director approval
report is absent. The hold opposes dispatch. Only support **without**
opposition permits it.

| Change to the reports | Support | Opposition | Dispatch |
|---|---|---|---|
| None | Absent | Present | Withhold |
| Withdraw Hold | Absent | Absent | Withhold |
| Add Current or add Director | Present | Present | Withhold |
| Withdraw Hold and add Current | Present | Absent | Permit |
| Withdraw Hold and add Director | Present | Absent | Permit |

The first withdrawal eliminates opposition. Either addition supplies
support. Only the last two edits reverse permission minimally. Using
the [report weights](dispatch.md#how-to-read-an-answer), those two edits
are 72 and 96. Withdrawing a report never asserts its opposite.
On [director order 7](edit_run/director.jsonl#L520) the minimal choices
are Current alone or Waiver together with Director. A search for only
the fewest changed reports would lose the second option.

## What the exhaustive searches found

An input is an order under one version. Count the original dispatch
version once across the two comparisons. One solution is a set of
changes for which **no proper subset** achieves that particular effect.
Every input had a complete search. There were no stops or disagreements
with either reference or any saved workflow.

| Inputs | Reversal possible | No permitted reversal | Every reversal needs both operations | Multiple minimal reversals | Different sizes | Minimal reversals |
|---|---:|---:|---:|---:|---:|---:|
| Public dispatch, 1,536 | 1,536 | 0 | 1,044 | 420 | 78 | 2,168 |
| Development, 384 | 192 | 192 | 66 | 70 | 14 | 296 |
| Activation controls, 256 | 128 | 128 | 45 | 59 | 13 | 213 |

The middle columns overlap. In public dispatch the 1,044 mixed cases
were exactly the orders with opposition alone. All nine report bits
were editable. For each policy amendment, 134 of the 512 original
orders changed their minimal reversal lists. Eight changed signed
state, six kept their state but changed reasons, and **120 kept both
state and reasons**. The earlier [dispatch finding](dispatch.md) held
on the new source runs.

Departmental cases kept the sixth report fixed. In every version all
32 orders where it was present had an objection no permitted edit
could remove. For example, on [replenishment order 53](edit_run/ns-c5bbcd3627d6d61f-old.jsonl#L118)
a purchasing freeze opposes an otherwise supported purchase. Removing
support would leave the purchase blocked. The search held the freeze
fixed across all 32 permitted destinations. No solution here concerns
only these edit rights, the fixed policy, July 1, 2025 and 5,000 cents.

The following cells count **minimal edits / applicable inputs**. Only
a present sign can be withdrawn and only a missing sign supplied.
The 192 and 128 impossible opposition withdrawals are included in their
respective denominators.

| Population | Withdraw support | Supply support | Withdraw opposition | Supply opposition |
|---|---:|---:|---:|---:|
| Public dispatch | 592 / 144 | 1,840 / 1,392 | 1,152 / 1,152 | 768 / 384 |
| Development | 256 / 120 | 344 / 264 | 96 / 288 | 96 / 96 |
| Activation controls | 180 / 76 | 260 / 180 | 64 / 192 | 64 / 64 |

## What a reviewer might miss

On [original order 31](reason_run/records.jsonl#L94) the cited credit
parent used Waiver. Withdrawing it left [order 15](edit_run/original.jsonl#L528)
supported by Current. To eliminate support by changing credit reports
one must [withdraw both](edit_run/original.jsonl#L544). Removing Sale,
Stock or Insurance individually would also work. The same issue spans
departments. For replenishment order 21, withdrawing delegation alone
left the standing mandate in force [before](edit_run/ns-c5bbcd3627d6d61f-old.jsonl#L86)
the threshold change but eliminated support [after](edit_run/ns-c5bbcd3627d6d61f-new.jsonl#L86).

For each present sign, take the [previous readings](reasons.md) and
withdraw the smallest sets by inclusion that touch every visible route.
Count **ineffective proposals / all proposals** after checking the sign
at the resulting source input. A route with no editable report makes
that withdrawal impossible. These proposals simulate reviewers choosing
different parts of the record. The engine did not recommend them.

| Population and sign | One proof | Every root via cited parents | All applications |
|---|---:|---:|---:|
| Dispatch support | 64 / 592 | 48 / 592 | 0 / 592 |
| Dispatch opposition | 384 / 1,152 | 0 / 1,152 | 0 / 1,152 |
| Development support | 28 / 252 | 24 / 256 | 0 / 256 |
| Development opposition | 0 / 96 | 0 / 96 | 0 / 96 |
| Control support | 20 / 172 | 12 / 176 | 0 / 180 |
| Control opposition | 32 / 96 | 0 / 64 | 0 / 64 |

The cited reading also omitted 48 valid public, 24 development and
16 control withdrawals. Full reconstruction missed none. The positive
report tests here are monotone with context fixed. Any surviving
derivation after a withdrawal contains a minimal reason that was
already present before it. Blocking every such reason therefore suffices.
Reversing permission can require new reports too.

## How to check it

The [collector](collect_edits.py) used the original graphs, new input
objects and no prior hits. The [closed graph reader](python_model.py)
restricts predicates to reports, earlier results and fixed guards.
Order IDs pass through without affecting selection. Each distinct
destination was evaluated once per version. Reusing that table for
every starting order and subset is valid only with these restrictions.

Each version file in [edit_run](edit_run) starts with 512 public or
64 departmental request and response records. The same number of
search records follow in ascending mask order. State codes 0 through
3 mean neither, support alone, opposition alone and both. The two
lists under each of `withdraw` and `add` are support then opposition.
Apply a mask by exclusive OR with the starting mask. Use the report
order in [dispatch](dispatch.md), [development](challenge_run/review/inputs.jsonl)
or [controls](challenge_run/controls/inputs.jsonl).

The [search](edits.py) examined 806,912 candidate sets including empty
edits. It checked 2,410,776 strict subsets of successful candidates,
sharing comparisons across effects. The maximum for a start was 19,148
of the 262,144 allowed. The [offline check](check_edits.py) rescans
every row, checks every hit and signed result, then groups successful
destinations by effect. Every reported edit must succeed with no
successful proper subset. Every successful edit must contain a reported
one. That last test catches missing alternatives. A single verified
witness can establish possibility. An empty answer requires an
applicable question and exhaustive coverage to establish impossibility.
A stop leaves that search incomplete.

[Grading](grade_edits.py) compares the five lists with the [public
answers](fixtures/dispatch.jsonl), [development answers](challenge_run/answers.jsonl)
and [activation controls](challenge_run/controls/answers.jsonl), then
with each previous review. The check reuses input and row readers.
It does not establish that the version, translation or question was
independently authorized. That separate test comes in Step 45.14.

This single additional pass took 4.579 s including startup and export.
Timed engine calls summed to 1.650 s and subset searches to 0.680 s.
The 13 files total 3,898,836 bytes. The largest child reached 31,904
KiB resident memory. These are descriptive costs for this check.
They exclude later grading, prior method work and proof replay.
Enumeration grows exponentially in editable reports. The results
apply to these finite synthetic policies only.

## Reproduction

Verify the sealed runs, the earlier records and the [search](test_edits.py)
and [grading](test_edit_score.py) controls offline from the repository
root with Dune and the standard Python library.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

To collect in a separate directory on Linux x86-64, use the same
optional ZEN wheel. The collector records the checkout revision. Pass
that expected revision to grade a fresh run. The committed run uses
the default pinned collector `927655d`. Compare the population and
change counts. Times and native performance strings will vary.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
cd bench/northstar
revision=$(git rev-parse HEAD)
timeout -k 1s 1800s prlimit --as=805306368 -- "$py" -EB collect_edits.py "$trial_dir/run"
python3 -ESB grade_edits.py "$trial_dir/run" "$revision" > "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
