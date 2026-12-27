"""Candidate order and contract checks shared across discovery methods."""

from datetime import date
from itertools import product


def boundaries(models):
    prices, days = set(), set()
    for model in models:
        for stage in model.stages:
            for row in stage:
                prices.update((row.low, row.high))
                days.update((row.start.toordinal(), row.stop.toordinal()))
    return prices, days


def property_points(job, models):
    from hypothesis import Phase, given, seed, settings, strategies as st

    def axis(low, high, guards):
        edges = {low, high} | {v + i for v in guards for i in (-1, 0, 1)
                              if low <= v <= high and low <= v + i <= high}
        return st.one_of(st.sampled_from(sorted(edges)), st.integers(low, high))

    d = job["domain"]
    prices, days = boundaries(models)
    start, stop = (date.fromisoformat(v).toordinal() for v in (d["days"][0], d["days"][-1]))
    sample = []

    @seed(job["seed"])
    @settings(max_examples=64, database=None, deadline=None, phases=(Phase.generate,))
    @given(axis(start, stop, days), axis(d["prices"][0], d["prices"][-1], prices),
           st.integers(0, (1 << len(d["flags"])) - 1))
    def collect(day, cents, mask):
        sample.append((date.fromordinal(day).isoformat(), cents, mask))

    collect()
    return sample


def candidates(job, models):
    task, method, domain = job["task"], job["method"], job["domain"]
    if task == "history":
        yield from domain["orders"]
        return
    count = 1 << len(domain["flags"])
    days, prices = domain["days"], domain["prices"]
    if method == "examples":
        if task == "shipping":
            prices = [0, 2500, 7500, 10000]
        points = product(sorted(set((days[0], days[-1]))), (prices[0], prices[-1])
                         if task != "shipping" else prices, (0, count - 1))
    elif method == "property":
        points = property_points(job, models)
    else:
        if task == "shipping":
            prices = sorted({0} | {p for p in boundaries(models)[0] if 0 <= p <= 10000})
        points = product(days, prices, range(count))
    for day, cents, mask in points:
        name = (f"dispatch-{mask}" if task == "dispatch"
                else f'{domain["id"]}-{day}-{cents}-{mask}')
        yield [name, day, cents, mask]


def request(model, domain, coordinate):
    name, day, cents, mask = coordinate
    active = set(domain["fixed"])
    active.update(k for i, k in enumerate(domain["flags"]) if mask & (1 << i))
    result = dict(version=model.version, order=name,
                  reports={key: key in active for key in sorted(model.reports)})
    if day is not None:
        result.update(day=day, cents=cents)
    return result


def events(domain, point, before, after):
    """Test the declared obligation without knowing which edit produced the graph."""
    _, day, cents, mask = point
    present = set(domain["fixed"])
    present.update(k for i, k in enumerate(domain["flags"]) if mask & (1 << i))
    old, new = before["state"], after["state"]
    changed = old != new
    gained, lost = new == 1 and old != 1, old == 1 and new != 1
    reasons = before["reasons"] != after["reasons"]
    differences = dict(gain=gained, loss=lost, reasons_only=reasons and not changed)
    for side, bit in (("support", 1), ("opposition", 2)):
        if (old ^ new) & bit:
            differences[side + ("_added" if new & bit else "_removed")] = True
    contract = domain["contract"]
    outside = day not in domain["active_days"]
    if outside:
        bad = changed
    elif contract == "same_states_and_reasons":
        bad = changed or reasons
    elif contract == "retain_permissions":
        bad = lost
    elif contract == "no_new_permissions":
        bad = gained
    elif contract == "outside_framework_campaign_below_4500":
        outside = cents >= 4500 or not {"framework_calloff", "case_pack", "campaign_approved"} <= present
        bad = outside and changed
    elif contract == "mainland_freight_5000":
        outside = cents < 5000 or cents >= 5500
        waived = {"freight_signed", "freight_scoped"} <= present
        support = "mainland_route" in present and (waived or cents >= 5000)
        bad = (outside and changed) or new != ((old & 2) | int(support))
    elif contract == "require_bond_for_new_support":
        bad = "support_added" in differences and "bond_verified" not in present
    elif contract == "only_disputes_below_1000":
        outside = cents >= 1000 or "invoice_disputed" not in present
        bad = (outside and changed) or bool((old ^ new) & 1)
    elif contract == "director_on_delegation_only":
        allowed = ("standing_mandate" in present or {"director_purchase", "buyer_delegated"} <= present)
        bad = new != ((old & 2) | int(allowed and "supplier_listed" in present))
    else:
        raise ValueError("unknown obligation")
    differences.update(outside_scope=outside and changed, violation=bad)
    return [key for key, value in differences.items() if value]
