# Step 40.3 · Checking recursive rule traversal

**All 830 selections agreed** on outcomes, work, rule observations and
canonical evidence. The [parent run](rule-parent.jsonl) compares
`c409677` with `0a282d5`, which have identical release inputs.
The [private run](rule-private.jsonl) compares the same reference
with the reproducible [Step 40.2 substitution](ground.md). The latter
still changes the compiler identity and the project fingerprint.
The original pin returned `different_build`. Only the parent comparison
passes strict v1.

This [protocol](rule-protocol.md) gives future traversal changes a test
that can fail even if every answer stays the same. In a one-object
example two rules both prove Q. A later rule using Q must cite step 4.
Step 3 proves Q too, but choosing it changes the promised proof.
Both the support verifier and the evidence checker rejected that edit.

## Observations per build

| Family | Cases | Rounds | Applications | Reads | Missing | Maximum work | Proof bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tiny controls | 4 | 8 | 8 | 46 | 28 | 46,534 | 21,124 |
| One name | 2 | 3 | 2 | 8 | 4 | 13,989 | 8,434 |
| Two names | 16 | 34 | 76 | 616 | 376 | 58,736 | 128,145 |
| Three names | 512 | 1,402 | 7,248 | 77,112 | 47,358 | 199,195 | 7,798,565 |
| Both signs | 256 | 598 | 2,432 | 21,392 | 13,472 | 106,704 | 2,810,198 |
| Diamond | 8 | 32 | 80 | 8,536 | 6,960 | 859,975 | 168,705 |
| Aliases | 8 | 24 | 560 | 7,592 | 4,864 | 832,797 | 390,637 |
| Repeated variables | 8 | 16 | 64 | 784 | 672 | 133,950 | 167,627 |
| Skew | 8 | 24 | 432 | 5,992 | 3,944 | 664,185 | 340,496 |
| Irrelevant rules | 8 | 32 | 80 | 16,536 | 14,160 | 1,580,715 | 174,953 |
| **Total or maximum** | **830** | **2,173** | **10,982** | **138,614** | **91,838** | **1,580,715** | **12,008,884** |

Rounds include the final pass without a new key. Work totaled
132,309,290 units. Of 6,705 ordered bindings, 3,801 had only support,
256 only opposition, 400 both and 2,248 neither. A missing read means
the requested sign had no parent in that snapshot. It does not prove
the opposite sign.

The diamonds and their variants with five irrelevant rules gave the
same states and number of applications. The latter required 8,000
extra reads, including 7,200 extra misses. An implementation that
silently skips disabled rules could lose observations used to track
future changes. These cases quantify the cost of the current behavior.
They do not show how much time a different algorithm could save.

## What checks what

- The [Python model](rule_model.py) joins signed facts until stable,
  expanding positive identity classes. Separately it enumerates
  assignments in source order against a round snapshot, predicts all
  reasons, costs and reads, and checks the two closures agree. For the
  530 directed graphs and 256 signed masks a third check uses nonempty
  transitive paths for each explicit sign. The four tiny cases and 40
  development samples use no phase holdout.
- The [native client](rule_probe.ml) runs selection and then observes
  saturation separately. It requires the same evidence with observers,
  including the ordered parents and assignment numbers. The driver
  compares both builds with the predictions and each other. Each case
  refused one unit below completion, succeeded exactly at and one above
  it and recovered on the same compiled program. The [class tests](../../test/test_support_rules.ml)
  also stop within a disabled rule and check exact read prefixes,
  diagnostics and Unicode locations.
- Every selection passed the native checker. Each comparison included
  1,660 replays in fresh processes across builds with identical re-export,
  rejection of reversed result columns and a separate one-unit replay
  refusal. Both builds also checked the original and 52 frozen records,
  commands, engine and project controls from [40.1](baseline.md).
- This is a finite model of these binary rules and this two-column
  query. It trusts the native parser and initial indexing charge.
  The model predicts work after indexing. Full native work, including
  indexing, must agree across builds. The two native readers share
  verification code. Independent checks cover closure and ordered
  observations, not the entire evidence format, arbitrary rule programs
  or incremental session histories.

