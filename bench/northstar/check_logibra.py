"""Replay saved native evidence against separately supplied assignments.

Rebuilding the translated request shares the adapter. The source table
scan in check_python uses the original cells, without the translation.
"""

from collections import Counter
from pathlib import Path
import resource
import sys
from time import monotonic_ns

from check_python import check
from check_zen import require, same
from logibra_bridge import Stopped, driver, translations
from logibra_records import read
from python_search import request
from zen_graph import decode, encode


def nonnegative(value):
    return type(value) is int and value >= 0


def verify(job, path, call, *, progress=False):
    sides = translations(job)
    stream = read(path)
    result = next(stream)
    same(result.pop("maps"), [s.key for s in sides], "source map")
    records, counts = [], Counter()
    for entry in stream:
        if "summary" in entry:
            break
        i = counts["calls"] % len(sides)
        index = counts["calls"] // len(sides)
        same([entry["index"], entry["side"]], [index, i], "call order")
        point = entry["point"]
        if i == 0:
            records.append(dict(point=point, outcomes=[]))
        same(point, records[-1]["point"], "paired coordinates")
        side = sides[i]
        start = monotonic_ns()
        req = request(side.model, job["domain"], point)
        query, eligible = side.translate(req)
        ready = monotonic_ns()
        wire = entry["wire"]
        meta, _ = call(query, wire)
        counts["replay_ns"] += monotonic_ns() - ready
        counts["rebuild_ns"] += ready - start
        counts["replay_cpu_us"] += meta["cpu_us"]["replay"]
        hits, state = side.project(meta, eligible)
        claim = entry["claim"]
        same([hits, state], [claim["rows"], claim["state"]], "native applications and signs")
        same(entry["work"], meta["work"], "native work")
        same(entry["size"], len(wire), "canonical evidence length")
        require(0 < entry["work"] <= 8_000_000, "work outside budget")
        counts["wire_bytes"] += len(wire)
        counts["work"] += entry["work"]
        counts["peak_work"] = max(counts["peak_work"], entry["work"])
        counts["applications"] += len(hits)
        counts["calls"] += 1
        if progress:
            print(meta["cpu_us"]["replay"], flush=True)
        for name in ("translate_ns", "native_ns", "explain_ns", "pack_ns"):
            require(nonnegative(entry[name]), "invalid wall time")
            counts[name] += entry[name]
        for name in ("compile", "ask", "check", "export"):
            value = entry["cpu_us"][name]
            require(nonnegative(value), "invalid CPU time")
            counts[name + "_cpu_us"] += value
        records[-1]["outcomes"].append(claim)
    else:
        raise ValueError("no completed summary")
    require(next(stream, None) is None, "trailing receipt")
    require(counts["calls"] == len(records) * len(sides), "unfinished pair")
    summary = entry["summary"]
    changes = summary.pop("edits")
    review = job["task"] in ("review", "controls", "dispatch")
    require(len(changes) == (len(sides) if review else 0), "edit tables")
    for i, table in enumerate(changes):
        for row, extra in zip(records, table, strict=True):
            same(sorted(extra), ["add", "reverse", "withdraw"], "edit keys")
            row["outcomes"][i].update(extra)
    same(sorted(summary), sorted(["first", "replays", "guards"] +
                                 (["decision"] if job["task"] in ("discovery", "shipping") else [])),
         "summary keys")
    result.update(records=records, **summary)
    start = monotonic_ns()
    check(job, result)
    counts["scan_ns"] = monotonic_ns() - start
    return result, counts


if __name__ == "__main__":
    try:
        with driver(sys.argv[2], announce=True) as process:
            _, totals = verify(decode(sys.stdin.buffer.read()), Path(sys.argv[1]), process, progress=True)
        output = dict(totals=totals)
    except Stopped as exc:
        output = dict(status=exc.status, refusal=exc.report)
    except ValueError as exc:
        output = dict(status="rejected", detail=str(exc))
    output.update(rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    print(encode(output))
