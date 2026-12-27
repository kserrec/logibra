"""Hand predicates for all intermediate signs on the development domains.

Only the registered reports, dates and amounts are covered. Everything
outside those report rosters is absent. No source table or candidate imports.
"""

from challenge_reference import decide


def signed_results(family, variant, revised, question, price, present):
    def has(*names):
        return present.issuperset(names)

    def changed(key):
        return revised and family == key

    signs = set()

    def put(key, pro, con=False):
        if pro:
            signs.add(key + ".support")
        if con:
            signs.add(key + ".opposition")

    # Buyer verification and listing are fixed in all development orders.
    contract = has("signed_contract") or has("framework_calloff")
    quote, stopped = contract, has("catalog_stop")
    sale = quote and has("order_accepted")
    cancelled = has("order_cancelled") or (stopped and has("order_accepted"))
    put("contract", contract)
    put("quote", quote, stopped)
    put("sale", sale, cancelled)
    volume = has("case_pack") and price >= 4500
    if changed("expansion"):
        volume = has("case_pack") and price >= 4000 and (not variant or price < 4500)
    if changed("discount") and variant == 2:
        volume &= has("promotion_code")
    promotion = has("promotion_code", "campaign_approved") and not (changed("discount") and not variant)
    put("volume_band", volume)
    put("promotion", promotion)
    put("margin_block", has("below_margin"))
    put("discount", quote and (volume or promotion), has("below_margin") or has("fixed_price") or stopped)

    waiver = has("waiver_signed", "waiver_scoped")
    if changed("restriction") and price > 6500:
        waiver = variant and has("director_credit", "waiver_scoped")
    if changed("dispatch"):
        waiver &= has("director_credit")
    credit = has("account_current") or waiver
    dispute = has("invoice_disputed") and (not changed("objection") or price >= 1000)
    paid = (sale and credit) or (changed("objection") and variant and dispute)
    withheld = (has("manual_hold") or has("credit_frozen") or cancelled or
                (dispute and not (changed("objection") and variant)))
    put("credit_waiver", waiver)
    put("credit", credit, has("credit_frozen"))
    put("payment", paid, withheld)

    transfer = has("crossdock_reserved", "arrival_confirmed")
    if changed("rewrite") and variant:
        transfer &= has("carrier_contract")
    stock = has("stock_reserved") or transfer
    covered = has("insurance_confirmed")
    if family == "prerequisite":
        covered |= (has("carrier_contract" if variant else "bond_verified") if revised
                    else has("bond_verified", "carrier_contract"))
    mainland, blocked = has("mainland_route"), has("carrier_stop")
    limit = 5000 if changed("threshold") else 5500
    freight = has("freight_signed", "freight_scoped") and price < limit
    put("freight_waiver", freight)
    put("allocated", stock)
    put("coverage", covered, has("insurance_adverse"))
    put("serviceable", mainland, blocked)
    put("free_shipping", sale and mainland and (price >= limit or freight),
        cancelled or blocked or has("special_handling"))
    put("dispatch", paid and stock and covered and mainland,
        withheld or blocked or has("insurance_adverse"))

    audited, suspended = has("supplier_audit_passed"), has("supplier_suspended")
    supplier = has("supplier_listed") and audited
    delegation = has("buyer_delegated", "request_signed")
    director, standing = has("director_purchase"), has("standing_mandate")
    if changed("approval") and not variant:
        delegation &= director
    if changed("replenishment"):
        standing &= variant == 2 and director
    purchase = supplier and (delegation or standing)
    if changed("approval") and variant:
        purchase &= director
    need = sale and has("below_reorder_point")
    put("certificate", audited)
    put("supplier", supplier, suspended)
    put("delegated_purchase", delegation)
    put("purchase_authority", standing or delegation)
    put("purchase", purchase, suspended)
    put("restock_need", need)
    put("funding", has("restock_budget"), has("purchasing_freeze"))
    put("replenishment", purchase and need and has("restock_budget"),
        suspended or has("purchasing_freeze") or cancelled)

    # Replace the target with its independently registered decision predicate
    # before testing the downstream escalation rule.
    signs.difference_update((question + ".support", question + ".opposition"))
    put(question, *decide(family, "development", variant, revised, price, present))
    put("escalation", any({q + ".support", q + ".opposition"} <= signs for q in
                          ("quote", "discount", "payment", "free_shipping", "dispatch", "replenishment")))
    return signs
