"""Independent amendments for Step 45.5. No patch reader, graph builder or engine."""

from datetime import date

from policy_map import QUESTIONS


def amendments(month):
    # Establish each replacement from the written contract. Presence includes
    # earlier signed results. The two adjacent credit bands move together.
    rules = {}
    if month >= 2:
        cap = 7500 if month < 6 else 6500
        rules["MA01"] = ("credit_waiver.support", lambda has, c, d:
                         d >= "2025-02-01" and c <= cap and has("waiver_signed waiver_scoped"))
        rules["MA03"] = ("promotion.support", lambda has, c, d:
                         d >= "2025-02-01" and has("promotion_code campaign_approved"))
        rules["MA09"] = ("delegated_purchase.support", lambda has, c, d:
                         d >= "2025-02-01" and c <= 9000 and has("buyer_delegated request_signed"))
    if month >= 3:
        rules["MA06"] = ("freight_waiver.support", lambda has, c, d:
                         c <= 5499 and has("freight_signed freight_scoped"))
        rules["SH08"] = ("free_shipping.support", lambda has, c, d:
                         c > 5499 and has("sale.support serviceable.support"))
    if month >= 4:
        rules["SA12"] = ("volume_band.support", lambda has, c, d:
                         4500 <= c <= 7999 and has("case_pack"))
    if month >= 5:
        rules["CO02"] = ("coverage.support", lambda has, c, d:
                         has("bond_verified carrier_contract"))
    if month >= 6:
        rules["MA02"] = ("credit_waiver.support", lambda has, c, d:
                         c > 6500 and has("director_credit waiver_scoped"))
    if month >= 7:
        rules["SA19"] = ("discount.support", lambda has, c, d:
                         c < 4500 and has("quote.support framework_calloff case_pack campaign_approved"))
    if month >= 8:
        rules["PR05"] = ("purchase_authority.support", lambda has, c, d:
                         c <= 8000 and has("standing_mandate"))
    if month >= 9:
        rules["FI11"] = ("payment.opposition", lambda has, c, d:
                         c >= 1000 and has("invoice_disputed"))
    if month >= 10:
        rules["CO14"] = ("destination_block.support", lambda has, c, d:
                         has("island_route pallet_pack"))
    if month >= 11:
        rules["SH02"] = ("allocated.support", lambda has, c, d:
                         has("crossdock_reserved arrival_confirmed"))
    if month >= 12:
        rules["MA18"] = ("escalation.support", lambda has, c, d:
                         c >= 9000 and has("dispatch.support crossdock_reserved"))
    return rules


def expected(january, month, order):
    cents, day = order["cents"], order["day"]
    when = date.fromisoformat(day)
    known = {name for name, present in order["reports"].items() if present}
    revised = amendments(month)
    base = [r for r in january if r.id not in revised and r.low <= cents < r.high
            and r.start <= when < r.stop]
    fired = set()

    def has(names):
        return known.issuperset(names.split())

    # Saturate the positive rules without using table order or the stage map.
    while True:
        count = len(known)
        for r in base:
            if known.issuperset(r.requires):
                known.add(r.conclusion)
                fired.add(r.id)
        for key, (sign, applies) in revised.items():
            if applies(has, cents, day):
                known.add(sign)
                fired.add(key)
        if len(known) == count:
            break
    states = {}
    for q in QUESTIONS:
        if q + ".support" in known:
            states[q] = "both" if q + ".opposition" in known else "support-only"
        else:
            states[q] = "opposition-only" if q + ".opposition" in known else "neither"
    return fired, states
