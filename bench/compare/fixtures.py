"""Generate the paired ZEN documents. Oracle predicates do not read the documents."""
from itertools import product

FLAGS = ("member", "promo", "approved")
FAMILIES = [
    ("shipping", 5000, (), "promo"),
    ("discount", 3000, ("member",), "approved"),
    ("price", 7000, ("promo",), "member"),
    ("approval", 6000, ("approved",), "member"),
    ("benefit", 2000, ("member", "approved"), "promo"),
]
INTENTS = dict(split="same", restrict="restrict", expand="expand", boundary="same",
               missing="expand", exception="outside", spill="outside", correct="restrict",
               bypass="restrict", swap="same")


def inputs(amounts):
    for amount in amounts:
        for values in product((False, True), repeat=3):
            yield dict(amount=amount, **dict(zip(FLAGS, values)))


def document(rows):
    def quote(x):
        return "'" + x + "'"
    table = []
    for i, (sign, guard) in enumerate(rows):
        key = "r" + str(i + 1)
        row = {"_id": key, "effect": quote(sign), "row": quote(key), "amount": ""}
        if "min" in guard:
            row["amount"] = ">= " + str(guard["min"])
        if "max" in guard:
            row["amount"] = "< " + str(guard["max"])
        row.update({f: str(guard[f]).lower() if f in guard else "" for f in FLAGS})
        table.append(row)
    content = dict(hitPolicy="collect", inputs=[dict(id=k, field=k) for k in ("amount", *FLAGS)],
                   outputs=[dict(id=k, field=k) for k in ("effect", "row")], rules=table)
    return dict(nodes=[dict(id="in", name="input", type="inputNode"),
                       dict(id="t", name="policy", type="decisionTableNode", content=content),
                       dict(id="out", name="output", type="outputNode")],
                edges=[dict(id="a", sourceId="in", targetId="t", type="edge"),
                       dict(id="b", sourceId="t", targetId="out", type="edge")])


def fixtures():
    for family, threshold, required, flag in FAMILIES:
        base = dict(min=threshold, **dict.fromkeys(required, True))
        old = [("allow", base)]
        narrow = [("allow", dict(base, **{flag: True}))]
        variants = dict(
            split=narrow + [("allow", dict(base, **{flag: False}))],
            restrict=narrow, expand=old + [("allow", {flag: True})],
            boundary=[("allow", dict(base, min=threshold - 1))], missing=narrow,
            exception=old + [("deny", {flag: True})], spill=old + [("deny", {})])
        if family == "shipping":
            members = [("allow", dict(base, member=True))]
            variants.update(correct=members + narrow, bypass=members + [("allow", dict(promo=True))])
        if family == "approval":
            variants["swap"] = [("allow", dict(min=threshold, member=True))]
        for edit, after in variants.items():
            yield dict(name=family + "/" + edit, intent=INTENTS[edit], flag=flag,
                       before=document(old), after=document(after))


def specification(family, edit, amount, member, promo, approved):
    # Hand formulas. Only this routine and the scorer define the oracle.
    t, eligible, flag = {
        "shipping": (5000, True, promo), "discount": (3000, member, approved),
        "price": (7000, promo, member), "approval": (6000, approved, member),
        "benefit": (2000, member and approved, promo),
    }[family]
    old = eligible and amount >= t
    new, denied = old, False
    if edit in ("restrict", "missing"):
        new = old and flag
    elif edit == "expand":
        new = old or flag
    elif edit == "boundary":
        new = eligible and amount >= t - 1
    elif edit in ("exception", "spill"):
        denied = flag or edit == "spill"
    elif edit == "correct":
        new = old and (member or promo)
    elif edit == "bypass":
        new = old and member or promo
    elif edit == "swap":
        new = member and amount >= t
    elif edit != "split":
        raise ValueError(edit)
    return int(old), int(new) + 2 * denied, flag