## Attempts to make the checks fail

The [five isolated changes](rule-negative.jsonl) all compiled.
The first distinction in each disposable build was the intended one.
Restoring each change passed before the next.

| Change | Smallest distinguishing input in the control sequence | Expected → observed |
|---|---|---|
| Prefer the oldest proof | `twins`, step 4 | Parent 2 → 1 |
| Omit unsuccessful observations | `missing`, first rule | One read → zero |
| Reverse the pending batch | `order`, step 5 | Reach(u1,u0) → Reach(u0,u0) |
| Increase the recorded round | `twins`, step 4 | Round 1 → 2 |
| Increase assignment work by one | `missing`, first rule | 928 → 929 |

The first draft of the model predicted 4,746 units after indexing
for `missing` against 4,748 observed. Each empty reason list still
costs one. In `repeated-40031` a previously applied ground rule costs
128 to revisit. The draft reused 160 from a different rule. Both
errors were in the benchmark. The offline tests retain both examples.

Repeated comparisons agreed before freezing the deterministic digest
`d607aa22972f9dcc1fe1349a19a8d2b15ecf097ce5b15d2de2d85e2495e37f81`.
The reader regenerates predictions and checks that digest over the
batch records excluding measurements. It checks consistency of the
recorded compiler stamp, project pin and comparison mode. Offline tests
also pin the two named candidate revisions and compiler identities.
The file stores lengths and digests in place of full proofs and traces.
These checks detect drift. They cannot authenticate the recording or
independently reproduce the native runs without rebuilding.

## Measurement context

Each row below sums the first selection per case across 56 batches
on Linux, Intel i5-8350U, OCaml 4.14.5, Python 3.12.3. Compilation,
repeat calls, tracing and evidence checks fall outside these timers.
Live words give the median of batch medians after collection. Peak
is the maximum sampled process VmHWM, which includes other client
work. Headers retain build settings, source digests, affinity and load.

| Comparison | Side | Wall ms | CPU ms | Allocated bytes | Live words | Peak KiB |
|---|---|---:|---:|---:|---:|---:|
| Strict | Reference | 536.06 | 539.87 | 286,031,456 | 15,530 | 10,488 |
| Strict | Parent | 561.85 | 564.35 | 286,031,456 | 15,530 | 10,516 |
| Private | Reference | 476.48 | 477.41 | 286,031,456 | 15,530 | 10,488 |
| Private | Prototype | 331.76 | 332.24 | 181,724,904 | 15,530 | 10,532 |

The final recordings include concurrent test activity. Before tightening
the offline memory check, the strict pair took 438.17 and 406.01 ms
and the private pair 458.63 and 333.60 ms. Allocations and deterministic
summaries agreed on repeat. Even the ordering of the identical release
inputs changed. These fixed-order observations serve as diagnostics
only. Use the [paired
trial](ground.md) for the earlier rendering decision. This step made
no optimization or capacity change.

## Reproduce

From the repository root with the locked switch, local Git history,
Linux procfs and Python 3.12, run the offline checks or rebuild in
temporary directories. The runner requires a new output path.

```sh
python3 -IB bench/performance/test_rule_oracle.py
python3 -IB bench/performance/rule_oracle.py --read bench/performance/rule-parent.jsonl
python3 -IB bench/performance/rule_oracle.py --read bench/performance/rule-private.jsonl
python3 -IB bench/performance/rule_oracle.py --fixture competing
```

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/rule_oracle.py --measure "$work/parent.jsonl"
opam exec -- python3 -IB bench/performance/rule_oracle.py --ground --measure "$work/private.jsonl"
opam exec -- python3 -IB bench/performance/rule_oracle.py --mutations > "$work/negative.jsonl"
cmp bench/performance/rule-negative.jsonl "$work/negative.jsonl"
opam exec -- dune runtest --force test/test_support_rules.exe
```

For a later committed candidate use `--candidate HEAD` with `--measure`.
A changed project identity requires explicit `--private-compiler` for
diagnosis. That mode requires a different fingerprint and a rejected
old pin. It cannot pass the strict comparison.
