# Northstar Supply revision ledger

Step 45.5 · [Protocol](protocol.md) · [January](policies/2025-01/README.md)
· [Dated amendments](policies/changes.csv) · [Assigned orders](history_cases.py)

These are intended changes at a fictional distributor. Each takes effect
on the first day of the month, replacing the named rows in place or
appending a new row. Carry every other source row forward verbatim.
An ID keeps its department and sign. Keep all 71 report meanings and
all seven questions. Never pick a different January order to explain a
later decision.

## Contracts before any faults

Read this table on the same order and day, with the immediately preceding
and succeeding policies explicitly selected. The allowed changes apply
to the month of introduction and the registered three-day checks.
Conditions within a row are conjunctive. Preserve alternate routes and
all signs, authorizations and report reasons outside the specified paths.
Only a change in support alone versus any other state may change permission.
A newly created or resolved dispute can add or remove a referral through
MA11–16 when no other referral suffices. A changed route can also change
the sufficient reports for a sign without changing the sign.

| Month | Scope and expected effect | Protected behavior |
|---|---|---|
| February | From Feb 1 renew MA01 signed scoped waiver through 7,500, MA03 approved campaign code and MA09 delegated buyer with signed request through 9,000. May add payment, dispatch, discount and replenishment support. | Jan 31 stays outside both offers. Keep January's explicit expirations when evaluating the old version. All opposition stays fixed. |
| March | At 5,000–5,499 cents remove automatic freight under SH08 and extend MA06 to the same band. May lose freight support. | A signed scoped exception keeps the benefit via SH09, with a different reason. All other bands and objections stay fixed. |
| April | Extend SA12 down to 4,500. Quoted cases at 4,500–4,999 may gain discount support via SA14. | Keep the pallet boundary at 8,000 and discounts from promotions. |
| May | CO02 accepts verified bonds only with carrier terms. Uncontracted loads may lose dispatch support. | CO01 positive insurance still suffices. Keep adverse evidence. |
| June | Move the scoped credit cutover from 7,501 to 6,501. In that band MA01 loses the manager route and MA02 gains the director route. Payment and dispatch support may go either way. | Both signatures preserve clearance with a different reason. Keep current accounts and all opposition. |
| July | Add SA19 for supported quotes on framework case packs with approved campaigns below 4,500. May add discount support. | No change to volumes, ordinary promotion codes or objections. |
| August | Extend PR05 standing mandates through 8,000. May add replenishment support at 7,501–8,000. | Keep supplier, need, funding, delegation and revocation checks. |
| September | Remove FI11 invoice dispute holds below 1,000. May remove payment and dispatch opposition. | Preserve all positive routes and independent holds. |
| October | Add CO14 blocking pallet delivery to islands. May add opposition to free shipping and dispatch via SH06. | Keep positive route evidence, including authorized island service. |
| November | Reverse the printed order of SH02's two conditions. | Same conjunction, matching rows, signs, permissions and report reasons everywhere. |
| December | Add MA18 to refer supported dispatches with a cross-dock reservation at 9,000 or above. | Require the reservation even if ordinary stock supports dispatch. Keep every earlier decision and referral. |

## Selection and checks

* Select by calendar in 2025 for ordinary processing. For paired runs,
  substitute only the version. Blank date bounds span the whole study
  year for those runs. Explicit dates still constrain the row. Reject
  any date outside 2025. Keep the Step 45.4 January-only graphs separate.
* Use question order quote, discount, payment, free shipping, dispatch,
  replenishment, escalation. Take the first reachable question from a
  changed row, including a rewrite. Use the first changed cent bound
  by row ID, lower then upper, using the new bound. Additions count.
* For each transition in calendar order, index 0–10, use family `adjacent`
  and the [public seed](protocol.md#selection-and-independence). Start
  with threshold −1, exact, +1 cent on day one if present. Follow with
  5,000 cents on days −1, 0, +1. Try empty then full masks. Drop repeated
  tuples and amounts outside 0–10,000. Fill to 16 with CPython 3.12
  `Random` seeded for `cases`. Draw day by `randrange(3)`, mask by
  `getrandbits(71)` with bit zero on the first catalog row, then cents
  by `randrange(10001)`. Use the first occurrence of each tuple. Run
  one order per group per round, sorting groups by `order` seed then month.
* Check every matching row and all seven signed states against the
  January rules overlaid with separately written intent predicates.
  The [controls](history_cases.py) predict the exact signed differences
  on day one. Plus and minus mean gain and loss, `!` marks opposition.
  Also check those same orders one day either side, holding version
  fixed to isolate date effects. February's renewals alone should
  activate across midnight on these orders. Independently select by
  calendar on all three dates and compare to the corresponding explicit
  run. Keep the 13 controls and calendar runs outside the 176 orders.
* Retain whole graphs, original requests and lossless ZEN traces. Check
  each whole monthly dependency graph within its effective month. Count
  a head, each prerequisite and each nontrivial interval comparison as
  fields. Count one possible binding per source row for a single order,
  plus actual row matches separately. These structural counts precede
  translation. Keep any over-limit graph and report any partitioning.
* Use the registered 768 MiB limit and a 12-second outer deadline for
  this entire source recording including preparation and export, with
  no retries or candidate timings. Preserve unfinished slots on failure.
  Disagreement rejects the history check. Agreement on this sample
  cannot establish general preservation or complete reason equivalence.
