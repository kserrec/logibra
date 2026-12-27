# Term Logibra · Northstar dispatch reference

Step 45.2 · [Registered protocol](protocol.md#public-controls-and-history)
· [Business brief](../../PLAN.md#one-business-and-a-concrete-test)
· [All 1,536 expected answers](fixtures/dispatch.jsonl)

## What changed

All registered counts matched. Each edit changed permission to
dispatch for **two of 512 orders**. In six more orders the evidence
for dispatch changed while an objection still prevented dispatch.
Another 24 kept their state but changed their minimal reasons.
Each comparison starts with the original policy.

| Version | Support alone | Opposition alone | Both | Neither |
|---|---:|---:|---:|---:|
| Original | 12 | 348 | 36 | 116 |
| Director required | 10 | 354 | 30 | 118 |
| Promotion bypass | 14 | 342 | 42 | 114 |

**Exploratory finding.** For each edit, 134 orders changed the set
of minimal ways to reverse the action. Eight changed state, six kept
their state but changed reasons, and **120 kept both state and reasons**.
We counted this breakdown after generation. It was outside the
registered predictions.

Order 7 illustrates the last group. It has a sale, stock and positive
insurance. There is no credit clearance and no objection. Every version
returns neither, with no reasons for either sign.

| Version | Minimal changes that permit dispatch for order 7 |
|---|---|
| Original | Add Current, or add Waiver |
| Director required | Add Current, or add Waiver and Director together |
| Promotion bypass | Add Current, add Waiver, or add Promotion |

Promotion alone does not establish credit clearance. It bypasses the
check. These are changes to hypothetical reports under the public
exercise's permissions. They say nothing about who can change a real
order. No competing implementation was run or scored.

## How to read an answer

Each JSON line identifies a version and one order by `mask`. The first
512 lines use `original`, then `director`, then `bypass`. All nine flags
are supplied. Add the weights of the reports present to obtain a mask.

| Report | Sale | Stock | Insurance | Current | Waiver | Director | Hold | Adverse | Promotion |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Weight | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 |

`credit` records the intermediate clearance. `state` covers the two
independent signs. `dispatch` is true only for `support-only`.
Each sign has three lists of masks, sorted by numeric value.

* `reasons` lists minimal sufficient subsets of the present reports.
* `withdraw` lists minimal sets to remove to eliminate a present sign.
* `add` lists minimal sets to supply to establish an absent sign.

`reverse` lists minimal sets of reports to toggle to change permission.
Apply one mask by exclusive OR with the starting mask. Every set is
minimal by inclusion. One solution may contain more reports than
another. An empty list means no such set. A zero mask denotes an empty set.

For order 87 under the director rule, Hold opposes dispatch. Waiver
lacks Director. Withdrawing Hold alone gives neither. Adding Current
or Director alone gives both. The two minimal reversals are 72 and
96, withdrawing Hold together with adding Current or Director respectively.

## Checks and reproduction

The [generator](dispatch_oracle.py) evaluates handwritten predicates
once per version and order. For every starting order it considers all
512 destinations, including the unchanged order, making 786,432 ordered
comparisons across the three versions. It also checks all subsets for
both signs and discards any candidate with a sufficient proper subset.

The [cross-check](test_dispatch.py) starts from independently listed
routes. It constructs withdrawals by blocking each active route and
additions from missing route members. For a withheld action, remove
every active objection and complete one positive route. This calculation
works because the two objection reports are independent of the positive
routes in this example. It shares the brief, mask convention and Python
runtime with the generator. Neither calculation uses a candidate engine.

Run from the repository root. The offline check regenerates the fixture
in the build directory, compares it with the saved bytes and tests every
field, including examples with omitted dependencies or alternatives.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

To print the fixture directly using only Python's standard library, run

```sh
python3 -ESB bench/northstar/dispatch_oracle.py
```
