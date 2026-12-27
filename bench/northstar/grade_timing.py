"""Validate one-order timing observations offline. Never read live clocks as scores."""

from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import resource
import sys

from check_external import replayer
from check_zen import same
from collect_timing import LIMIT, ROW, UNIT
from hybrid_cases import archive, artifact
from review_source import Rejected, Unsupported, decode, encode
from timing_cases import (CALLS, DESIGN, FREEZE, L, P, RESERVED, REVIEW, ROOT, SPLITS,
                          require, schedule)
from timing_check import check
from timing_rule import evaluate, verdict


TIMER = "5eaf43442ead6ca2b1bc47e79691e3b2802d4dcd"
STOPS = {"timeout", "process_failure", "memory_limit", "unsupported", "invalid_input",
         "work_refusal", "incomplete", "rejected", "unknown", "missing_tool"}


def fingerprint(data):
    return dict(bytes=len(data), sha256=sha256(data).hexdigest())


def validate_manifest(folder, timer):
    env = decode((folder / "environment.json").read_bytes())
    for k, v in dict(revision=FREEZE, design=DESIGN, timer=timer, unit_ns=UNIT, row_ns=ROW,
                     work=8_000_000, address_bytes=LIMIT, zen="2.1.8").items():
        same(env[k], v, k)
    names = ["artifacts.jsonl"] + [f"{s}/{f}.jsonl" for s in (*SPLITS, "public")
                                   for f in ("inputs", "attempts")]
    same(env["files"], {name: fingerprint((folder / name).read_bytes()) for name in names}, "raw files")
    return env


def restore(data, call):
    """Reproduce the exact canonical bytes, including every varying trace clock."""
    items = decode(data)
    traces = [i["trace"] for i in items if "trace" in i]
    for trace, (elapsed, performance, durations) in zip(traces, call["trace_times"], strict=True):
        require(type(elapsed) is int and 0 <= elapsed < UNIT and type(performance) is str
                and all(type(t) is str for t in durations), "trace timings")
        trace["elapsed_ns"] = elapsed
        response = trace["response"]
        response["performance"] = performance
        for node, duration in zip(response["nodes"].values(), durations, strict=True):
            node["performance"] = duration
    same(fingerprint(encode(items).encode()), {k: call[k] for k in ("sha256", "bytes")}, "artifact")
    return items


def expected_scale(unit):
    """Closed-form prediction, separate from the rule graph and checker."""
    n = unit["size"] - 1 if unit["family"] == "chain" else 3
    rows = [f"R{i}" for i in range(1, n + 1)]
    return [dict(state=1, permit=True, rows=rows, reasons=[[1], []], reverse=[1, 8],
                 withdraw=[[1], []], add=[[], [8]]),
            dict(state=0, permit=False, rows=rows[:-1], reasons=[[], []], reverse=[2],
                 withdraw=[[], []], add=[[2], [8]])]


@lru_cache(maxsize=24)
def batch(split, version, stage):
    header, records = archive(RESERVED / "review" / split, version, stage)
    return [artifact(header, r) for r in records]


@lru_cache(maxsize=6)
def reference(split, name):
    with (RESERVED / "reference-review" / split / (name + ".jsonl")).open() as stream:
        return {(r["version"], r["mask"]): [row for hits in r["matches"] for row in hits]
                for r in map(decode, stream)}


def confirm(unit, job, items, replay):
    method, mask, split = unit["method"], unit["mask"], unit["split"]
    phases = []
    if not method.startswith("minimal-"):
        check(job, method, mask, items, replay, phases)
    if split == "public":
        for side, (item, expected) in enumerate(zip(items, expected_scale(unit), strict=True)):
            if method.startswith("minimal-"):
                expected = {k: expected[k] for k in ("state", "permit", "rows")}
                name = unit["family"] + "-2025-07-01-5000-1"
                same(item, dict(point=[name, "2025-07-01", 5000, 1], claim=expected, side=side,
                                versions=["original", "edited"]), "minimal prediction")
            same(item["claim"], expected, "scale prediction")
    else:
        for side, item in enumerate(items):
            version = job["sources"][side]["version"]
            prior = batch(split, version, "index" if method == P else "replace")[mask]
            same({k: item[k] for k in prior}, prior, "batch proof and claims")
            same(item["claim"]["rows"], reference(split, unit["key"])[version, mask], "original rows")
    return phases


def nonnegative(value):
    return type(value) is int and value >= 0


def accounting(call, remaining, failed):
    if failed or remaining <= 0:
        same(call, dict(status="unattempted", detail="prior stop" if failed else "row cap"), "skip")
        return 0
    require(call["status"] != "unattempted" and "elapsed_ns" in call, "missing assigned measurement")
    status, elapsed = call["status"], call["elapsed_ns"]
    limit = min(remaining, UNIT)
    require(nonnegative(elapsed) and status in STOPS | {"complete"}, "invalid outcome")
    if status == "timeout":
        require(elapsed >= limit, "early timeout")
    else:
        require(elapsed <= limit, "late completion")
    peaks = call["peak_kib"]
    same(call["children"], sum(len(v) for v in peaks.values()), "child count")
    require(all(type(k) is int and k > 0 for values in peaks.values() for k in values), "peak RSS")
    if status != "complete":
        require("stderr" in call, "missing stop diagnostics")
        if status not in ("timeout", "process_failure"):
            same(call.get("check", call["produce"])["status"], status, "stop cause")
    return elapsed


