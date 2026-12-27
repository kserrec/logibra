"""One public or development assignment from stdin. No grading data."""

from hashlib import sha256
from pathlib import Path
import resource
import sys
from time import monotonic_ns

from history_trace import pack
from python_model import Index, edits, read, receipt
from python_search import candidates, events, request
from zen_graph import UnsupportedGraph, decode, encode


def native(decision, model, req, trace=False):
    point = model.point(req)
    start = monotonic_ns()
    result = decision.evaluate(point, {"trace": trace})
    elapsed = monotonic_ns() - start
    restored, hits = dict(point), []
    for i, stage in enumerate(model.stages, 1):
        key = f"hits{i}"
        signs = {row.id: row.conclusion for row in stage}
        rows = [h["row"] for h in result["result"][key]]
        restored[key] = [dict(row=r, result=signs[r]) for r in rows]
        hits.extend(rows)
    if encode(restored) != encode(result["result"]):
        raise ValueError("wrong native handoff or signed output")
    return hits, dict(request=req, response=result, elapsed_ns=elapsed)


def run(job):
    start = monotonic_ns()
    task, method, domain = job["task"], job["method"], job["domain"]
    discovery = task in ("discovery", "shipping")
    declared = domain["flags"] + domain["fixed"]
    if len(declared) != len(set(declared)):
        raise ValueError("duplicate or overlapping observations")
    models = [read(s, task != "dispatch", declared) for s in job["sources"]]
    if any(m.reports != models[0].reports for m in models):
        raise ValueError("versions have different rosters")
    rows = [{r.id: r for stage in m.stages for r in stage} for m in models]
    indices = [Index(m) for m in models] if method == "python" else []
    decisions = []
    if discovery or not indices:
        import zen
        engine = zen.ZenEngine()
        decisions = [engine.create_decision(encode(s["graph"])) for s in job["sources"]]
    prepared = monotonic_ns()
    points = list(candidates(job, models))
    selected = monotonic_ns()
    records, first = [], {}
    for point in points:
        outcomes = []
        for i, model in enumerate(models):
            req = request(model, domain, point)
            tick = monotonic_ns()
            if indices:
                hits = indices[i].evaluate(model.point(req))
            else:
                hits, raw = native(decisions[i], model, req)
            answered = monotonic_ns()
            claim = receipt(rows[i], hits, domain, point[-1], task != "history")
            claim.update(answer_ns=answered - tick, explanation_ns=monotonic_ns() - answered)
            if not indices:
                claim["native"] = raw["response"]["performance"]
            outcomes.append(claim)
        if discovery:
            for category in events(domain, point, *outcomes):
                first.setdefault(category, len(records))
        records.append(dict(point=point, outcomes=outcomes))
    evaluated = monotonic_ns()
    if task in ("review", "controls", "dispatch"):
        for i in range(len(models)):
            table = [entry["outcomes"][i] for entry in records]
            for mask, item in enumerate(table):
                item.update(edits(table, mask, 9 if task == "dispatch" else 5))
    explained = monotonic_ns()

    # Share a replay only when several categories name the identical order.
    replays, guards = [], [{} for _ in models]
    for index in sorted(set(first.values())):
        record = records[index]
        pair = []
        for i, model in enumerate(models):
            req = request(model, domain, record["point"])
            hits, raw = native(decisions[i], model, req, trace=True)
            if hits != record["outcomes"][i]["rows"]:
                raise ValueError("unconfirmed witness")
            pair.append(pack(raw, guards[i]))
        replays.append(dict(index=index, versions=pair))
    verified = monotonic_ns()
    timings = dict(prepare=prepared - start, select=selected - prepared,
                   evaluate=evaluated - selected, edits=explained - evaluated,
                   confirm=verified - explained)
    result = dict(id=domain["id"], method=method, task=task,
                  assignment=sha256(encode(job).encode()).hexdigest(),
                  versions=[m.version for m in models], records=records, phases_ns=timings,
                  first=first, replays=replays, guards=guards)
    if discovery:
        result["decision"] = ("violation" if "violation" in first else
                              "preserved_on_grid" if method == "python" else "inconclusive")
    return result


if __name__ == "__main__":
    try:
        output = run(decode(sys.stdin.buffer.read()))
    except (UnsupportedGraph, OverflowError, MemoryError, ImportError, ValueError) as exc:
        status = {UnsupportedGraph: "unsupported", OverflowError: "work_refusal",
                  MemoryError: "memory_limit", ValueError: "invalid_input"}.get(type(exc), "missing_tool")
        output = dict(failure=status, detail=str(exc))
    start = monotonic_ns()
    with Path(sys.argv[1]).open("x") as dest:
        dest.write(encode(output) + "\n")
    details = dict(export_ns=monotonic_ns() - start,
                   producer_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if "failure" in output:
        details["status"] = output["failure"]
    print(encode(details))
