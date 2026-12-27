# Term Logibra · Northstar Supply, January 2025

[Step 45.3](../../../../PLAN.md#phase-45--applied-business-rule-verification-at-northstar-supply)
· [Comparison protocol](../../protocol.md)
· [Reports](reports.csv) · [Dependency map](dependencies.csv)

**Order NS-1042 can replenish stock but cannot leave the warehouse.**
Finance placed the invoice on hold after the buyer accepted the quote.
The stock reservation still takes inventory below its reorder point.
Management must review the conflicting approval and hold.

## Source documents

This is Northstar's first fictional snapshot, effective January 1 through
January 31, 2025. It extends the [small dispatch example](../../dispatch.md)
with a quotation, actual allocation requirements and separate decisions
on freight, purchasing and conflict review. The small example keeps its
own inputs and expected answers.

| Owner and source | Requirements and purpose |
|---|---|
| [Sales](sales.csv) | SA01–03 qualify a contract. SA04–08 quote a listed item or substitute. SA09–11 establish the sale. SA12–18 allow volume or promotional discounts subject to objections. |
| [Finance](finance.csv) | FI01–05 establish or challenge credit. FI06–11 decide whether to invoice. FI12–13 protect margins. FI14–16 identify funds for replenishment. |
| [Shipping](shipping.csv) | SH01–07 check allocation and destination. SH08–12 decide whether to waive freight. SH13–18 decide expedited dispatch. SH19–20 report a stock need. |
| [Procurement](procurement.csv) | PR01–04 qualify a supplier. PR05–07 check authority to buy. PR08–10 combine those checks. PR11–16 decide whether to replenish stock. |
| [Compliance](compliance.csv) | CO01–04 retain favorable and adverse coverage reports. CO05–10 restrict trade or delivery. CO11–13 report supplier certification. |
| [Management](management.csv) | MA01–06 scope credit, promotional and shipping exceptions. MA07–10 authorize reserves, alternate suppliers and delegated buying. MA11–17 refer disputes and explicit requests for review. |

Each source row pairs a business requirement with its exact conditions
and one signed conclusion. Cite the snapshot, stable row ID and file
line in the map. A revision can move a row without changing its ID.
These six authored tables are separate from any generated scale cases.
GoRules ZEN execution and translation checks belong to Step 45.4.

### Reading a row

* One request describes an order, its proposed stock purchase and a
  single evaluation day. For this exercise both the order and the
  replacement purchase use the same amount, 0 through 10,000 integer
  cents. The amount precedes any discount. The decisions authorize
  actions without computing prices or changing the order.
* Every report in the catalog has a Boolean field. Its ID identifies
  one observation on this order. False means absent. Reports from
  different sources may disagree. Supply an explicit adverse report
  to establish opposition.
* All space-separated items in `requires` must be present. An undotted
  name refers to a report. A dotted name requires that exact signed
  result from at least one earlier row. Retain every matching producer.
  For example, FI06 requires the sale from SA09 **and** credit from
  FI01 or FI02. Credit opposition does not cancel either producer.
* `min_cents` and `from_day` are inclusive. `before_cents` and
  `before_day` are exclusive. A blank adds no restriction within this
  snapshot. The bounds refer to the same amount and day at every stage.
* Collect all hits. A question with support alone permits the action.
  Opposition alone, both signs and neither withhold it. An objection
  affects another decision only through a named dependency. A payment
  hold blocks dispatch through SH14. A purchasing freeze blocks
  replenishment through PR13. Neither implies the other.

## Hand trace

On January 15 the [order](../../fixtures/order_1042.json) is for a
6,500-cent full case. Twenty-two of 71 reports are present. The
[expected record](../../fixtures/order_1042_expected.json) lists the
30 matching source rows separately from the request.

| Stage | Matching rows | What follows |
|---|---|---|
| 1 | SA01, SA12, FI01, FI09, SH01, SH04, PR05, CO01, CO11, MA01, MA03, MA07, MA09 | Verified terms, a volume band, a current account and a manual hold coexist. Stock, mainland service, insurance, supplier certification and a standing mandate are present. The credit waiver, promotion, reserve release and delegation qualify. |
| 2 | SA04, FI02, FI15, PR01, PR06 | The listed item qualifies for a quote. The waiver supplies a second credit route. Reserves fund the purchase. The supplier qualifies and the delegated buyer supplies a second authorization. |
| 3 | SA09, SA14, SA15, PR08 | Acceptance establishes the sale. The volume band and promotion each support a discount. Procurement can source the replacement. |
| 4 | FI06, SH08, SH19 | The same sale supports invoicing, free shipping and a stock request. FI09 still opposes invoicing. |
| 5 | SH13, SH14, PR11, MA13 | All four dispatch requirements hold. The payment hold independently opposes dispatch. Funds, purchasing approval and stock need support replenishment. The invoice dispute calls for review. |
| 6 | MA15 | The dispatch dispute supplies a second reason for review. |

**Expected decisions.** Quote, discount, free shipping, replenishment
and escalation have support alone. Payment and expedited dispatch have
both signs. Removing only the hold removes FI09, SH14, MA13 and MA15.
Payment and dispatch then have support alone. Escalation has neither
sign. The replenishment decision is unaffected.

## What the map checks

The [map builder](../../policy_map.py) connects each required sign to
every possible producer. The 100 rows form six stages with 128 links,
81 crossing departments. A stage waits for all possible producers,
even when just one matching producer would establish the condition.
The source row gives the grouping of prerequisites and alternatives.

The checker rejects undeclared reports, missing signs, cycles, unused
reports and rows without a path to a question. Amount and date guards
divide January into five amount bands and five date intervals. Within
each of the 25 combinations the guards are constant. Since rows only
require presence, making all reports present maximizes the set of
reachable rows. Opposing evidence still permits a row to fire.

The checker propagates feasible combinations forward through every
requirement and backward from each question. The example amount and
day in each map row allow the row to fire and participate in a path
to a decision on **the same input**. This checks reachable evidence.
It cannot establish whether removing that row would change permission,
whether a real order is likely or whether an engine translates it correctly.

Run the [policy tests](../../test_policy_map.py) and regenerate the map
for comparison from the repository root.

```sh
opam exec -- dune build @bench/northstar/policies --sandbox=copy --force
```
