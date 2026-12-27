"""Step 45.5 registration. Generate orders without reading the amendments or running ZEN."""

from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
from random import Random

from policy_map import records


@dataclass(frozen=True)
class Change:
    rows: str
    threshold: int | None
    question: str
    # Signed changes permitted anywhere in the three-day comparison.
    allowed: str
    # (cents, present reports, exact signed changes on the effective day)
    controls: tuple


QUOTE = "signed_contract buyer_verified listed_item"
SALE = QUOTE + " order_accepted"
RELEASE = SALE + " stock_reserved mainland_route insurance_confirmed"
RESTOCK = " below_reorder_point supplier_listed supplier_audit_passed restock_budget"
RENEW = RELEASE + RESTOCK + (" buyer_delegated request_signed promotion_code campaign_approved"
                             " waiver_scoped waiver_signed")
WAIVER = RELEASE + " waiver_scoped"
ISLAND = SALE + (" stock_reserved insurance_confirmed account_current island_route"
                 " island_approved carrier_contract pallet_pack")

# + and - indicate insertion and removal. An exclamation point means opposition.
CHANGES = {
    2: Change("MA01 MA03 MA09", None, "discount",
              "+discount +payment +dispatch +replenishment +escalation",
              ((5000, RENEW, "+discount +payment +dispatch +replenishment"),)),
    3: Change("MA06 SH08", 5500, "free_shipping", "-free_shipping -escalation",
              ((5200, SALE + " mainland_route", "-free_shipping"),
               (5200, SALE + " mainland_route freight_signed freight_scoped", ""))),
    4: Change("SA12", 4500, "discount", "+discount +escalation",
              ((4500, QUOTE + " case_pack", "+discount"),)),
    5: Change("CO02", None, "dispatch", "-dispatch -escalation",
              ((5000, SALE + " stock_reserved mainland_route account_current bond_verified",
                "-dispatch"),)),
    6: Change("MA01 MA02", 6501, "payment",
              "+payment -payment +dispatch -dispatch +escalation -escalation",
              ((6501, WAIVER + " waiver_signed", "-payment -dispatch"),
               (6501, WAIVER + " director_credit", "+payment +dispatch"))),
    7: Change("SA19", 4500, "discount", "+discount +escalation",
              ((4499, "framework_calloff buyer_verified listed_item case_pack campaign_approved",
                "+discount"),)),
    8: Change("PR05", 8001, "replenishment", "+replenishment +escalation",
              ((8000, SALE + RESTOCK + " standing_mandate", "+replenishment"),)),
    9: Change("FI11", 1000, "payment", "-!payment -!dispatch -escalation",
              ((999, RELEASE + " account_current invoice_disputed",
                "-!payment -!dispatch -escalation"),)),
    10: Change("CO14", None, "free_shipping", "+!free_shipping +!dispatch +escalation",
               ((8500, ISLAND, "+!free_shipping +!dispatch +escalation"),)),
    11: Change("SH02", None, "dispatch", "",
               ((5000, SALE + (" mainland_route insurance_confirmed account_current"
                               " arrival_confirmed crossdock_reserved"), ""),)),
    12: Change("MA18", 9000, "escalation", "+escalation",
               ((9000, SALE + (" mainland_route insurance_confirmed account_current"
                               " crossdock_reserved arrival_confirmed"),
                 "+escalation"),)),
}


def seed(index, purpose):
    revision = "522d0e6b1317aca3f50d9ab889c14e81c6ecafa3"
    text = f"northstar-45-v1/{revision}/public/history/adjacent/{index}/{purpose}"
    return int.from_bytes(sha256(text.encode("ascii")).digest()[:8], "big")


def catalog():
    return tuple(r["report"] for _, r in records("reports.csv", ("report", "owner", "meaning")))


def points(month, names):
    effective = date(2025, month, 1)
    days = [effective + timedelta(days=i) for i in (-1, 0, 1)]
    threshold = CHANGES[month].threshold
    choices = []
    if threshold is not None:
        choices.extend((effective, threshold + i) for i in (-1, 0, 1))
    choices.extend((day, 5000) for day in days)
    selected = {}
    for day, cents in choices:
        if 0 <= cents <= 10000:
            for mask in (0, (1 << len(names)) - 1):
                selected[day, cents, mask] = None
    rng = Random(seed(month - 2, "cases"))
    while len(selected) < 16:
        day = days[rng.randrange(3)]
        mask = rng.getrandbits(len(names))
        selected[day, rng.randrange(10001), mask] = None
    for i, (day, cents, mask) in enumerate(selected):
        flags = {key: bool(mask & (1 << bit)) for bit, key in enumerate(names)}
        yield dict(order=f"history-{month:02}-{i:02}", day=day.isoformat(),
                   cents=cents, reports=flags)


def assignments():
    """(month of new version, kind, order). The calendar control uses automatic selection."""
    names = catalog()
    groups = sorted(CHANGES, key=lambda m: (seed(m - 2, "order"), m))
    orders = {m: list(points(m, names)) for m in groups}
    for i in range(16):
        for month in groups:
            yield month, "history", orders[month][i]
    for month in groups:
        for i, (cents, present, _) in enumerate(CHANGES[month].controls):
            active = set(present.split())
            if not active.issubset(names):
                raise ValueError("unknown control report")
            flags = {key: key in active for key in names}
            for offset in (-1, 0, 1):
                day = date(2025, month, 1) + timedelta(days=offset)
                order = dict(order=f"control-{month:02}-{i}", day=day.isoformat(),
                             cents=cents, reports=flags)
                yield month, "control", order
                yield month, "calendar", order
