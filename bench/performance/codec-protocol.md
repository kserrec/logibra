# Term Logibra Step 41.6 · Evidence strings and Phase 41 review

Freeze at `ea9f537fb56a524360cb150d41872ce2a09d1f1d` before the runs.
Use the [40.1 rules](README.md). Linux, locked OCaml 4.14.5 and
Python 3.12. No shipping changes, new dependencies or budget changes.
Keep earlier trials and unsuccessful observations. No tuning on the
holdout or timing retries.

## Phase gates

The cumulative release at the parent contains no Phase 40 or 41
private experiment. Compare its release inputs with 39.1. On a
clean export of the parent build the maintained long checks and run
`test_oracle.exe -n 20000` (fixed seed 20260704) and
`test_differential.exe -mass -seed 410616` against the frozen JavaScript.
Expect all seven groups to pass and zero unexplained divergences.
Allow 7,200 seconds per gate. Run the maintained suite and the native
evidence tests on the private build. Keep diagnostic output and
review the earlier phases' recorded controls before closing locally.
Keep the timed series separate from the gates.

## Prediction and scope

41.4 found its largest codec allocation while reading the proof on
partial conflict 256. Count strings and allocated bytes at that reader
in an isolated copy of the generated decoder, with and without the
string calls charged. Expect ordinary strings to account for over
half. Compare the locked reader against a direct slice of the same
input after scanning to its closing quote. Keep UTF-8 validation and
use the old canonical check for escapes and DEL. Change only the
private reader. Keep hashing, generated traversal, writer, work,
limits, external request and verification intact. Expect lower replay
allocation, especially for many small strings. A single huge string
or mostly escaped text might gain little.

## Proof obligations

* Compare the actual compiled clients at 39.1, the parent and the
  private build. Reuse the 41.5 interface, codec, source identity,
  foreign project, CLI, engine and native controls. Require the same
  public interfaces, check real build IDs and keep any incompatible
  prototype private. Replay and re-export all 53 saved records,
  including 41.4 substitutions, forgeries and adjacent work, byte,
  traversal node and depth cutoffs. Check all 23 signed controls,
  the entire 40.1 grid including refusals, and a fresh holdout.
  Compare exact wire, ID, result, work, order and unchecked suffix.
* Use the README seed for phase 41 and the parent with Python's
  Random. Shuffle first mentions in 12 small signed catalogs with
  declared objects, quoted aliases, positive, negative and absent
  facts, alternating query signs and a contradiction every fourth
  case. Predict from polarity and global conflict. Generate four
  shuffled graphs on 3 through 6 vertices. Check all ordered pairs
  by transitive closure without adding reflexive edges.
* Compare consumed position and result or rejection for every one-
  and two-byte payload framed in quotes, canonical ASCII escapes,
  multi-byte scalars, raw controls and DEL, invalid UTF-8, incomplete
  and noncanonical escapes. Test malformed integer lengths, alternate
  spellings even with a recomputed ID, truncation, replacement,
  request binding and competing work, schema, size and identity
  failures on full records. Require recovery and check the controls
  distinguish deliberately omitted checks.
* For a valid near-limit record use a finite structure with 32
  points in each of four classes named by 59,800 ASCII bytes,
  and an empty guard class. Three universal premises and the goal
  should all hold. The request and proof each repeat the member
  keys. Expect over 15 MiB with public limits. Keep refusal if
  observed. Separately extend a v1 English rendering to make a
  canonical but false proof at the byte ceiling and one byte either
  side. Expect two semantic rejections followed by a byte refusal.

## Measurement

Use new processes, each given an external request and wire. Measure
public replay including verification, with the 40.1 warm-up, one
timed call per large input, 16 on the small v1 and escaped examples.
Check the returned ID and exact re-export outside timing. Include
wall and CPU time, allocations, collections and process high water
before re-export. Estimate temporary bytes as allocation per replay
less the increase in live bytes across a separate full collection
with one result held. Report signed differences and live words,
without interpreting an allocation total as peak memory.

Use 41.5's two reversed series of nine alternating ABBA blocks on
conflict 256 only. Compare reference to parent for calibration and
reference to candidate. For each metric use the worse eighth absolute
control deviation with a floor of 5%, inconclusive above 10%. Require
a median allocation reduction beyond the margin with eight improving
pairs in each series, flag any median increase beyond the margin in
either series on allocation, wall, CPU, live words or peak. Reject
retention on a material regression or semantic drift. Inspect the
original v1, an escaped example, the near-limit valid and exact-ceiling
invalid records with two opposite pairs and people 64 at the eight
41.3 balanced launch lengths. Flag secondary median increases above
5% descriptively. No secondary speed claims. Keep every observation,
including failures. Use 600 seconds per build, 12 seconds and 768 MiB
per measured child, and 900 seconds per recording for controls,
blocks and grid. Retain the implementation only for reproduction
if strict identity blocks integration.
