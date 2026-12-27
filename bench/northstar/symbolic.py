"""Z3 formulas for the registered Northstar collect tables and contracts."""

from datetime import date
from time import monotonic_ns

import z3 as z

from python_model import read
from symbolic_cases import QUESTIONS, QUERY_MS, ordinal, point, validate
from zen_graph import UnsupportedGraph


def table(model, present, day, price):
    """Read only earlier stages. Keep every signed producer and application."""
    absent = z.BoolVal(False, day.ctx)
    known = {key: present.get(key, absent) for key in model.reports}
    hits = {}
    for stage in model.stages:
        for row in stage:
            hits[row.id] = z.simplify(z.And(
                price >= row.low, price < row.high,
                day >= row.start.toordinal(), day < row.stop.toordinal(),
                *(known[name] for name in row.requires)))
        for row in stage:
            key = row.conclusion
            known[key] = z.Or(known.get(key, False), hits[row.id])
    return hits, known


def contract(d, facts, day, price, old, new, changed, gain, loss, subset_diff):
    """Return a breach and a state change outside the allowed scope."""
    pro, con = old
    now, against = new
    active = z.Or([day == ordinal(t) for t in d["active_days"]] or [z.BoolVal(False, day.ctx)])
    scope = z.BoolVal(True, day.ctx)
    rule = d["contract"]
    if rule == "same_states_and_reasons":
        bad = z.Or(changed, subset_diff)
    elif rule == "no_new_permissions":
        bad = gain
    elif rule == "retain_permissions":
        bad = loss
    elif rule == "outside_framework_campaign_below_4500":
        scope = z.And(price < 4500, facts["framework_calloff"], facts["case_pack"],
                      facts["campaign_approved"])
        bad = z.And(changed, z.Not(scope))
    elif rule == "mainland_freight_5000":
        scope = z.And(price >= 5000, price < 5500)
        eligible = z.And(facts["mainland_route"],
                         z.Or(price >= 5000, z.And(facts["freight_signed"], facts["freight_scoped"])))
        bad = z.Or(z.And(changed, z.Not(scope)), now != eligible, against != con)
    elif rule == "require_bond_for_new_support":
        bad = z.And(now, z.Not(pro), z.Not(facts["bond_verified"]))
    elif rule == "only_disputes_below_1000":
        scope = z.And(price < 1000, facts["invoice_disputed"])
        bad = z.Or(now != pro, z.And(changed, z.Not(scope)))
    elif rule == "director_on_delegation_only":
        authority = z.Or(facts["standing_mandate"],
                         z.And(facts["buyer_delegated"], facts["director_purchase"]))
        bad = z.Or(against != con, now != z.And(facts["supplier_listed"], authority))
    else:
        raise UnsupportedGraph("unregistered contract")
    return z.If(active, bad, changed), z.And(changed, z.Not(z.And(active, scope)))


def predicates(d, facts, day, price, old, new, subset_diff):
    a, b = old
    c, e = new
    before, after = z.And(a, z.Not(b)), z.And(c, z.Not(e))
    changed = z.Or(a != c, b != e)
    gain, loss = z.And(z.Not(before), after), z.And(before, z.Not(after))
    bad, outside = contract(d, facts, day, price, old, new, changed, gain, loss, subset_diff)

    def membership(signs, state):
        return z.And([v == bool(state & (1 << i)) for i, v in enumerate(signs)])

    return dict(violation=bad, gain=gain, loss=loss, changed=changed,
                **{key: membership(old, i) != membership(new, i)
                   for i, key in enumerate(QUESTIONS[4:8])},
                support_added=z.And(c, z.Not(a)), support_removed=z.And(a, z.Not(c)),
                opposition_added=z.And(e, z.Not(b)), opposition_removed=z.And(b, z.Not(e)),
                outside_scope=outside, reasons_only=z.And(z.Not(changed), subset_diff))


