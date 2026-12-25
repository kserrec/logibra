# Step 40.7 · Follow-up to the people-64 memory observation

Register after the first [grid](capacity/grid.jsonl) and before any
additional samples. Keep the original alert and decisions intact.
Peak resident memory for the partial signed catalog was 14,312 KiB
against 13,592 with 40.5 (+5.30%) and 14,212 with the original.
Full pipeline allocation was identical. In all three triples the
40.5 pipeline made four major and 157 minor collections, against
three and 156 for the other two. In 40.6 the earlier comparison
also found this collection difference and a 4.28% peak increase.

Repeat only the partial catalog. Use the separate builds prepared
during setup from exactly the same revisions, before the timed run.
Include a separate reference copy as control. Keep the original
warmed single-call stages, full outcome, expected-request cross-replay,
locked release profile, 12 s and 768 MiB per child and 900 s for the
series. No time decision. No edits to the prototypes. Use nine
four-build groups in each of two orders. Reverse the initial order,
rotate which build goes first in each group. Keep every observation.

Expect the same allocation, partial prefix and checked proof, small
retained differences, and a potential repeat of the collection and
peak differences despite using a different reasoning path. Report
ranges, medians and signed differences in peak and retained memory.
Flag any increase in median above 5% in either order vs each comparator.
A repeated alert keeps the candidate under review. A smaller result
does not erase the original discrepancy. Collection counts and peak
measurements cannot by themselves establish the cause of a peak.
No tuning of the OCaml heap or remeasurement to get below threshold.
