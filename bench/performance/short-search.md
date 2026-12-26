# Step 44.4b · Term Logibra short compound searches

**Take the bounded writer forward for review. Reject the structural
cache.** On the two hardest inputs, a private search-local writer
used 28.27–36.55% less CPU and allocated 37.09% fewer bytes. The
ordinary build also passed the time check here. The [earlier failures](reliability.md)
remain open. Both experiments changed project fingerprints. Neither
is in the installed code.

[Search protocol](short-search-protocol.md) · [Replay protocol](short-replay-protocol.md)
· [Writer protocol](short-writer-protocol.md) · [Report](short-search/report.json)
· [Log](../../LOG.md#step-444b)

## Where the time goes

[Previous stack samples](reliability-closures.md) often found
`Notation.print_term`. The [new counters](short_counts.ml) in a
disposable copy agree exactly across two launches, one with an
extra worker. These are the four fixed arguments from
[the safety test](../../test/test_safe.ml), in order. Each returns
the required 8,000,000-unit argument refusal.

| Input | Outer calls at labeled sites | Distinct spellings summed over sites | Recursive term visits | Atom visits | Same atom among previous four visits to atoms |
|---|---:|---:|---:|---:|---:|
| 1 | 487,952 | 1,590 | 923,580 | 843,750 | 736,971 |
| 2 | 361,080 | 1,932 | 717,487 | 627,179 | 538,421 |
| 3 and 4, each | 638,289 | 19,169 | 2,828,858 | 1,833,086 | 1,181,530 |

[Site counts](short-search/counts.json) include unlabeled term visits
under `other`. On each of 3 and 4, wide sorts printed 466,997 signed
elements in only 407 spellings. Two-element and wider sorts together
accounted for 1,469,967 term visits. Printing donation candidates for
insertion took another 901,962. Repeated spellings alone cannot justify
merging propositions, skipping a comparison or changing a work charge.

### Why the structural cache lost

The [first prototype](short_keys.ml) kept up to 512 signed trees
with keys at most 256 bytes long, comparing full trees on a slot
match. It saved 26.39% and 26.61% of allocated bytes on 3 and 4.
Neither CPU result cleared the performance rule. Input 2 took 18.03–34.04%
more CPU, beyond the margin in all four comparisons. Input 1 also
regressed in the reverse order under contention. [All observations](short-search/cpu.jsonl)
are retained.

A separate [component replay](short_replay.ml) used the actual signed
inputs at that boundary. Across [three launches](short-search/replay.jsonl),
input 2 had 349,731 hits in 356,352 lookups. Even with replacement
strings supplied for free, hashing, checking and replacing entries
cost 62–71 ms against 46–52 ms for printing. Clearing the table
between blocks and the extra counters affect this comparison. The
replay excludes each final partial block. All complete-block keys
qualified. The last two inputs each yielded 1,650,947 atom-name
visits to only 57 physically distinct strings per replay. Checking
those names alone cost 143–159 ms per input on the flattened sequence.
These components do not add to a whole-search CPU estimate.

### What worked better

A fresh [writer](short_writer.ml) uses a 256-byte scratch area per
saturation and 128 slots for individual rendered atoms. It starts
after 16 lines. The slot distinguishes the sign, including unsigned
use, and a hit requires the very same immutable atom. A length collision
can only replace an entry. The ordinary printer handles overflow,
levels and malformed text, including competing errors. Each finished
compound key owns its bytes. No tree hashing, shared cache or changes
to inference charges. The [collector](short_search.py) specializes
the binary rules from the committed source in disposable builds.
This duplicates code in those builds. A maintainable implementation
would need to share the rule bodies and guard against grammar drift.

## CPU measurements

The [writer series](short-search/writer/cpu.jsonl) used the locked
development build on Linux 6.17.0-35, OCaml 4.14.5 and Dune 3.25.0.
The main process ran on logical CPU 6 of an Intel i5-8350U. The extra
worker, when present, ran on CPU 2 of the same core. Each cell has
nine fresh processes per build. A and B had byte-identical executables.
C had the writer. The table shows median CPU seconds and the median
of paired reductions against A. The margin comes from B versus A.
Ratios of the displayed medians need not give the paired reductions.

| Launch order and load | Input | A | C | Reduction | Margin |
|---|---:|---:|---:|---:|---:|
| Forward, ambient | 3 | 0.373 | 0.281 | 29.01% | 19.17% |
| Forward, ambient | 4 | 0.438 | 0.272 | 28.27% | 20.38% |
| Forward, sibling | 3 | 0.678 | 0.481 | 29.05% | 9.95% |
| Forward, sibling | 4 | 0.718 | 0.475 | 32.69% | 7.18% |
| Reverse, ambient | 3 | 0.429 | 0.281 | 34.34% | 14.36% |
| Reverse, ambient | 4 | 0.420 | 0.286 | 35.59% | 10.47% |
| Reverse, sibling | 3 | 0.738 | 0.496 | 35.30% | 17.37% |
| Reverse, sibling | 4 | 0.722 | 0.462 | 36.55% | 10.84% |

C beat A in all 72 hard-input pairs. Each hard search allocated
356,399,632 bytes against 566,535,200. Inputs 1 and 2 also cleared
the CPU and allocation gates. Whole-quartet elapsed time fell
31.06–36.97%. Peak resident memory stayed within the 5% margin.
All 432 searches per experiment gave the expected refusal. None
took a full CPU second. The writer's maximum was 0.640125 s, compared
with 0.868777 s on A and 0.822287 s on B in that experiment.

**Limits on confidence.** Load readings during the writer series
were 3.46–4.78 versus roughly 12–13 during 44.4a. Temperatures reached
98 °C. The package throttle counter rose during at least one launch
in 22 of 36 triplets. A post hoc split kept entire triplets. Against
A the writer won 44/44 hard pairs in those groups and 28/28 in the
others. Against B it won 44/44 and 27/28. This supports the direction
of the effect on this host. Neither the magnitude on a different
machine nor behavior under the earlier load is established. No
extra stress was added to chase a failure.

## Correctness and adoption

- The [board client](short_boards.ml) ran 250 searches per build
  over five premise sets, five rule selections, two stopping policies
  and five budgets including exact cost and its neighbors. Extra
  probes cover collisions, large keys, mutable quantity spellings and
  malformed input. The 1,655,816 trace bytes matched, including keys,
  ordering, parents, extracted proofs and remaining work.
- Each [direct printer comparison](short_direct.ml) matched 35,168
  observations including 15,460 errors. All five deliberate changes
  to equality, sign selection, syntax or failure precedence were
  [detected](short-search/direct.json). These generated trees include
  raw OCaml shapes beyond the grammar.
- Both [cache](short-search/checks.jsonl) and [writer](short-search/writer/checks.jsonl)
  builds passed notation, inference, conformance and resource checks
  and three safety launches apiece. Each safety run covered 16 fixed
  tests and 102,000 generated cases. The public `Derive` signature
  matched. Release-profile clients agreed on the 53 frozen records,
  project evidence, command responses and engine stream except for
  the predicted compiler-specific metadata.
- The example project fingerprint starts with `ba3643c9` on the
  original and `55fdf5d5` on the writer. The full IDs are in the
  timing headers. Each rejected the other's approval with
  `different_build`. This blocks integration under [Milestone XI](README.md).
  Keep the one-second test and original work budget. Before integration,
  allow a genuinely new compiler ID with explicit fresh project
  approvals, avoid generated copies of the rules, and rerun the full
  suite and long comparisons on that implementation. This focused
  experiment did not run those gates on the prototypes.

## Step 40.2 in isolation

The [original size bound](bound.ml) leaves assignment enumeration
alone. The [separate repeat](short-search/bound.jsonl) used the
44.4a collector's `308e0cf` export. Its product sources match this
step's parent. Both builds matched the two independent model paths
on all 72 rules, including a repeated first variable followed by
two new ones. Answers, step counts, charges and proof digests
matched. The observer checked budget neighbors and replay against
the release. Each passed [27,660 direct comparisons](short-search/ground.json).
The new fingerprint again blocked strict adoption.

Keep 40.2 as a separate candidate for recursive support. Its
[earlier roughly 30% reduction](ground.md) concerned a warmed path
of size eight. We did not retime it or combine it with the writer.
It has no demonstrated benefit for these short compound searches.
Do not carry the later 40.5 or 40.6 indexes forward.

## Review of the collector

The [new tests](test_short_search.py) exercise the decision rule and
fresh data. The original reader rounded before comparing to 5%, so
an exact tie could count as a gain or regression. Decisions now use
exact fractions. Review also found that reversed CPU counters, swapped
executable roles and contradictory success records could pass. The
reader checks both series, validates sensor intervals and rejects
changed replay counts, wrong input labels and failed test exits.
Fresh results still rely on the collector to identify new binaries.

The collector now requests the development profile explicitly. All
six measured binaries matched when rebuilt with that flag. A timeout
used to stop GNU time while leaving its child running. A new launch
uses its own process group so the timeout can stop both. No measured
run timed out. Separate checks of the corrected launcher used a
sleeping child and two successful quartets. These checks are outside
the timing comparison. The original observations remain intact.

## Reproduce

At the repository root with Python 3.12, check the archived raw file
digests and reproduce the timing summary. This verifies the recorded
bytes and calculations, without authenticating the host.

```sh
set -eo pipefail
b=bench/performance
python3 -IB "$b/test_short_search.py"
python3 -IB "$b/short_report.py" | cmp - "$b/short-search/report.json"
```

For a fresh run use the locked switch, Git history, Linux with
one available sibling for the selected CPU, `taskset` and GNU time. A temporary
worker adds load in the sibling condition. Use a new directory and
keep it for inspection. Each verification records all seven test
exits before rejecting a failure. The fresh report also checks
those exits and the replay counts before summarizing timing.

```sh
set -e
b=bench/performance
work=$(mktemp -d)
mkdir "$work/writer"
for action in profile measure verify replay
do
  opam exec -- python3 -IB "$b/short_search.py" "$action" "$work"
done
for action in writer verify
do
  opam exec -- python3 -IB "$b/short_search.py" "$action" "$work/writer"
done
for action in direct ground
do
  opam exec -- python3 -IB "$b/short_search.py" "$action" "$work"
done
python3 -IB "$b/short_report.py" "$work" > "$work/report.json"
printf '%s\n' "$work"
```
