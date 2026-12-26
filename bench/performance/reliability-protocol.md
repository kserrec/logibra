# Term Logibra Step 44.4a · Reliability review

Freeze before collection on `308e0cf7336bdf5fa41575626d7826ac4c6bb301`.
Use locked OCaml 4.14.5 and Dune on the same Linux host. Record results
locally, including failures. Keep earlier protocols and data. No changes
to product code, maintained tests, limits or system settings. Reuse
44.4's long gates for the identical inference and test sources.

## Cold review and falsification

Independently review Phases 40–44, the strict identity requirement
and the smallest remaining opportunity. One candidate counterexample
from the fresh review is a first edge R(x,x) followed by S(y,z).
The private join assumes the first edge binds two different variables.
Check 3, 4 and 5 names, positive and negative signed conditions, a
loop and a non-loop, a second edge starting on the same name or another
name, and ordinary connected and swapped-order controls. Expect exact
agreement with [both closure models](rule_model.py) on the release.
Expect a risk of lost or spurious candidates in 40.5 and 40.6 at
widths 4 and 5. Check 40.4 as the pre-index control. Record answers
separately from checked exports. A verified mismatch disqualifies the
original prototype regardless of speed. Only if confirmed, try the
smallest admission guard in disposable copies of both indexes.
Require the model, exact reference answers, work, checked proof bytes
and cross-replay in the new grid. This is a diagnostic, with no new
performance claim. Allow 600 seconds per build and 12 seconds and
768 MiB per measured client.

Run the 44.4 tests before and after review. Challenge fresh assembly
as well as sealed copies with mixed, incomplete and contradictory
inputs. Retest confirmed failures by class. Require byte-identical
historical reports and a fresh agent review of new tests.

## CPU and scheduling

Run the unmodified `test_safe.exe` and `test_resource_limits.exe`
serially three times each. Allow 180 seconds each. Keep generated
seeds and failure messages. The first uses random fuzz inputs and a
fixed four-search regression. Then repeat the four searches in order
with the same process CPU clock and refusal check as [41](phase41/costs.ml).
Use one fresh child per block. Pick a CPU by the 44.3a idle rule
over three seconds with a visible sibling. Compare ambient load,
one local worker sharing the logical CPU, and one on the sibling
hardware thread of the same core. Run all six permutations of the
three conditions in lexical order. Six observations per input per
condition. Limit each diagnostic to 30 seconds and 768 MiB and stop
the worker at the end of each block. No system-wide isolation.

Expect the work refusal on every input. Count CPU times at or above
one second separately from incorrect outcomes. Expect scheduling
delay to raise elapsed cost more than CPU on the shared logical CPU.
Sharing physical resources may also raise process CPU, especially
on inputs 3 and 4. Record CPU placement, load, frequency readings,
package temperature and changes in throttle counters where available.
These are observations, not interventions on clock rate or temperature.
Do not infer what happened during 44.4 from later readings.

## Timing sensitivity

Use the unchanged [44.4 scoring rule](confirmation-protocol.md).
Replay all historical timing pairs against imposed cost ratios
0.75, 0.90, 1, 1.10, 1.25 and 2. Scale D alone. Retain A/B noise,
compare against A and C. Expect a failed control to block every
ratio. Check the same ratios on ideal equal-cost controls to
distinguish a scoring defect from an uninformative run.

Separately run the existing release probe on path 4, comparing
total cost of 12, 16 and 20 checked full calls to 16. Two additional
16-call roles A and B supply the reference and calibration. Each
order rotates A, B, N (16), L (12), H (20) by pair index, reversing
the sequence in order two. Nine fresh groups per order, same chosen
CPU, no extra worker. Check the precise work, proof and result on
every launch. Score full-batch CPU, wall time and allocated bytes.
The known difference is call count. Per-call time can vary. Expect
allocation to distinguish both changes without a false alarm on N.
Check whether either clock succeeds. Retain all noisy and adverse
results. Allow 12 seconds and 768 MiB per child and 900 seconds
per order. Run after other heavy checks finish. No tuning or pooling.
