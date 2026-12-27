"""Public Northstar dispatch answers, calculated only from the business brief."""

import json
from typing import NamedTuple


REPORTS = ("sale", "stock", "insurance", "current", "waiver", "director",
           "hold", "adverse", "promotion")
ORDERS = range(1 << len(REPORTS))
VERSIONS = ("original", "director", "bypass")
STATES = ("neither", "support-only", "opposition-only", "both")


class Decision(NamedTuple):
    credit: bool
    support: bool
    opposition: bool

    @property
    def dispatch(self):
        return self.support and not self.opposition


def decide(version, mask):
    if version not in VERSIONS or type(mask) is not int or mask not in ORDERS:
        raise ValueError("outside the public dispatch domain")
    sale, stock, insurance, current, waiver, director, hold, adverse, promotion = (
        bool(mask & (1 << i)) for i in range(len(REPORTS))
    )
    credit = current or (waiver and (version != "director" or director))
    # The faulty exception affects dispatch without granting credit clearance.
    support = sale and stock and insurance and (credit or (version == "bypass" and promotion))
    return Decision(credit, support, hold or adverse)


def proper_subsets(mask):
    """Visit every strict subset, including zero for a nonempty mask."""
    subset = mask
    while subset:
        subset = (subset - 1) & mask
        yield subset


def minimal(candidates):
    return sorted(m for m in candidates
                  if not any(s in candidates for s in proper_subsets(m)))


def explain(mask, present):
    """Read one sign from the full truth table. A withdrawal never adds a fact."""
    reasons, withdrawals, additions = set(), set(), set()
    for target, holds in enumerate(present):
        if target & ~mask == 0:  # All subsets of the starting order.
            if holds:
                reasons.add(target)
            elif present[mask]:
                withdrawals.add(mask ^ target)
        if not present[mask] and holds and mask & ~target == 0:
            additions.add(mask ^ target)
    return dict(reasons=minimal(reasons), withdraw=minimal(withdrawals),
                add=minimal(additions))


def records():
    for version in VERSIONS:
        table = [decide(version, mask) for mask in ORDERS]
        support = [d.support for d in table]
        opposition = [d.opposition for d in table]
        for mask, decision in enumerate(table):
            # Each destination determines one set of toggles, including mixed edits.
            flips = {mask ^ target for target, other in enumerate(table)
                     if other.dispatch != decision.dispatch}
            yield dict(version=version, mask=mask, credit=decision.credit,
                       state=STATES[decision.support + 2 * decision.opposition],
                       dispatch=decision.dispatch, support=explain(mask, support),
                       opposition=explain(mask, opposition), reverse=minimal(flips))


if __name__ == "__main__":
    for record in records():
        print(json.dumps(record, separators=(",", ":")))
