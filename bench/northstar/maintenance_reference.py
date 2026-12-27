"""Bounded business brief. No policy, translator, graph or solver imports."""

from challenge_reference import explain


def predict(revised, day, cents, present):
    """For the assigned contexts, sale and route are fixed and bonds absent."""
    scoped = "waiver_scoped" in present
    director = "director_credit" in present
    manager = "waiver_signed" in present
    insured = "insurance_confirmed" in present
    pilot = (revised and day.startswith("2025-07-") and 5000 <= cents <= 7500
             and scoped and director)
    ordinary = scoped and (manager if cents <= 7500 else director)
    paid = "account_current" in present or ordinary or (pilot and insured)
    hold = "manual_hold" in present
    released = paid and insured and "stock_reserved" in present
    blocked = hold or "insurance_adverse" in present
    return dict(payment=(paid, hold), dispatch=(released, blocked),
                rows={"MA19": pilot, "FI17": pilot and insured, "FI06": paid,
                      "FI09": hold, "SH13": released, "SH14": hold,
                      "SH17": "insurance_adverse" in present})


def compare(tables):
    counts = dict(gained=0, lost=0, opposition_changes=0, new_support=0, lost_support=0,
                  reasons_only=0, changed_edits=0, same_review=0)
    answers = []
    for mask, (before, after) in enumerate(zip(*tables, strict=True)):
        a, b = (explain(table, mask) for table in tables)
        counts["new_support"] += after[0] and not before[0]
        counts["lost_support"] += before[0] and not after[0]
        counts["opposition_changes"] += before[1] != after[1]
        counts["gained"] += b["permit"] and not a["permit"]
        counts["lost"] += a["permit"] and not b["permit"]
        reasons = any(a[s]["reasons"] != b[s]["reasons"] for s in ("support", "opposition"))
        counts["reasons_only"] += reasons and before == after
        counts["changed_edits"] += a["reverse"] != b["reverse"] or any(
            a[s][k] != b[s][k] for s in ("support", "opposition") for k in ("add", "withdraw"))
        counts["same_review"] += a == b
        answers.append(dict(mask=mask, old=a, new=b))
    return counts, answers
