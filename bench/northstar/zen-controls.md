# Term Logibra · Northstar source execution controls

Step 45.4 · [Protocol](protocol.md) · [January source](policies/2025-01/README.md)

Freeze these public translation checks before running Northstar in
GoRules ZEN 2.1.8. They earn no points in the later comparisons.
Keep the original dispatch exercise separate from the January snapshot.
One execution per case, trace enabled. Apply the registered 12-second
execution deadline, 768 MiB process ceiling and 30-minute collection
limit. Save failures and the original attempts before any corrections.

## Dispatch

Use two collect tables per version. D01 accepts Current and D02 accepts
Waiver for credit. D02 additionally requires Director in the director
version. D03 needs sale, stock, insurance and credit. D04 and D05 retain
Hold and Adverse as separate objections. Only the bypass version has
D06, accepting sale, stock, insurance and Promotion without credit.
Check every intermediate hit, both final signs and dispatch permission
on all 512 masks in each of the three [reference tables](dispatch.md).

## January

Use one six-stage graph with all 100 source rows. Check all hits and
non-hits, the results passed between stages and all seven final states.
The [hand trace](fixtures/order_1042_expected.json) predicts 30 hits.
Lifting just the hold removes FI09, SH14, MA13 and MA15. Expect payment
and dispatch to become supported only and escalation to become neither.

For the [boundary orders](zen_cases.py) start with a signed contract,
verified buyer, listed item, accepted order, reserved stock, mainland
route and insurance. Stock is below the reorder point, the supplier
is listed and certified, and funds are available. Always expect SA01,
SA04, SA09, SH01, SH04, SH19, CO01, CO11, FI14 and PR01. No objection
or escalation is expected. Use two independent sets of extra reports.

| Effect | Temporary approvals and case pack | Director approvals and pallet |
|---|---|---|
| Credit, payment and dispatch | Through 7,500 cents and Jan 20 | Starting at 7,501 cents |
| Volume discount | 5,000 through 7,999 cents | From 8,000 cents |
| Free shipping | From 5,000 cents | Freight waiver below 5,000, ordinary terms from 5,000 |
| Purchase and replenishment | Through 9,000 cents and Jan 25 | From 9,001 cents |

Both sets have an authorized campaign code, active Jan 10 through 24
inclusive. It supplies an independent discount route. Hold price at
4,000 cents for date checks and use Jan 5 for price checks. Include
the previous, exact and next value at each distinct internal cutoff,
plus both ends of the bounded domain. Deduplicate overlapping days.
Require rejection outside January or the cent range before evaluation.

As coverage controls, require no hits with all reports absent and
exercise all reports present at 0, 5,000, 7,501, 8,000 and 9,001 cents
on Jan 15. The latter should collectively hit every row. Expect both
signs on all six operating decisions and support alone for escalation.

## Scope

Require exact agreement, including duplicate routes, original row IDs
and signed results. Keep the graphs, engine inputs and native trace
records. A missing case, graph mismatch, incomplete trace, unexplained
extra row or unexpected stop blocks a claim of agreement. January
coverage is sampled. No claim of equivalence on other orders, other
graph formats, recursion, commercial demand or competing performance.
