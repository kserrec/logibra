# Term Logibra · Step 46.2 results

**Take direct traversal to the decision review.** Both ordinary
methods met the [registered requirements](protocol.md) on every tested
case. The recipient already holds the graph, so it can derive the answer
without receiving a proof. The parent records also worked, including
alternative derivations. They cost 21 extra bytes on average here and
require the recipient to validate additional fields. The trial found no
requirement for a Logibra integration.

## What was checked

The [producer](ordinary.py) starts at the entry, follows calls in
breadth-first order and sends the entire request and sorted answer.
Parent mode also sends one pair per answer in answer order. Each pair
names a predecessor and a depth. The direct recipient independently
runs depth-first search. The parent recipient checks all edges for
omissions and checks each link and its rank to exclude invented paths.
The [argument for these checks](README.md#what-the-recipient-should-accept)
uses only reachability in the supplied graph.

The recipient compares the embedded request against separately supplied
canonical bytes in both modes. Each side trusts the same small request
format, Python JSON library and validation code. Both searches use the
same graph convention, with separate implementations of indexing and
search. Checking a matching record cannot show who ran the producer,
which graph it actually used or whether that graph reflects real code.
An independently supplied request and different checking algorithms
reduce different risks. This experiment provides no formal verification
of any implementation.

## Results

The [reference](compare.py) enumerated all paths without repeated
vertices. Every directed graph on ABC, including self loops, was tried
with every entry and candidate set. The table separates the producer's
actual records from the deliberately varied records. The [saved
counts](results.json) include all statuses, sizes and discrepancies.

| Measure | Direct | Parent |
|---|---:|---:|
| Correct producer records accepted | 1,536 / 1,536 | 1,536 / 1,536 |
| Correct sets with at least one accepted record | 1,536 | 1,536 |
| Incorrect sets with all records rejected | 10,752 | 10,752 |
| Individual records tried in the set comparison | 12,288 | 75,264 |
| Individual records accepted | 1,536 | 3,456 |
| Individual records rejected | 10,752 | 71,808 |
| Unexpected outcomes, including refusals | 0 | 0 |
| Fixed controls agreeing with expectations | 26 / 26 | 39 / 39 |

A correct set can carry bad evidence. Of 29,568 parent records for
correct sets, 26,112 failed their proof checks. The remaining 45,696
records for incorrect sets all failed. The [cross-checks](test_compare.py)
also count valid proofs without using the path enumerator. Per entry,
128 graphs have only the entry reachable and 128 have one additional
vertex with two possible ranks. With all vertices reachable, a star
admits four rank assignments and either of two chains admits one each.
Each tree fixes two of nine edge bits, leaving 128 choices. Across
three entries that gives 3 × (128 + 256 + 6 × 128) = 3,456 valid records.

The enumeration varies all listed parents and allowed non-entry ranks
when the entry is present with its prescribed row. Entry-free sets get
one assignment each. Other malformed proofs, stale requests and the
five-vertex graph are [targeted controls](controls.py). We did not
enumerate every malformed byte string or every larger graph.

### Changes and interruptions

Both recipients accepted ABC for either matching graph. Both returned
`different_request` in each direction when AC changed, even though the
answer stayed ABC. They also distinguished changes to vertices, entry,
operation, version, rule and question. Removing C or adding the
disconnected cycle XY failed. The parent checker accepted the longer
route through B, rejected the missing AC link on the edited graph and
rejected circular support. A bad proof alone cannot refute its answer.

For the original five-vertex request the direct build and check each
required 300 units. Parent mode required 327 to build and 323 to check.
All 1,250 smaller nonnegative allowances across the four operations
yielded `limit`. Each exact allowance and subsequent full allowance
succeeded. The two oversized-record refusals in the fixed controls are
separate. There were no interruptions of the comparison itself.

### Work and time

Totals below cover the same 1,536 real outputs per method, excluding
the extra proof attempts. Each column includes parsing and validating
the recipient's or producer's own request. Record bytes count output
on construction and input on checking. The units measure the declared
operations. They do not estimate individual machine instructions.

| Work | Direct build | Direct check | Parent build | Parent check |
|---|---:|---:|---:|---:|
| Request bytes | 197,379 | 197,379 | 197,379 | 197,379 |
| Record bytes | 208,515 | 208,515 | 240,771 | 240,771 |
| Edges scanned | 6,912 | 6,912 | 6,912 | 6,912 |
| Outgoing edges followed | 5,184 | 5,184 | 5,184 | 0 |
| Vertices expanded or proof rows checked | 3,456 | 3,456 | 3,456 | 3,456 |
| Answer entries | 3,456 | 3,456 | 3,456 | 3,456 |
| Combined units | 424,902 | 424,902 | 457,158 | 451,974 |

Direct records ranged from 113 to 159 bytes. Parent records ranged
from 124 to 186. The extra 32,256 bytes increased total record size
by 15.47%. Both formats repeat the full graph, so changing the format
could change that percentage. The parent check avoided a search but
still inspected every edge and looked up each non-entry parent link.

[Six warm passes](timings.json) alternated the order after one warm-up
for each method on CPython 3.12.3, Linux x86-64. Each cell gives the
median and range in milliseconds for a batch of 1,536 requests. Combined
times sum each pass's two stages before taking the median.

| Method | Build | Check | Combined |
|---|---:|---:|---:|
| Direct | 53.45 (51.32–55.92) | 82.14 (79.90–90.61) | 135.80 (132.45–144.89) |
| Parent | 56.44 (54.50–64.35) | 87.66 (86.42–95.10) | 143.88 (140.92–158.75) |

Timing ranges overlap. These small batches include JSON and the work
counters. No network, disk transfer, translation from source code or
process startup is timed. There is no speed claim for larger workloads
and no head-to-head timing with Logibra. The direct method suffices
even if the timing order reverses. A recipient required to review a
particular derivation would have a different obligation.

## Reproduce

Run from the repository root with Python's standard library. The first
command checks coverage and accounting. The second reruns all judgments
and compares deterministic output byte for byte. The last prints fresh
timings without altering the historical measurements.

```sh
timeout 60s python3 -ESB bench/certificates/test_compare.py
timeout 60s python3 -ESB bench/certificates/compare.py | cmp bench/certificates/results.json -
timeout 60s python3 -ESB bench/certificates/compare.py --time
```

To inspect an unexpected judgment directly, run the second command
without the pipe to `cmp`. Set case coordinates give graph mask, entry
and answer mask. Individual record coordinates add the zero-based
assignment index in [generator order](compare.py). The [protocol](protocol.md)
specifies the masks. A fresh successful run has empty discrepancy lists.
