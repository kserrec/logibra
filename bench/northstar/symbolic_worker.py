"""One unlabelled pair, with original ZEN confirmation of every model."""

from pathlib import Path
import resource
import sys
from time import monotonic_ns

from history_trace import pack
from python_search import request
from python_worker import native
from symbolic_cases import QUESTIONS, digest, write
from zen_graph import UnsupportedGraph, decode, encode


def run(job, out):
    start = monotonic_ns()
    import zen
    from symbolic import Search, solve

    search = Search(job)
    assertions = search.solver.sexpr()
    engine = zen.ZenEngine()
    decisions = [engine.create_decision(encode(s["graph"])) for s in job["sources"]]
    write(out, dict(assignment=digest(job), assertions=assertions, method="z3",
                    versions=[m.version for m in search.models], task=job["task"],
                    id=search.d["id"]))
    prepared = monotonic_ns()
    confirmed = {}
    for name in QUESTIONS:
        row = solve(search.solver, name)
        if row["status"] == "sat":
            tick = monotonic_ns()
            model = search.solver.model()
            order, outcomes = search.witness(model)
            row.update(point=order, fresh=[])
            points = [(order, outcomes)]
            if name == "reasons_only" or (name == "violation" and
                    search.d["contract"] == "same_states_and_reasons" and
                    outcomes[0]["state"] == outcomes[1]["state"]):
                subset = search.witness(model, subset=True)
                row["subset"] = subset[0]
                points.append(subset)
            answered = monotonic_ns()
            for point, items in points:
                if point[0] in confirmed:
                    if confirmed[point[0]] != items:
                        raise ValueError("inconsistent model projections")
                    continue
                pair = []
                for side, item in enumerate(items):
                    source = search.models[side]
                    req = request(source, search.d, point)
                    hits, raw = native(decisions[side], source, req, trace=True)
                    guards = {}
                    pair.append(dict(item, trace=pack(raw, guards), guards=guards, native_rows=hits))
                row["fresh"].append(dict(point=point, versions=pair))
                confirmed[point[0]] = items
            row.update(model_ns=answered - tick, confirm_ns=monotonic_ns() - answered)
        write(out, row)
    return dict(prepare_ns=prepared - start, questions_ns=monotonic_ns() - prepared)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as stream:
        try:
            info = run(decode(sys.stdin.buffer.read()), stream)
        except (UnsupportedGraph, ValueError, ImportError, MemoryError) as exc:
            status = ("unsupported" if isinstance(exc, UnsupportedGraph) else
                      "missing_tool" if isinstance(exc, ImportError) else
                      "memory_limit" if isinstance(exc, MemoryError) else "invalid_input")
            info = dict(status=status, detail=str(exc))
            write(stream, info)
    print(encode(dict(info, rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
