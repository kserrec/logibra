# Term Logibra · Direct Northstar evaluation

Step 45.8 · [Registration](logibra-protocol.md) · [Study](protocol.md)
· [Python](python.md) · [Summary](logibra_run/summary.json)
· [Attempts](logibra_run/attempts.jsonl) · [Environment](logibra_run/environment.json)

**All eight faulty changes produced valid counterexamples. All 16
discovery batches timed out during replay.** Indexed Python found the
same eight faults and completed all 16 checks. On these small grids
the extra proof record cost time and added no detection. For this
rehearsal I would keep the simpler Python workflow. The primary
comparison of two ZEN reviews on unseen cases is still open.

## What finished

| Assignment | Logibra result | Elapsed | Direct Python elapsed |
|---|---|---:|---:|
| Development discovery | 0/16 batches finished, 8 valid partial detections | 192.046 s | 6.691 s |
| Shipping | 2/2, restriction preserved and bypass detected | 0.493 s | 0.360 s |
| Development reviews | 192/192 matched | 6.118 s | 0.677 s |
| Additional controls | 128/128 matched | 4.014 s | 0.428 s |
| Public dispatch | 1,024/1,024 comparisons matched | 4.210 s | 0.612 s |
| Monthly history | 176/176 sampled pairs matched | 9.688 s | 2.094 s |

Each development pair covered 576 candidate orders. All 9,216
comparisons finished at the producer, including witness selection and
source confirmation. The fresh checker replayed 9,302 of 18,432
versioned proofs before the deadlines, ranging from 219 to 1,062 of
1,152 per pair. It never reached the final full-batch source scan in
discovery. Two facts matter for interpreting this result.

