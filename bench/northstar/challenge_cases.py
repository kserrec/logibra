"""Generate whole Northstar source pairs. No answers or measured method imports."""

from dataclasses import dataclass, replace
from datetime import date
from functools import lru_cache
from hashlib import sha256
from random import Random
import subprocess

import history
import policy_map as policy
from zen_graph import Source, document, encode


DESIGN = "28b9a01b564226fad903f099db7121511ccbceee"
ADDENDUM = "16aae58204d5dfb032db74ae203893e484ca7582"
PUBLIC = "522d0e6b1317aca3f50d9ab889c14e81c6ecafa3"
FREEZE = "Step 45.16 — Freeze Northstar implementations"
DAYS = ("2025-06-30", "2025-07-01", "2025-07-02")
Q = "buyer_verified listed_item"
S = Q + " signed_contract order_accepted"
D = S + " mainland_route insurance_confirmed"
R = S + " below_reorder_point supplier_audit_passed restock_budget request_signed"
DISCOUNT = "signed_contract case_pack promotion_code campaign_approved below_margin fixed_price"
PURCHASE = ("supplier_listed standing_mandate buyer_delegated director_purchase "
            "supplier_suspended purchasing_freeze")

# The relation names below specify what to check. No correct/incorrect bit
# or recipe number goes into the assigned documents.
DISCOVERY = {
    "rewrite": ("dispatch", 5000, D + " account_current",
                "crossdock_reserved arrival_confirmed stock_reserved carrier_contract "
                "manual_hold insurance_adverse", "same_states_and_reasons"),
    "expansion": ("discount", 4500, Q, DISCOUNT, "retain_permissions"),
    "restriction": ("payment", 6501, S + " waiver_scoped",
                    "account_current waiver_signed director_credit manual_hold invoice_disputed "
                    "credit_frozen", "no_new_permissions"),
    "scoped": ("discount", 4500, Q, "framework_calloff signed_contract case_pack "
               "campaign_approved below_margin fixed_price", "outside_framework_campaign_below_4500"),
    "threshold": ("free_shipping", 5000, S, "mainland_route carrier_stop freight_signed "
                  "freight_scoped special_handling order_cancelled", "mainland_freight_5000"),
    "prerequisite": ("dispatch", 5000, S + " mainland_route account_current",
                     "bond_verified carrier_contract insurance_confirmed stock_reserved "
                     "manual_hold insurance_adverse", "require_bond_for_new_support"),
    "objection": ("dispatch", 1000, D, "invoice_disputed manual_hold account_current "
                  "stock_reserved insurance_adverse credit_frozen", "only_disputes_below_1000"),
    "approval": ("replenishment", 5000, R, PURCHASE, "director_on_delegation_only"),
}
REVIEW = {
    "dispatch": (D + " waiver_scoped", "stock_reserved account_current waiver_signed "
                 "director_credit manual_hold insurance_adverse"),
    "replenishment": (R, PURCHASE),
    "discount": (Q, DISCOUNT),
}
SCHEDULES = {"development": ("all",), "heldout": ("before", "from"),
             "confirmation": ("on", "flanks")}


@dataclass(frozen=True)
class Pair:
    task: str
    split: str
    family: str
    index: int
    schedule: str
    variant: int
    order: int
    domain: dict
    models: tuple


def first_freeze():
    commits = subprocess.check_output(
        ["git", "log", "--reverse", "--format=%H %s", "--fixed-strings", "--grep=" + FREEZE],
        text=True)
    for line in commits.splitlines():
        revision, _, subject = line.partition(" ")
        if subject == FREEZE:
            return revision
    raise ValueError("final generation requires the first Step 45.16 freeze")


def seed(revision, split, task, family, index, purpose):
    label = f"northstar-45-v1/{revision}/{split}/{task}/{family}/{index}/{purpose}"
    return int.from_bytes(sha256(label.encode("ascii")).digest()[:8], "big")


def intervals(schedule):
    day, next_day = map(date.fromisoformat, DAYS[1:])
    spans = ((policy.START, day), (day, next_day), (next_day, history.END))
    return {"all": ((policy.START, history.END),), "before": spans[:1],
            "from": ((day, history.END),), "on": spans[1:2], "flanks": spans[::2]}[schedule]


def extra(key, needs, result, **bounds):
    row = policy.Row(key, "", tuple(needs.split()), result, 0, 10001, policy.START, history.END)
    return replace(row, **bounds)


