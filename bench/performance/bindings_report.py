"""Offline checks and summaries of the Step 40.4 recordings."""
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings as b
import ground
import ground_report as paired
import report
import rule_oracle as oracle
import run
from common import encode, require

WIDTHS = [1, 2, 3, 4, 6, 8, 12, 16]
ARITIES = [1, 2, 4, 6, 8]
REVISIONS = dict(reference=run.BASE, slots="e03bae2fe21724c9f80d74712f6644e07113f101",
                 bound="4b678e7233aafc562c02149058b96c4e71947d3d",
                 combined="7b716f1c566c5c78cf99b8095e7e06ddd7a26255")
STAMPS = dict(slots="782e65c6df76c9b08589f93059ddf19a37c90b8d89716d43a2d08e2a5277c5ab",
              bound="59d34680a84654b17c1cb1cea47071d720aeb27b3c509ed4aa3cce7286560474",
              combined="7fb9fdcb1b0e0cf26d2da28d4b4495644d5d919a48d8c79fb6935722ec425ffb")


def check_header(directory, header, baseline):
    report.check_environment(header)
    report.check_load(header)
    require(header["strict_v1"] is False and header["flags"] == run.FLAGS
            and header["parent"] == b.PARENT, "private comparison")
    require(header["sources"] == {s: run.digest((HERE/s).read_bytes()) for s in b.SOURCES},
            "changed experiment inputs")
    builds = header["builds"]
    require(set(builds) == set(REVISIONS) | {"control"}, "missing build")
    for name, entry in builds.items():
        rev = REVISIONS["bound" if name == "control" else name]
        report.check_builds([entry["build"]], [rev], baseline[1]["builds"][0])
        require(report.hex_id(entry["observer"]), "observer")
    controls = header["controls"]
    stamp = "logibra-sha256:"+STAMPS["bound"]
    require(controls["bound"] == dict(old_pin="different_build", compiler=stamp,
                                       fingerprint=run.identity.fingerprint(stamp)), "bound identity")
    require(report.hex_id(controls["signature"]) and
            set(controls["clients"]) == {"reference", "combined", "slots"}, "client set")
    for client in controls["clients"].values():
        require(report.hex_id(client["executable"]) and
                client["tests"] == dict(checks=4427, refusals=4388, overflow=2), "direct controls")
    for edit, case in zip(controls["negative"], ("reverse", "catalog", "fixed"), strict=True):
        require(edit["restored"] is True and "different "+case+" at " in edit["mismatch"],
                "missing deliberate failure")
    for name in ("slots", "combined"):
        records = report.read(directory/(name+".jsonl"))
        side = records[0]
        for key in ("cpu", "affinity", "platform", "python"):
            require(side[key] == header[key], key)
        require(side["candidate_compiler"] == "logibra-sha256:"+STAMPS[name] and
                side["builds"] == [builds[k]["build"] for k in ("reference", name)] and
                side["observers"] == [builds[k]["observer"] for k in ("reference", name)],
                "unrelated rule recording")
        require(oracle.summarize(records)["strict_v1"] is False, "comparison mode")


def counts(profiles, baseline, expected):
    cases = [r for r in baseline if "profile" in r]
    summary = {}
    for row, (name, ref) in zip(profiles, ((n, p) for n in ("bound", "combined") for p in cases),
                                strict=True):
        case = ref["case"]
        kind, width = case.split("-")
        n = int(width)
        facts = len(run.fixture(kind, n)["source"].splitlines()) - 1
        prepared = name == "combined" and n >= 4
        applications = expected[case]["steps"]-facts-n
        target = dict(build=name, case=case, trial=ref["profile"], visits=ref["visits"],
                      calls=ref["renders"]-n*n, lists=applications if prepared else ref["visits"],
                      plans=2 if prepared else 0, wire_sha256=expected[case]["wire_sha256"])
        require(encode(row) == encode(target), "profile "+case)
        summary.setdefault(case, {})[name] = {k: row[k] for k in ("visits", "calls", "lists", "plans")}
    return summary


def batch(row, n):
    fields = ("cpu_ns", "wall_ns", "allocated")
    require(set(row) == set(fields) | {"calls"} and type(row["calls"]) is int and row["calls"] == n
            and all(report.number(row[k], True) for k in fields)
            and max(row["wall_ns"], row["cpu_ns"])*n <= 12e9, "micro batch")


def check_child(batches):
    # The client times its batches sequentially within one invocation.
    for metric in ("wall_ns", "cpu_ns"):
        require(sum(x[metric]*x["calls"] for x in batches) <= 12e9, "micro child limit")


