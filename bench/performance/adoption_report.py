"""Read Step 44.4c recordings without compiling or retiming anything."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adoption as trial
from adoption import encode, require, run
import phase43_gates as gates
import short_report as prior

ARCHIVE = HERE/"adoption"
FILES = ("builds.json", "controls.json", "rules.jsonl", "installed.json", "samples.jsonl", "gates.json")
SEAL = "ed3230c3d2989532b3a8933bb675e2c8aa3431c5a671caf22ac02624951b0c40"


def seal(folder):
    return run.digest(encode([[f, run.digest((folder/f).read_bytes())] for f in FILES]).encode())


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=run.report.unique)


def controls(folder):
    # Executable digests can depend on the build path. Keep
    # the compiler identities, interfaces and byte comparisons fixed.
    builds = load(folder/"builds.json")
    original = load(ARCHIVE/"builds.json")
    require(set(builds) == set(trial.SIDES), "builds")
    binaries = ("executable", "probe", "observer")
    known = {row[key] for row in original.values() for key in binaries}
    for side in trial.SIDES:
        row = builds[side]
        for key in binaries:
            require(run.report.hex_id(row[key]) and
                    (row[key] not in known or row[key] == original[side][key]), "binary digest")
            original[side][key] = row[key]
        require(row == original[side] and row["pin"] == run.identity.fingerprint(row["stamp"]),
                "compiler, trace or interfaces")
    for key in binaries:
        # The short search client doesn't link Support or Compiler_id.
        values = [builds[side][key] for side in trial.SIDES]
        require(len(set(values)) == (2 if key == "executable" else 3)
                and values[0] != values[1] and values[0] != values[2], "build roles")
    client = load(folder/"installed.json")
    frozen = load(ARCHIVE/"installed.json")
    require(client == dict(frozen, commands=client["commands"]) and client["pin"] == builds["both"]["pin"]
            and set(client["commands"]) == set(frozen["commands"])
            and all(map(run.report.hex_id, client["commands"].values())), "installed client")
    for f in ("rules.jsonl", "controls.json"):
        require((folder/f).read_bytes() == (ARCHIVE/f).read_bytes(), "different controls " + f)
    grid = load(folder/"controls.json")["grid"]
    expected = {r["case"]:{k:v for k,v in r.items() if k not in ("case","input_sha256","batch")}
                for r in run.report.baseline() if "case" in r and "work" in r}
    require(grid == expected, "historical outcomes")
    return builds, grid["path-8"]


def comparison(values, left, right):
    def changes(a, b):
        return [Fraction(str(y)) / Fraction(str(x)) - 1
                for x,y in zip(values[a], values[b], strict=True)]
    noise = sorted(map(abs, changes("base", "repeat")))
    margin = max(Fraction(1,20), noise[7])
    ratios = changes(left, right)
    change = median(ratios)
    wins = sum(r < 0 for r in ratios)
    return dict(change=float(change), margin=float(margin), wins=wins,
                gain=change < -margin and wins >= 8, adverse=change > margin)


def summarize(rows):
    def metric(get, pipeline=False):
        values = {key:[get(r) for r in rows if r["role"] == key] for key in trial.ORDER}
        require(all(len(v) == 9 and min(v) > 0 for v in values.values()), "paired observations")
        result = dict(ranges={key:prior.bounds(v) for key,v in values.items()},
                      writer=comparison(values, "base", "writer"), both=comparison(values, "base", "both"))
        if pipeline:
            result["grounding"] = comparison(values, "writer", "both")
        return result
    search = {f"{field}{i+1}":metric(lambda r:r["search"]["args"][i][field])
              for i in range(4) for field in ("cpu","allocated")}
    for field in ("wall","peak_kib"):
        search[field] = metric(lambda r:r["search"][field])
    pipeline = {field:metric(lambda r:r["path"]["stages"]["full"][field], True)
                for field in ("cpu_ms","allocated")}
    overruns = {role:sum(a["cpu"] >= 1 for r in rows if r["role"] == role for a in r["search"]["args"])
                for role in trial.ORDER}
    return dict(search=search, pipeline=pipeline, overruns=overruns,
                telemetry=prior.telemetry([r["search"] for r in rows]))


def costs(search, path, expected):
    require(set(search) == {"args","wall","peak_kib","before","after"}, "search fields")
    prior.sensors(search["before"], search["after"])
    args = search["args"]
    positive = lambda x:run.report.number(x, True)
    require(len(args) == 4 and all(set(a) == {"cpu","refusal","allocated"} and a["refusal"] is True
            and positive(a["cpu"]) and type(a["allocated"]) is int and a["allocated"] > 0 for a in args),
            "fixed refusals")
    require(positive(search["wall"]) and sum(a["cpu"] for a in args) <= search["wall"] <= 30,
            "quartet duration")
    for row in (search, path):
        require(type(row["peak_kib"]) is int and 0 < row["peak_kib"] <= 768 * 1024, "memory")
    require(set(path) == {"process_ms","answer","stages","peak_kib","live_words"}
            and path["answer"] == expected and type(path["live_words"]) is int and path["live_words"] > 0
            and positive(path["process_ms"]) and path["process_ms"] <= 12000
            and set(path["stages"]) == {"compile","solve","check","export","replay","full"}, "path sample")
    run.report.check_stages(path["stages"], "path-8", trial.BATCH, path["process_ms"])
    return search["wall"] + path["process_ms"]/1000


def series(rows, builds, expected):
    head, *rest = rows
    require(len(rest) == 74 and set(head) == {"parent","protocol","platform","cpu","python","locked",
            "builds","placement","batch"} and head["builds"] == builds and head["batch"] == trial.BATCH
            and head["parent"] == trial.PARENT and head["protocol"] == run.digest((HERE/trial.PROTOCOL).read_bytes())
            and all(type(head[k]) is str and head[k].strip() for k in ("platform","cpu","python"))
            and head["locked"] == run.report.baseline()[1]["builds"][0]["locked"], "experiment")
    p = head["placement"]
    require(set(p) == {"allowed","selected","ticks"}
            and all(type(i) is int and i >= 0 for i in [*p["allowed"],p["selected"]]), "CPU IDs")
    prior.final.placement(p, p["allowed"])
    entries = iter(rest)
    result = {}
    for reverse in (False, True):
        batch = []
        elapsed = 0
        for group, role in trial.schedule(reverse):
            row = next(entries)
            require(set(row) == {"role","group","reverse","search","path"} and row["reverse"] is reverse
                    and type(row["group"]) is int and row["group"] == group and row["role"] == role,
                    "measurement order")
            elapsed += costs(row["search"], row["path"], expected)
            batch.append(row)
        end = next(entries)
        require(set(end) == {"finished","seconds"} and end["finished"] is reverse
                and run.report.number(end["seconds"], True) and elapsed <= end["seconds"] <= 900, "elapsed")
        result["reverse" if reverse else "forward"] = summarize(batch)
    return result


def gate_results(data):
    # The original suite's test_differential output hit Dune's display
    # limit. Count its separate replay only for that missing summary.
    checks = data["checks"]
    require(data["parent"] == trial.PARENT and data["protocol"] == run.digest((HERE/trial.PROTOCOL).read_bytes())
            and data["oracle_seed"] == 20260704 and data["differential_seed"] == 431143
            and set(checks) == {*gates.COMMANDS, "standing"}, "gate settings")
    saved = gates.reference()["checks"]
    suite = checks["runtest"]["output"]
    seed = "205133555"
    standing = checks["standing"]["output"]
    tag = "random seed: " + seed
    require(tag in suite and standing[0] == tag and "...TRUNCATED BY DUNE..." in suite
            and "success (ran 18 tests)" in standing
            and sum(int(s.split()[1]) for s in standing if s.startswith("[✓]")) == 88200,
            "standing comparison replay")
    def groups(lines):
        return [s.split(" differential: ")[1] for s in lines if s.startswith("[✓]")]
    require(groups(standing) == groups(saved["differential"]["output"]), "standing groups")
    commands = dict(gates.COMMANDS, standing=[gates.COMMANDS["differential"][0], "-seed", seed])
    for name, command in commands.items():
        r = checks[name]
        require(r["command"] == command and type(r["exit"]) is int and r["exit"] == 0
                and type(r["seconds"]) is int and 0 < r["seconds"] <= gates.CAPS.get(name, 3600)
                and run.report.hex_id(r["sha256"]) and all("[✗]" not in s for s in r["output"]), name)
    def summaries(lines):
        return Counter(s for s in lines if "passed" in s or s.startswith("success (ran"))
    expected = summaries(saved["runtest"]["output"])
    for name, before, after in [("infer unit tests",25,27), ("support rules",7,8)]:
        expected[f"{name}: {before} passed, 0 failed"] -= 1
        expected[f"{name}: {after} passed, 0 failed"] += 1
    require(summaries(suite+standing) == expected, "suite summary counts")
    for name in ("oracle", "differential"):
        gates.seeded_output(name, checks[name], saved[name]["output"])
    return dict(seconds={n:r["seconds"] for n,r in checks.items()}, summaries=sum("passed" in s for s in suite),
                generated=sum(int(s.split()[1]) for s in checks["differential"]["output"] if s.startswith("[✓]")))


def compare(folder):
    require(seal(ARCHIVE) == SEAL, "changed archive")
    builds, expected = controls(folder)
    rows = run.report.read(folder/"samples.jsonl")
    if rows and rows[0] == load_header():
        require((folder/"samples.jsonl").read_bytes() == (ARCHIVE/"samples.jsonl").read_bytes(),
                "changed archived measurements")
    result = series(rows, builds, expected)
    if folder.resolve() == ARCHIVE.resolve():
        result["gates"] = gate_results(load(folder/"gates.json"))
    return result


def load_header():
    with (ARCHIVE/"samples.jsonl").open() as source:
        return json.loads(next(source))


if __name__ == "__main__":
    print(encode(compare(Path(sys.argv[1]) if len(sys.argv) > 1 else ARCHIVE)))
