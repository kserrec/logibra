# Step 43.5 · Larger batches

Register after the original complete series
`6a4a12a2374f8b24720458dbc6bc27e4dfa68ff5a4f76029549e84d30eed4087`.
The allocation comparisons cleared both targets. The two size-three
wall comparisons had calibration noise above 16% despite paired
medians close to half of the parent times. This fails the 10% rule.

Make one further run with the same clients and builds. Repeat the
entire grid with the original outcome, measurement, controls, budgets,
pairing, order and decision rules. Use the following fixed batches.
At size three the longest individual sums of timed stages were below
51 ms for visits and 361 ms for counts. Batching 32 and 8 respectively
leaves headroom under the 12 s limit. Use 128 calls at size two and
1,024 calls on the small and refused inputs. Expect lower calibration
variation and lower allocation on both targets. Preserve every earlier
result and report the orders and series separately. Treat remaining
noise as inconclusive. No further timing runs, pooled comparisons or
code changes to obtain a favorable decision.
