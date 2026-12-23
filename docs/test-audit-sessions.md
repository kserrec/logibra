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

## Phase 28 follow-up

### Scope and findings

The review covered the three Phase 28 commits through `08792b9`.
It closely traced the session API, rule cache, support and integrity
evaluation, changed source-file and command paths, and session tests.
It inspected the related runtime and identity code, benchmark, installed
consumer, build inputs and documentation where they interact with
those paths. It checked generated graph files for repository hygiene
only. Other language profiles and the legacy translation client were
outside this review.

No stale result, retained-program leak or new security defect was
reproduced. The previous tests could miss mistakes shared by the
fresh and session evaluators. The refactor stores only immutable
index data, reconstructs a private table for each scan and skips
rule history when no rules are supplied. The REPL now renders only
the selected format for source listings and snapshot summaries.

### History, branches and proofs

The [history test](../test/test_session_history.ml) replaces six
comments with facts in all 720 orders. Shared prefixes form 1,956
distinct transitions. Every child matches fresh compilation at one
unit, one unit short of completion and the exact cost. Each leaf
also matches the same complete report under the default allowance.
Sibling checks alternate retained versions, rejected edits and different
rule selections. Replaying the old proof against moved inputs fails.

The final proof is specified separately from the evaluator. It checks
all 15 steps, the two rule parents in condition order, substitutions,
assignment IDs, source spans, an equality link, both signs and every
violation citation. A second case publishes two rules together and a
third rule in the next round. The expected rule IDs are 2, 3, 1 and
the rounds are 1, 1, 2.

An additional local sweep compared all allowances from zero through one
beyond completion for joined and separated names, an empty domain, no
rules and reordered rules. All 146,949 results matched, including
127,166 early refusals and 19,773 incomplete reports. Repeating the
256-graph calculation above against the pre-review build also matched.
Eighteen human and JSON transcripts, including 79 machine records,
agreed byte for byte across invalid commands, control characters,
line and command limits, edits, reload and recovery. Twelve JSON
listings of a one MiB comment file preserved all 25,167,960 output
bytes while avoiding the unused human rendering.

### Test sensitivity

All 35 deliberate faults failed their intended checks in isolated
copies, with passing controls after restoration. Four previously
escaped the targeted checks. Reversing the order of rule parents or
substitutions escaped the original comparisons. Reversing simultaneous
rule publication and retaining a program only across an inherited
index escaped the first follow-up checks. The new explicit proof,
simultaneous publication and comment-edit cases detect those changes.
Independent reviewers checked the implementation and the stronger
assertions. The installed consumer and frozen reference were exercised
without deliberate faults.

The security pass checked all 373 install entries, the four action
references pinned by commit, read-only CI permissions, the unchanged
dependency lock and the [advisory record](../SECURITY.md#audit-history).
A limited scan of the Phase 28 patches and local changes found no
private-key headers, common token patterns or long literal credential
assignments. A pattern scan cannot exclude all secrets.

### Retention and performance

Run `opam exec -- dune exec test/session_stress.exe` to repeat
the [stress workload](../test/session_stress.ml). Each of 20,000 cycles
changes a comment, adds a fact and an alias, then retracts both.
The check includes 100,000 successful edits, 20,000 partial scans,
20,000 refusals and recovery. Every 5,000 edits it measures the live
OCaml heap after a major collection with 128 earlier versions retained
and again after release. Weak references check that the old programs
can be collected, including when the successor inherits the index.
This measures retained OCaml objects. It does not impose a limit on
process memory or on versions deliberately retained by an application.

In the final run all 20 samples measured 1,589,280 live bytes with the
retained versions and 30,752 after release. Both paths in the following
comparison validate the same UTF-8 input and perform the same scan.
The program alternates measurement order and reports medians of nine
batches. Each batch makes 12 changes for 100 names or 100 changes for
the two-name example. Allocated bytes include temporary objects.

| Edit | Fresh CPU, ms | Session CPU, ms | Fresh allocated bytes | Session allocated bytes |
|---|---:|---:|---:|---:|
| Two names, no rules | 0.048 | 0.052 | 68,709 | 69,129 |
| 100 names, no rules | 2.449 | 2.716 | 1,563,240 | 1,575,512 |
| Change a fact outside the cycle | 4.248 | 3.931 | 2,188,168 | 1,824,720 |
| Replace a name | 4.022 | 4.220 | 2,199,768 | 2,233,392 |
| Change duplicate support | 4.191 | 4.336 | 2,188,760 | 1,991,848 |
| Change a final comment | 4.048 | 2.628 | 2,181,992 | 1,353,968 |

These local observations were recorded after the test suites finished.
Timings vary, particularly for small edits and duplicate support.
Changing the name catalog invalidates the rule history. With no rules
and a changed fact, neither rule applications nor the initial index
can save work. In those cases the session can cost more than compiling
and checking afresh. No timing threshold determines acceptance.