def discovery_edits(rows, family, variant):
    if family == "rewrite":
        gate = "carrier_contract" if variant else "order_accepted"
        return [replace(rows["SH02"], requires=("arrival_confirmed", "crossdock_reserved", gate))]
    if family == "expansion":
        return [replace(rows["SA12"], low=4000, high=4500 if variant else 8000)]
    if family == "restriction":
        changes = [replace(rows["MA01"], high=6501)]
        if variant:
            changes.append(replace(rows["MA02"], low=6501))
        return changes
    if family == "scoped":
        needs = "quote.support case_pack campaign_approved"
        return [extra("SA19", needs if variant else needs + " framework_calloff",
                      "discount.support", high=4500)]
    if family == "threshold":
        return [replace(rows["SH08"], low=5001 if variant else 5000),
                replace(rows["MA06"], high=5000)]
    if family == "prerequisite":
        return [extra("CO14", "carrier_contract" if variant else "bond_verified", "coverage.support")]
    if family == "objection":
        return [replace(rows["FI11"], low=1000,
                        conclusion="payment.support" if variant else "payment.opposition")]
    if family == "approval":
        row = rows["PR08" if variant else "MA09"]
        return [replace(row, requires=row.requires + ("director_purchase",))]
    raise ValueError("unregistered discovery family")


def review_edits(rows, family, split, variant):
    if variant == 2:
        key, gate = {"replenishment": ("PR05", "director_purchase"),
                     "discount": ("SA12", "promotion_code")}[family]
        return [replace(rows[key], requires=rows[key].requires + (gate,))]
    if variant:
        return [{
            "heldout": {
                "dispatch": extra("FI17", "waiver_signed", "payment.opposition"),
                "replenishment": extra("PR17", "buyer_delegated", "purchase_authority.opposition"),
                "discount": extra("FI17", "promotion_code", "margin_block.support"),
            },
            "confirmation": {
                "dispatch": extra("SH21", "credit_waiver.support allocated.support", "dispatch.opposition"),
                "replenishment": extra("PR17", "delegated_purchase.support supplier.support",
                                       "replenishment.opposition"),
                "discount": extra("SA21", "promotion.support quote.support", "discount.opposition"),
            },
        }[split][family]]
    if split == "confirmation":
        return [{"dispatch": extra("MA19", "director_credit waiver_scoped", "credit_waiver.support"),
                 "replenishment": extra("PR17", "director_purchase", "purchase_authority.support"),
                 "discount": extra("MA19", "promotion_code", "promotion.support")}[family]]
    if split == "development" and family == "replenishment":
        return [replace(rows["PR05"], high=5000)]
    if split == "development" and family == "discount":
        return [replace(rows["MA03"], stop=date(2025, 7, 1))]
    key, gate = {"dispatch": ("MA01" if split == "development" else "FI01", "director_credit"),
                 "replenishment": ("MA09", "director_purchase"),
                 "discount": ("SA12", "campaign_approved")}[family]
    return [replace(rows[key], requires=rows[key].requires + (gate,))]


def apply(rows, edits, schedule):
    result = rows.copy()
    for edit in edits:
        original = result.pop(edit.id, None)
        spans = [(edit, intervals(schedule))]
        if original and schedule != "all":
            inverse = {"before": "from", "from": "before", "flanks": "on", "on": "flanks"}
            spans.append((original, intervals(inverse[schedule])))
        copy = 0
        for row, ranges in spans:
            for lower, upper in ranges:
                start, stop = max(row.start, lower), min(row.stop, upper)
                if start >= stop:
                    continue
                key = row.id if not copy else row.id[:2] + str(100 * copy + int(row.id[2:]))
                if key in result:
                    raise ValueError(f"colliding source ID {key}")
                result[key] = replace(row, id=key, start=start, stop=stop, source="rows/" + key)
                copy += 1
    return result


@lru_cache(maxsize=1)
def snapshots():
    return history.build()[0]


def model(version, reports, rows):
    _, levels, _ = policy.analyze(reports, list(rows.values()), stop=history.END)
    stages = tuple(tuple(row for row in rows.values() if levels[row.id] == level)
                   for level in range(1, max(levels.values()) + 1))
    return Source(version, reports, stages, history.END)


def generate(task, split="development"):
    return regenerate(task, split, PUBLIC if split == "development" else first_freeze())


