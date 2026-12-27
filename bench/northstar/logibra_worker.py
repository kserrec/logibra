"""Produce evidence one order at a time, before examining any labels."""

from pathlib import Path
import resource
import sys
from time import monotonic_ns

from history_trace import pack
from logibra_bridge import Stopped, digest, driver, translations
from logibra_records import Archive, write
from python_model import edits, receipt
from python_search import candidates, events, request
from python_worker import native
from zen_graph import UnsupportedGraph, decode, encode


def run(job, exe, stream, *, announce=False):
    start = monotonic_ns()
    task, domain = job["task"], job["domain"]
    sides = translations(job)
    discover = task in ("discovery", "shipping")
    if discover:
        import zen
        engine = zen.ZenEngine()
        decisions = [engine.create_decision(encode(s["graph"])) for s in job["sources"]]
    prepared = monotonic_ns()
    points = list(candidates(job, [s.model for s in sides]))
    selected = monotonic_ns()
    write(stream, assignment=digest(job), id=domain["id"], method=job["method"], task=task,
          versions=[s.model.version for s in sides], maps=[s.key for s in sides])
    archive = Archive()
    records, first = [], {}
    with driver(exe, announce=announce) as call:
        for index, point in enumerate(points):
            outcomes = []
            for i, side in enumerate(sides):
                tick = monotonic_ns()
                req = request(side.model, domain, point)
                query, eligible = side.translate(req)
                ready = monotonic_ns()
                meta, wire = call(query)
                answered = monotonic_ns()
                hits, state = side.project(meta, eligible)
                claim = receipt(side.rows, hits, domain, point[-1], task != "history")
                if claim["state"] != state:
                    raise ValueError("application and native answer disagree")
                explained = monotonic_ns()
                saved = archive.pack(wire)
                packed = monotonic_ns()
                write(stream, index=index, point=point, side=i, claim=claim,
                      translate_ns=ready - tick, native_ns=answered - ready,
                      explain_ns=explained - answered, pack_ns=packed - explained,
                      cpu_us=meta["cpu_us"], work=meta["work"], size=len(wire), archive=saved)
                outcomes.append(claim)
            if discover:
                for category in events(domain, point, *outcomes):
                    first.setdefault(category, index)
            records.append(outcomes)
    evaluated = monotonic_ns()
    changes = []
    if task in ("review", "controls", "dispatch"):
        for i in range(len(sides)):
            table = [items[i] for items in records]
            changes.append([edits(table, mask, 9 if task == "dispatch" else 5)
                            for mask in range(len(table))])
    explained = monotonic_ns()
    replays, guards = [], [{} for _ in sides]
    for index in sorted(set(first.values())):
        pair = []
        for i, side in enumerate(sides):
            req = request(side.model, domain, points[index])
            hits, raw = native(decisions[i], side.model, req, trace=True)
            if hits != records[index][i]["rows"]:
                raise ValueError("witness failed in source")
            pair.append(pack(raw, guards[i]))
        replays.append(dict(index=index, versions=pair))
    summary = dict(first=first, replays=replays, guards=guards, edits=changes)
    if discover:
        summary["decision"] = "violation" if "violation" in first else "preserved_on_grid"
    write(stream, summary=summary)
    return dict(prepare=prepared-start, select=selected-prepared, evaluate=evaluated-selected,
                edits=explained-evaluated, confirm=monotonic_ns()-explained)


def stats():
    return dict(rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as out:
        try:
            phases = run(decode(sys.stdin.buffer.read()), sys.argv[2], out, announce=True)
            result = dict(phases_ns=phases)
        except Stopped as exc:
            result = dict(status=exc.status, refusal=exc.report)
            write(out, **result)
        except (ValueError, OverflowError, MemoryError, ImportError) as exc:
            kind = {UnsupportedGraph: "unsupported", OverflowError: "work_refusal",
                    MemoryError: "memory_limit", ImportError: "missing_tool"}.get(type(exc), "invalid_input")
            result = dict(status=kind, detail=str(exc))
            write(out, **result)
    print(encode(dict(result, **stats())))