def sweep(rows):
    order = [(r, d, w) for r in range(3) for d in ("forward", "reverse")
             for w in (WIDTHS if d == "forward" else WIDTHS[::-1])]
    groups = {w: [] for w in WIDTHS}
    for row, (repeat, direction, width) in zip(rows[:len(order)], order, strict=True):
        # Two absent class lookups, one disabled head. Account for u10 and up.
        work = 192*width**2 + 16*width*sum(65+len(f"u{i}") for i in range(width))
        require((row["repeat"], row["order"], row["width"], row["visits"], row["work"]) ==
                (repeat, direction, width, width**2, work), "micro order or cost")
        for k in ("old", "slots"):
            batch(row[k], max(32, 16384//width**2))
        batch(row["prepare"], 16384)
        require(row["slots"]["allocated"] >= row["prepare"]["allocated"],
                "complete pass omitted preparation")
        groups[width].append(row)
    for start in range(0, len(order), len(WIDTHS)):
        check_child([r[k] for r in rows[start:start+len(WIDTHS)] for k in ("old", "slots", "prepare")])
    sizes = rows[len(order):]
    for row, arity in zip(sizes, ARITIES, strict=True):
        require(row["arity"] == arity and row["product"] == 64**arity, "large product")
        batch(row["prepare"], 16384)
    check_child([row["prepare"] for row in sizes])
    for row in rows:
        require(type(row["plan_bytes"]) is int and 0 < row["plan_bytes"] < row["prepare"]["allocated"],
                "invalid reachable size")
    metrics = ("wall_ns", "cpu_ns", "allocated")
    summary = {}
    for width, group in groups.items():
        require(len({r["plan_bytes"] for r in group}) == 1, "plan size drift")
        summary[width**2] = dict(plan_bytes=group[0]["plan_bytes"],
                                 **{k: {m: median(r[k][m] for r in group) for m in metrics}
                                    for k in ("old", "slots", "prepare")})
    # First tested size from which every larger tested size also wins.
    crossings = {}
    for metric in metrics:
        losses = [n for n, item in summary.items() if item["slots"][metric] >= item["old"][metric]]
        crossings[metric] = next((n for n in summary if n > max(losses, default=0)), None)
    return dict(crossings=crossings, per_pass=summary, arity=sizes)

def check_sample(row, schedule, outcome):
    extra = {"outcome", "stages", "process_ms", "peak_kib", "live_words"}
    require(set(row) == set(schedule) | extra and
            all(type(row[k]) is type(v) and row[k] == v for k, v in schedule.items()), "sample order")
    require(encode(row["outcome"]) == encode(outcome), "changed outcome")
    stages = {"compile", "solve"}
    if outcome["wire_sha256"] is not None:
        stages.update(("check", "export", "replay", "full"))
    require(set(row["stages"]) == stages and row["peak_kib"] <= 768*1024, "stage or memory")
    report.check_sample(row, schedule["batch"], schedule["case"])


def grid(rows, expected):
    groups = {}
    for row, (kind, n, trial, name, batch_size) in zip(rows, b.grid_order(), strict=True):
        case = f"{kind}-{n}"
        check_sample(row, dict(case=case, pair=trial, build=name, batch=batch_size), expected[case])
        groups.setdefault(case, {}).setdefault(name, []).append(dict(report.measures(row)))
    alerts = []
    medians = {}
    for case, variants in groups.items():
        data = {k: {metric: median(r[metric] for r in v) for metric in v[0]}
                for k, v in variants.items()}
        medians[case] = data
        for old, new in (("reference", "slots"), ("bound", "combined")):
            for k, value in data[old].items():
                if k.endswith(".allocated") or k in ("peak_kib", "live_words"):
                    if data[new][k] > 1.05*value:
                        alerts.append([case, new, k, value, data[new][k]])
    return medians, alerts


def validate(directory, rows):
    require(len(rows) > 2 and rows[-1].get("completed") is True, "incomplete comparison")
    header, end = rows[0], rows[-1]
    report.check_load(end)
    baseline = report.baseline()
    check_header(directory, header, baseline)
    expected = {r["case"]: {k: v for k, v in r.items()
                            if k not in ("case", "batch", "input_sha256")}
                for r in baseline if "wire_sha256" in r}
    profiles = counts(header["profiles"], baseline, expected)
    i = 1+6*len(WIDTHS)+len(ARITIES)
    j = i+len(list(b.grid_order()))
    micro = sweep(rows[1:i])
    cases, alerts = grid(rows[i:j], expected)
    samples = rows[j:-1]
    for row, item in zip(samples, ground.schedule(), strict=True):
        check_sample(row, item, expected["path-8"])
    elapsed = sum(r["process_ms"] for r in rows[i:-1])
    require(report.number(end["seconds"], True) and elapsed <= end["seconds"]*1000 <= 900000,
            "impossible duration")
    block = {m: paired.decision(paired.pairs(samples, "control", m),
                                paired.pairs(samples, "prototype", m)) for m in paired.METRICS}
    return dict(strict_v1=False, path8=block, preparation=micro, profiles=profiles,
                grid=cases, allocation_or_memory_alerts=alerts)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    print(json.dumps(validate(directory, report.read(directory/"samples.jsonl")), indent=2))
