"""Business predicates and finite labels. No graph, amendment or evaluator imports."""

from dispatch_oracle import STATES, minimal


def decide(family, split, variant, revised, cents, present):
    """Two independent signs on the ledger domains. Fixed prerequisites
    such as approved carrier service on a dispatch order are implicit."""
    def has(report):
        return report in present

    case, campaign = has("case_pack"), has("campaign_approved")
    code, signed = has("promotion_code"), has("signed_contract")
    if family in ("discount", "expansion", "scoped"):
        quote = signed or has("framework_calloff")
        volume = case and cents >= 4500
        promotion = code and campaign
        objection = has("below_margin") or has("fixed_price") or has("catalog_stop")
        if revised and family == "expansion":
            volume = case and cents >= 4000 and (not variant or cents < 4500)
        if revised and family == "scoped":
            promotion |= bool(case and campaign and cents < 4500
                              and (variant or has("framework_calloff")))
        if revised and family == "discount":
            if variant == 2:
                volume &= code
            elif variant:
                objection |= code if split == "heldout" else promotion and quote
            elif split == "development":
                promotion = False
            elif split == "heldout":
                volume &= campaign
            else:
                promotion = code
        return quote and (volume or promotion), objection

    if family in ("replenishment", "approval"):
        supplier, standing = has("supplier_listed"), has("standing_mandate")
        delegated, director = has("buyer_delegated"), has("director_purchase")
        objection = has("supplier_suspended") or has("purchasing_freeze")
        authority = standing or delegated
        if revised and family == "approval":
            authority = authority and director if variant else standing or (delegated and director)
        if revised and family == "replenishment":
            if variant == 2:
                authority = delegated or (standing and director)
            elif variant:
                objection |= delegated if split == "heldout" else delegated and supplier
            elif split == "development":
                authority = delegated
            elif split == "heldout":
                authority = standing or (delegated and director)
            else:
                authority |= director
        return supplier and authority, objection

    if family == "threshold":
        limit = (5001 if variant else 5000) if revised else 5500
        waived = has("freight_signed") and has("freight_scoped") and cents < (5000 if revised else 5500)
        return (has("mainland_route") and (cents >= limit or waived),
                has("carrier_stop") or has("special_handling") or has("order_cancelled"))

    stock, current = has("stock_reserved"), has("account_current")
    waiver, director = has("waiver_signed"), has("director_credit")
    hold = has("manual_hold") or has("credit_frozen")
    adverse = has("insurance_adverse")
    if family == "restriction":
        if revised and cents > 6500:
            waiver = bool(variant and director)
        return current or waiver, hold or has("invoice_disputed")
    if family == "rewrite":
        transfer = has("crossdock_reserved") and has("arrival_confirmed")
        if revised and variant:
            transfer &= has("carrier_contract")
        return stock or transfer, hold or adverse
    if family == "prerequisite":
        bond, terms = has("bond_verified"), has("carrier_contract")
        cover = (terms if variant else bond) if revised else bond and terms
        return stock and (has("insurance_confirmed") or cover), hold or adverse
    if family == "objection":
        dispute = has("invoice_disputed") and (not revised or cents >= 1000)
        if revised and variant:
            current |= dispute
            dispute = False
        return stock and current, hold or adverse or dispute
    if family == "dispatch":
        if revised:
            if variant:
                hold |= waiver if split == "heldout" else waiver and stock
            elif split == "development":
                waiver &= director
            elif split == "heldout":
                current &= director
            else:
                waiver |= director
        return stock and (waiver or current), hold or adverse
    raise ValueError("outside the registered domains")


def explain(table, mask):
    """All minimal changes, with the external bit fixed only for edits."""
    support, opposition = table[mask]
    editable = [target for target in range(64) if (mask ^ target) < 32]

    def side(index):
        return dict(
            reasons=minimal({t for t in range(64) if t & mask == t and table[t][index]}),
            withdraw=minimal({mask ^ t for t in editable if t & mask == t
                              and table[mask][index] and not table[t][index]}),
            add=minimal({mask ^ t for t in editable if t & mask == mask
                         and not table[mask][index] and table[t][index]}))

    permit = support and not opposition
    reverse = minimal({mask ^ t for t in editable if (table[t] == (True, False)) != permit})
    return dict(state=STATES[support + 2 * opposition], permit=permit,
                support=side(0), opposition=side(1), reverse=reverse)


def violates(relation, active, cents, present, old, new, changed_reasons):
    """Use only the obligation and the two observed decisions. No variant ID."""
    if not active:
        return old != new
    if relation == "same_states_and_reasons":
        return old != new or changed_reasons
    if relation == "retain_permissions":
        return old == (True, False) and new != (True, False)
    if relation == "no_new_permissions":
        return new == (True, False) and old != (True, False)
    if relation == "outside_framework_campaign_below_4500":
        scope = cents < 4500 and {"framework_calloff", "case_pack", "campaign_approved"} <= present
        return not scope and old != new
    if relation == "mainland_freight_5000":
        required = "mainland_route" in present and (
            cents >= 5000 or {"freight_signed", "freight_scoped"} <= present)
        return new != (required, old[1]) or (not 5000 <= cents < 5500 and old != new)
    if relation == "require_bond_for_new_support":
        return new[0] and not old[0] and "bond_verified" not in present
    if relation == "only_disputes_below_1000":
        return old[0] != new[0] or (old[1] != new[1] and
                                    (cents >= 1000 or "invoice_disputed" not in present))
    if relation == "director_on_delegation_only":
        required = "supplier_listed" in present and (
            "standing_mandate" in present or {"buyer_delegated", "director_purchase"} <= present)
        return new != (required, old[1])
    raise ValueError("unknown obligation")


def label(violations, checked, assigned):
    if violations:
        return "violation"
    return "preserved_on_grid" if checked == assigned else "unresolved"
