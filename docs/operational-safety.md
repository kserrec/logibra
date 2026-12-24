# Term Logibra operational safety

Use the guarded entry points in [SECURITY.md](../SECURITY.md). The shared
[limits](../lib/tfl/limits.ml) include byte ceilings and search thresholds.
The program byte total includes LF separators. The individual line limit
excludes the terminating LF. A work unit is an algorithmic
charge. It has no fixed duration. Callers may lower supported allowances.

| Operation | What can stop it |
| --- | --- |
| Parse and compile | 65,536 bytes per expression or line and 64 nested delimiters. Arguments allow 1,024 premises and 1 MiB. Programs allow 1 MiB, 10,000 physical lines and 1,024 entries including facts and declarations. |
| Link or build | 128 modules and 1,024 imports within the aggregate program limits. Paths allow 4,096 bytes and 128 components inside the module graph. A project allows a 65,536-byte manifest and up to 128 data files totaling 1 MiB. |
| [Import](data-import.md) | 1 MiB of input, 1,024 records, 128 fields including the key, 256 bytes per field name, labels up to 4,096 bytes and two levels for JSON data. Generated facts share the base program limits. |
| Search | The default work budget is 8,000,000 units. Saturation checks a 400-line threshold between batches. `describe` uses 300 for saturation and 60 for each subsumption check. Setup and the last batch can cross these thresholds. Binary search limits terms to 4,096, points to 32 and branch depth to 2,048. Finite enumeration allows 131,072 cases. |
| Ground and recurse | Binding products and rule totals must fit an OCaml integer. Planning can count more assignments than evaluation can afford. Evaluation charges work as it goes. Recursive rule rounds require fresh heads from a finite set. Rebuilt programs must still fit the program limits. |
| Specialized operations | A supplied class model allows 1,024 regions. A modal branch has 128 line positions. Relevance, Synthetic TFL and Moss each allow 64 premises. Relevance accepts a proof limit up to 1,024. Moss allows depth 24, 16 comparative names and 128 bytes per name. |
| Compare | The complete statement table allows 16 atoms, an estimated 8 MiB of disjunctive normal form and 8,388,608 estimated node visits. Outside those bounds the legacy comparator can return its incomplete rewrite result. |
| Check and save evidence | 16 MiB per record, 1,000,000 traversal nodes and 4,096 levels, plus the semantic work allowance. The optional atomic cancellation display has a separate 500,000-node search. Omitting that display leaves the decision intact. |
| Exchange messages | 1 MiB per engine or interactive line. Engine JSON allows 64 levels, counts delimiters outside strings and rejects comments. The ordinary reply cap is 32 MiB before line framing. Terminal history and editing output each have a 16 MiB budget. History holds up to 100 entries. |
| Run a test suite | 128 cases, JSON depth 8, 32,768 bindings per checked list, 128,000,000 aggregate requested work units, 1 MiB for the snapshot and 8 MiB for report details. |

Check the diagnostic and its source before retrying. Byte, count, depth
and work failures name the exhausted resource. The parser retains its
syntactic nesting error. Legacy [incomplete searches](runtime-api.md)
report the bounded method in `completeness`. This does not establish
that a particular line threshold was reached. No exhausted budget establishes a negative
answer. See [the evidence contract](evidence.md) for saved proofs.
`Tfl.Evidence.check_detailed`, `export_detailed` and `replay_detailed`
retain the resource diagnostic in `Failure`. The older entry points
collapse these cases to `Limit` for compatibility.

These are independent limits. A reply cap guards the serialized payload.
Producing intermediate values and encoding a single string may use more
memory. A host handling untrusted input should also limit process memory,
concurrency, transport buffering and time spent waiting for peers.

## Time limits and cancellation

On POSIX, opt into a deadline of 1 to 86,400,000 milliseconds. Untimed
calls keep their previous resource controls. A stop withholds the entire
result, even when one side of a comparison has already finished.

- Prefix a command with `tfl --timeout-ms 5000`, for example
  `tfl --timeout-ms 5000 check --json examples/readers.tfl`. The limit
  includes opening inputs, reading replay evidence, execution and rendering.
  For `repl`, loading and each submitted command get separate deadlines.
  Idle time and editing are outside the deadline. A stopped command keeps the
  last published session. A stopped initial load ends the process.
- Supply a single top-level integer `timeout_ms` in a `logibra-engine`
  request. For example, send
  `{"cmd":"parse","tfl":"-A+B","timeout_ms":5000}`. The limit starts after
  bounded line reading, JSON decoding and extraction of the option. It
  covers dispatch through serialization. Wait for the reply before sending
  another request.
