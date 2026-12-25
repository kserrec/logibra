# Term Logibra Step 41.5 · Reuse a verified base within one check

Register at `8ca542ff87133405d1c3c0e67a4a1bbce905a9d0` before collection.
Follow the [40.1 rules](README.md). Keep the shipped library and all
earlier experiments intact. Use locked native release builds on Linux
with Python 3.12 and procfs. No randomness, new dependencies, higher
allowances or integration. Preserve unsuccessful observations.

## Hypothesis and scope

[41.4](replay.md) puts most people 32/64 replay CPU in verification.
Within the independent reconstruction of a signed enumeration, the same
premises and vocabulary recur with the same unassumed proof. Try one
entry per verification, populated only after direct source checking of
a freshly computed base. Require the same premise context, vocabulary,
absence of an assumption and exact proof equality. Never use claimed
work or the producer's state. Keep all searches, assumed source checks,
whole-result comparison, request checks and limits.

Record each base source debit in order, up to 16,384 entries (128 KiB
of integer slots on this platform). Stop recording and use fresh checks
on overflow. Charge hits in the original order including interruptions.
Discard state on every exit. Expect fewer source visits and reduced replay
CPU on people 32, the largest complete alternating case. Expect smaller
gains on short refutations and possible extra allocation on tiny scans.
A large alternating model should exercise overflow.

## Controls

- Compare 39.1, the parent, a checker-only prototype and two diagnostic
  builds for debit and node counts. Use the runtime source fragments
  from the pinned parent in the private checker so the producer stays
  unmodified. Keep real compiler and project identities, CLI and engine
  checks, refusal of foreign approvals, compiled interfaces on ordinary
  and prototype builds, schema and codec. A different compiler identity
  blocks strict integration.
- Replay the original and all 52 frozen operations. Compare all 23
  [signed fixtures](signed-protocol.md) against the archived results,
  exact proof bytes, ordered rows and unchecked suffixes. Cross-check
  external requests, export, work and byte transitions. Preserve
  partial people 64/128 and conflict 128/256. Profile uncached and
  private replay of the same bytes in fresh processes. Compare the
  ordered debit stream including budget limit, remaining work and amount,
  signed searches, base, assumed and traversal visits. Exercise a
  stopped first row within the repeated check at adjacent allowances
  on a consistent and inconsistent program. Check fallback directly.
- Reuse the [41.3](base.md) small model and interleaving controls. Add
  native cases to disposable copies of `test/test_evidence.ml` to keep
  the [41.4](replay-protocol.md) source archive intact. Include wrong
  parents, swapped bindings, repeated proofs, opposite assumptions,
  altered work, changed inputs and failure recovery. Test valid and
  forged records both with and without producer calls in the process.
  Exercise key mismatches directly, including changed evidence and
  vocabulary. Require deliberate omissions to be caught. Run the
  maintained evidence, signed, binding, model index and support tests.

## Measurement and decision

Use the uninstrumented [40.1 probe](probe.ml). Warm each stage once,
then time one call. Compare typed check, expected-request replay, and
the complete compile, solve, check, export and replay path. Include
elapsed time, CPU, allocation, collections, live words and process
peak. Count source term visits, proof steps, points and typed evidence
nodes separately. Keep the measurement processes free of trace hooks.

Apply the [41.3 blocked design](base-protocol.md) on people 32.
Use two orders of nine blocks comparing reference against parent
for calibration and reference against prototype for the experiment.
Reverse both comparison and ABBA order in alternating blocks and
between series. Use the worse eighth absolute control deviation per
metric, minimum 5%, inconclusive above 10%. Require at least eight
improving pairs out of nine and a median reduction beyond that margin
in both series. Flag increases beyond it in either series. Require a
confirmed replay gain and no material regression to recommend retention.
For the other cases collect two opposite pairs, with the eight balanced
launch locations from 41.3 for people 64. Flag descriptive median
increases over 5% on check, replay, full pipeline, peak and live words.
Do not infer timing gains from these secondary cases. No timing retries.
Cap builds at 600 s per invocation and observations at 12 s and 768 MiB
virtual memory. Allow 900 s per series for controls, grid and blocks.
Keep the exact recordings and checksums. No concurrent timed trials.
