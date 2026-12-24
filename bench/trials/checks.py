"""Small independent checks against the targets frozen before measurement."""
from itertools import product

PEOPLE = ("ada", "ben", "cal", "dia")


def require(condition, context):
    if not condition:
        raise ValueError(context)


def classes(stage, target):
    # Enumerate one person's possible memberships, including unknown bits.
    allowed = {person: set() for person in PEOPLE}
    for fellow, staff, reader, suspended, visitor, eligible in product((0, 1), repeat=6):
        if fellow > staff or reader > eligible or suspended + eligible > 1:
            continue
        if stage < 2 and staff > reader or stage >= 1 and visitor > reader:
            continue
        for person, fact in zip(PEOPLE, (fellow, suspended and (stage < 3 or reader), visitor, reader)):
            if fact:
                allowed[person].add(eligible)
    expected = dict(zip(PEOPLE, target))
    if all(allowed.values()):
        calculated = {p: "open" if len(bits) == 2 else "yes" if 1 in bits else "no"
                      for p, bits in allowed.items()}
    else:
        calculated = dict.fromkeys(PEOPLE, "conflict")
    require(len(target) == 4 and calculated == expected, (stage, target, calculated))
    return expected


def tuples(answers, arity, names):
    require(isinstance(answers, list) and len(answers) == 2, answers)
    for rows in answers:
        require(isinstance(rows, list) and all(isinstance(row, list) and len(row) == arity
                                              and set(row) <= set(names) for row in rows), rows)
        keys = {tuple(row) for row in rows}
        require(len(keys) == len(rows), "duplicate tuples")
        yield keys


def classify(answers):
    eligible, excluded = tuples(answers, 1, PEOPLE)
    if eligible & excluded:
        # Check the clash itself even though the global policy masks individual rows.
        require(eligible == {("dia",), ("cal",), ("ben",)} and excluded == {("ben",)}, answers)
        return dict.fromkeys(PEOPLE, "conflict")
    return {p: "yes" if (p,) in eligible else "no" if (p,) in excluded else "open"
            for p in PEOPLE}


TARGETS = {"classes": classes}
NORMALIZE = {"classes": classify}