- During supervised execution, Ctrl+C or SIGINT to the parent requests
  cancellation. The ordinary signal behavior resumes outside that interval.
  Timed-out and cancelled commands have status 3 and diagnostic class
  `timeout` or `cancelled`. The REPL reports the command status in its
  stream. The engine returns a protocol error with that class and no
  verdict. Invalid options are usage errors. A worker failure is internal.
- Wrap long OCaml operations with `Tfl.Operation.run`. It returns an outer
  result distinguishing an operational stop from the computation's own
  outcome. The cancellation predicate runs in the parent. Keep it quick
  and nonblocking. Existing rule-specific cooperative polling is separate.

```ocaml
let add_fact ~cancelled session fact =
  match Tfl.Operation.run ~timeout_ms:5000 ~cancelled
          (fun () -> Tfl.Session.apply session (Add fact)) with
  | Ok (Ok next) -> next, `Updated
  | Ok (Error errors) -> session, `Rejected errors
  | Error stop -> session, `Stopped (Tfl.Operation.class_name stop)
```

### Execution conditions

Use a single-threaded POSIX process with normal child ownership, fork,
pipes, SIGKILL and a monotonic clock. Do not ignore SIGCHLD or install
another child reaper. The parent checks a monotonic deadline and polls
cancellation while draining a private pipe at intervals of up to 10 ms.
It checks again after decoding. On a stop it discards the response and
kills and reaps any live worker. The result must fit 64 MiB including
transfer framing. A smaller `max_bytes` can lower that limit. The parent
checks the frame size before allocating the payload and requires a full
frame, end of file and a successful worker exit. The child still pays
for constructing and encoding the result.

The worker resets and unblocks SIGALRM and reserves ITIMER_REAL for
the remaining time. Leave these alone inside the callback. The parent
keeps its own timer and signal mask. Linux workers also require
`prctl(PR_SET_PDEATHSIG)` to request SIGKILL if the parent dies. They
check the parent identity after registration. If setup fails the
worker exits before calling the callback. Other POSIX systems rely on
the timer after the initial parent check. If the supervisor exits,
the operating system assigns responsibility for reaping the orphan
to another process.

Only trusted callbacks returning plain serializable data may run in the
worker. The private pipe carries OCaml values from the same program via
Marshal. Never supply externally encoded values to that decoder. Do not
return functions, descriptors, exceptions or objects with external
resources. Memory changes in the child do not update the parent. Return a
new version explicitly. External effects cannot be undone. Do not spawn
children, mutate files or publish from a callback. Reading an inherited
descriptor can advance its offset. Replay consumes standard input even
if interrupted.

The deadline controls worker execution and result acceptance. It assumes
the OS schedules the parent and can terminate the worker. Scheduling,
decoding a bounded result, cleanup and an uninterruptible kernel wait
can delay return. Waiting for request bytes in a persistent stream or
writing a completed reply to a slow peer requires separate transport
deadlines. This mechanism does not isolate malicious code or enforce
a process memory quota.

## Recovery checks

The [deterministic generator](../test/boundary_samples.ml) inserts, deletes,
duplicates and truncates bytes, including bytes within UTF-8 sequences.
It includes valid controls. The seed is derived from the sample number.
These are sampled regression checks. They do not enumerate all possible
programs, paths, edits, wire encodings or signal delivery times.

| Boundary | Samples | Successful follow-up checked after each |
| --- | ---: | --- |
| Source and file compilation | 512 | Compile the reference program and compare its statements |
| Project manifest, modules and data | 256 | Restore the private fixture and reproduce the build fingerprint, linked program and work |
| Signed query | 512 | Repeat a known query and compare the complete report |
| Session edit | 512 | Check the old version, compare against fresh compilation and append a comment |
| Engine request | 192 | Parse a known proposition in the same process |
| Supervised REPL edit | 96 | Read the exact last accepted lines in the same session |

See the [Phase 33 review](test-audit-operations.md) for worker lifetime,
memory measurements and boundary coverage. Run the library and process
checks from the checkout with the test dependencies installed.

```sh
opam exec -- dune build bin/tfl_cli.exe bin/tfl_command.exe
opam exec -- dune exec test/test_operation.exe
opam exec -- dune exec test/test_resource_limits.exe
opam exec -- dune exec test/test_boundary_fuzz.exe
opam exec -- dune exec test/test_cli.exe
opam exec -- dune exec test/test_tfl_command.exe
```
