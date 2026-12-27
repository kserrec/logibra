"""One policy fork, ten regression cells. Never send reference answers to workers."""

from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from random import Random

from challenge_cases import Pair, distinct, regenerate, seed, snapshots
from maintenance_policy import extend
from reserved_cases import job_for, lines
from zen_graph import encode


ROOT = Path(__file__).resolve().parent
DESIGN = "9105340547148a43c2395d4af61894f237642edb"
FREEZE = "136902c1792679f455734e4c8e71b93bc541268a"
PILOT = ROOT / "maintenance" / "pilot.csv"
ARCHIVE = ROOT / "reserved_run" / "review" / "heldout"
CELLS = {
    "payment": (("06-30", 5000), ("07-01", 5000), ("07-31", 7500), ("08-01", 7500),
                ("07-15", 4999), ("07-15", 5000), ("07-15", 7500), ("07-15", 7501)),
    "dispatch": (("07-01", 5000), ("08-01", 5000)),
}


@lru_cache(maxsize=1)
def archived():
    anchor, = (p for p in regenerate("review", "heldout", FREEZE)
               if p.family == "dispatch" and p.index == 0)
    job, = (j for j in lines(ARCHIVE / "inputs.jsonl") if j["domain"]["id"] == anchor.domain["id"])
    if encode(job) != encode(job_for(anchor, FREEZE)):
        raise ValueError("archived assignment differs from the frozen draw")
    return job


def draw(family, index, purpose):
    return seed(FREEZE, "reserved", "maintenance", family, index, purpose)


def cases():
    if (ROOT / "reserved_run" / "freeze.txt").read_text().strip() != FREEZE:
        raise ValueError("wrong implementation freeze")
    base = snapshots()[4]
    changed = extend(base, "pilot", PILOT)
    anchor = archived()["domain"]
    flags = "director_credit waiver_scoped waiver_signed account_current manual_hold".split()
    Random(draw("payment", 0, "cases")).shuffle(flags)
    flags.append("insurance_confirmed")
    fixed = "buyer_verified listed_item signed_contract order_accepted stock_reserved mainland_route"
    result = []
    for family, cells in CELLS.items():
        for i, (day, price) in enumerate(cells):
            rank = draw(family, i, "order")
            name = f"ns-{rank:016x}"
            d = dict(anchor, id=name, days=["2025-" + day], prices=[price], question=family)
            del d["active_days"]
            if family == "payment":
                d.update(flags=flags, fixed=sorted(fixed.split()))
            if len(set(d["fixed"] + d["flags"])) != len(d["fixed"]) + 6 or not (
                    set(d["fixed"] + d["flags"]) <= base.reports):
                raise ValueError("report domain")
            models = (replace(base, version=name + "-old"), replace(changed, version=name + "-new"))
            result.append(Pair("review", "reserved", family, i, "pilot", 0, rank, d, models))
    if len({p.order for p in result}) != len(result):
        raise ValueError("duplicate cell")
    return sorted(result, key=lambda p: p.order)


def check_distinct(pairs):
    # Fingerprints omit date and amount by design. Count the fork once per question.
    prior = [p for s in ("development", "heldout", "confirmation") for t in ("review", "discovery")
             for p in regenerate(t, s, FREEZE)] + regenerate("controls", "development", FREEZE)
    if len(prior) != 97 or len(distinct(prior + [p for p in pairs if p.index == 0])) != 99:
        raise ValueError("unexpected assignment population")
