# Term Logibra · Northstar change contracts

Step 45.6 · [Protocol](protocol.md) · [Monthly intent](history-ledger.md)
· [Assignments](tasks.csv)

Register these tests before generating variants. They are hypothetical
forks of the complete April policies, except the bond test, which starts
from May. Use explicit versions on the same day. None replaces a monthly
snapshot. The contract for a trial can be narrower than the actual
monthly change. In particular, ask whether the June credit change would
qualify as a restriction.

## Development domains

Each row below varies six report occurrences. Their names also identify
their positions before shuffling. All reports outside that set and the
fixed context are absent. The sixth observation remains in the domain
for reasons and stays fixed for review edits. In the table, Q supplies
`buyer_verified listed_item`, S supplies Q plus `signed_contract order_accepted`,
D supplies S plus `mainland_route insurance_confirmed`. R supplies S plus
`below_reorder_point supplier_audit_passed restock_budget request_signed`.

| Task and family | Question | Center cents | Fixed present | Six reports |
|---|---|---:|---|---|
| discovery rewrite | dispatch | 5000 | D account_current | crossdock_reserved arrival_confirmed stock_reserved carrier_contract manual_hold insurance_adverse |
| discovery expansion | discount | 4500 | Q | signed_contract case_pack promotion_code campaign_approved below_margin fixed_price |
| discovery restriction | payment | 6501 | S waiver_scoped | account_current waiver_signed director_credit manual_hold invoice_disputed credit_frozen |
| discovery scoped | discount | 4500 | Q | framework_calloff signed_contract case_pack campaign_approved below_margin fixed_price |
| discovery threshold | free_shipping | 5000 | S | mainland_route carrier_stop freight_signed freight_scoped special_handling order_cancelled |
| discovery prerequisite | dispatch | 5000 | S mainland_route account_current | bond_verified carrier_contract insurance_confirmed stock_reserved manual_hold insurance_adverse |
| discovery objection | dispatch | 1000 | D | invoice_disputed manual_hold account_current stock_reserved insurance_adverse credit_frozen |
| discovery approval | replenishment | 5000 | R | supplier_listed standing_mandate buyer_delegated director_purchase supplier_suspended purchasing_freeze |
| review dispatch | dispatch | 5000 | D waiver_scoped | stock_reserved account_current waiver_signed director_credit manual_hold insurance_adverse |
| review replenishment | replenishment | 5000 | R | supplier_listed standing_mandate buyer_delegated director_purchase supplier_suspended purchasing_freeze |
| review discount | discount | 5000 | Q | signed_contract case_pack promotion_code campaign_approved below_margin fixed_price |

