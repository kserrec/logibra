"""Check a complete Term Logibra comparison before calculating any ratios."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import identity

BASELINE_HASH = "6f53dce4cf49454ae63f7c74c446ef8d0e0dde3ad1eaa8bb6d79324ef984fa14"


def require(condition, context):
    if not condition:
        raise ValueError(context)


def unique(fields):
    d = dict(fields)
    require(len(fields) == len(d), "duplicate JSON key")
    return d


def read(path):
    return [json.loads(line, object_pairs_hook=unique) for line in path.read_bytes().splitlines()]


def baseline():
    # Bind the deterministic outcomes to the pre-review recording, even
    # when that recording is itself the file being checked.
    raw = (HERE / "baseline.jsonl").read_bytes()
    require(sha256(raw).hexdigest() == BASELINE_HASH, "changed Step 40.1 reference")
    return [json.loads(line) for line in raw.splitlines()]


def number(x, positive=False):
    return (type(x) in (float, int) and math.isfinite(x) and
            (x > 0 if positive else x >= 0))


def hex_id(value, length=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(length) + "}", value)


def check_load(row):
    load = row["load"]
    require(type(load) is list and len(load) == 3 and all(map(number, load)), "machine load")


def check_environment(header):
    require(type(header.get("platform")) is str and header["platform"] and
            type(header.get("affinity")) is list and header["affinity"] and
            all(type(n) is int and n >= 0 for n in header["affinity"]), "run environment")


def check_builds(builds, revisions, reference):
    require(len(builds) == len(revisions), "build count")
    for i, (actual, rev) in enumerate(zip(builds, revisions)):
        require(set(actual) == set(reference) and actual["commit"] == rev and
                actual["instrumented"] is (i == 2) and actual["locked"] == reference["locked"],
                f"build {i} revision, profile or lock")
        images = actual["executables"]
        require(images.keys() == reference["executables"].keys() and all(map(hex_id, images.values())),
                f"build {i} executable digests")


def check_header(rows, frozen):
    header, builds, checks = rows[:3]
    private = header.get("comparison") == "private-compiler"
    expected = frozen[0]
    legacy = header["sources"] == expected["sources"]
    if legacy:
        require(set(header) == set(expected), "legacy header")
        require(set(builds) == {"builds"}, "legacy build metadata")
    else:
        require(set(header) == set(expected) | {"comparison"} and
                header["comparison"] in ("strict", "private-compiler"), "comparison mode")
        require(set(header["sources"]) == set(expected["sources"]) | {"identity.py", "report.py"}
                and all(map(hex_id, header["sources"].values())), "harness digests")
        require(set(builds) == {"builds", "candidate_compiler"} and
                re.fullmatch("logibra-sha256:[0-9a-f]{64}", builds["candidate_compiler"]),
                "candidate compiler")
        pin = identity.fingerprint(builds["candidate_compiler"])
        require(private == (pin != frozen[2]["controls"]["fingerprint"]), "compiler mode")
    require(header["base"] == expected["base"] and hex_id(header["candidate"], 40)
            and header["flags"] == expected["flags"] and type(header["reverse"]) is bool,
            "revision, flags or order")
    check_environment(header)
    require(all(type(header[k]) is str and header[k] for k in ("cpu", "python")), "host")
    check_builds(builds["builds"], [header["base"], header["candidate"], header["base"]],
                 frozen[1]["builds"][0])
    require(set(checks) == ({"controls", "load", "difference"} if private else {"controls", "load"})
            and json.dumps(checks["controls"]) == json.dumps(frozen[2]["controls"]), "process controls")
    check_load(checks)
    if private:
        diff = checks["difference"]
        require(header["candidate"] != header["base"] and
                set(diff) == {"compiler", "fingerprint", "old_pin"} and
                diff["compiler"] == builds["candidate_compiler"] and diff["fingerprint"] == pin and
                diff["old_pin"] == "different_build", "private identity control")
    return private


def check_stages(stages, context, batch, process_ms=12000):
    for key, stage in stages.items():
        require(set(stage) == {"wall_ms", "cpu_ms", "allocated", "minor_gc", "major_gc"} and
                number(stage["wall_ms"], True) and number(stage["cpu_ms"]) and
                number(stage["allocated"]) and
                all(type(stage[k]) is int and stage[k] >= 0 for k in ("minor_gc", "major_gc")),
                f"{context} {key}")
    # The single-threaded probe times these batches sequentially in one child.
    for metric in ("wall_ms", "cpu_ms"):
        elapsed = batch * sum(s[metric] for s in stages.values())
        require(elapsed <= min(12000, process_ms), f"{context} shorter than timed stages")


def check_sample(row, batch, idx):
    context = f"line {idx} sample"
    require(type(row["pair"]) is int and number(row["process_ms"], True) and
            all(type(row[k]) is int and row[k] > 0 for k in ("peak_kib", "live_words")), context)
    check_stages(row["stages"], context, batch, row["process_ms"])


def check_rows(rows):
    frozen = baseline()
    require(len(rows) == len(frozen) and all(type(r) is dict for r in rows),
            "incomplete or extra records")
    private = check_header(rows, frozen)
    reverse = rows[0]["reverse"]
    # Reference shape fixes row positions. Timings, allocation, collection
    # counts and platform-dependent metadata may vary.
    for i, (row, ref) in enumerate(zip(rows[3:-1], frozen[3:-1]), 4):
        require(set(row) == set(ref) and row["case"] == ref["case"], f"line {i} layout")
        if "pair" in ref:
            side = ref["side"]
            if reverse:
                side = "reference" if side == "candidate" else "candidate"
            require(row["pair"] == ref["pair"] and row["side"] == side and
                    set(row["stages"]) == set(ref["stages"]), f"line {i} order or stages")
            check_sample(row, batch, i)
        elif "profile" in ref:
            for key, value in ref.items():
                if key.endswith("_ms"):
                    require(number(row[key]) and row[key] <= 12000, f"line {i} {key}")
                elif key.endswith("_alloc"):
                    require(type(row[key]) is int and row[key] >= 0, f"line {i} {key}")
                else:
                    require(type(row[key]) is type(value) and row[key] == value, f"line {i} {key}")
            require(row["blank_alloc"] <= row["render_alloc"] <= row["solve_alloc"] and
                    row["closure_alloc"] <= row["solve_alloc"], f"line {i} allocation")
        else:
            require(all(type(row[k]) is type(v) and row[k] == v for k, v in ref.items()),
                    f"line {i} changed {ref['case']} inputs, outcome, work or proof")
            batch = ref["batch"]
    end = rows[-1]
    process_seconds = sum(row["process_ms"] for row in rows if "process_ms" in row) / 1000
    require(set(end) == set(frozen[-1]) and end["completed"] is True and
            number(end["seconds"], True) and process_seconds <= end["seconds"] <= 900,
            "incomplete run or impossible duration")
    check_load(end)
    return private


def paired(pairs, calibration):
    a, b = zip(*pairs)
    ratios = [y/x for x, y in pairs if x]
    return dict(reference=[min(a), median(a), max(a)],
                candidate=[min(b), median(b), max(b)],
                median_ratio=median(ratios) if len(ratios) == 9 else None,
                lower=sum(y < x for x, y in pairs),
                margin=max(.05, sorted(abs(x-1) for x in ratios)[7])
                if calibration and len(ratios) == 9 else None)


def measures(sample):
    for name in ("peak_kib", "live_words", "process_ms"):
        yield name, sample[name]
    for stage, values in sample["stages"].items():
        for key in ("wall_ms", "cpu_ms", "allocated"):
            yield stage + "." + key, values[key]


def summarize(rows):
    try:
        private = check_rows(rows)
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError(f"invalid comparison record: {exc}") from exc
    calibration = not private and rows[0]["base"] == rows[0]["candidate"]
    result = {}
    for outcome in (r for r in rows if "wire_sha256" in r):
        case = outcome["case"]
        group = [r for r in rows if r.get("case") == case]
        a = [dict(measures(r)) for r in group if r.get("side") == "reference"]
        b = [dict(measures(r)) for r in group if r.get("side") == "candidate"]
        metrics = {k: paired([(x[k], y[k]) for x, y in zip(a, b)], calibration) for k in a[0]}
        profiles = [r for r in group if "profile" in r]
        profile = None
        if profiles:
            profile = {key: profiles[0][key] for key in
                       ("rounds", "visits", "parents", "missing", "renders", "text_bytes")}
            for k in ("ms", "alloc"):
                profile["net_render_" + k] = median(p["render_"+k] - p["blank_"+k]
                                                     for p in profiles)
        result[case] = dict(outcome=outcome, metrics=metrics, profile=profile)
        if private:
            result[case]["strict_v1"] = False
            result[case]["difference"] = rows[2]["difference"]
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(read(Path(sys.argv[1]))), indent=2, allow_nan=False))