* The [scoring rule](protocol.md#scoring) credits a source-confirmed
  violation. There were eight detections in eight violating pairs, zero
  misses and zero invalid counterexamples. All eight first violations
  had both native replays within time. All eight are partial results.
  Counting every interrupted check as a miss would lose valid witnesses.
  No discovery batch delivered the entire checked record on time.
* For the eight compliant pairs, the producer predicted preservation
  on the grids. The timed workflow established **zero** complete
  preservation results. All eight remain inconclusive. There were no
  false alarms or false preservation claims. The eight families each
  had one partial detection and one inconclusive compliant pair.

All 37 discovery witnesses across event categories had fresh traces
in both original versions. Both native proofs were replayed within
time for 35. On the [faulty freight threshold](logibra_run/discovery-logibra-ns-8d851f2db96931c0.jsonl),
the first violation was order index 80. The checker stopped after 219
versioned proofs, before orders 144 and 154. The two shipping pairs
added five fully checked witnesses.

After sealing the runs, all 21,024 versioned proofs replayed offline
against the expected translation. All 183,730 rule applications agreed
with the source checks. Dates, amounts, masks, order, first changes and
reported results agreed with direct Python. There was no observed loss
of a signed intermediate result on the tested orders. Offline checking
gives no extra credit against the deadline.

**What “matched” means.** The timed review checker verifies proofs,
rows, signs and permissions. The offline grader compares the actual
lists of sufficient report sets, withdrawals, additions and minimal
action reversals with the reference tables. In a reviewer's in-memory
test a substituted reason or action reversal passed the timed scan
and failed offline grading. The 192 matches establish agreement.
Complete independent verification of those lists within the deadline
remains untested.

All 35 batches were attempted. The full and supported populations
coincided. No invalid inputs, unsupported cases, unknowns, work
refusals, memory limits or process errors occurred. History samples
cannot establish equivalence. No case here was blind.

## Where the time went

These are one-shot, whole-batch costs covering startup through checking.
The original Python receipt is smaller and has different verification
obligations. Its timings predate the [additional checks](python.md#how-to-read-the-evidence).
The workflow totals describe these implementations only. The interrupted
times include process shutdown. They cannot measure time to completion.

| Discovery, summed over 16 batches | Time |
|---|---:|
| Producer including confirmation and storage | 141.95 s elapsed |
| Within producer, translation per order | 4.03 s elapsed |
| Within producer, native calls including process communication | 127.67 s elapsed |
| Within producer, reconstruction from applications | 1.91 s elapsed |
| Within producer, factoring canonical records | 3.70 s elapsed |
| Fresh checker until cutoff | 50.02 s elapsed |

The native process recorded CPU time separately. Compiling took
15.19 s, asking 31.25 s, checking before export 57.47 s and exporting
11.75 s. Completed replays before cutoff used another 38.65 s of CPU.
These figures overlap the wall times. Checking repeats compilation
and support search. Even before fresh replay, producing one pair
took 7.12–10.78 s. The highest recorded answer cost across tasks was
803,486 of 8,000,000 work units. The observed limit was wall time.

The 140 worker and native processes ran under the 768 MiB address
limit. Recorded peak child resident memory was 32,092 KiB. The
assignments occupied 7,487,162 bytes. Canonical native evidence totaled
1,323,318,663 bytes. Factored results including timings and witness
traces occupied 28,629,121 bytes. Development review alone used
1,238,144 stored bytes compared with 97,079 for the Python receipts.
This is a useful distinction between sharing a batch archive and
exporting each proof on its own.

## What ran

The [host](logibra_worker.py) uses the [same graph reader](python_model.py),
[candidate order, contract checks and witness selection](python_search.py)
as indexed Python. It compares two explicit versions on the same day,
including the older history snapshot outside its effective month.
It validates every report flag and date, computes integer day numbers,
tests amount and calendar boundaries and includes every eligible row.
The shipping control uses the starts of the two constant price intervals
for each mask. The independent [shipping check](grade_python.py) covers
all 80,008 orders per version. The six-report discovery grids have
three days and three prices each. No final or maintenance cases enter.

The [translation](logibra_bridge.py) creates one program per version
and order. The subject `o*` denotes only this order. Sorted report IDs
map to `F0`, `F1` and so on. Sorted decision names independently map to
`D0`, `D1` and so on. Declarations supply vocabulary. Presence adds one
positive fact per flag in that order. Absence adds nothing. A hold is
a positive observation that can lead to a negative decision. The fixed
fact `Here` lets a row without report requirements fire. Every active
row becomes one rule on `?x`, with explicit signs in bodies and heads.
The subject has just one substitution. A disputed condition can activate
both downstream routes. No slicing by reachability or current truth.

The [native process](support_driver.ml) compiles each order, asks the
positive question with `Support.ask`, checks the complete report with
`Evidence.check_detailed` and exports it. The host checks each application
against its one-based eligible row number, sign and binding. It restores
source order and uses every hit for the shared Python reconstruction
of sufficient report sets and editable reversals. Permission requires
support alone. The host confirms each selected order in both unmodified
ZEN graphs with tracing. Logibra supplies the signed closure, application
records and checked evidence. The search, business contract, explanation
sets and changes of action are host operations.

## Reading the records

Each assignment starts with a header. Its source maps link native symbols
to report and decision names and original row IDs to node and row offsets.
Join to the [separate assignments](baseline_inputs.py) for source metadata
including owner and location where provided. Filter source rows by day
and amount before numbering rules. The first report premise follows
the declarations and `Here`. A trailing comment in the program binds
the complete assignment digest, version position and specific request.
A change even to an unused source cell changes this binding.

The [archive reader](logibra_records.py) reconstructs the exact UTF-8
evidence from interned text fragments. Each version appends strings
to a per-batch dictionary. Concatenating the zero-based references in
order restores one canonical wire. The producer compares it byte for
byte before recording. Native steps retain source occurrences, parents,
rounds and substitutions. The final line contains edits or first event
positions and native witness traces.

A second [process](check_logibra.py) rebuilds the expected translation
from the separately supplied assignment and calls `Evidence.replay_detailed`.
This repeats the same support operation, as does the export check.
It checks the translated argument. A correct proof can still describe
a faulty translation. The [separate table scan](check_python.py) uses
original cells to check coverage, signed answers, permissions and fired
rows. The [offline grader](grade_logibra.py) also compares the recorded
source traces, reference decisions and subset tables, Python coordinates
and [intermediate predicates](intermediate_reference.py). The latter
share the existing target predicates and use the development assignment
recipe to identify each edit. History uses the independent monthly
amendments over the common January policy. These comparisons reuse
the source data. Neither replay nor a digest establishes authorship.

Only the registered acyclic collect graphs and Boolean presence reports
are translated. A repeated report ID is invalid. Distinct duplicate
premises are tested separately in native support. Row guards, original
locations, flags that are absent and the meaning of business edits
require the external source and mapping. A native proof does not verify
ZEN's implementation or the intended contract. The broader external
checks and hybrid comparisons remain in Steps 45.14 and 45.15.

## Reproduce

From the root, check the stored evidence and regenerate the scores
offline with the OCaml switch and Python standard library. The
[adapter](test_logibra.py) and [scoring](test_logibra_score.py)
controls run with these checks.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

For fresh descriptive measurements, use Linux x86-64, OCaml 4.14.5,
Dune 3.25.0 and CPython 3.12. The adapter was committed at `1b78d3f`,
the untouched recordings at `95b4fb2`. The optional ZEN wheel is
needed only for collection. Start a new directory. Timings, native
trace metadata and the number of replays before a stop can vary.
The grader checks this rehearsal's complete producer files. A stop
during production requires inspection of its saved prefix and cannot
be graded as a complete search.

```sh
set -e
trial_dir=$(mktemp -d)
uv venv --python 3.12 "$trial_dir/venv"
py="$trial_dir/venv/bin/python"
uv pip install --python "$py" --only-binary :all: zen-engine==2.1.8
timeout 600s opam exec -- dune build bench/northstar/support_driver.exe
exe="$PWD/_build/default/bench/northstar/support_driver.exe"
opam exec -- "$py" -EB bench/northstar/collect_logibra.py "$trial_dir/run" "$exe"
timeout -k 1s 1800s python3 -ESB bench/northstar/grade_logibra.py "$trial_dir/run" "$exe" > "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
