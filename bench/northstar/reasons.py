"""Grounded signed keys to finite proofs and minimal report sets.

A seed pairs a key with a mask. A rule pairs its head with a sequence of
required keys. Alternative occurrences and rules may have the same head.
"""

from collections import defaultdict


def reconstruct(seeds, rules, limit=262_144):
    """Use preceding-round inputs for both the first proof and all alternatives."""
    remaining = limit

    def charge():
        nonlocal remaining
        remaining -= 1
        if remaining < 0:
            raise OverflowError("reason combination and subset limit")

    def minimal(candidates):
        kept = []
        # Every proper submask is numerically smaller, including zero.
        for candidate in sorted(set(candidates)):
            for prior in kept:
                charge()
                if prior & candidate == prior:
                    break
            else:
                kept.append(candidate)
        return kept

    first, starts = {}, defaultdict(list)
    for key, mask in seeds:
        first.setdefault(key, mask)
        starts[key].append(mask)
    reasons = {key: minimal(masks) for key, masks in starts.items()}
    while True:
        new, alternatives = {}, defaultdict(list)
        for head, needs in rules:
            if any(key not in reasons for key in needs):
                continue
            routes, witness = [0], 0
            for key in needs:
                witness |= first[key]
                products = []
                for left in routes:
                    for right in reasons[key]:
                        charge()
                        products.append(left | right)
                routes = minimal(products)
            if head not in first:
                new.setdefault(head, witness)
            alternatives[head].extend(routes)
        changed = False
        for key, more in alternatives.items():
            before = reasons.get(key, [])
            after = minimal(before + more)
            if before != after:
                changed = True
                reasons[key] = after
        first.update(new)
        if not changed:
            return first, reasons


def cited_proofs(steps, written):
    """Follow only the actual IDs, preserving alternatives at the question."""
    proofs, keys = {}, {}
    for i, step in enumerate(steps, 1):
        if type(step["id"]) is not int or step["id"] != i:
            raise ValueError("nonconsecutive proof ID")
        kind, detail = step["reason"]
        if kind == "Written":
            mask = written(step)
        elif kind == "Reflexive":
            mask = 0
        elif kind == "Applied":
            mask = 0
            for key, parent in detail["parents"]:
                if type(parent) is not int or parent not in keys or keys[parent] != key:
                    raise ValueError("wrong or unfounded cited parent")
                mask |= proofs[parent]
        else:
            raise ValueError("unknown proof step")
        proofs[i] = mask
        keys[i] = step["conclusion"]

    def roots(answer):
        result = []
        for sign in ("support", "opposition"):
            expected = dict(answer["question"], positive=sign == "support")
            masks = []
            for root in answer[sign]:
                if type(root) is not int or keys.get(root) != expected:
                    raise ValueError("wrong signed root")
                masks.append(proofs[root])
            result.append(masks)
        return result

    return roots


def readings(solved, keys, links=None):
    first, reasons = solved
    result = dict(full=[reasons.get(k, []) for k in keys])
    if links is None:
        result["one"] = [[first[k]] if k in first else [] for k in keys]
    else:
        result["one"] = [masks[:1] for masks in links]
        result["cited"] = [sorted(set(masks)) for masks in links]
    return result
