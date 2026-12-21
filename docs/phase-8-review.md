# Phase 8 review

Reviewed the seven commits after `8f8e7de` through `87d9b8c` on
2026-12-20. The starting inventory contained 23 paths.

## Coverage

- Traced the [public interface](../lib/tfl/existence.mli), parsing,
  admission, direct interpretation, generated obligations, search,
  proof replay and the shared finite index. Read the four Phase 8
  test files and their Dune registrations. Followed the caller in
  [finite search](../lib/tfl/finite.ml) and its evaluation tests.
- Checked the contract against the changes in eight documents.
  Sampled relevant parts of input validation, role selection, signed
  model verification, ground tuples and the two long test drivers.
  Used the six generated graph files for navigation and integrity
  checks. The graph and historical research are outside the logical
  evidence for the results below.
- The security review covered the local typed operations, package and
  workflow. The frozen JavaScript engine served as a compatibility
  reference. Unrelated phases, the legacy translation service, private
  material and dotenv files were outside this review.

## Confirmed findings

**A valid model could exhaust the verifier.** Deny the conjunction
of inhabited S, inhabited S again and `−S+S`. On an empty carrier
either of the first two denials suffices. With nine repetitions and
the unrelated question `−A+B`, asking took 22,541 work units before
the repair. Relabelling the same empty model to use the second
choice in each premise exhausted all eight million units. Removing
all the model lines did too.

[Verification](../lib/tfl/existence.ml) used to search the product
until it rediscovered the supplied lines. It now checks the header
and one complete choice at a time, including both the origin and
the claim. The original probe verified valid choices and rejected
missing lines through 64 repetitions. Search and replay share the
choice construction. A refutation still needs every case in order.

**The shared index undercounted long names.** A 32-point model
with 1,024 tuples and a 62,000-byte relation name supplied
63,488,000 bytes of keys. Both evaluators accepted it with 600,000
units. A single ternary tuple also allowed 4,096 lookups of that
name with 300,000 units. Each coordinate or lookup cost a fixed
amount regardless of spelling. The [finite evaluator](../lib/tfl/finite_structure.ml)
now charges for the key before indexing or comparing it. Both
large probes reach the work limit. Short controls still succeed.

This is local resource hardening. There is no separate process or
network endpoint for the three policies. Callers may see an earlier
refusal with long names or a tight budget, including during finite
enumeration. The budget is a work estimate, with no wall-clock or
memory guarantee. Neither issue produced a wrong logical verdict.

## Test audit

The [project rules](../CLAUDE.md) say “Tests protect concrete threats”
and “New features require their own independent semantics and tests.”
Each experiment introduced one fault in an isolated copy, ran the
focused suite, restored the original file, checked the hashes and
reran the suite. A fault that survived exposed a gap in that test.

| Deliberate change | Initial result | Protection |
|---|---|---|
| Drop predicate import when the subject has no commitment | Survived | All 128 single commitments in both argument positions |
| Admit 33 points or admit a negative size | Both survived | Check −1, 32 and 33 with all three policies |
| Merge a class with its complement or admit a repeated class | Caught | Mixed models and duplicate validation |
| Give every required class number one | Survived | Inspect the ordered origins and reject a relabelled model |
| Skip checking the evidence under correct refutation lines | Survived | Corrupt each of the three proofs in turn |
| Ignore model claim text or skip the selected ground model check | Both survived early tests | Substitute a true tautology and select a legal but false alternative |
| Omit the owner key charge | Survived early tests | Oversized and short unrecognized owners have distinct errors |
| Charge a key only after checking whether it is known | The owner test caught it. The other two survived. | Test both oversized and short unknown keys for all three kinds |
| Omit any of the other five coordinate or lookup charges | Caught | Indexing, binary, ternary and membership cases with short controls |
| Skip a guard on identity or quantification, swap role order or combine denials incorrectly | Caught | Direct truth and independent decision checks |
| Accept a wrong origin, missing line or extra line | Caught | Exact model path and restriction checks |

The [import tests](../test/test_import.ml) retain all 65,536 ordered
pairs of the 256 two-sided forms. They now check 384 forms on each
of 16 occupancies. For each single commitment and occupancy, four
ordinary formulas fix exactly which regions are populated. Asking
the commitment and then adding it as a premise gives 4,096 further
decisions. These checks supplement the independent free-name and
restricted-model enumerations. No existing tests were removed.

