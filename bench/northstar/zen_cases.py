"""Public Step 45.4 requests and independent expected hits. No engine imports."""

import json
from pathlib import Path


FIXTURES = Path(__file__).parent / "fixtures"
FLAGS = ("sale", "stock", "insurance", "current", "waiver", "director",
         "hold", "adverse", "promotion")
PRICES = (0, 4999, 5000, 5001, 7500, 7501, 7502, 7999, 8000, 8001, 9000, 9001, 9002, 10000)
DAYS = (1, 2, 9, 10, 11, 20, 21, 22, 24, 25, 26, 27, 31)
COMMON = """signed_contract buyer_verified listed_item order_accepted stock_reserved
mainland_route insurance_confirmed below_reorder_point supplier_listed
supplier_audit_passed restock_budget promotion_code campaign_approved
waiver_scoped buyer_delegated""".split()
EXTRA = {
    "temporary": "case_pack waiver_signed request_signed".split(),
    "director": "pallet_pack director_credit director_purchase freight_signed freight_scoped".split(),
}


def dispatch_requests(version):
    for mask in range(512):
        yield dict(version=version, order=f"dispatch-{mask}",
                   reports={name: bool(mask & (1 << i)) for i, name in enumerate(FLAGS)})


def january_requests():
    original = json.loads((FIXTURES / "order_1042.json").read_bytes())
    yield original
    yield dict(original, order="released", reports=dict(original["reports"], manual_hold=False))
    fields = original["reports"].keys()
    for kind, extras in EXTRA.items():
        active = set(COMMON + extras)
        if not active <= fields:
            raise ValueError("unknown boundary report")
        flags = {f: f in active for f in fields}
        points = [(cents, 5) for cents in PRICES] + [(4000, day) for day in DAYS]
        for cents, day in points:
            yield dict(version="2025-01", order=f"{kind}-{cents}-{day}",
                       day=f"2025-01-{day:02}", cents=cents, reports=flags)
    yield dict(original, order="empty", reports=dict.fromkeys(fields, False))
    for cents in (0, 5000, 7501, 8000, 9001):
        yield dict(original, order=f"all-{cents}", cents=cents, reports=dict.fromkeys(fields, True))


def dispatch_hits(request, reference):
    flags = request["reports"]
    hits = set()
    if flags["current"]:
        hits.add("D01")
    if flags["waiver"] and (request["version"] != "director" or flags["director"]):
        hits.add("D02")
    # The only promotion reason in 45.2 is sale + stock + insurance + promotion.
    for reason in reference["support"]["reasons"]:
        hits.add("D06" if reason == 263 else "D03")
    for reason in reference["opposition"]["reasons"]:
        hits.add({64: "D04", 128: "D05"}[reason])
    return hits


def positive(*questions):
    return {name: "support-only" if name in questions else "neither"
            for name in ("quote", "discount", "payment", "free_shipping",
                         "dispatch", "replenishment", "escalation")}


def january_expected(request):
    order, cents = request["order"], request["cents"]
    day = int(request["day"][-2:])
    if order in ("NS-1042", "released"):
        hand = json.loads((FIXTURES / "order_1042_expected.json").read_bytes())
        hits, states = set(hand["rows"]), hand["states"]
        if order == "released":
            hits -= {"FI09", "SH14", "MA13", "MA15"}
            states.update(payment="support-only", dispatch="support-only", escalation="neither")
        return hits, states
    if order == "empty":
        return set(), positive()
    if order.startswith("all-"):
        # On Jan 15 with every report present only the bands exclude rows.
        hits = {f"{owner}{i:02}" for owner, count in (("SA", 18), ("FI", 16), ("SH", 20),
                                                     ("PR", 16), ("CO", 13), ("MA", 17))
                for i in range(1, count + 1)}
        hits -= {"SA12", "SA13", "SA14", "SH08"} if cents < 5000 else {"SH09", "MA06"}
        if cents >= 5000:
            hits.remove("SA12" if cents >= 8000 else "SA13")
        hits -= {"MA02"} if cents <= 7500 else {"MA01", "PR05"}
        hits.remove("MA10" if cents <= 9000 else "MA09")
        states = dict.fromkeys(positive(), "both")
        states["escalation"] = "support-only"
        return hits, states

    kind = order.split("-")[0]
    if kind not in EXTRA:
        raise ValueError(f"unknown January control {order}")
    temp = kind == "temporary"
    credit = (cents <= 7500 and day <= 20) if temp else cents > 7500
    volume = (5000 <= cents < 8000) if temp else cents >= 8000
    authority = (cents <= 9000 and day <= 25) if temp else cents > 9000
    hits = set("SA01 SA04 SA09 SH01 SH04 SH19 CO01 CO11 FI14 PR01".split())
    permitted = {"quote"}
    if credit:
        hits.update({"MA01" if temp else "MA02", "FI02", "FI06", "SH13"})
        permitted.update({"payment", "dispatch"})
    if volume:
        hits.update({"SA12" if temp else "SA13", "SA14"})
        permitted.add("discount")
    if 10 <= day <= 24:
        hits.update({"MA03", "SA15"})
        permitted.add("discount")
    if cents >= 5000 or not temp:
        hits.update({"SH08"} if cents >= 5000 else {"SH09", "MA06"})
        permitted.add("free_shipping")
    if authority:
        hits.update({"MA09" if temp else "MA10", "PR06", "PR08", "PR11"})
        permitted.add("replenishment")
    return hits, positive(*permitted)
