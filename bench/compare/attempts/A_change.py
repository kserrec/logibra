"""Exact comparison of reduced Term Logibra decision tables."""

from itertools import product


_FLAGS = ("member", "promo", "approved", "staff")
_STOP = 10001  # Exclusive upper limit in cents.


def _matches_flags(row, flags):
    return all(row.get(name, value) == value for name, value in flags.items())


def _coverage(rows, flags):
    """Bit i of each effect's mask records whether it applies at i cents."""
    masks = {"allow": 0, "deny": 0}
    for row in rows:
        start = row.get("min", 0)
        stop = row.get("max", _STOP)
        if start < stop and _matches_flags(row, flags):
            masks[row["effect"]] |= (1 << stop) - (1 << start)
    return masks["allow"], masks["deny"]


def _matching_ids(rows, flags, amount):
    return [
        row["id"]
        for row in rows
        if row.get("min", 0) <= amount < row.get("max", _STOP)
        and _matches_flags(row, flags)
    ]


def compare(before, after):
    """Find acceptance and state changes, including changes for nonstaff without promo."""
    result = {"new": None, "lost": None, "changed": None, "outside": None}
    for values in product((False, True), repeat=len(_FLAGS)):
        flags = dict(zip(_FLAGS, values))
        old_allow, old_deny = _coverage(before, flags)
        new_allow, new_deny = _coverage(after, flags)
        old_accepted = old_allow & ~old_deny
        new_accepted = new_allow & ~new_deny
        # Either presence bit changing is enough, even if both states reject.
        changed = (old_allow ^ new_allow) | (old_deny ^ new_deny)
        candidates = {
            "new": new_accepted & ~old_accepted,
            "lost": old_accepted & ~new_accepted,
            "changed": changed,
            "outside": changed if not flags["staff"] and not flags["promo"] else 0,
        }
        for kind, mask in candidates.items():
            if mask and result[kind] is None:
                amount = mask.bit_length() - 1  # Highest set bit.
                result[kind] = {
                    "amount": amount,
                    **flags,
                    "before": _matching_ids(before, flags, amount),
                    "after": _matching_ids(after, flags, amount),
                }
        if all(result.values()):
            break
    return result
