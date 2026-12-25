# Term Logibra Step 41.3 · A reusable base result with an observable cost

[Protocol](base-protocol.md) · [Primary data](base/blocks.jsonl) ·
[Grid](base/grid.jsonl) · [Capacity](base/capacity.jsonl) ·
[Client observation](base/identity.txt) · [Checks](../../LOG.md#step-413)

**Reject this implementation. Keep [41.2](shared.md) as the private
comparison.** On the 32-name alternating catalog, reusing a completed
base search reduced allocation by 23.84% during the scan and by 22.17%
through expected-request replay. Timing was inconclusive. Answers,
proofs and work limits agreed across the grid. However, a native
client lost access to its own hash-table entry after checking one
compiled program. This occurs in the disposable prototype. The
reference and 41.2 passed the same check.

## What the client saw

The [extra client](base_identity.ml) was added after designing the
trial, separately from timing. It compiles identical premises twice,
inserts the first object into an OCaml hash table, then calls
`Signed_terms.consistency` on one and finally both objects. It uses
only the public interface, polymorphic equality and ordinary
`Hashtbl` operations. No access to the hidden representation.

| Prototype input and state | Objects equal | Find original key | Find equivalent key |
|---|---|---|---|
| Either input before checking | Yes | Yes | Yes |
| Reader fact, first checked | No | No | No |
| Reader fact, both checked | Yes | No | No |
| Fact and denial, first checked | No | Yes | No |
| Fact and denial, both checked | Yes | Yes | Yes |

All entries were yes in the two comparison builds. A new set of
exports reproduced all observations. The exact bucket behavior is
specific to these data and the locked compiler. Equality changed on
both inputs. The elapsed-time and memory exceptions in the milestone
do not cover lost lookups.

The [prototype](base_trial.py) puts one initially empty slot in the
abstract value returned by `Signed_terms.compile`. A successful
[consistency search](base_search.ml) stores its immutable model or
refutation and its exact search cost. The slot itself changes. OCaml's
structural equality and hashing can observe that change even though
the type is abstract. The slot can also retain the result for the
lifetime of a low-level client's object. In `Runtime.Signed.find`
the internal compilation lives only for the scan.

The reference, parent and private builds had byte-identical compiled
`Runtime` and `Signed_terms` interfaces. Checking those interfaces
alone missed this behavior. The private project's fingerprint also
changed from `ba3643c9…` on the reference to `5a4f428e…`, compared
with `7d5a51b0…` on 41.2. All private builds rejected the original
pin. Even an explicit decision to accept accurate compiler-specific
IDs would leave the key problem unresolved.

A future design should pass the base result explicitly inside a
private scan operation. Keep every caller-held compiled value immutable
and include the lookup client in any reconsideration. This trial
does not establish the performance of that design.

## Which work can be shared

Every candidate in a scan starts from the same signed premises.
The [decision table](../../lib/tfl/answer_policy.ml) first checks
that base. If it is consistent, the positive test adds the denial
of the query and the negative test adds the query. A closed base
yields conflict without either test.

Only the base obligation reads the slot. If enough work remains,
it pays the measured cost of the original successful search in one
debit. Each debit inside the original search is positive and there
is no intermediate cancellation poll. When the remaining balance
would be insufficient, the original search runs to the original
failure. An interrupted initial search publishes nothing.

The two assumption searches receive separate immutable extensions of
the original premises. Their type contains no slot. Returning or
raising discards that extension, including all branch-local assignments
and joins. Source replay is unchanged. Checking a saved enumeration
and replaying its bytes each perform a fresh scan. This is re-execution
by the same solver. The small-model calculations below are separate.

- On all 23 [41.1 cases](signed.md), 39.1, the immediate parent,
  two builds of 41.2 and the prototype produced identical normal
  results and records. Each also replayed the records, rejected a
  different external request and rejected work of one. The process
  checks included 53 frozen evidence records, diagnostics and recovery.
- At 399 thresholds and 1,312 case/limit combinations per variant,
  41.2 and 41.3 agreed with the fresh standalone reports on base cost,
  row order, first mentions, exact models and proofs, work, limits
  and unchecked suffixes. Across 376 finished rows the prototype
  shared the actual base model or closed proof on every row. 41.2
  shared none by physical identity. None of the four partial scans
  admitted another row.
- The [low-level client](base_probe.ml) compared a fresh program
  and one with a completed base over 16,746 work allowances per
  build. It tried both signs through the completion cost plus one
  on five programs covering required, open, aliased, conflicting and
  compound facts. Every attempt was followed by an opposed question.
  Failure balances and successful results matched. A deliberately
  incorrect build that used the base under a denial failed the
  recovery comparison.
- For two names and one predicate, the Python driver enumerated all
  denotations and predicate subsets on one and two points. These
  suffice for these ground facts as only the two named individuals
  are relevant. All 16 signed fact subsets, with and without aliasing,
  for two predicate names gave 64 programs. Testing both signs in
  both program orders gave 256 full scans per build. The driver
  checked all verdicts independently. The client also interrupted
  each scan one unit before the last row, asked the opposite query,
  checked recovery and rejected a stale request.

## Performance at the original ceiling

Compare 41.2 to the rejected prototype. The primary workload is the
largest complete alternating scale case, people 32. Each order used
nine blocks, alternating a trial and a separately compiled same-source
control. Each side contributed two warmed observations to a block mean.
The table shows the median of those means. Control noise is the
worse eighth absolute deviation across the two sets of nine pairs.

| Metric | First order, 41.2 → 41.3 | Reverse order, 41.2 → 41.3 | Noise | Decision |
|---|---:|---:|---:|---|
| Scan elapsed ms | 74.87 → 64.74 | 78.50 → 67.74 | 16.60% | Inconclusive |
| Scan CPU ms | 74.88 → 64.37 | 78.25 → 67.71 | 16.67% | Inconclusive |
| Scan bytes allocated | 39,396,160 → 30,003,600 | 39,396,160 → 30,003,600 | 0% | Gain |
| Full elapsed ms | 244.46 → 201.75 | 257.53 → 221.24 | 16.33% | Inconclusive |
| Full CPU ms | 244.47 → 200.93 | 257.47 → 219.77 | 16.07% | Inconclusive |
| Full bytes allocated | 127,079,176 → 98,901,496 | 127,079,176 → 98,901,496 | 0% | Gain |
| Live words | 73,251 → 64,033 | 73,251 → 64,033 | 0% | Gain |
| Process peak KiB | 12,184 → 11,502 | 12,144 → 11,472 | 1.43% | Gain |

All 18 trial blocks favored the prototype. Both timing measures at
both stages exceeded the 10% control ceiling. No speed conclusion or
repeat. The scan saved 9,392,560 allocated bytes. The full call saved
exactly three times as much because it solves, checks and replays.

Secondary results are descriptive medians over two pairs per case,
eight for people 64. Full includes compile, scan, evidence check,
export and replay against the expected request. MB are decimal.

| Case | Rows | Work | Proof bytes | Full ms | Full MB |
|---|---:|---:|---:|---:|---:|
| People 64 | 22 | 8,000,000 | 303,522 | 791.10 → 655.13 | 318.95 → 244.54 |
| People 128 | 6 | 8,000,000 | 199,349 | 964.63 → 735.11 | 345.77 → 259.19 |
| Conflict 64 | 64 | 2,742,801 | 783,616 | 41.25 → 35.43 | 37.00 → 30.09 |
| Conflict 128 | 99 | 8,000,000 | 2,325,540 | 113.58 → 104.58 | 105.13 → 84.70 |
| Conflict 256 | 50 | 8,000,000 | 2,380,581 | 139.92 → 110.90 | 108.73 → 88.59 |

At four matched launch lengths, people 64 saved 12,672 live words at
each length. The full call triggered 153 versus 117 minor collections,
with three major collections on both sides. Median process peaks were
13,460 and 12,958 KiB. The previous [peak investigation](phase40-review.md)
remains separate.

Three small cases crossed the 5% warning line on both elapsed and CPU
time. Alias scan CPU rose from 77.5 to 101.5 microseconds and full CPU
from 481 to 508. People 2 full CPU rose from 494 to 557.5 microseconds
and conflict 1 scan CPU from 21.5 to 27.5. Each pair of ranges
overlapped. The two pairs per case cannot settle those effects.
Both empty catalogs allocated 80 extra bytes per scan.

## Separate internal capacity

Only disposable builds changed the upper clamp for an explicitly
funded signed enumeration and its verification. The allowance was
64,000,000 units with all charges, defaults and evidence limits
retained. The [capacity client](base_capacity.py) checked the full
records byte for byte across the equally funded original, 41.2 and
41.3. Every row in the old prefix and every candidate in its remaining
suffix agreed. The last row was absent at one below the measured work
and present at and above it. Strict builds kept their default partial
answers and rejected replay of the larger requests. No extra row
became available at the published limit.

| Case | Rows | Work | Proof bytes | Full ms, original / 41.2 / 41.3 | Full MB, same order |
|---|---:|---:|---:|---:|---:|
| People 64 | 64 | 22,183,355 | 835,563 | 2,318 / 2,219 / 1,901 | 909.45 / 888.23 / 681.17 |
| Conflict 128 | 128 | 10,232,257 | 2,992,526 | 293 / 153 / 150 | 227.00 / 134.35 / 107.94 |

These are three rotating first calls per build. The independent
interpreter read the original ground facts. For these fixtures, put
the queried name on one point and all others on another and enumerate
both predicate extensions. All membership requirements are positive
except a direct contradiction at the same name on the conflict grid.
This suffices to exhibit both choices on open rows and the forced
memberships on the others. It also explains why the contradiction
affects every name. The interpreter checked the base model and all
96 supplied assumption models on people 64, including unique
denotations and literal satisfaction. It checked the verdicts and
common closed result on conflict 128. Only Logibra replay checked
the internal refutation trees. This model argument does not extend
to arbitrary constraints.

## Reproduction

The recorded machine used Linux 6.17, an Intel i5-8350U and Python
3.12.3. [Offline checks](test_base_search.py) verify stored identities,
case and block order, counts, thresholds, costs and evidence digests.
Fresh native runs are needed to inspect actual solver output. The
[reader](base_report.py) reports per-case medians, ranges and paired
decisions. From the repository root run

```sh
python3 -IB bench/performance/test_base_search.py
python3 -IB bench/performance/base_report.py bench/performance/base
```

For the standalone lookup reproduction and a new full collection,
use the locked OCaml 4.14.5 switch, local Git history and Linux procfs.
The two commands build separate disposable exports. The recorded
series used the driver in stages with the same executables throughout.

```sh
opam exec -- python3 -IB bench/performance/test_base_search.py --identity
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/base_trial.py "$work/results"
```

Keep the JSONL files with their SHA-256 sidecars. Preserve partial
files on failure. The tests have no speed threshold.
