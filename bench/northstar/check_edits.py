"""Offline verification by destination and coverage. No producer search imports."""

from check_python import scan, scan_plan
from check_zen import require, same


def source_table(job, records):
    domain, source = job["domain"], job["source"]
    dated = job["task"] != "dispatch"
    model = scan_plan(source, domain["flags"] + domain["fixed"], dated)
    size = 64 if dated else 512
    require(len(records) == size, "incomplete source table")
    states = []
    for mask, entry in enumerate(records):
        point = ([f'{domain["id"]}-2025-07-01-5000-{mask}', "2025-07-01", 5000, mask]
                 if dated else [f"dispatch-{mask}", None, None, mask])
        request, hits, state = scan(model, domain, point)
        same(entry["request"], request, "fresh input")
        expected = model.point(request)
        for index, stage in enumerate(model.stages, 1):
            expected[f"hits{index}"] = [dict(row=row.id, result=row.conclusion)
                                        for row in stage if row.id in hits]
        same(entry["response"]["result"], expected, "native context, rows and signs")
        states.append(state)
    return states


def verify_family(claim, successes, applicable, exhaustive):
    """A witness can establish an effect. Only coverage can establish all minima."""
    require(type(claim) is list and all(type(m) is int and m > 0 for m in claim)
            and claim == sorted(set(claim)), "invalid edit list")
    if not applicable:
        require(not claim and not successes, "inapplicable direction")
        return "inapplicable"
    for change in claim:
        require(change in successes, "inadmissible or ineffective edit")
        # Include the empty edit. Check all proper subsets, even non-neighbors.
        require(not any(k in successes for k in range(change) if k & change == k),
                "nonminimal edit")
    covered = all(any(m & change == m for m in claim) for change in successes)
    if not exhaustive or not covered:
        return "witness_only" if claim else "incomplete"
    return "complete" if claim else "no_permitted_solution"


def verify_search(states, mask, allowed, record):
    """Partition reachable source destinations independently of submask search."""
    same([record["mask"], record["state"], record["candidates"]],
         [mask, states[mask], allowed + 1], "search coordinates or coverage")
    before = states[mask]
    reverse, withdraw, add = set(), [set(), set()], [set(), set()]
    for target, after in enumerate(states):
        change = mask ^ target
        if change & ~allowed:
            continue
        if (after == 1) != (before == 1):
            reverse.add(change)
        for i, bit in enumerate((1, 2)):
            if target & mask == target and before & bit and not after & bit:
                withdraw[i].add(change)
            if target & mask == mask and after & bit and not before & bit:
                add[i].add(change)
    # The producer tests submasks once per successful edit, sharing
    # comparisons even when that edit changes multiple signs and action.
    count = sum((1 << m.bit_count()) - 1 for m in reverse.union(*withdraw, *add))
    same(record["comparisons"], count, "proper subset work")
    require(count <= 262144, "work limit")
    edits = record["edits"]
    require(edits.keys() == {"withdraw", "add", "reverse"}
            and all(type(edits[k]) is list and len(edits[k]) == 2 for k in ("add", "withdraw")),
            "expected five lists")
    statuses = {"reverse": verify_family(edits["reverse"], reverse, True, True)}
    for i, name in enumerate(("support", "opposition")):
        present = bool(before & (1 << i))
        statuses[name + "_withdraw"] = verify_family(edits["withdraw"][i], withdraw[i], present, True)
        statuses[name + "_add"] = verify_family(edits["add"][i], add[i], not present, True)
    require(all(s not in ("incomplete", "witness_only") for s in statuses.values()),
            "omitted minimal edit")
    return statuses
