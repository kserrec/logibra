"""Validate Step 40.2 raw results and summarize paired private observations."""
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ground
import report
import run
import study
from common import encode, require

METRICS = [stage + "." + field for stage in ("solve", "full")
           for field in ("wall_ms", "cpu_ms", "allocated")]
COUNTS = ("rounds", "visits", "parents", "missing")


def validate(rows, directory):
    frozen = report.baseline()
    header, end = rows[0], rows[-1]
    report.check_environment(header)
    report.check_load(header)
    report.check_load(end)
    require(header["parent"] == ground.PARENT and header["strict_v1"] is False and
            header["flags"] == run.FLAGS, "wrong comparison")
    candidate = header["candidate"]
    data = (encode(dict(run.fixture("path", 8), batch=6)) + "\n").encode()
    require(header["input_sha256"] == run.digest(data), "grouped fixture")
    expected = {r["case"]: r for r in frozen if "wire_sha256" in r}
    reference = frozen[1]["builds"][0]
    builds = header["builds"]
    report.check_builds([builds["reference"], builds["prototype"], header["instrument"]],
                        [run.BASE, candidate, candidate], reference)
    report.check_builds([builds["control"]], [ground.PARENT], reference)
    checks = header["checks"]
    require(report.hex_id(checks["signature"]) and checks["direct"] == "27660 ground comparisons"
            and len(checks["detected"]) == 3 and all("ground differential case " in message
            for message in checks["detected"].values()), "missing negative control")
    require(header["sources"]["bound.ml"] == run.digest((HERE/"bound.ml").read_bytes())
            and header["sources"]["check_bound.ml"] == run.digest((HERE/"check_bound.ml").read_bytes()),
            "different prototype or differential client")
    grids = []
    for index, name in enumerate(("forward", "reverse")):
        records = report.read(directory/name/"raw.jsonl")
        grid = report.summarize(records)
        controls = dict(records[2]["controls"])
        del controls["profile_fingerprint"]
        require(records[0]["candidate"] == candidate and records[0]["reverse"] is bool(index)
                and records[0]["comparison"] == "private-compiler"
                and records[2]["difference"] == header["difference"]
                and encode(controls) == encode(header["controls"]), "grid identity")
        for k in ("affinity", "python", "platform", "cpu"):
            require(records[0][k] == header[k], "host mismatch")
        grids.append(grid)

    outcome = {k: v for k, v in expected["path-8"].items()
               if k not in ("batch", "case", "input_sha256")}
    profiles = [r for r in frozen if "profile" in r]
    samples = rows[1:-1-len(profiles)]
    for i, (actual, item) in enumerate(zip(samples, ground.schedule(), strict=True), 2):
        require(set(actual) == set(item) | {"outcome", "stages", "process_ms", "peak_kib", "live_words"}
                and all(type(actual[k]) is type(v) and actual[k] == v for k, v in item.items()),
                f"line {i} method or order")
        require(encode(actual["outcome"]) == encode(outcome) and
                set(actual["stages"]) == {"compile", "solve", "check", "export", "replay", "full"},
                f"line {i} work, proof or stages")
        report.check_sample(actual, item["batch"], i)
    for actual, ref in zip(rows[-1-len(profiles):-1], profiles, strict=True):
        require(set(actual) == set(ref) | {"wire_sha256"} and
                actual["wire_sha256"] == expected[ref["case"]]["wire_sha256"] and
                all(type(actual[k]) is type(ref[k]) and actual[k] == ref[k]
                    for k in ("case", "profile", *COUNTS)), "changed profile")
        for k in actual:
            if k.endswith("_ms"):
                require(report.number(actual[k]) and actual[k] <= 12000, "profile timing")
            elif k.endswith("_alloc") or k in ("renders", "text_bytes"):
                require(type(actual[k]) is int and actual[k] >= 0, "profile count")
    elapsed = sum(r["process_ms"] for r in samples)
    require(end["completed"] is True and report.number(end["seconds"], True) and
            elapsed <= 1000*end["seconds"] <= 900000, "incomplete grouped recording")
    return grids, samples, rows[-1-len(profiles):-1]


def pairs(samples, name, metric):
    blocks = {}
    for row in samples:
        if row["comparison"] == name:
            key = row["series"], row["pair"], row["side"]
            blocks.setdefault(key, []).append(dict(report.measures(row))[metric])
    return [[[mean(blocks[s, i, side]) for side in (0, 1)] for i in range(9)] for s in (0, 1)]


def decision(controls, comparisons):
    band = study.calibration(controls)
    margin = band["margin"]
    series = [report.paired(values, False) for values in comparisons]
    if margin is None or any(r["median_ratio"] is None for r in series):
        result = "inconclusive"
    elif any(r["median_ratio"] > 1 + margin for r in series):
        result = "investigate"
    elif all(r["median_ratio"] < 1 - margin and r["lower"] >= 8 for r in series):
        result = "gain"
    else:
        result = "no confirmed gain"
    return dict(control=band, series=series, decision=result)


def summarize(directory):
    rows = report.read(directory/"path.jsonl")
    grids, samples, profiles = validate(rows, directory)
    block = {k: decision(pairs(samples, "control", k), pairs(samples, "prototype", k))
             for k in METRICS}
    grid = {}
    alerts = []
    for case, entry in grids[0].items():
        metrics = {k: [series[case]["metrics"][k]["median_ratio"] for series in grids]
                   for k in entry["metrics"]}
        for k, ratios in metrics.items():
            if k.endswith(".allocated") or k in ("peak_kib", "live_words"):
                if any(r is None or r > 1.05 for r in ratios):
                    alerts.append([case, k, ratios])
        grid[case] = dict(outcome=entry["outcome"], ratios=metrics,
                          reference_profile=entry["profile"],
                          candidate_renders=[r["renders"] for r in profiles if r["case"] == case])
    return dict(strict_v1=False, difference=rows[0]["difference"], path8=block,
                grid=grid, allocation_or_memory_alerts=alerts)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, allow_nan=False))
