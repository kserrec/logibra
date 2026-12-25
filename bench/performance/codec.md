# Term Logibra Step 41.6 · Evidence strings and Phase 41 review

[Protocol](codec-protocol.md) · [Controls](codec/controls.jsonl) ·
[Rule comparisons](codec/rules.jsonl) · [Primary pairs](codec/blocks.jsonl) ·
[Other records](codec/grid.jsonl) · [Work log](../../LOG.md#step-416)

**Keep the plain string reader as a private candidate for reducing
allocation.** On conflict 256 it saved 24,546,240 bytes per checked
replay (29.91%) in both orders. The same operation retained the same
number of live words, and process peak rose slightly. Timing noise
exceeded the decision threshold. There is no demonstrated latency
win. The changed compiler identity blocks integration under strict v1.

## Where the allocation went

[Step 41.4](replay.md) attributed 43,807,152 allocated bytes to reading
the proof on conflict 256. This is a partial result. The signed scan
spent 8,000,000 work units, reported 50 conflicts, left 206 names
unchecked and produced 2,380,581 bytes of evidence. The experiment
uses that same request and proof throughout.

The [allocation probe](codec_probe.ml) uses each build's generated
decoder in a separate diagnostic module. First it records each string,
its start and its end. Then it measures decoding with ordinary reads
and with those reads replaced by the saved values. Both traversals
must produce the public decoder's proof and end at the closing brace.
This estimates the allocation attributable to the string reader,
including the returned strings. It cannot separate library internals
by function or establish elapsed cost. No hooks run inside public replay.

| Allocated bytes per proof | 39.1 | Parent | Private reader |
|---|---:|---:|---:|
| Whole proof decoder | 43,807,120 | 43,807,120 | 19,264,712 |
| With string values supplied | 16,970,592 | 16,970,592 | 16,970,592 |
| Difference | 26,836,528 | 26,836,528 | 2,294,120 |

All 27,287 string values in this proof used simple spelling. Their
reads account for 61.26% of original decoder allocation by subtraction.
The [existing reader](../../lib/tfl/evidence_json.ml) scans to a
closing quote, takes a substring including quotes, asks Yojson to
parse it, validates UTF-8 and asks Yojson to reproduce the token
exactly. The [private reader](codec_string.ml) takes just the inside
of the token for a plain string. It still rejects control bytes, checks
UTF-8 and goes through the original canonical check on any escape
or DEL. The locked Yojson writer escapes DEL. This argument depends
on its escaping rules. Review those rules again before changing
versions. The generated traversal, direct hash of the original request
bytes, writer, work limits and semantic verifier are untouched.

## Correctness and compatibility

The 39.1 and immediate parent release inputs match. The private edit
changes the compiler ID from
`logibra-sha256:3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec`
to
`logibra-sha256:308a77a45d5c91937cf72b5b63ca5f936d3bb0cc27987f216e7b87c8652a1a62`.
A project approved on the reference returns `different_build` on
the prototype. The four sampled compiled interfaces, generated codec,
schema, process controls, individual evidence source IDs and proof
bytes agreed. Project approval and evidence identity are distinct.

* 65,973 token comparisons per build cover parsed bytes and cursor
  position or rejection, including every one- and two-byte payload
  between quotes. A token can end before the end of that input.
  Two deliberate omissions, allowing DEL and skipping UTF-8 validation,
  each failed the negative controls. Token enumeration alone cannot
  establish full-document validity.
* The original and 52 saved operations passed the 41.4 edit and
  limit checks. There were 33 additional full-record checks per
  build, including alternate spelling of a request with a recomputed
  ID, malformed integers, clipped scalars and incomplete escapes.
  No-work refusal precedes the byte check. Size precedes schema.
  After a canonical request, a different external request wins over
  an incorrect ID and damaged proof. All replayed valid records
  re-exported exactly. Comparing a stored request with itself would
  only test internal consistency. The generated and timed tests use
  separately supplied requests.
* The 23 signed examples and eight 40.1 cases overlap on two inputs.
  Four signed scans retained their partial coverage. Path 16 retained
  its work refusal with no proof. With seed `7727344739711397405`,
  12 shuffled catalogs matched independent polarity and conflict
  predictions. Four generated graphs matched reachability by
  transitive closure on all 86 ordered pairs. The seed derives from
  phase 41 and the pre-review parent. No fitting used these inputs.
* The [cumulative check](codec_rules.py) replayed 1,254 Phase 40
  examples, including its holdout, arrival cases and application
  examples. It used the existing rule model, ordered reports and
  bidirectional cross-replay against both later builds. All 16,399
  applications, 410,495,487 work units and 20,003,177 proof bytes
  agreed, counted once per input. The observer timings are incidental.
  Earlier private variants remain separate. No private capacity
  allowance applies here.
* The finite model has 32 points, four long class names and an empty
  guard. All three premises and the goal hold universally. The first
  fixture draft accidentally used an existential guard. Its truth
  assertion failed before timing. Correcting the quantifier gave a
  valid 16,271,331-byte record. Separately, a padded v1 rendering
  keeps the canonical structure and request but misstates the proof.
  At 16,777,215 and 16,777,216 bytes it is invalid. At 16,777,217
  the byte limit intervenes. Neither synthetic case represents a
  normal distribution of string lengths.

## Replay results

Each child receives a request and the reference wire. The measured
operation is `Evidence.replay_detailed ~expected` through semantic
verification. It excludes startup, creating the input and checking the
re-export. The first call measures retention separately. The timed
batch follows a warm-up and full collection. The reference and parent
calibrate the two reference/prototype series. For each comparison
average the two observations per side within a block, then compare
the nine paired ratios per series. Reverse both comparison and launch
order on alternate blocks and in the second series.

Percent changes below are private relative to 39.1. Noise is the
larger eighth absolute relative deviation of the two calibration
series. Require both series to clear the larger of 5% and noise,
with at least eight lower pairs each. Above 10% noise the decision
is inconclusive. All 144 observations completed.

| Conflict 256 | First order | Reverse | Noise | Lower blocks | Decision |
|---|---:|---:|---:|---:|---|
| Allocated bytes | −29.91% | −29.91% | 0.00% | 9, 9 | Gain |
| Wall time | −9.76% | −3.67% | 10.67% | 6, 7 | Inconclusive |
| CPU time | −9.40% | −3.68% | 10.62% | 6, 7 | Inconclusive |
| Live words | 0.00% | 0.00% | 0.00% | 0, 0 | Equal |
| Process peak | +2.13% | +2.34% | 0.39% | 0, 0 | Increase within margin |

Minor collections per timed replay fell from 39 to 27 at the median.
Major collections stayed at one. Median live words were 706,915 in
both builds. The extra 3,832 bytes saved beyond the isolated proof
reader are consistent with direct reads elsewhere in the envelope.
The experiment does not attribute them individually.

### Temporary bytes and process peak

Each cell gives the median for 39.1 followed by the private reader.
Temporary bytes estimate allocated bytes less the change in live
heap across a separate call retaining one result through a full
collection. The request and input remain live. This estimate includes
runtime overhead. Peak is Linux process high water through the end of
the batch, including startup and warm-up, before re-export. Peak and
total allocation answer different questions.

| Case | Allocated bytes | Estimated temporary bytes | Peak KiB |
|---|---:|---:|---:|
| Conflict 256 | 82,073,960 → 57,527,720 | 78,923,568 → 54,377,328 | 21,332 → 21,832 |
| Original v1 | 94,440 → 68,008 | 91,976 → 65,544 | 9,616 → 9,122 |
| Quoted alias | 204,080 → 148,008 | 198,672 → 142,600 | 10,184 → 10,182 |
| People 64 | 111,989,336 → 108,972,192 | 111,354,096 → 108,336,952 | 12,786 → 12,888 |
| Large finite model | 123,158,808 → 38,431,672 | 106,868,040 → 22,140,904 | 92,384 → 77,398 |
| Invalid proof at ceiling | 100,741,080 → 16,833,264 | 100,741,080 → 16,833,264 | 140,242 → 41,378 |

The other five cases have 32 observations in total. People 64 used
eight pairs at four balanced path lengths. Each remaining case has
two opposite pairs. The first two small records used batches of 16.
No secondary paired median increase exceeded 5%. No secondary timing
decision follows. The exact-ceiling rejection retains no result
payload. Its larger reduction says little about accepted proofs.
People 64 saves just 2.69% allocation. The semantic work identified
in [41.4](replay.md) is still there.

## Phase 41 disposition

Keep the current release behavior for Phase 42. None of the private
changes were combined or promoted. Their percentages cannot be added.

1. [41.1](signed.md) identified preparation as the main cost in the
   conflicting catalog and repeated base work in the alternating one.
   [41.2](shared.md) saved 66.22% of scan allocation on conflict 64
   and 2.43% on people 64. Keep it as the preparation comparison.
2. [41.3](base.md) saved allocation but broke a client's hash-table
   lookup on compiled objects. Reject that implementation even if
   compiler-specific project IDs become acceptable.
3. [41.4](replay.md) separated semantic work from decoding.
   [41.5](checker.md) reduced replay CPU by 17.52% and 17.17% on
   people 32, with 15 secondary warning cases. Resolve those warnings
   and the debit-log fallback before considering this checker.
4. For consumers with many conflict records, try the small reader
   change before introducing streaming machinery. Test on a new mix
   of real records and recalibrate latency. Integration would first
   need an explicit decision accepting accurate build-specific project
   IDs while keeping old approvals invalid across builds. No waiver
   was made. These experiments establish no production demand.

The [log](../../LOG.md#step-416) records the long oracle, differential,
native, offline and independent checks. The unchanged parent showed an
intermittent one-second CPU assertion on short compound inference.
The serial suite passed. Keep that separate timing issue open. No
remote CI, push or release is implied.

## Reproduction

Read the retained data without compiling anything.

```sh
python3 -IB bench/performance/test_codec.py
python3 -IB bench/performance/codec_report.py bench/performance/codec
```

For all four fresh series use Linux with procfs, Git history,
Python 3.12 and the existing locked OCaml 4.14.5 switch with test
dependencies. Use an unused directory and a quiet host. The command
builds isolated exports and runs the native controls. It does not
rerun the separate phase gates.

```sh
opam exec -- python3 -IB bench/performance/codec_rules.py /tmp/logibra-41-6
python3 -IB bench/performance/codec_report.py /tmp/logibra-41-6
```

The [reader](codec_report.py) pins the archived files, checks the
control and rule outcomes separately, checks build and source
metadata and replays the pairing schedule. It binds known observer
and client hashes to the executable role and compiler. It checks
both heap readings against the process high water. Rule summaries
use integer KiB for peak and may contain half words for a median
over an even batch. Checksums detect changes
to retained data. They cannot authenticate a new executable or
establish that a fresh process really ran. The [driver](codec_trial.py)
records child identities, load and elapsed duration. Reproduce the
native checks to evaluate an independent build.
