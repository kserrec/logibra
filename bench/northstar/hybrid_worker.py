"""One fresh source, indexed, substitute or additional derivation. No labels."""

from contextlib import nullcontext
from copy import deepcopy
from datetime import date
from importlib.metadata import version
from pathlib import Path
import resource
import sys
from time import monotonic_ns

from history_trace import pack
from hybrid_cases import traces
from logibra_bridge import Stopped, Translation, digest, driver
from logibra_records import Archive, write
from policy_map import START
from python_model import Index, edits, read, receipt
from python_search import candidates, request
from python_worker import native
from zen_graph import UnsupportedGraph, decode, encode


def omit_director(job, side):
    """Alter the imported body only, keeping the actual assignment for binding."""
    shadow = deepcopy(job)
    table = shadow["sources"][side]["graph"]["nodes"][1]["content"]
    waiver = next(row for row in table["rules"] if row["_id"] == "D02")
    if waiver["director"] != "true" or waiver["waiver"] != "true":
        raise ValueError("missing original waiver requirement")
    waiver["director"] = ""
    if not any(row["director"] for row in table["rules"]):
        table["inputs"] = [c for c in table["inputs"] if c["id"] != "director"]
        for row in table["rules"]:
            del row["director"]
    return shadow


def execute_zen(job, side, stream):
    import zen

    if version("zen-engine") != "2.1.8":
        raise UnsupportedGraph("requires zen-engine 2.1.8")
    d, source = job["domain"], job["sources"][side]
    model = read(source, job["task"] != "dispatch", d["flags"] + d["fixed"])
    engine = zen.ZenEngine()
    decision = engine.create_decision(encode(source["graph"]))
    guards = {}
    for point in candidates(dict(job, method="zen-python"), [model]):
        _, entry = native(decision, model, request(model, d, point), trace=True)
        write(stream, **pack(entry, guards))
    write(stream, guards=guards)


def produce(job, side, stage, directory, stream, exe):
    tick = monotonic_ns()
    indexed, extra = stage.endswith("index") or stage == "python", stage == "extra"
    component = dict(job, method="python" if indexed else "logibra")
    assignment = digest(component)
    d = job["domain"]
    shadow = stage.startswith("drop-")
    inputs = omit_director(component, side) if shadow else component
    source = inputs["sources"][side]
    header = dict(assignment=assignment, side=side, versions=[s["version"] for s in job["sources"]])
    if indexed:
        model = read(source, job["task"] != "dispatch", d["flags"] + d["fixed"])
        evaluator = Index(model)
        rows = {r.id: r for r in evaluator.rows}
        day = date.fromisoformat(d["days"][0]) if d["days"][0] else START
        header["eligible"] = [[r.id, list(r.requires), r.conclusion] for r in rows.values()
                              if r.covers(d["prices"][0] or 0, day)]
    else:
        adapter = Translation(inputs, side, assignment)
        model, rows = adapter.model, adapter.rows
        header["mapping"] = adapter.key
    ready = monotonic_ns()
    write(stream, **header)
    evidence = Archive()
    stored = None if extra or shadow or stage in ("python", "logibra") else traces(directory, model.version)[0]
    extracted = monotonic_ns()
    claims = []
    with nullcontext() if indexed else driver(exe) as call:
        for point in candidates(component, [model]):
            mask = point[-1]
            req = request(model, d, point)
            fields = dict(point=point)
            start = monotonic_ns()
            if indexed:
                hits = evaluator.evaluate(model.point(req))
                fields.update(derive_ns=monotonic_ns()-start)
            else:
                query, eligible = adapter.translate(req)
                translated = monotonic_ns()
                meta, wire = call(query)
                solved = monotonic_ns()
                hits, state = adapter.project(meta, eligible)
                fields.update(translate_ns=translated-start, derive_ns=solved-translated,
                              work=meta["work"], cpu_us=meta["cpu_us"], wire_bytes=len(wire),
                              archive=evidence.pack(wire))
            check = monotonic_ns()
            if stored is not None:
                trace = stored[mask]
                observed = [hit["row"] for node in source["graph"]["nodes"][1:-1]
                            for hit in trace["response"]["result"][node["id"]]]
                if encode(trace["request"]) != encode(req) or hits != observed:
                    raise ValueError("derivation and ZEN differ")
            explain = monotonic_ns()
            if extra:
                claim = dict(rows=hits, state=state)
            else:
                claim = receipt(rows, hits, d, mask)
                if not indexed and state != claim["state"]:
                    raise ValueError("native and reconstructed signs differ")
                claims.append(claim)
            write(stream, **fields, claim=claim, trace_ns=explain-check, reason_ns=monotonic_ns()-explain)
    done = monotonic_ns()
    changes = [edits(claims, mask, 9 if job["task"] == "dispatch" else 5)
               for mask in range(len(claims))]
    write(stream, edits=changes)
    return dict(prepare_ns=ready-tick, extraction_ns=extracted-ready, edits_ns=monotonic_ns()-done)


if __name__ == "__main__":
    stage, filename, exe = sys.argv[1:]
    job, side = decode(sys.stdin.buffer.read())
    with Path(filename).open("x") as stream:
        try:
            if stage == "zen":
                execute_zen(job, side, stream)
                timings = {}
            else:
                timings = produce(job, side, stage, Path(filename).parent, stream, exe)
            result = dict(status="complete", **timings)
        except Stopped as exc:
            result = dict(status=exc.status, detail=exc.report)
        except (ValueError, ImportError, OverflowError, MemoryError) as exc:
            kind = {UnsupportedGraph: "unsupported", ModuleNotFoundError: "unavailable",
                    MemoryError: "memory_limit", OverflowError: "work_refusal"}.get(type(exc), "invalid_input")
            result = dict(status=kind, detail=str(exc))
    print(encode(dict(result, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)))
