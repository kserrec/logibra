"""Check source witnesses without the producer's translation. Replay is optional."""

from pathlib import Path
import resource
import sys
from time import monotonic_ns

from check_python import STATES, breaks_contract, scan, scan_plan
from check_zen import check_record, require, same
from history_trace import expand
from symbolic_cases import QUESTIONS, QUERY_MS, digest, point, unresolved, validate
from zen_graph import decode, encode


def outside(domain, order):
    _, day, price, mask = order
    if day not in domain["active_days"]:
        return True
    present = set(domain["fixed"]) | {k for i, k in enumerate(domain["flags"]) if mask >> i & 1}
    rule = domain["contract"]
    if rule == "outside_framework_campaign_below_4500":
        return price >= 4500 or not {"framework_calloff", "case_pack", "campaign_approved"} <= present
    if rule == "mainland_freight_5000":
        return not 5000 <= price < 5500
    if rule == "only_disputes_below_1000":
        return price >= 1000 or "invoice_disputed" not in present
    return False


def event(domain, row, states, subset):
    old, new = states
    name = row["name"]
    if name == "violation":
        return breaks_contract(domain, row["point"], old, new, lambda: old != new or subset)
    if name == "gain":
        return new == 1 and old != 1
    if name == "loss":
        return old == 1 and new != 1
    if name == "changed":
        return old != new
    if name in QUESTIONS[4:8]:
        target = QUESTIONS[4:8].index(name)
        return old != new and target in states
    if name == "outside_scope":
        return old != new and outside(domain, row["point"])
    if name == "reasons_only":
        return old == new and subset
    bit = 1 if name.startswith("support_") else 2
    return bool((old ^ new) & bit) and bool(new & bit) == name.endswith("_added")


def validate_order(job, order):
    _, day, price, mask = order
    d = job["domain"]
    require(day in d["days"] and type(price) is int and type(mask) is int, "order types")
    require(0 <= mask < 1 << len(d["flags"]), "out-of-domain mask")
    require(0 <= price <= 10000 if job["task"] == "shipping" else price in d["prices"],
            "out-of-domain price")
    same(order, point(d, day, price, mask), "order identity")


def witness(job, plans, entry):
    order = entry["point"]
    validate_order(job, order)
    states = []
    for model, source, item in zip(plans, job["sources"], entry["versions"], strict=True):
        req, hits, state = scan(model, job["domain"], order)
        same(item["rows"], hits, "model rows")
        same(item["state"], state, "model signs")
        same(item["native_rows"], hits, "native rows")
        raw = expand(item["trace"], item["guards"])
        check_record(model, source["graph"], raw, req, set(hits), {job["domain"]["question"]: STATES[state]})
        states.append(state)
    return states


def check(job, path):
    with path.open() as stream:
        header = decode(next(stream))
        rows = list(map(decode, stream))
    return check_rows(job, header, rows)


def check_rows(job, header, rows, *, partial=False):
    """Only offline inspection of interrupted files may accept a proper prefix."""
    validate(job)
    d = job["domain"]
    header = dict(header)
    assertions = header.pop("assertions")
    require(isinstance(assertions, str) and assertions, "missing SMT assertions")
    same(header, dict(assignment=digest(job), method="z3", task=job["task"], id=d["id"],
                      versions=[s["version"] for s in job["sources"]]), "external request")
    plans = [scan_plan(s, d["flags"] + d["fixed"], True) for s in job["sources"]]
    verified = {}
    expected = QUESTIONS[:len(rows)] if partial else QUESTIONS
    same([r["name"] for r in rows], list(expected), "question order")
    for row in rows:
        status = row["status"]
        require(status in ("sat", "unsat", "unknown", "solver_timeout"), "unexpected solver status")
        fields = {"name", "status", "work", "elapsed_ns"}
        costs = ["work", "elapsed_ns"]
        if status in ("unknown", "solver_timeout"):
            fields.add("reason")
            reason = row["reason"]
            require(isinstance(reason, str) and reason and
                    unresolved(reason, row["elapsed_ns"]) == status, "solver reason")
        if status == "sat":
            fields.update(("point", "fresh", "model_ns", "confirm_ns"))
            costs.extend(("model_ns", "confirm_ns"))
            fresh = iter(row["fresh"])

            def confirm(order):
                validate_order(job, order)
                key = tuple(order)
                if key not in verified:
                    item = next(fresh, None)
                    require(item is not None, "missing confirmation")
                    same(item["point"], order, "wrong confirmation")
                    verified[key] = witness(job, plans, item)
                return verified[key]

            main = row["point"]
            states = confirm(main)
            need = row["name"] == "reasons_only" or (row["name"] == "violation" and
                    d["contract"] == "same_states_and_reasons" and states[0] == states[1])
            if need:
                fields.add("subset")
                require("subset" in row, "missing subset")
                part = row["subset"]
                left, right = confirm(part)
                require(part[1:3] == main[1:3] and part[3] & main[3] == part[3] and left != right,
                        "not a distinguishing subset")
            require(next(fresh, None) is None, "extra confirmation")
            require(event(d, row, states, need), "model does not witness event")
        same(sorted(row), sorted(fields), "question fields")
        require(all(type(row[k]) is int and row[k] >= 0 for k in costs), "invalid measurement")
    return assertions, rows, verified


def replay(job, assertions, rows):
    """Rebuild first. Only load bytes identical to our own generated assertions."""
    import z3 as z
    from symbolic import Search, solve

    search = Search(job)
    same(assertions, search.solver.sexpr(), "SMT assertions")
    solver = z.Solver(ctx=search.solver.ctx)
    solver.set(timeout=QUERY_MS)
    solver.from_string(assertions)
    checks = []
    for row in rows:
        if row["status"] in ("unknown", "solver_timeout"):
            continue
        bindings = search.bind(row) if row["status"] == "sat" else ()
        result = solve(solver, row["name"], bindings)
        checks.append(result)
        if result["status"] in ("unknown", "solver_timeout"):
            return checks, result["status"]
        same(result["status"], row["status"], "SMT replay")
    return checks, next((r["status"] for r in rows if r["status"] not in ("sat", "unsat")), None)


if __name__ == "__main__":
    try:
        start = monotonic_ns()
        assignment = decode(sys.stdin.buffer.read())
        text, answers, _ = check(assignment, Path(sys.argv[1]))
        scanned = monotonic_ns()
        checks, stopped = replay(assignment, text, answers)
        info = dict(scan_ns=scanned - start, replay_ns=monotonic_ns() - scanned, checks=checks)
        if stopped:
            info.update(status=stopped)
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        info = dict(status="rejected", detail=str(exc))
    print(encode(dict(info, rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