def metrics(call, method, cold, items, fresh):
    """Only completed, checked results may contribute to a distribution."""
    native, minimal = method.endswith("logibra"), method.startswith("minimal-")
    stages = ["producer"] if minimal else ["producer", "checker"]
    same({k: len(v) for k, v in call["peak_kib"].items()}, {k: 1 + int(native) for k in stages},
         "process roster")
    same("check" in call, not minimal, "checker presence")
    for k in stages:
        same(k + "_start_ns" in call, cold, "startup accounting")
    p, c = call["produce"], call.get("check", {})
    elapsed = call["elapsed_ns"]
    same(p["status"], "complete", "producer status")
    if not minimal:
        same(c["status"], "complete", "checker status")
    totals = dict(elapsed_ns=elapsed, producer_ns=call["producer_ns"],
                  check_ns=elapsed - call["producer_ns"], bytes=call["bytes"],
                  peak_kib=max(max(v) for v in call["peak_kib"].values()),
                  startup_ns=sum(call.get(k + "_start_ns", 0) for k in stages),
                  setup_ns=p["setup_ns"], export_ns=p["export_ns"])
    if c:
        totals["restore_ns"] = c["restore_ns"]
    for name, phases in (("producer", p["phases"]), ("checker", c.get("phases", []))):
        if name == "checker" and minimal:
            continue
        expected = {"total_ns", "receipt_ns"}
        if name == "producer":
            expected.update(("prepare_ns", "derive_ns"))
            if not minimal:
                expected.update(("edit_candidates", "edits_ns"))
            if method.startswith("zen-") or method == "minimal-zen":
                expected.add("zen_ns")
            if method.startswith("zen-"):
                expected.add("pack_ns")
            if native:
                expected.update(("translate_ns", "cpu_us", "work", "wire_bytes"))
        else:
            expected.update(("comparisons", "source_ns"))
            if method.startswith("zen-"):
                expected.add("trace_ns")
            if native:
                expected.update(("proof_ns", "replay_ns", "replay"))
        for i, (item, phase) in enumerate(zip(items, phases, strict=True)):
            require(set(phase) == expected, "phase coverage")
            prefix = "" if name == "producer" else "verify_"
            total = phase["total_ns"]
            totals[prefix + ("original_ns" if i == 0 else "edited_ns")] = total
            require(nonnegative(total) and total <= elapsed, "side elapsed")
            for key, value in phase.items():
                if key != "total_ns" and key.endswith("_ns"):
                    require(nonnegative(value) and value <= total, "phase elapsed")
                    totals[prefix + key] = totals.get(prefix + key, 0) + value
            if name == "producer":
                if not minimal:
                    same(phase["edit_candidates"], 31, "edit coverage")
                if native:
                    same(phase["work"], item["work"], "work")
                    same(phase["wire_bytes"], len(item["wire"].encode()), "wire size")
                    same(sorted(phase["cpu_us"]), ["ask", "check", "compile", "export"], "native phases")
                    for key, us in phase["cpu_us"].items():
                        totals[key + "_us"] = totals.get(key + "_us", 0) + us
                    totals["work"] = totals.get("work", 0) + phase["work"]
                    totals["wire_bytes"] = totals.get("wire_bytes", 0) + phase["wire_bytes"]
            else:
                same(phase["comparisons"], fresh[i]["comparisons"], "subset comparisons")
                if native:
                    same(phase["replay"], fresh[i]["replay"], "native replay")
        budget = totals["producer_ns"] if name == "producer" else totals["check_ns"]
        require(sum(x["total_ns"] for x in phases) + call.get(name + "_start_ns", 0) <= budget,
                "phases exceed measurement")
    require(all(map(nonnegative, totals.values())), "invalid measurement")
    return totals


