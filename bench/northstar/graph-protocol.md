# Delegated authority on finite graphs

Term Logibra · Step 45.10 · Public diagnostic, registered before collection

Apply the [study protocol](protocol.md#additional-checks) and the
[graphs row](tasks.csv) to two methods here. Reserve the same inputs
for SQLite and a logic system in Step 45.11. These synthetic relations
have no ZEN source. They do not test translation of an actual policy.

## Meaning and predictions

Names are numbered from zero. For every ordered pair (issuer, holder),
including the diagonal, ask for each sign of Authority. A signed report
starts that sign at the specified pair. Along a directed delegation
from holder to successor, transmit that sign for the same issuer.
An objection explicitly travels too. A dispute propagates both signs.
There is no identity substitution, priority, implicit permission or
inference from silence. Keep each written occurrence with its own ID.
At closure record each enabled (edge, issuer, sign) once, even if the
destination already has that sign. Retain the applications of unrelated
rules separately. The checks for reachability and for the immediate
grounds are distinct. Full reconstruction of minimal observation sets
is a later question.

Use n = 2, 4, 8, 16, 32 in each family. Except on rings start with
+(0,0), −(0,1) and −(1,0). The table predicts counts of positive
and negative pairs (each includes both), disputed pairs and enabled
delegation applications. Unlisted names are isolated. A zero in both
signs means neither only after a complete answer.

| Family | Edges and changes | Names | Positive | Negative | Both | Applications |
|---|---|---:|---:|---:|---:|---:|
| depth | Path from 0 to n in unit steps | n+1 | n+1 | 2n+1 | n | 3n−1 |
| branch | 0 to i, then i to n+i, for i = 1…n | 2n+1 | 2n+1 | 2n+3 | 2 | 4n+1 |
| shared | Same fork, all second edges end at n+1 | 2n+1 | n+2 | n+4 | 2 | 4n+1 |
| duplicates | Depth 2, n copies each of the first two reports | 3 | 3 | 5 | 2 | 5 |
| irrelevant | Depth 2, n additional enabled ground rules | 3 | 3 | 5 | 2 | 5 |
| started | Ring on 0…n−1 in increasing order wrapping to 0, only +(0,0) | n | n | 0 | 0 | n |
| empty | Same ring without that report | n | 0 | 0 | 0 | 0 |

For example, the two starts at holder 0 each traverse every accessible
edge. The objection at 1 traverses only the suffix, or one second edge
on either fork. Match the forks at each width for depth, catalog, fanout,
reports and edge count. This controls for the extra names as width grows.
Keep the isolated leaves on the shared side. For irrelevant rules hold
the path and reports fixed and derive distinct unrelated flags from one
fixed context fact, present on every graph. These flags have no consumers.

## Methods and checks

* Use an indexed Python worklist over signed pairs. Save a compact
  receipt bound to the complete graph, with facts in discovery order,
  a dense pair table and all immediate applications. In a fresh process
  check a finite derivation for each fact, coverage of every report,
  closure under all edges, the complete application list and table.
  Closure alone would accept self-support on a ring.
* Use [named support selection](../../docs/support.md#selection) once
  per graph with both variables projected. Specialize the two signed
  transfer rules to each supplied edge, keeping issuer variable and
  the edge as a written condition. Charge the host translation. This
  trades a three-variable product for more rules and applies uniformly
  to every graph. Keep explicit occurrence order and bind the request
  to its graph. Check and export the native record and replay it in a
  fresh process against the separately translated expected request.
  Compare complete bindings and both signs, occurrences and applications.
  This replay trusts the same implementation and translator.
* Outside timings compute path closure by Boolean matrix elimination,
  include paths of length zero for the reported holders only, and
  transport the two report sets independently. Cross-check the table
  above. Grade every pair and all immediate applications against these
  results, including returning edges on a started cycle. Keep reference
  discrepancies unresolved and withhold the affected comparison.
  No method receives the predictions or closure. Freeze the adapter and
  inputs before collection and commit attempts before grading.

## Collection

Use public order seeds from [selection](protocol.md#selection-and-independence)
with task `graphs`, family as above, index 0…4 and purpose `order`.
Sort by seed, alternating the first method starting with Python. No random
content draws. Apply the [budgets](protocol.md#budgets-and-stopping-rules)
including 600 s to build, 12 s per cold graph across producer and
checker, 768 MiB per process, native default 8,000,000 work per call,
1,800 s per method and separately for reference. Record returned work
where available. Never estimate spent work on a refusal. One correctness
run per assignment. Preserve stops and unattempted slots. Report the
full denominator and matched completions separately. Include startup,
translation, evidence export and checking. Native selection includes
evidence construction. Do not infer steady-state speed from cold runs.
Expect repeated rule scans to risk native work refusals on larger graphs.
A stop gives no signed verdict. No retries with larger budgets.
