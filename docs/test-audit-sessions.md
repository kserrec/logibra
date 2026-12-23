# Term Logibra session checks

Phase 28 covers [in-memory edits](sessions.md) through the library,
installed consumer and REPL. The project standard in
[CLAUDE.md](../CLAUDE.md#engineering-principles) is “Tests protect
concrete threats” and “Public operations are total and bounded.”
This review targets stale answers, stale evidence, changed work
limits and lost edits. The historical JavaScript engine has no session
interface.

## Comparisons

- [Physical edits](../test/test_session.ml) exercise duplicate lines,
  mixed line endings, missing targets, malformed bytes, name resolution
  and the byte, line and proposition limits. Branches remain usable.
- [Integrity tests](../test/test_session_integrity.ml) independently
  maintain a line list, including final LF state. Eight seeded sequences
  of 100 edits accepted 719 changes and rejected 81. After every attempt,
  the session agreed with fresh compilation on the resulting source,
  premise trees and spans, declarations, statements and named mentions.
  Complete scans, exact budgets, one unit short and very early refusal
  matched. Fresh verification accepted both complete and partial reports.
  A separate sweep sampled every 31st work allowance up to completion
  on a disputed program with three rules.
- With two copies of the only positive Reader fact, Reader implies Flag
  and Flag implies Reader. The expected first parent changes from step 2
  to step 1 when the duplicate is removed. Removing the remaining parent
  leaves no application in either direction. A new fact restarts both
  rounds. The test specifies the expected IDs and parent edges directly.
- The [REPL comparison](../test/test_tfl_command.ml) repeats the
  [Step 25.3 check](../LOG.md#step-253). A separate one-shot invocation
  uses the expected text on disk. Complete and partial scans match
  on status, counts, violations, next assignment, evidence and work.
  An invalid edit keeps the earlier result. The ordinary file check,
  REPL and installed consumer also exercise the new API outside the
  source directory.

## Independent calculation

A separate local check rebuilt the engine at `801be95`. Take two
names, their four signed Reader facts and all four directed Likes
edges. A Reader sign at the left endpoint supports that Flag sign
at the right endpoint. For each of the 256 subsets, calculate the two
sets of endpoints directly. Test denials for their intersection and
for each set separately. Switch one fact at a time in a live session
by replacing a comment or restoring it.

The direct calculation and the three clients agreed on 584 violations
in 1,536 assignments. All 1,024 rule parent references led to earlier
matching keys with the expected source lines. All 768 pre-phase and
current engine responses were byte-identical across complete scans,
one unit short and one unit total. The live session agreed on the
result fields and on the resource refusal class. This comparison
checks the shared rule evaluator against an earlier implementation
as well as an independent expected result.

## Deliberate faults

Each experiment changed one behavior in a separate local copy.
The check ran again after restoring that change. Five faults initially
escaped their targeted tests.

| Deliberate change | Why it escaped | Added check |
|---|---|---|
| Skip file UTF-8 validation | Parsing also rejects the malformed byte | A malformed comment after a syntax error must give just the decoding error |
| Allow empty or multiline replacements | Only additions had both malformed cases | Exercise both operations through the embedding API |
| Ignore identity representatives when reusing a rule | The random aliases had equal byte lengths | Merge and separate unequal names while all lookups miss, checking exact work |
| Drop user rules in the REPL constraint request | The transcript used direct facts | Derive Flag, remove its Reader parent and compare complete and partial scans and proof fields |
| Increment each serialized rule parent ID | Both commands used the same encoder | Follow the Flag violation to step 4, its parent at step 2 and premise 3 on line 3 |

The other experiments covered missing and changed parents, lost lookup
misses, rule order, reuse after a changed round, altered costs, shared
mutable tables, stale consistency, invalid line addresses, LF handling,
terminal escapes and discarded updates. The installed consumer and timed
workload were exercised directly. No timing threshold determines test
success.

## Workload measurements

Run `opam exec -- dune exec test/session_workload.exe` to repeat the
[workload](../test/session_workload.ml). Reader and Flag form a cycle
on 100 names. A separate Book rule derives Seen. Alternate the sign of
one Book fact. Each version returned one complete scan, one partial
scan and one refusal at the three chosen allowances. Fresh and session
proofs had identical serialized JSON bytes.

| Book sign | Violations | Complete work | Proof steps | JSON proof bytes |
|---|---:|---:|---:|---:|
| Positive | 2 | 870,313 | 403 | 125,647 |
| Negative | 1 | 870,634 | 402 | 125,318 |

Median CPU time per operation on one local OCaml 4.14.5 run, over nine
batches of 30 scans or ten consistency checks per batch, was as follows.

| Operation | Fresh | Session |
|---|---:|---:|
| Repeat a scan of the same compiled source | 3.222 ms | 1.655 ms |
| Alternate Book, compile and scan | 4.457 ms | 3.984 ms |
| Edit a comment and check consistency on 12 facts | 1.823 ms | 0.063 ms |

The initial breakdown on the 100-name program measured 0.554 ms to
compile, 0.578 ms to index and 1.081 ms for rule closure. These are
local observations from separate runs. Full compilation keeps
declaration checks, source positions and first mentions synchronized.
The measured savings come from retaining verified computations after
that check. A change to name order or identity representatives can
require all rules to run again.
