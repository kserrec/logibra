# Term Logibra at Northstar Supply

[Phase 45](../../PLAN.md#phase-45--applied-business-rule-verification-at-northstar-supply)
· Step 45.1 · [Task matrix](tasks.csv) · Registered before the trials

## Decision to make

Assume a fictional distributor already runs GoRules ZEN. Should it add
Logibra to review disputed orders after a policy change? Start with ZEN
and a small Python reviewer. Consider a trial only if Logibra completes
more reviews correctly within the same limits or repeatedly saves time
at full coverage. Test discovery of unintended changes separately.

In the [payment trial](../compare/dispute.md), shared Python code recovered
all reasons from three different records. Following just the cited parents
missed 12 of 184 reasons. Predict that a single path will again miss at
least one alternative, Python will suffice for the simple table, and the
two complete reviews will tie on small inputs. The open question is
whether explicit dependencies help once departments share prerequisites.
An exact match from path traversal on every case would overturn the first
prediction. A verified missed violation by exhaustive Python or a coverage
gap between complete reviewers would overturn the corresponding prediction.

Use the compiler at `631163e83052d3238acaf9b11c6273553bd9491b`.
Keep the earlier experiments and their measurements separate. Use local
synthetic inputs and [optional benchmark packages](../compare/requirements.txt).
No customer records, runtime additions, kernel changes or enlarged limits.

## What a request means

* Keep the original ZEN decision graphs, department, effective version,
  source row IDs and locations, order and occurrence IDs, named entities,
  question, evaluation day and change contract separately from the
  producer. A contract names the decisions in scope, permitted direction
  of change, protected signs, actions or reasons and the required behavior
  outside scope. Write it before generating faulty edits.
* Use twelve monthly snapshots for 2025. Dates are Gregorian calendar
  days, with inclusive starts and exclusive ends. Select a snapshot by
  date for normal operation. For a revision comparison explicitly select
  both versions and keep the evaluation day and order fixed. Test date
  rollover separately, including the day before, on and after a boundary.
  Use integer cents from 0 through 10,000 for the bounded price tests.
* Start from the [collect table](../compare/policy_protocol.md). Conjoin
  guards, retain every matching row and pass signed results through an
  acyclic sequence of tables. Check each added graph shape against actual
  ZEN execution in 45.4 before use. No priority, implicit defaults,
  coercions, general expressions or monetary arithmetic. Reject malformed
  records, missing mandatory fields and duplicate IDs. Classify valid
  inputs outside the supported grammar separately.
* A report flag records presence. False supplies no opposite. An adverse
  report is a separate observation and both may be present. Keep repeated
  reports under distinct occurrence IDs. A rule can fire even when a
  supported condition is disputed. After complete evaluation retain
  support and opposition independently, as in
  [named support](../../docs/support.md). Only
  support alone permits the action. Opposition alone, both and neither
  withhold it for different reasons. An unfinished result has no action.
* In a reason comparison vary only reports tested for presence. Fix the
  source version, other facts, catalog, date and amount. A reason for one
  sign is a subset of present report IDs sufficient for it with no
  sufficient proper subset. Include the empty set if context suffices.
  Compare sets of sets by ID. Keep row changes and duplicate derivations
  visible separately. Renaming a row alone preserves reasons.
* An edit adds an absent report or withdraws a present one. Permit both
  in a set, at most once per editable ID. Preserve fixed observations and
  recompute from source. For each sign distinguish withdrawals eliminating
  it from additions supplying it. For action reversal require the opposite
  permission and check **every admissible proper subset** for minimality.
  Record all inclusion-minimal edits, even those of different sizes. Only
  a complete check can establish that no permitted edit works.

## Methods and costs to attribute

Matrix names specify methods. A group count times its units gives the
denominator **per method**. Repetitions, individual witnesses, signs and
alternative paths never enlarge it.

| Method | Work performed |
|---|---|
| `zen` | Original ZEN execution and native row trace. Also the source check for every nonrecursive workload. |
| `python` | Direct indexed evaluation and a compact receipt with order, request and fired rows. Use exact enumeration or a justified interval cover for discovery. |
| `logibra` | Translate to named support, save and replay native evidence. Use the same host candidate search as Python. |
| `zen-python` | ZEN execution plus Python review of source, trace and dependencies. The primary baseline. |
| `zen-logibra` | Same execution and trace. Substitute Logibra for derivation checks it can perform. Retain necessary host work. The primary challenger. |
| `zen-both` | Add Logibra after the complete baseline. Count extra errors found and added cost separately. |
| `examples`, `property` | Fixed regression cases and boundary-aware property tests in ZEN. A clean sample is inconclusive. |
| `z3` | Encode both signs independently. Seek a violating model over the shared finite domain. Record solver uncertainty and assumptions for absence of a model. |
| `sqlite`, `logic` | Recursive SQLite and SWI-Prolog for the graph task. Use Soufflé if SWI-Prolog is unavailable. Record versions, native tracing and any unavailability. |

Give matched reviewers identical inputs, output obligations, access to
the full source and the same independent check. Compare one cited path,
all grounded applications and reconstruction of all reasons from those
applications. Use common reconstruction wherever possible. Attribute
date selection, amount partitions, graph extraction, search, translation,
serialization and checking to the workflows that need them. Record which
work the substitution actually removes. Report the cost of the shared
ZEN execution in every ZEN workflow and its review increment separately.

## Assigned cases

### Public controls and history

* **Dispatch.** Use the [nine observations and predictions](../../PLAN.md#one-business-and-a-concrete-test)
  in the order listed, sale as the least significant bit. All nine may
  change. Compare the original independently with the director rule and
  with the promotion bypass. Check all 512 orders per pair, 1,536 distinct
  versioned inputs. Expect eight changed states, two changed actions and
  another 24 changed explanations per pair. Reuse complete truth tables
  for subset checks. Step 45.2 establishes these answers before adapters.
* **Shipping.** One table, every cent in range and independent Member,
  Promo and Hold flags. Hold opposes. Original support requires at least
  5,000 cents. The intended restriction also needs Member or Promo.
  A faulty variant allows Promo regardless of price. Compare each to the
  original under the contract of no new permissions. Expect preservation
  of that inclusion for the restriction and a violation for the bypass.
  Establish labels on all 80,008 orders per version. For exact search a
  representative per constant guard interval and flag tuple suffices
  with a checked partition. Keep this familiar example out of final scores.
* **History.** Compare 11 adjacent month pairs. Per transition use the
  first changed threshold in source ID order and the first affected
  question. Test one cent below, at and above it on the effective day
  with all reports absent and all present. Repeat on the three days
  around that date at 5,000 cents. Fill to 16 distinct orders using
  seeded draws from the same three days, all report masks and the
  full cent range. Skip missing thresholds and out-of-range values.
  Pin the draw order before the history check in 45.5. Check both
  versions on the same input. This sample cannot certify preservation.

### Primary review

| Family | Shared prerequisite | Independent routes | Possible objection |
|---|---|---|---|
| Dispatch | Stock allocated to the order | Current account or authorized waiver | Finance hold |
| Replenishment | Approved supplier | Standing purchase authority or delegated approval | Supplier suspension |
| Discount | Qualified contract | Volume band or authorized promotion | Margin objection |

Embed each question in a whole departmental snapshot. Require at least
three dependent rule applications, a shared intermediate used by two
departments, two sufficient routes and explicit opposition. Try the
whole policy first. Report any partition as a separate experiment.

Use one development pair per family. Reserve two distinct pairs per
family in **each** final set, held-out and confirmation. Change a positive
route in one pair and an objection in the other. Vary six independent
report occurrences in declared order. Each pair has 64 orders and all
four original states must be attainable. The first five reports are
editable. The sixth is an externally supplied report, fixed for edits
but still available to explain the decision. Reason subsets test
sufficiency even for observations the reviewer cannot change.

For each family that gives 128 final reviews per set, 384 across the three
families. Independently tabulate both versions from the business brief.
Use the table to test every subset and allowed destination. Cross-check
the same orders, intermediate results and final actions in the original
graphs. Keep the reference calculation outside the measured methods.
Never supply these tables to a competitor.

### Change discovery

Use eight edit families. Generate two pairs per family for development
and four per family for each final set. Aim for equal numbers of faithful
and faulty edits in each family. Keep inert mutations under their actual
behavioral label. Include changes with offsetting gains and losses and
changes affecting another department.

| Edit family | Required relation between old and new |
|---|---|
| Rewrite | Same four-state answer and same minimal reasons |
| Expansion | Every old permission survives |
| Restriction | Every new permission existed before |
| Scoped exception | Identical states outside the named subset |
| Threshold shift | Exact new cutoff, identical states outside the changed interval |
| Removed prerequisite | No new support without the protected requirement |
| Changed objection | Only the specified opposition may change, preserve all support |
| Additional approval | Gate only the named route, preserve every unrelated route |

Fix a question, two versions, a contract and a domain per pair. Use all
64 report masks at three consecutive cent values and three consecutive
days centered on the registered interior cutoffs, 576 inputs per pair.
Use 5,000 cents and 2025-07-01 when there is no relevant boundary. State
contract predicates precisely in the ledger before producing variants.
Evaluate independent predicates over this whole grid and check source
execution. Test both inclusion directions, state and reason differences
even when the contract protects only one. Give methods the contract
and domain, withholding mutation labels, witnesses and review orders.
Keep discovery pairs separate from the review pairs.

For fixed tests use the lowest and highest price and day in all
combinations at masks 0 and 63. For shipping use 0, 2,500, 7,500 and
10,000 cents at both extreme masks. For property tests use one seeded
Hypothesis run per pair, up to 64 examples without a database or
shrinking. Allow every mask. Draw cents and days from the union of
in-domain guard boundaries, their in-domain neighbors and the domain
endpoints, mixed equally with a draw over the full domain. Record actual
examples tried. Allow a stop on a confirmed violation. Require exact
methods to account for all unsearched cells before claiming preservation.

### Additional checks

* **Evidence.** Pair each of eleven challenges with an intact control.
  Substitute another order, revision, fact set or question. Separately
  alter an unused source row, a binding, a sign or a parent. Omit an
  uncited route with consistent numbering. Finally, drop a translated
  condition once where the action agrees and once where it changes.
  Keep each challenge structurally valid. Expect every control to pass
  and every false full claim to fail at its responsible layer. Record
  fields a format cannot express and check the corresponding business
  claim in the complete workflow.
* **Graphs.** Test delegation with depth, branching, shared paths,
  duplicate reports and irrelevant rules varied individually. Add rings
  with and without a starting fact. Use sizes 2, 4, 8, 16 and 32 for
  each of these seven series. Check all named pairs and both signs by
  independent finite closure. A cycle alone cannot start a derivation.
  Compare reachability separately from reconstruction. No ZEN claims.
* **Scale.** Grow total rules through 25, 50, 100, 200 and 400. Grow the
  relevant chain in one series and unrelated rules in the other. Keep
  one order and query fixed within each series. Keep requests exceeding
  the [rule field or work limits](../../lib/tfl/limits.ml) in the results.
* **Maintenance.** Reserve one cross-department amendment with new and
  unchanged cases. Start each attempt from the same freeze. Check old
  artifacts against their old inputs and rerun boundary cases. Count
  touched files, changed lines, duplicated logic, dependencies and
  reusable versus policy-specific work. No inference about human effort.

## Selection and independence

Use separate development, held-out, confirmation and maintenance inputs.
For public and development generation use revision
`522d0e6b1317aca3f50d9ab889c14e81c6ecafa3`. For the other splits use
the full lowercase ID of the **first** commit titled
`Step 45.16 — Freeze Northstar implementations`. It must include the
adapters, translations, searches, checkers, scorer, timers and tool
versions. Record it before deriving either final set. Do not choose
among commits after inspecting seeds.

Use the first eight bytes of SHA-256 as an unsigned big-endian integer
over the ASCII text below, replacing fields without a trailing newline.

`northstar-45-v1/<revision>/<split>/<task>/<family>/<index>/<purpose>`

Use matrix spellings, lowercase ASCII family names, zero-based decimal
indices without padding and separate purposes `cases`, `order` and
`property`. Pin the family names, deterministic generation algorithm,
structural exclusions and order of draws with the generator in 45.6.
Reserve different rule shapes and edit combinations from development.
Detect duplicate cases across splits after removing incidental names
and row order. Log generator exposure, duplicates and failed generation.
Flag a duplicated final pair or failure to generate a required input
as a protocol failure blocking the affected comparison. Never replace
a case based on a method's output. A public generator does not
guarantee a blind trial.

Run discovery before disclosing review inputs. Seal both sets of initial
outputs before inspecting their scores. Keep the maintenance change
unopened until 45.18. Record protocol changes before any rerun. Corrections
after disclosure require separately registered fresh cases. Retain both
the initial attempts and later results.

Three checks answer different questions.

1. [Native replay](../../docs/evidence.md#replay) checks the embedded
   argument. Supplying the independently retained expected request
   additionally checks its identity. Both can share the original solver.
2. A fresh checker receives the saved bytes and original business inputs.
   Check version, source, date, question, intent, observations, bindings,
   applicable rows, signed conclusions, parent dependencies and claimed
   completeness without importing the producing translation or explanation
   code. Compare the translation to the full source, including unused rows.
   A valid proof for a faulty translation can pass the first check
   and must fail this comparison with the source.
3. Grade against separate business predicates, complete subset tables
   where specified, and execution of the unmodified graphs. Confirm every
   proposed counterexample in **both** versions. Report shared code, data
   and engine reruns. Neither a fresh process nor a project fingerprint
   establishes independent semantics, authorship or real-world approval.

## Scoring

**One review** is one order, question and version pair. Award one success
only when both versions have exact states and actions, all minimal reasons
per sign, all permitted minimal action reversals and successful external
checks of the saved claims within budget. Reject omissions and extras.
Report sign-specific withdrawals and additions separately. Also score
the answer alone and one valid derivation per present sign separately.
An absent sign needs completed evaluation. Never count a single proof
as a certificate of completeness.

**Worked example, hypothetical.** Four assigned reviews produce the
following outcomes. In the second, the original dispatch record cites
Current and omits the equally sufficient Waiver route. Only sale, stock,
positive insurance, Current and Waiver are present. Both the original
and the director revision still permit dispatch.

| Review | Both answers correct | One proof per present sign | Complete and checked |
|---|---|---|---|
| Complete two-sided dispute | Yes | Yes | Yes |
| Missing uncited route | Yes | Yes | No |
| Timeout before either answer | No credit | No credit | No credit |
| Complete support-only order | Yes | Yes | Yes |

Answers and proofs each score 3/4. Complete review scores **2/4**.
The missing route is an incomplete explanation. The timeout remains a
timeout. Accepting a claim of completeness for the missing route is a
separate checker failure.

For a disputed order replace Current with Hold. Originally both signs
hold. Under the director rule only opposition remains. Removing Hold
alone now leaves neither. To permit dispatch in that revision, withdraw
Hold and add either Current or Director. These are two distinct minimal
edits. Neither addition by itself removes opposition.

**One discovery** is one version pair and contract. A true detection
needs a source-confirmed violating order. Count each pair once, even
with several witnesses. Report valid witnesses over all proposed ones.
On labeled violations report detections and misses over all violations,
including abstentions among misses. Break out false preservation claims.
On compliant pairs report false alarms, correct complete preservation
and inconclusive results. An invalid witness earns no detection.
Evidence from a finite grid supports conclusions only on that grid.

For every method report assigned, attempted, correct and complete,
incorrect, unsupported, invalid input, unknown, partial, work refusal,
timeout, memory limit, process failure and unattempted counts. Preserve
the specific stop and any valid partial witnesses. Show the full
population and the common supported subset by family. Never delete
failures from assigned denominators. Flag unresolved reference labels
separately, exclude them from accuracy calculations and withhold a
comparative decision for an affected family.

## Budgets and stopping rules

Use one Linux x86-64 host offline. Record build flags, versions, CPU,
load, environment, source IDs and commands. Follow the [earlier
resource controls](../compare/common.py) with these explicit units.

* Allow 600 seconds per build. Give each method 12 seconds elapsed per
  execution of a unit including startup, preparation, export and required
  checks. Use a single deadline across subprocesses, 768 MiB virtual
  memory per process, one order at a time. Keep the native 8,000,000
  work units per Logibra call. No retries with higher limits. Record
  maximum resident memory, child count and work per call. Work units
  cannot be compared across solvers.
* Bound host enumeration by the declared domain. For one review permit
  per version at most 512 distinct report masks, 512 distinct candidate
  edit sets per starting order and 262,144 subset comparisons. Count
  repeated evaluations and include their time. Stop on a limit, classify
  it and continue with the next assigned unit. Run every scale size
  even after an earlier refusal.
* Run correctness once per unit. Cap each matrix row at 30 minutes per
  method, including repeats and calibration. Use 30 minutes separately
  for independent reference construction per row. For maintenance,
  apply execution limits to regression runs and record editing effort
  separately. Interleave groups in seeded order.
  On exhaustion keep the unfinished unit and all unattempted slots.
  A missing tool stays visible. No early stop for a promising result.
* Save raw requests, source revisions, assignments, tool and method IDs,
  outcomes, artifacts, diagnostics and individual measurements. Keep
  reference grading outside method timings. Include any independent
  checking required to deliver a usable review inside them. Report
  evidence bytes and separately held source bytes. Reconcile the
  expected case list against the raw records before scoring.

## Timing and decision rule

Measure total elapsed time to a checked answer and separately preparation,
answer, explanation, export, replay and external check where separable.
Record cold starts, repeated queries with unchanged data and a single
rule edit followed by a fresh query. Include any cache construction and
invalidation. Report descriptive costs for discovery, direct methods,
the added check and scale runs. Never subtract a failed method's time.

For paired timing take the lowest report mask in each original state
per final review pair, four orders per pair, eight per family. Select
using reference answers alone. These are repeats of assigned cases.
Use nine paired rounds, alternating which method runs first. Start
with `zen-python` on the held-out set and `zen-logibra` on confirmation.
In each round use fresh processes for cold reviews and one untimed
warm-up before each warm measurement. Do not
reuse final answers. Repeat the same schedule for each method paired
with itself. Retain distributions and any failed or incomplete pairs.

Decide per family. Compare `zen-logibra` with `zen-python` first.
An unexplained wrong decision, accepted false evidence, invalid claimed
witness or unresolved reference disagreement blocks a recommendation
for that method and task. Require complete assignment records, valid
controls and the same outcome on **both** final sets.

1. Prefer coverage. Require at least one additional correct, complete
   review on each of the two distinct pairs in that family and no lost
   successes. That is at least 2/128 per set and rules out a gain confined
   to one edit. Report smaller differences without changing the default.
2. At 128/128 for both methods, compare cold elapsed time summed over
   the same eight checked reviews per round. Use the [paired noise
   rule](../performance/README.md). For each set take the largest of 5%
   and the eighth smallest of nine absolute relative differences from
   each method's self-comparison, relative to the first run in the pair.
   Require a median paired reduction
   relative to the baseline above that margin and at least eight of
   nine rounds faster. No timing verdict on a zero denominator, failed
   pair or material warm slowdown beyond its own calibrated margin.
3. Attribute a gain only if it survives shared reconstruction and a
   competent matched implementation. Report maintenance, memory, extra
   trusted code and any simpler sufficient direct method alongside it.
   A fixable baseline error cannot justify switching. No advantage on
   the registered measures means retain the simpler sufficient method.

These thresholds express replication across edits and the project's
measurement resolution. They are engineering criteria for considering
a separate reviewer trial. They establish neither human preference,
production reliability nor demand.