def regenerate(task, split, revision):
    """Reproduce a sealed selection offline, including in a sandbox without Git."""
    controls = task == "controls"
    if controls:
        if split != "development":
            raise ValueError("no final activation controls")
        task = "review"
    if task not in ("discovery", "review") or split not in SCHEDULES:
        raise ValueError("unknown task or split")
    if split == "development":
        revision = PUBLIC
    pairs = []
    for family in (DISCOVERY if task == "discovery" else REVIEW):
        base = snapshots()[5 if family == "prerequisite" else 4]
        rows = {r.id: r for stage in base.stages for r in stage}
        if task == "discovery":
            question, price, fixed, reports, contract = DISCOVERY[family]
            variants = [(s, v) for s in SCHEDULES[split] for v in (0, 1)]
            days, prices = DAYS, (price - 1, price, price + 1)
        else:
            fixed, reports = REVIEW[family]
            question, contract = family, "complete_review"
            variants = [("all", 0)] if split == "development" else [("all", 0), ("all", 1)]
            if controls:
                if family == "dispatch":
                    continue
                variants = [("all", 2)]
            if controls or split != "development":
                if family == "replenishment":
                    fixed += " account_current"
                if family == "discount":
                    reports = reports.replace("fixed_price", "catalog_stop")
            days, prices = DAYS[1:2], (5000,)
        present = set(fixed.split())
        if split == "heldout":
            present.add("substitute_accepted")
        if split == "confirmation":
            present.add("order_accepted")
            rows = apply(rows, [extra("SA20", "listed_item order_accepted", "reserved_quote.support"),
                                replace(rows["SA04"], requires=("contract.support", "reserved_quote.support"))],
                         "all")
        prefix = (revision, split, task, family)
        Random(seed(*prefix, 0, "cases")).shuffle(variants)
        for index, (schedule, variant) in enumerate(variants, start=int(controls)):
            order = seed(*prefix, index, "order")
            name = f"ns-{order:016x}"
            flags = reports.split()
            editable = flags[:5]
            Random(seed(*prefix, index, "cases")).shuffle(editable)
            flags = editable + flags[5:]
            if (len(set(flags)) != 6 or present.intersection(flags)
                    or not present.union(flags) <= base.reports):
                raise ValueError("invalid report assignment")
            changes = (discovery_edits(rows, family, variant) if task == "discovery"
                       else review_edits(rows, family, split, variant))
            models = (model(name + "-old", base.reports, rows),
                      model(name + "-new", base.reports, apply(rows, changes, schedule)))
            active = [d for d in days if any(a <= date.fromisoformat(d) < b
                                            for a, b in intervals(schedule))]
            domain = dict(id=name, base=base.version, question=question, contract=contract,
                          flags=flags, fixed=sorted(present), prices=list(prices),
                          days=list(days), active_days=active)
            pairs.append(Pair(task, split, family, index, schedule, variant, order, domain, models))
    # Check all already eligible assignments before releasing a new group.
    # A discovery request never needs the same split's review orders.
    prior = []
    if split != "development":
        for earlier in ("development", "heldout"):
            if earlier == split:
                break
            prior.extend(regenerate(task, earlier, revision))
    if task == "review":
        prior.extend(regenerate("discovery", split, revision))
        if controls:
            prior.extend(generate("review"))
        elif split != "development":
            prior.extend(generate("controls"))
    distinct(prior + pairs)
    return sorted(pairs, key=lambda p: (p.order, p.family, p.index))


def fingerprint(pair):
    def canonical(source):
        return sorted((r.conclusion, sorted(r.requires), r.low, r.high,
                       r.start.isoformat(), r.stop.isoformat())
                      for stage in source.stages for r in stage)
    d = pair.domain
    key = [d["question"], sorted(d["fixed"]), sorted(d["flags"]), *map(canonical, pair.models)]
    return sha256(encode(key).encode()).hexdigest()


def distinct(pairs):
    seen, ids = {}, set()
    for pair in pairs:
        key, name = fingerprint(pair), pair.domain["id"]
        if key in seen or name in ids:
            raise ValueError(f"duplicate pair {name} / {seen.get(key, name)}")
        seen[key] = name
        ids.add(name)
    return seen


def assignment(pair):
    def source(model):
        rows = {r.id: dict(owner=history.OWNERS[r.id[:2]], location=r.source)
                for stage in model.stages for r in stage}
        return dict(version=model.version, rows=rows, graph=document(model))
    return dict(domain=pair.domain, sources=[source(m) for m in pair.models])


def orders(domain, catalog):
    for day in domain["days"]:
        for cents in domain["prices"]:
            for mask in range(64):
                present = set(domain["fixed"])
                present.update(r for i, r in enumerate(domain["flags"]) if mask & (1 << i))
                name = f'{domain["id"]}-{day}-{cents}-{mask}'
                yield mask, dict(order=name, cents=cents, day=day,
                                 reports={r: r in present for r in catalog})
