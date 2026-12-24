# Term Logibra scale experiment

[Limits and expected results](cost_protocol.md) · [Raw samples](results/scale.json)
· [Generator](scale.py) · [Driver](native.ml)

339 fresh processes, three per size and tool. Logibra completed 180 of
222, returned 12 partial scans and refused 30. SQLite completed 69 of
72. All three dense 256-node runs timed out. Z3 completed all 45
projected numerical checks. No observed wrong complete answers. These
fractions describe the selected grid and its stopping rule. Treating
them as field failure rates would be misleading.

The table gives the largest complete size sampled for each Logibra
family. Timings are medians in ms. Warm pools the two repeats in each
process, retaining the compiled source. The other columns use three
observations each. Peak is Linux VmHWM in KiB through verification,
before writing the JSON reply. A ceiling means we did not find the limit.

| Series | Size | Warm | Work | Exported bytes | Check | Export | Replay | Peak | Next sampled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| People | 32 | 86.799 | 3649376 | 226160 | 90.502 | 2.864 | 94.399 | 10992 | 22 of 64 |
| Global conflict | 64 | 13.840 | 2742801 | 783616 | 18.402 | 7.555 | 28.667 | 12156 | 99 of 128 |
| Chain | 64 | 3.774 | 2228907 | 56126 | 5.238 | 0.452 | 4.955 | 9964 | 128 refused |
| Fan | 256 | 3.244 | 776419 | 225361 | 7.107 | 2.338 | 11.228 | 11296 | ceiling |
| Body | 256 | 2.163 | 360901 | 137764 | 4.580 | 1.101 | 6.309 | 10476 | ceiling |
| Path | 8 | 13.025 | 6166650 | 38704 | 12.485 | 0.347 | 13.801 | 9468 | 16 refused |
| Cycle | 8 | 15.629 | 6801464 | 58021 | 16.056 | 0.593 | 18.704 | 9680 | 16 refused |
| Dense | 8 | 6.850 | 2259848 | 255531 | 10.191 | 2.862 | 14.305 | 11292 | 16 refused |
| Bound multiplier | 256 | 0.116 | 9783 | 1393 | 0.060 | 0.018 | 0.094 | 7248 | ceiling |
| Credentials | 8 | 0.679 | 104431 | 3000 | 0.085 | 0.031 | 0.197 | 7372 | 16 refused |

An empty capped native launch took 7.10–14.49 ms, median 11.97.
Wall measurements include launch, reading a fixture, compilation, all
three calls, any edits and replay, plus answer serialization. They are
not one-query latency. Preparation converts JSON fields into API types
after decoding. SQL setup includes database construction. Z3 setup also
includes the Python binding import. The OCaml clock is wall time. Very
short stages are noisy. Peak memory on a killed child is unavailable.

## What costs the time

- **Catalog scans.** At 32 names median compilation was 0.371 ms,
  first query 96.13 ms. Warm queries ranged from 83.19 to 135.38 ms
  (10.3 queries/s over their measured time). A session addition took
  0.21 ms followed by 83.75 ms for the query. Independent rebuilding
  and querying took 88.50 ms and gave identical evidence. No reliable
  incremental advantage. [Signed.find](../../lib/tfl/runtime.ml)
  visits candidates under a shared allowance. At 128 names only six
  were checked. Global conflict can be cheaper to classify, yet the
  evidence at 64 names costs nearly 784 KB.
- **Propagation.** A chain and a fan both have 64 rules on one subject.
  Work was 2,228,907 versus 195,247. [Support.saturate](../../lib/tfl/support.ml)
  revisits rules across rounds. Chains need more rounds than parallel
  consequences. Replacing the final rule in a 256-rule fan took
  3.86 ms including reevaluation, compared with 3.24 ms warm (305
  queries/s). No cached rule delta was assumed.
- **Recursion.** Returning the entire pair matrix alone requires quadratic
  space. Repeated three-variable assignment checks across rounds are
  implementation choices. The eight-node path cost 13.025 ms warm
  (77.5 queries/s) against SQLite's 0.081 ms (11,771/s). SQLite produced
  the same complete states but no derivation. It also completed the
  16-node path and cycle in 0.306 and 0.643 ms warm, reaching 256 in
  both series. Dense graphs saturate in fewer rounds and can have many
  more proofs. SQLite needed 1.38 s warm by 128 dense nodes and failed
  the 12 s whole-process allowance at 256. That is not a timeout on an
  individual query.
- **Counts.** With two fixed predicates the largest multiplier still
  gave 0.113–0.119 ms warm (8,630 queries/s), faster here than the
  Python Z3 projection at 0.256–0.377 ms. All answers were open, never
  exact optimum reports. At 16 credentials Logibra reported too many
  membership regions for the remaining work. The general solver has to
  account for interactions. In this special problem disjoint sets alone
  witness both sides. Z3 on that projection reached 32 in 0.369 ms.
  Neither result establishes a general integer solver advantage.

All failures are retained, including second sizes after initial
refusals. A work ceiling does not prove a lower bound on alternative
algorithms. First failures describe the geometric grid, not an exact
maximum acceptable input.
