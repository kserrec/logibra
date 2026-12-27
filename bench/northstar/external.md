# Term Logibra · Which order did this proof answer?

Step 45.14 · [Registration](external-protocol.md) · [Attempts](external_run/attempts.jsonl)
· [Scores](external_run/summary.json) · [Host](external_run/environment.json)

**Keep the business request separately.** Five of nine challenged
Logibra records replayed successfully on their own. All five were
genuine proofs for different inputs. Supplying the expected logical
request rejected each of them. A separate reader of the business rules
rejected all nine false claims, including one missing a route that
the surviving proof never used.

All three workflows passed their nine paired checks, the old-request
check after an update and every intact saved review. On this exercise
the additional Logibra proof exposed more detail about derivations.
It gave no additional correct business decisions. The receipt formats
differ, so these counts cannot establish equal assurance.

## A valid path with a missing alternative

[Original dispatch order 31](reason_run/records.jsonl#L94) qualifies
through either Current (D01) or Waiver (D02). D03 uses the credit
decision. Its saved proof cites the Waiver route. Remove D01, its
minimal reason and the unused proof step. Renumber the remaining
steps, parents and final answer consistently. Keep the question,
source rules, action and Waiver route.

The [intact control](external_run/attempts.jsonl#L85) passed. For the
[altered record](external_run/attempts.jsonl#L18), all retained links
still pointed to earlier proofs of the required conditions.
[The construction test](test_external_score.py) checks that directly.
Both native replay modes rejected the incomplete evidence. The external
reader also found an applicable source row missing from both the
business claim and the native applications. Checking only that D03
had a valid route could have missed the omission.

## Where the checks made a difference

Each row below had its own intact control. The two native columns
apply to Logibra. “Different” is `Different_request`, before proof
verification. “Invalid” is `Invalid` for the proof under the same
logical request. A full review needs every applicable check to pass.

| Challenge | Embedded replay | Expected replay | Independent business or proof check |
|---|---|---|---|
| Other order, 15 for 31 | Accepted | Different | Order ID and translated premises |
| Old version for director 31 | Accepted | Different | Version and source map |
| Same order ID, Current now absent | Accepted | Different | Observation mask and translated facts |
| Credit requested instead of dispatch | Accepted | Different | Assignment and goal |
| D04 additionally needs Stock, still unused | Accepted | Different | Assignment and translated rule |
| Wrong subject in D03 | Invalid | Invalid | Application binding |
| Opposite sign on D03 | Invalid | Invalid | Ground conclusion |
| Credit parent replaced by Here on order 15 | Invalid | Invalid | Cited parent does not supply credit |
| Uncited Current route removed | Invalid | Invalid | Missing application |

The [old review](external_run/attempts.jsonl#L64) failed against the
director version even though both versions permitted order 31.
The same bytes [passed against the original request](external_run/attempts.jsonl#L96)
after the change. A different assignment changes the source comment
that binds a translated order. An extra unscored test also kept that
comment fixed and substituted a different absent condition in an unused
rule on a synthetic graph. Applications and answer stayed the same.
A newly issued proof replayed internally, while expected replay and
the independent translation comparison both rejected it.

Python and ZEN with Python keep the bound order, fired row IDs and
business answer. They have no native proof, substitution or parent
field. Their binding challenge changed the bound order, their sign
challenge changed the state and permission, and their parent challenge
removed the only credit row while retaining D03. For the three
corresponding Logibra challenges the business summary alone was still
correct. The proof checks detected the altered detail. Neither Python
workflow received credit for verifying native proof fields.

## Coverage and costs

| Workflow | Public | Development | Activation controls | Intact pairs | False claims rejected | Old request after update |
|---|---:|---:|---:|---:|---:|---:|
| Indexed Python | 1,536 / 1,536 | 384 / 384 | 256 / 256 | 9 / 9 | 9 / 9 | 1 / 1 |
| ZEN with Python | 1,536 / 1,536 | 384 / 384 | 256 / 256 | 9 / 9 | 9 / 9 | 1 / 1 |
| Logibra | 1,536 / 1,536 | 384 / 384 | 256 / 256 | 9 / 9 | 9 / 9 | 1 / 1 |

The original public version counts once. All 96 additional checks
finished, with no wrong rejection layers, unattempted slots, work
refusals, timeouts or other stops. The [evidence matrix](tasks.csv)
has two more pairs involving a missing translated requirement. They
and the hybrid methods remain for Step 45.15. This result covers no
held-out policy or discovery task. The earlier [discovery timeouts](logibra.md)
stand.

Costs below sum the 13 intact version batches per method, excluding
paired challenges, the after-update check and offline grading. Each
batch used one fresh Python process and, for Logibra, one replay
process. The largest batch elapsed time was 1.556 s. The maximum
reported process peak was 50,840 KiB. All three workflows reached
that same reported peak. This measure includes process startup and
can reflect the parent's memory at launch.

| Workflow | External input bytes | Projected artifact bytes | Preparation | Expected replay within check | Total elapsed |
|---|---:|---:|---:|---:|---:|
| Indexed Python | 3,853,358 | 729,067 | 0.294 s | Inapplicable | 2.095 s |
| ZEN with Python | 3,853,410 | 729,067 | 0.282 s | Inapplicable | 2.236 s |
| Logibra | 3,853,371 | 72,580,651 | 1.289 s | 4.493 s | 12.960 s |

These are one-pass costs for rechecking saved data. Preparation reads
the old archives and constructs the two input streams. Total includes
startup, preparation, checking, transfer and result collection.
Projected size counts the serialized envelopes, including repeated
mappings and escaped proof strings. The archives themselves factor
repeated data. These figures cannot predict storage requirements or
end-to-end production performance. No new ZEN evaluation was timed.

## What must be trusted

1. [Projection](external_cases.py) keeps the original assignment
   identifier, version list, side, point, claims, and where available
   the mapping and restored proof bytes. It uses the existing input
   loader, JSON conventions and lossless archive reader. It removes
   method timing metadata. Separately it supplies the registered job,
   complete-review intent and only the request fields of the
   [previous source executions](edits.md). The checker learns no
   expected labels from those files. The job binds the complete graphs,
   source metadata and question. Its digest checks identity. The
   caller must supply the intended originals and establish who
   authorized them separately.
2. The [fresh checker](check_external.py) uses only standard Python
   modules and two new readers. The [source reader](review_source.py)
   checks the closed acyclic collect syntax, including earlier-stage
   references, guards and inactive rows. It computes both signs and
   exact hits for every report mask and enumerates reasons and permitted
   edits from those states. At most 3,806 subset comparisons were
   charged per order. Management's reasons for a policy change lie
   outside this permission check. The only supported intent
   is complete review on the registered domains.
3. The [proof reader](review_native.py) independently builds the
   expected mapping, declarations, facts, context tag, goal and all
   eligible rules, including unmatched rules. Ineligible rows remain
   in the assignment and location map. It checks one-object bindings,
   signed conclusions, earlier parents, complete row coverage and
   result roots. It checks business meaning for this restricted
   translation. Exact canonical bytes, spans, identity evidence,
   round selection and work accounting still rely on
   [native replay](review_replay.ml). That adapter runs the original
   OCaml verifier again. The two native modes share the solver.
4. [Grading](grade_external.py) checks order, counts, limits and both
   input digests, regenerates the streams and reruns the semantic
   checks. The earlier verification targets retain separate business
   predicates, source traces and edit tables. These checks share data
   and format conventions. Neither [embedded replay](../../docs/evidence.md#replay)
   nor a [project fingerprint](../../docs/projects.md#checking-a-saved-fingerprint)
   establishes business authorization, authorship or customer demand.

## Reproduction

From the repository root, replay the sealed attempts and earlier source
checks offline with Dune and the Python standard library.

```sh
opam exec -- dune build @bench/northstar/verify --sandbox=copy --force
```

The collection implementation was frozen at `6fd17e4` and the raw
observations at `0b5e198`. To repeat in a new directory from a clean
checkout, use Linux, Python 3.12, OCaml 4.14.5 and Dune 3.25.0.
The checker needs no optional engine wheel. Compare the classifications.
Elapsed times, process peaks and build identifiers may change.

```sh
set -e
trial_dir=$(mktemp -d)
revision=$(git rev-parse HEAD)
timeout 600 opam exec -- dune build bench/northstar/review_replay.exe
exe="$PWD/_build/default/bench/northstar/review_replay.exe"
opam exec -- python3 -ESB bench/northstar/collect_external.py "$trial_dir/run" "$exe"
python3 -ESB bench/northstar/grade_external.py "$trial_dir/run" "$exe" "$revision" > "$trial_dir/summary.json"
printf '%s\n' "$trial_dir"
```