## Independent comparisons and refactoring

A client of the staged package checked the 24 documented policy
comparisons, replayed the 18 explicitly selected certificates and
ran the three examples. It repeated the 15,360 two-name comparisons
from [Step 8.7](../LOG.md#step-87). All agreed. There were 126
structured refusals and nine verified follow-up requests.

A separate comparison used X as class, starred name and binary
relation. It tried every subset of nine fixed facts or universal
restrictions against twelve questions for each policy. These
included complemented subjects, singleton predicates, guarded
identity and reversed roles. All 18,432 comparisons agreed.

For that comparison, identify the two named owners or keep them
distinct. Keep at most one additional witness for the question
and, for the restricted policy, one each for the required class
and its complement. Restricting the model preserves ground facts
and universals. Only edges between named owners matter here. The
enumeration therefore suffices for these questions. It does not
establish a bound for other arguments.

The duplicate check now stores the parsed general term, so a class
and its complement are distinct without reusing the flag for a
singular name. All 1,111 lists of length zero through three over
ten sample spellings had byte-identical outcomes before and after
this refactoring alone, including all 104 successful reports.

The five timed examples in Step 8.7 now use 12,146, 13,969, 9,576,
7,059 and 16,849 units in table order. Verdicts and certificate
sizes matched the original record. All five completed at the exact
limit and refused one unit below it.

## Verification

The initial three forced runs took 101, 95 and 97 seconds. A new
clean build with OCaml 4.14.5 took 19 seconds. All 75 Dune test
executables passed three times after the repairs in 148, 147 and
144 seconds under concurrent load. After extending the unknown-key
test, a fresh build took 20 seconds and three more full runs passed
in 113, 108 and 108 seconds. The four Phase 8 suites passed
6 supplied-model, 7 free-term, 6 restriction and 10 import groups.
The two related finite suites passed 8 and 11 groups. The frozen
JavaScript unit suite passed 201 tests three times in 70.65, 64.83
and 73.98 seconds. These elapsed times describe the runs only.

The first independent review identified two missing checks for
unknown symbols. Moving a charge after key validation confirmed
both gaps. The revised suite caught all 25 distinct deliberate
faults, including the three changes to check ordering. Every
restored control passed and source hashes matched after restoration. The remaining tests were read or executed normally.
The [security record](../SECURITY.md#audit-history) covers the lock,
package and advisory checks. A limited scan for common credential
patterns found no matches in the seven commits or the review diff.
The hosted CI jobs were not run.

The long OCaml checks started on the original Phase 8 snapshot.
Both executables matched the revised clean build byte for byte.
The mass comparison passed all 18 groups at seed `215052198` in
932.77 seconds. It generated 884,000 cases and made 2,374 corpus
checks on 604 strings with zero unexpected differences. The
[comparison rules](../test/test_differential.ml) stayed in effect.
The harness separately replayed six witness-scope differences and
confirmed eight joint singleton proofs. It skipped 45 sources for
the quoted-comment deviation and exempted eight corpus renderings.
The long compatibility checks exercise the inherited logic. The
policy-specific evidence comes from the independent checks above.

The OCaml model checker completed seven groups at 20,000 iterations
each in 1,638.8 seconds with zero failures. It checked 85,731 rule
steps, 1,805 relational derivations, 21,127 passive equivalences,
82,362 statement evaluations and 20,000 statement equivalences.
The guard excluded 8,832 passive cases. All categorical arguments
were checked through size four. In 956 cases the full bound exceeded
the cap. Of 3,912 indirect refutations, 3,670 were exhaustive through
size three and 242 used sampling. All 3,642 two-object refutations
were exhaustive through size two. Neither indirect suite reported
a refusal.

The frozen JavaScript model checker also finished all six groups at
20,000 iterations each, with zero failures in 6,070.30 seconds. It
checked 84,548 rule steps, 1,452 relational derivations, 20,705
passive equivalences, 3,503 indirect refutations, 83,584 statement
evaluations and 20,000 equivalences. Its passive guard excluded
8,846 cases. The frozen engine sources were unchanged.
