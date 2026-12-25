# Phase 40 · Location control

Register after the 48 memory diagnostics and before the relocation
trial. In fresh builds both 40.5 copies now report three major and
156 minor collections and 103,493 live words for people 64. The
40.7 follow-up had four and 157 for 40.5 and typically 103,488 live
words. Even the control's collection schedule has changed. A
different build directory is one candidate explanation.

Copy the same checked probe bytes for each of 40.5 and 40.6 to
temporary roots of length 24, 33, 45, 64, 128 and 256 ASCII bytes.
The first three represent short scratch paths including a build
directory. Use the same relative command, data, host and process
limits, without changing the GC settings. Run the six lengths in
ascending, descending and interleaved order, alternating which build
goes first. Record all 36 observations under the original 900 s cap.

Hypothesis: a small change in startup state may move an allocation
across a collection boundary. Compare peak, full call allocation,
live words and collections within each binary. Require unchanged
partial result, work and proof. Count a change as repeatable here only
when all three runs at one length differ from all three at another
in the same direction. Report possible peak shifts above 5% without
resetting or dismissing the original alert. A difference would show
sensitivity to relocation, not the cause of all past variation.
No timing decisions. No alternate invocation retries.