class Results:
    def __init__(self, folder, replay, timer):
        self.folder, self.replay = folder, replay
        self.env = validate_manifest(folder, timer)
        self.data, self.checked, self.used = {}, {}, set()
        with (folder / "artifacts.jsonl").open("rb") as stream:
            for line in stream:
                payload = line.rstrip(b"\n")
                key = sha256(payload).hexdigest()
                require(key not in self.data, "duplicate archive entry")
                self.data[key] = payload
        self.failures = []

    def score(self, unit, job, call, temperature):
        status = call["status"]
        if "artifact" in call:
            key = call["artifact"]
            self.used.add(key)
            items = restore(self.data[key], call)
        if status != "complete":
            return status, None
        require("artifact" in call and len(items) == 2, "incomplete artifact")
        # Replay once per distinct assignment and semantic record. Only
        # previously validated timing fields can differ between repetitions.
        identity = (unit["split"], unit["key"], unit["method"], unit["mask"], key)
        if identity not in self.checked:
            try:
                self.checked[identity] = confirm(unit, job, items, self.replay)
            except (ValueError, KeyError, TypeError, Rejected, Unsupported) as exc:
                self.checked[identity] = str(exc)
        fresh = self.checked[identity]
        if isinstance(fresh, str):
            self.failures.append(dict(unit=unit, temperature=temperature, detail=fresh))
            return "incorrect", None
        return "complete", metrics(call, unit["method"], temperature == "cold", items, fresh)

    def read(self, split):
        folder = self.folder / split
        cases, charged, requests = {}, Counter(), {}
        units = list(schedule(split, cases))
        with (folder / "inputs.jsonl").open() as stream:
            same(list(map(decode, stream)), list(cases.items()), "original assignments")
        with (folder / "attempts.jsonl").open() as stream:
            for line, unit in zip(stream, units, strict=True):
                record = decode(line)
                same(record["unit"], unit, "scheduled member")
                key, method, mask = unit["key"], unit["method"], unit["mask"]
                job = cases[key]
                identity = key, method, mask
                if identity not in requests:
                    requests[identity] = fingerprint(encode([job, method, mask]).encode())
                for k, v in requests[identity].items():
                    same(record["request_" + k], v, "request " + k)
                failed = False
                for temperature, call in zip(CALLS, record["calls"], strict=True):
                    charged[method] += accounting(call, ROW - charged[method], failed)
                    failed |= call["status"] != "complete"
                    status, costs = self.score(unit, job, call, temperature)
                    yield unit, temperature, status, costs
        same(charged, self.env[split]["charged_ns"], "row charges")


def distribution(values):
    ordered = sorted(values)
    n = len(ordered)
    return dict(n=n, min=ordered[0], p50=ordered[(n - 1) // 2],
                p95=ordered[(95 * n - 1) // 100], max=ordered[-1])


def eligible(split, family):
    prior = decode((RESERVED / f"review-{split}.json").read_bytes())
    same([prior["revision"], prior["split"], prior["task"]], [FREEZE, split, "review"], "prior")
    cases = [case for case in prior["cases"] if case["family"] == family]
    controls = decode((ROOT / "hybrid_run" / "summary.json").read_bytes())
    for method in (P, L):
        if len(cases) != 2 or not all(c["common"] and c["reference"]["orders"] == 64 and
                                      c["methods"][method]["counts"]["correct_complete"] == 64
                                      for c in cases):
            return False
        evidence = controls["evidence"][method]
        if any(evidence[k] != 11 for k in ("challenge_correct", "control_correct",
                                           "challenge_assigned", "control_assigned")):
            return False
        for group, n in (("controls", 128), ("dispatch", 1024), ("review", 192)):
            if sum(c[method]["complete"] for c in controls["reviews"][group].values()) != n:
                return False
    return True


def paired(results, split):
    samples, rows, counts, masks = defaultdict(list), defaultdict(dict), defaultdict(Counter), {}
    for unit, temperature, status, costs in results.read(split):
        family, method = unit["family"], unit["method"]
        counts[family, method, temperature][status] += 1
        key = unit["key"]
        masks.setdefault(key, {})[unit["state"]] = unit["mask"]
        if temperature == "warmup":
            continue
        index = tuple(unit[k] for k in ("round", "lane", "position", "index", "state"))
        rows[family, temperature][index] = costs["elapsed_ns"] if costs else None
        if unit["lane"] == "cross" and costs:
            samples[family, method, temperature].append(costs)
    output = {}
    for family in REVIEW:
        data = dict(eligible=eligible(split, family), methods={})
        for method in (P, L):
            details = data["methods"][method] = {}
            for t in CALLS:
                detail = dict(all_lanes=counts[family, method, t])
                if t != "warmup":
                    values = samples[family, method, t]
                    detail["cross"] = {k: distribution([v[k] for v in values]) for k in values[0]} if values else {}
                    data[t] = evaluate(split, rows[family, t])
                details[t] = detail
        output[family] = data
    return dict(masks=masks, families=output)


def diagnostic(results):
    cases = {}
    for unit, temperature, status, costs in results.read("public"):
        case = cases.setdefault(unit["key"], {})
        case.setdefault(unit["method"], {})[temperature] = dict(status=status, costs=costs)
    for case in cases.values():
        case["source_confirmed"] = case["minimal-zen"]["cold"]["status"] == "complete"
    return cases


def grade(folder, replay, timer=TIMER):
    results = Results(folder, replay, timer)
    pairs = {s: paired(results, s) for s in SPLITS}
    scale = diagnostic(results)
    require(results.used == results.data.keys(), "orphan artifact")
    decisions = {f: verdict([pairs[s]["families"][f] for s in SPLITS]) for f in REVIEW}
    return dict(timer=timer, comparisons=pairs, decisions=decisions, scale=scale,
                artifacts=len(results.data), checked=len(results.checked), failures=results.failures)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    with replayer(Path(sys.argv[2]).resolve()) as replay:
        # Supply the explicit checkout only for a new independent collection.
        timer = sys.argv[3] if len(sys.argv) == 4 else TIMER
        print(encode(grade(Path(sys.argv[1]), replay, timer)))