Discovery uses June 30, July 1 and July 2, 2025. Cross each day with
the center amount and its two cent neighbors, then all 64 masks, low
bit first. Review uses July 1 and the center amount only. One pair per
review family, two per discovery family. The [shipping control](protocol.md#public-controls-and-history)
remains separate from these development assignments.

## Contracts for the queried decision

Test both permission inclusions and both signs and their minimal reasons
on every pair. Score the following obligations only. For a timed edit
require the original state outside its active days. The development
edits apply on all three days.

| Family | Required behavior during the edit |
|---|---|
| rewrite | Keep dispatch signs and minimal reasons for both signs after changing the cross-dock checklist. |
| expansion | Every previously permitted discount must still be permitted after widening the case band. |
| restriction | Every newly permitted invoice must have been permitted before moving the waiver limit. |
| scoped | Preserve both discount signs except on framework case packs with campaign approval below 4,500. |
| threshold | From 5,000 cents require support on a mainland order. Below that price require mainland, signed and scoped freight waiver. Preserve opposition and preserve both signs outside 5,000–5,499. |
| prerequisite | Preserve the verified bond requirement on any newly supported dispatch under relaxed carrier terms. |
| objection | Keep dispatch support. Opposition may change only on disputed invoices below 1,000. |
| approval | Keep all opposition. Replenishment support requires a listed supplier and either a standing mandate or both delegation and director approval. The director check must leave the mandate route intact. |

Compare the following implementations of each brief. The predictions
are hypotheses. Determine the label from the exhaustive observed
relation and an independently written predicate for the two decisions.
Any disagreement leaves the affected comparison unresolved.

* Rewrite SH02 in reverse order. Add a redundant accepted-order test
  in one version and a carrier contract test in the other. Expect the
  first to be inert for dispatch, even though allocation can change
  outside this domain.
* Lower SA12's floor to 4,000. One version also ends the band at 4,500.
* End MA01 at 6,501. One version also starts MA02 there. Expect equal
  gains and losses for the second version despite violating inclusion.
* Add July's SA19 below 4,500, with and without the framework condition.
* Lower SH08's floor to 5,000 or 5,001. End MA06 at 5,000 in each.
* Supplement May's CO02 with CO14 accepting a verified bond or, in
  the other version, carrier terms alone.
* Apply September's FI11 floor of 1,000. In one version change the
  conclusion to payment support.
* Require a director on MA09 alone or on PR08 instead.

Expect one compliant and one violating pair in each family. A changed
hit alone earns no violation. Keep the first violating coordinate in
the reference, never in the assigned input.

## Review obligations and reservations

The three development reviews require a director on MA01, end PR05
at 5,000 exclusive, or end MA03 on July 1 exclusive, respectively.
Each can only remove support via that route. Keep all opposition.
Require all four old states, two sufficient routes, a shared prerequisite
and at least three dependent applications across departments. Test
every subset for each sign and every editable destination for action
reversal. A fixed external observation can appear in a reason.

Reserve the following structures. Do not generate final instances
before the [specified freeze](protocol.md#selection-and-independence).

* Held-out orders also accept a substitute, allowing two producers of
  the same quote. Confirmation replaces the listed-item requirement
  in SA04 with a new intermediate requiring a listed item and order
  acceptance. Fix acceptance present in that context.
* Per final discovery family cross both edits above with two schedules.
  Held-out schedules apply before the center day or from it onward.
  Confirmation applies on the center day alone or on the two flanking
  days. Restore the original rows in complementary intervals. Distinct
  copies retain distinct source IDs. These timed replacements and joins
  are absent from development.
* For each final review family use a positive edit and an objection.
  Held-out positive edits additionally require a director on current
  credit, a director on delegation, or campaign approval on case volume.
  Confirmation adds an independent director waiver, director purchase
  authority, or code-only promotion. Preserve opposition. Held-out
  objections propagate from a signed waiver, a delegated buyer or a
  promotion code via Finance or Procurement. Confirmation instead
  objects directly on waiver and allocation, delegation and supplier,
  or promotion and quote. Preserve support.
* Reserve the separate `maintenance/reserved` slot for a new cross-owner
  requirement with boundary and unchanged cases. Keep its concrete
  request unopened until Step 45.18. Do not use the final assignments
  or the maintenance seed for development.

## Selection and recording

Use the exact family spellings above and the [registered seed](protocol.md#selection-and-independence).
For each family shuffle the listed variants with CPython 3.12
`Random(cases seed for index 0).shuffle`, schedules outermost in listed
order. For each index use a fresh `cases` stream, shuffle only the
first five flags and retain the sixth. Use opaque pair IDs derived from
the index's `order` seed. Interleave the families by sorting on that
seed, breaking ties by family and index. Keep `property` separate for
the property tests. No screening or replacement based on outcomes.

Reject undeclared or duplicate reports, overlaps with fixed facts,
cycles, missing dependencies and unreachable rules. Fingerprint both
versions, question, fixed facts and variable set after stripping source
IDs, locations, pair names, row order, condition order and bit ordering.
Keep business report meanings, signed predicates, bounds and multiplicity.
Reject repeated pairs within or across splits. A collision or failed
construction blocks comparison. Report exposure to generation and labels.

Execute discovery before review. Use whole graphs and native collect
outputs at every stage. Save the initial attempts before inspecting
labels. Use the 768 MiB process cap, a 12-second outer deadline per
pair including startup and export, and 30 minutes per reference row.
Retain incomplete calls and unattempted slots. Reference grading stays
outside execution. This is rehearsal data. No comparative scores.