class Search:
    def __init__(self, job):
        validate(job)
        self.d = d = job["domain"]
        self.models = [read(s, declared=d["flags"] + d["fixed"]) for s in job["sources"]]
        if self.models[0].reports != self.models[1].reports:
            raise ValueError("report rosters differ")
        # Released ASTs can affect the ordering of commutative terms.
        # Isolate every translation to make the saved SMT-LIB reproducible.
        ctx = z.Context()
        self.day, self.price = z.Ints("day cents", ctx)
        self.flags = [z.Bool(f"f{i}", ctx) for i in range(len(d["flags"]))]
        self.sub = [z.Bool(f"u{i}", ctx) for i in range(len(self.flags))]
        facts = dict.fromkeys(d["fixed"], z.BoolVal(True, ctx))
        facts.update(zip(d["flags"], self.flags, strict=True))
        self.solver = s = z.Solver(ctx=ctx)
        s.set(timeout=QUERY_MS)
        s.add(z.Or([self.day == ordinal(t) for t in d["days"]]))
        if job["task"] == "shipping":
            s.add(self.price >= 0, self.price <= 10000)
        else:
            s.add(z.Or([self.price == p for p in d["prices"]]))
        self.replace = list(zip(self.flags, self.sub, strict=True))
        for main, part in self.replace:
            s.add(z.Implies(part, main))
        self.hits, self.signs = [], []
        for model in self.models:
            hits, known = table(model, facts, self.day, self.price)
            self.hits.append(hits)
            self.signs.append([z.simplify(known.get(d["question"] + suffix, z.BoolVal(False, ctx)))
                               for suffix in (".support", ".opposition")])
        if not any(r.conclusion.split(".")[0] == d["question"] for m in self.models
                   for stage in m.stages for r in stage):
            raise ValueError("unknown decision")
        changed = z.Or([a != b for a, b in zip(*self.signs)])
        subset_diff = z.substitute(changed, *self.replace)
        formulas = predicates(d, facts, self.day, self.price, *self.signs, subset_diff)
        for key in QUESTIONS:
            s.add(assumption(key, s) == z.simplify(formulas[key]))

    def witness(self, model, subset=False):
        def truth(term):
            if subset:
                term = z.substitute(term, *self.replace)
            return z.is_true(model.eval(term, model_completion=True))

        mask = sum(1 << i for i, flag in enumerate(self.flags) if truth(flag))
        day = date.fromordinal(model.eval(self.day).as_long()).isoformat()
        order = point(self.d, day, model.eval(self.price).as_long(), mask)
        outcomes = [dict(rows=[key for key, term in hits.items() if truth(term)],
                         state=sum(1 << i for i, term in enumerate(signs) if truth(term)))
                    for hits, signs in zip(self.hits, self.signs, strict=True)]
        return order, outcomes

    def bind(self, record):
        """Pin every primary coordinate and any requested distinguishing subset."""
        _, day, price, mask = record["point"]
        equalities = [self.day == ordinal(day), self.price == price]
        for i, flag in enumerate(self.flags):
            equalities.append(flag == bool(mask & (1 << i)))
            if "subset" in record:
                equalities.append(self.sub[i] == bool(record["subset"][-1] & (1 << i)))
        return equalities


def assumption(name, solver):
    return z.Bool("q_" + name, solver.ctx)


def unresolved(reason):
    return "solver_timeout" if "timeout" in reason.lower() else "unknown"


def solve(solver, name, bindings=()):
    work = solver.statistics().get_key_value("rlimit count")
    start = monotonic_ns()
    answer = solver.check(assumption(name, solver), *bindings)
    data = dict(name=name, status=str(answer), elapsed_ns=monotonic_ns() - start,
                work=solver.statistics().get_key_value("rlimit count") - work)
    if answer == z.unknown:
        reason = solver.reason_unknown()
        data["reason"] = reason
        data["status"] = unresolved(reason)
    return data
