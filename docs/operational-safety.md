# Operational safety

Use the guarded entry points in [SECURITY.md](../SECURITY.md). The shared
[ceilings](../lib/tfl/limits.ml) are inclusive. Source sizes count bytes,
including line separators where present. A work unit is an algorithmic
charge. It has no fixed duration. Callers may lower supported allowances.

| Operation | What can stop it |
| --- | --- |
| Parse and compile | 65,536 bytes per expression or line and 64 nested delimiters. Arguments allow 1,024 premises and 1 MiB. Programs allow 1 MiB, 10,000 physical lines and 1,024 entries including facts and declarations. |
| Link or build | 128 modules and 1,024 imports within the aggregate program limits. Paths allow 4,096 bytes and 128 components inside the module graph. A project allows a 65,536-byte manifest and up to 128 data files totaling 1 MiB. |
| Search | The default work budget is 8,000,000 units. Saturation defaults to 400 lines. Binary search limits terms to 4,096, points to 32 and branch depth to 2,048. Finite enumeration allows 131,072 cases. |
| Ground and recurse | Binding products and rule totals must fit an OCaml integer. Planning can count more assignments than evaluation can afford. Evaluation charges work as it goes. Recursive rule rounds require fresh heads from a finite set. Rebuilt programs must still fit the program limits. |
| Compare | The complete statement table allows 16 atoms, an estimated 8 MiB of disjunctive normal form and 8,388,608 estimated node visits. Outside those bounds the legacy comparator can return its incomplete rewrite result. |
| Check and save evidence | 16 MiB per record, 1,000,000 traversal nodes and 4,096 levels, plus the semantic work allowance. The optional atomic cancellation display has a separate 500,000-node search. Omitting that display leaves the decision intact. |
| Exchange messages | 1 MiB per engine or interactive line. Engine JSON allows 64 levels, counts delimiters outside strings and rejects comments. The ordinary reply cap is 32 MiB before line framing. Terminal history and editing output each have a 16 MiB budget. |
| Run a test suite | 128 cases, JSON depth 8, 32,768 bindings per checked list, 128,000,000 aggregate requested work units, 1 MiB for the snapshot and 8 MiB for report details. |

Check the diagnostic and its source before retrying. Byte, count, depth
and work failures name the exhausted resource. The parser retains its
syntactic nesting error. Incomplete proof search can report a line limit
without deciding the question. No exhausted budget establishes a negative
answer. See [the evidence contract](evidence.md) for saved proofs.
`Tfl.Evidence.check_detailed`, `export_detailed` and `replay_detailed`
retain the resource diagnostic in `Failure`. The older entry points
collapse these cases to `Limit` for compatibility.

These are independent limits. A reply cap guards the serialized payload.
Producing intermediate values and encoding a single string may use more
memory. A host handling untrusted input should also limit process memory,
concurrency, transport buffering and time spent waiting for peers.
