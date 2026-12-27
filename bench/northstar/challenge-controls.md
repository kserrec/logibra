# Term Logibra · Activation controls for the Northstar reviews

Step 45.6 · Addendum to the [development ledger](challenge-ledger.md)

The first three review pairs ran under `28b9a01`. They have whole
policies, shared intermediates, cross-department paths, four original
states and two original support routes. A stricter check after the
run found that a result consumed by two departments in the graph
did not always reach two matching consumers in the review domain.

At mask 63 every variable report is present. All guards test presence
at a fixed amount and date. This mask therefore enables every row that
can fire in the review. In both dispatch versions SH13 and MA13 consume
payment support. For replenishment SH19 uses the sale, but FI06 has no
credit report. For discount Sales uses the quote, but the fixed-price
objection affects the discount directly. MA11 has no quote dispute.
Removing a positive route entirely in the latter two revisions also
leaves only one minimal positive reason after the change.

## Additional checks before execution

Keep all 192 assigned reviews and their original answers. Add **two
diagnostic pairs** outside every matrix denominator. Keep the same
price, date and fixed background unless explicitly changed below.
Use the development `review` seed with index 1 for each named family.
Use the same flag shuffle and execution order as before. No resampling.

* **Replenishment.** Also fix `account_current` present so FI06
  and SH19 consume the same sale. Require `director_purchase` on
  PR05 alone. Delegation must still suffice. Preserve every objection.
* **Discount.** Replace the sixth report `fixed_price` with
  `catalog_stop`. SA08 and SA17 now propagate an objection and MA11
  can consume the same positive quote as SA14. Require `promotion_code`
  on SA12 alone. Preserve promotional eligibility and all objections.

Predict two distinct minimal support routes, all four states, at least
three dependent applications for the decision and an intermediate on
its positive path consumed by matching rows from different departments
at mask 63, on **both** versions of both pairs. Validate this for the
original dispatch pair too. Require the same activation checks for
all final reviews. Use the additional current account and substitute
the catalog objection in those two final families, retaining their
previously registered edits and split-specific structures. A failure
blocks the affected comparison. No final seed has been used.
