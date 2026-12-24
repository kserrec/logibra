"""Compare two decision tables over all 10,001 amounts and sixteen flag settings."""

from itertools import product


_FLAGS = ("member", "promo", "approved", "staff")
_STOP = 10_001


def _eligible(row, flags):
    return all(row.get(key, value) == value for key, value in flags.items())


def _coverage(rows, flags):
    """Bit i records whether any row of the given effect matches amount i."""
    masks = {"allow": 0, "deny": 0}
    for row in rows:
        low = row.get("min", 0)
        high = row.get("max", _STOP)
        if low < high and _eligible(row, flags):
            # The difference of these powers sets exactly bits [low, high).
            masks[row["effect"]] |= (1 << high) - (1 << low)
    return masks["allow"], masks["deny"]


def _ids(rows, flags, amount):
    return [
        row["id"]
        for row in rows
        if row.get("min", 0) <= amount < row.get("max", _STOP)
        and _eligible(row, flags)
    ]


def compare(before, after):
    """Return one witness per difference, leaving absent differences as None."""
    result = {"new": None, "lost": None, "changed": None, "outside": None}
    for values in product((False, True), repeat=len(_FLAGS)):
        flags = dict(zip(_FLAGS, values))
        old_allow, old_deny = _coverage(before, flags)
        new_allow, new_deny = _coverage(after, flags)
        old_ok = old_allow & ~old_deny
        new_ok = new_allow & ~new_deny

        # The two presence bits uniquely identify all four states.
        changed = (old_allow ^ new_allow) | (old_deny ^ new_deny)
        differences = {
            "new": new_ok & ~old_ok,
            "lost": old_ok & ~new_ok,
            "changed": changed,
            "outside": changed if not (flags["staff"] or flags["promo"]) else 0,
        }
        for kind, mask in differences.items():
            if mask and result[kind] is None:
                amount = mask.bit_length() - 1
                result[kind] = {
                    "amount": amount,
                    **flags,
                    "before": _ids(before, flags, amount),
                    "after": _ids(after, flags, amount),
                }
        if all(result.values()):
            break
    return result
