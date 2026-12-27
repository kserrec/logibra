"""Reconcile sealed attempts, replay records and grade all ordered pairs."""

from collections import Counter
from pathlib import Path
import sys

from collect_graphs import COMPILER, DESIGN, LIMIT, ROW, SECOND, filename
from graph_cases import FAMILIES, assignments, cases
from graph_methods import translate
from graph_receipts import check, native_receipt, require
from graph_reference import counts, references
from logibra_bridge import STOPS, driver
from zen_graph import decode, encode


METHODS = ("python", "logibra")
STATUSES = ("correct", "incorrect", "unsupported", "invalid_input", "unknown", "partial",
            "work_refusal", "timeout", "memory_limit", "process_failure", "unattempted")
WORK_DETAIL = "Inference search exceeded the 8000000-term-node work limit"


def worker_status(method, stage, info):
    """Use the actual driver event or host exception, then check the label."""
    result = None
    if "native" in info:
        native = info["native"]
        require(method == "logibra", "unexpected native record")
        phases = ["compile", "select", "check", "export"] if stage == "producer" else ["replay"]
        if "failure" in native:
            result = STOPS.get(native["failure"])
            phase = native.get("phase")
            require(result is not None and phase in phases and "detail" not in info, "unknown native stop")
            phases = phases[:phases.index(phase) + 1]
            require((result == "work_refusal") == (native.get("detail") == WORK_DETAIL),
                    "unconfirmed work refusal")
        else:
            require("phase" not in native and "detail" not in native, "unlabeled native stop")
        require(set(native["cpu_us"]) == set(phases), "inconsistent native phase")
        finished = phases[:-1] if result else phases
        require(set(native["work"]) == set(finished) & {"select", "check", "replay"},
                "inconsistent native work")
    if "detail" in info:
        result = "rejected" if stage == "check" else "invalid_input"
    require(info.get("status") == result, "stop disagrees with worker")
    if result is None:
        require(("native" in info) == (method == "logibra"), "missing native record")
    return result


def validate_stop(row, limit):
    stage = row.get("stopped")
    require(stage in ("producer", "check") and (stage == "check") == ("check_ns" in row),
            "invalid stop stage")
    if stage == "check":
        require(worker_status(row["method"], "producer", row["producer"]) is None,
                "checked after failed producer")
    else:
        require("check" not in row, "unexpected check after stop")
    if "code" in row:
        # A killed or failed subprocess supplied no worker result.
        require(stage not in row, "worker report with exit failure")
        memory = "MemoryError" in row["detail"] or "Out of memory" in row["detail"]
        expected = "memory_limit" if memory else "process_failure"
        if row["status"] == "timeout":
            expected = "timeout"
        else:
            require(row["code"] != 0, "missing failed process")
    else:
        require(stage in row, "missing worker report")
        expected = worker_status(row["method"], stage, row[stage]) or "timeout"
        if stage == "producer" and expected != "timeout":
            require("file" not in row, "unexpected output after stop")
    if expected == "timeout":
        require(row["total_ns"] >= limit, "premature timeout")
    require(row["status"] == expected, "stop disagrees with diagnostic")


def reconcile(records, methods=METHODS):
    left = dict.fromkeys(methods, ROW)
    children = {"python": 2, "logibra": 4, "sqlite": 2, "logic": 3}
    for (method, graph), row in zip(assignments(methods), records, strict=True):
        require((row["task"], row["method"], row["id"], row["source_bytes"]) ==
                ("graphs", method, graph["id"], len(encode(graph).encode())), "assignment mismatch")
        status = row["status"]
        if status == "unattempted":
            require(left[method] <= 0 and row["children"] == 0, "unexplained omission")
            continue
        limit = min(12 * SECOND, left[method])
        elapsed = row["total_ns"]
        require(limit > 0 and 0 < row["producer_ns"] + row.get("check_ns", 0) <= elapsed,
                "invalid timing")
        left[method] -= elapsed
        if status == "complete":
            require(elapsed <= limit and "stopped" not in row and "code" not in row
                    and row["check"]["verify_ns"] > 0
                    and all(worker_status(method, k, row[k]) is None for k in ("producer", "check"))
                    and row["children"] == children[method]
                    and row["file"] == filename(method, graph), "missing or late check")
        else:
            validate_stop(row, limit)


def inspect(graph, row, wire, replay):
    require(len(wire) == row["evidence_bytes"], "wrong evidence length")
    if row["method"] == "logibra":
        meta, _ = replay(translate(graph), wire)
        work = meta["work"]["replay"]
        require(0 < work <= 8_000_000 and row["check"]["native"]["work"] == meta["work"]
                and row["producer"]["native"]["work"] == dict(select=work, check=work),
                "native work mismatch")
        receipt = native_receipt(graph, wire)
    else:
        receipt = decode(wire)
    check(graph, receipt)
    return receipt


def compare(receipt, expected):
    pairs = receipt["table"] == expected["table"]
    grounds = receipt["applications"] == expected["applications"]
    return dict(pairs_match=pairs, applications_match=grounds,
                status="correct" if pairs and grounds else "incorrect")


def grade(graph, row, expected, directory, replay):
    result = dict(id=graph["id"], method=row["method"], total_ns=row.get("total_ns", 0),
                  status=row["status"])
    if row["status"] != "complete":
        result["status"] = {"rejected": "incorrect", "incomplete": "partial"}.get(
            row["status"], row["status"])
        require(result["status"] in STATUSES and result["status"] != "correct", "unknown stop")
        return result
    receipt = inspect(graph, row, (directory / row["file"]).read_bytes(), replay)
    result.update(compare(receipt, expected), pairs=graph["names"]**2,
                  applications=len(receipt["applications"]), reports=len(receipt["reports"]),
                  flags=len(receipt["flags"]), evidence_bytes=row["evidence_bytes"])
    return result


def totals(rows):
    tally = Counter(r["status"] for r in rows)
    return dict(assigned=len(rows), attempted=len(rows) - tally["unattempted"],
                **{key: tally[key] for key in STATUSES},
                **{key: sum(r.get(key, 0) for r in rows) for key in
                   ("total_ns", "pairs", "applications", "reports", "flags", "evidence_bytes")})


def summary(directory, exe):
    env = decode((directory / "environment.json").read_bytes())
    require(env["compiler"] == COMPILER and env["design"] == DESIGN
            and env["address_bytes"] == LIMIT and env["deadline_seconds"] == 12
            and env["row_seconds"] == 1800 and env["work"] == 8_000_000, "wrong protocol")
    records = [decode(line) for line in (directory / "attempts.jsonl").read_bytes().splitlines()]
    reconcile(records)
    inputs = cases()
    answers = references(inputs)
    with driver(exe) as replay:
        results = [grade(g, row, answers[g["id"]], directory, replay)
                   for (_, g), row in zip(assignments(), records, strict=True)]
    matched = {key for key, n in Counter(r["id"] for r in results if "pairs" in r).items()
               if n == len(METHODS)}
    by_method = {}
    for method in METHODS:
        rows = [r for r in results if r["method"] == method]
        by_method[method] = dict(
            all=totals(rows), matched=totals([r for r in rows if r["id"] in matched]),
            families={f: totals([r for r in rows if r["id"].startswith(f + "-")]) for f in FAMILIES})
    ref = {key: dict(counts(answer), applications=len(answer["applications"])) for key, answer in answers.items()}
    return dict(reference=ref, methods=by_method, results=results)


if __name__ == "__main__":
    print(encode(summary(Path(sys.argv[1]), Path(sys.argv[2]).resolve())))
