"""Check the saved Term Logibra rollout trials. No host-speed assertion."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rollout as trial
from rollout import encode, require, run
import short_report as prior

ARCHIVE = HERE/"rollout"
MODES = ("packages","clean","builds","applications","tests","grid","search")
SEAL = "5609667fe7a8abb3981c24610bebdf8b962bdc29183e5af51f15dacb53574cc9"


def seal(folder):
    return run.digest(encode([(m,run.digest((folder/(m+".jsonl")).read_bytes())) for m in MODES]).encode())


def read(folder, mode):
    head, *rows, end = run.report.read(folder/(mode+".jsonl"))
    require(set(head) == {"mode","base","candidate","protocol","platform","python"}
            and head["mode"] == mode and head["base"] == trial.BASE and head["candidate"] == trial.CANDIDATE
            and head["protocol"] == run.digest((HERE/trial.PROTOCOL).read_bytes())
            and all(type(head[k]) is str and head[k].strip() for k in ("python","platform")),
            "study header")
    run.report.check_load(end)
    require(end.get("completed") is True and run.report.number(end["seconds"], True), "unfinished")
    return head, rows, end["seconds"]


def controls(data):
    first, second, consumer, guard, host = data["packages"]
    lock = run.report.baseline()[1]["builds"][0]["locked"]
    manifest = first["manifest"]
    require(first["side"] == "candidate" and second == dict(first,side="second")
            and first["revision"] == manifest["commit"] == trial.CANDIDATE
            and manifest["locked_build_packages"] == lock and run.report.hex_id(first["archive"])
            and set(first["programs"]) == set(run.build.PROGRAMS)
            and all(map(run.report.hex_id,first["programs"].values())), "distribution builds")
    saved = json.loads((HERE/"adoption/installed.json").read_bytes())
    require(consumer["consumer"] == saved["consumer"] and consumer["source"] == saved["source"]
            and set(consumer["commands"]) == set(saved["commands"])
            and all(map(run.report.hex_id,consumer["commands"].values())), "consumer")
    expected = json.loads((HERE/"adoption/controls.json").read_bytes())
    require(guard == dict(pin=saved["pin"], bytes=41322, proof=expected["projects"][0]["proof"],
            rejected=["different_build","different_request"], executable=first["programs"]["bin/tfl"]),
            "packaged replay")
    clean, = data["clean"]
    require(clean["image"] == trial.install.IMAGE, "offline image")
    for row, mode in ((host, "comparisons"),(clean, "clean")):
        require(row["mode"] == mode and row["side"] == "candidate" and row["archive"] == first["archive"]
                and row["records"] == [96,52] and row["comparisons"] is (mode == "comparisons")
                and run.report.hex_id(row["output"])
                and row["result"] == "Install, tutorial, project, replay and uninstall passed.", "installation")
    a,c,checks = data["builds"]
    require(checks == dict(processes=expected["processes"][1]), "compiler approvals")
    saved = json.loads((HERE/"adoption/builds.json").read_bytes())
    images = {run.PROBE,run.CLI,run.ENGINE,trial.review.native.CELLS,trial.review.native.builds.NATIVE,
              trial.review.history.CLIENT,trial.review.recent.editor.builds.LSP}
    for row, rev, name in ((a,trial.BASE,"base"),(c,trial.CANDIDATE,"both")):
        tests = {"short/client.exe"}
        if name == "both":
            tests.update("test/"+t+".exe" for t in trial.short.clock.TESTS)
        require(row["revision"] == rev and row["locked"] == lock and set(row["binaries"]) == images
                and set(row["tests"]) == tests
                and all(map(run.report.hex_id,[*row["tests"].values(),*row["binaries"].values()]))
                and row["tests"]["short/client.exe"] == saved[name]["executable"], "client builds")
    require(a["binaries"][run.PROBE] != c["binaries"][run.PROBE], "release roles")
    reference = trial.reference()
    require(len(data["applications"]) == len(reference) == 800, "application coverage")
    for i,(row,item) in enumerate(zip(data["applications"],reference,strict=True)):
        require(type(row["index"]) is int and row == dict(index=i,result=run.digest(
                encode(trial.logical(item)).encode())), "application result")
    return dict(package=first["archive"], clients=sum("tool" in r for r in reference),
                outcomes=Counter(r["output"]["status"] for r in reference if r.get("stage") == "cell"),
                histories=sum("previous" in r or r.get("stage") == "history" for r in reference))


def safety(rows):
    require(len(rows) == 6, "test runs")
    failures = []
    for i,(row,name) in enumerate(zip(rows,trial.short.clock.TESTS*3,strict=True)):
        lines = row["output"]
        require(set(row) == {"test","exit","seconds","output"} and row["test"] == name
                and type(row["exit"]) is int and run.report.number(row["seconds"],True)
                and row["seconds"] <= 180 and lines, "test launch")
        if row["exit"] != 0:
            failures.append(i)
            continue
        require(not any("✗" in s or "Failure(" in s for s in lines), "contradictory success")
        if name == "test_safe":
            require("safe contract: 16 passed, 0 failed" in lines and "success (ran 6 tests)" in lines
                    and lines[-1].startswith("adversarial inputs: 102000,"), "safety groups")
        else:
            require("resource_limits: 8 passed, 0 failed" in lines, "resource groups")
    return failures


def search_case(row, worker):
    args = row["args"]
    require(set(row) == {"reverse","group","side","condition","worker","args","wall","peak_kib","before","after"}
            and (row["worker"] is None or type(row["worker"]) is int) and row["worker"] == worker,
            "contention")
    prior.sensors(row["before"],row["after"])
    require(len(args) == 4 and all(set(a) == {"cpu","allocated","refusal"} and a["refusal"] is True
            and run.report.number(a["cpu"],True) and type(a["allocated"]) is int and a["allocated"] > 0
            for a in args), "refusal")
    require(run.report.number(row["wall"],True) and sum(a["cpu"] for a in args) <= row["wall"] <= 30,
            "quartet duration")
    return row["wall"]


def grid_case(row, name, expected):
    stage = "solve" if expected["status"] == "resource_limit" else "full"
    fields = {"compile","solve"}
    if stage == "full":
        fields.update(["check","export","replay","full"])
    batch = {"path-2":32, "path-4":4}.get(name,1)
    require(set(row) == {"reverse","group","side","case","batch","answer","stages","process_ms",
                         "live_words","peak_kib"} and row["case"] == name and row["answer"] == expected
            and type(row["batch"]) is int and row["batch"] == batch and set(row["stages"]) == fields
            and type(row["live_words"]) is int and row["live_words"] > 0
            and run.report.number(row["process_ms"], True) and row["process_ms"] <= 12000,
            "grid outcome")
    run.report.check_stages(row["stages"],name,batch,row["process_ms"])
    require(all(row["stages"][stage][k] > 0 for k in ("cpu_ms","allocated")), "empty measurement")
    return row["process_ms"]/1000


def summarize(rows, expected):
    stage = "solve" if expected["status"] == "resource_limit" else "full"
    result = dict(stage=stage, status=expected["status"])
    for field in ("cpu_ms","allocated"):
        result[field] = prior.metric(rows, lambda row:row["stages"][stage][field])
    for field in ("process_ms","peak_kib"):
        result[field] = prior.metric(rows, lambda row:row[field])
    return result


def series(rows, location, search, duration):
    workers = dict(ambient=None, logical=location["cpu"], sibling=location["sibling"])
    grid = json.loads((HERE/"adoption/controls.json").read_bytes())["grid"]
    cases = [None] if search else [f"{kind}-{n}" for kind,n in run.GRID]
    require(len(rows) == 2*(1 + (81 if search else 216)), "complete series")
    result = {}
    ends = 0
    entries = iter(rows)
    for reverse in (False, True):
        times = {}
        elapsed = 0
        for name in cases:
            for group, condition, side in trial.schedule(reverse, search):
                row = next(entries)
                require(type(row["group"]) is int and row["group"] == group and row["side"] == side
                        and row["reverse"] is reverse and type(row["peak_kib"]) is int
                        and 0 < row["peak_kib"] <= 768*1024, "launch order or memory")
                if search:
                    require(row["condition"] == condition, "search condition")
                    elapsed += search_case(row, workers[condition])
                else:
                    elapsed += grid_case(row, name, grid[name])
                times.setdefault(name or condition, []).append(row)
        end = next(entries)
        require(set(end) == {"finished","seconds"} and end["finished"] is reverse
                and run.report.number(end["seconds"], True) and elapsed <= end["seconds"] <= 900,
                "order duration")
        ends += end["seconds"]
        result["reverse" if reverse else "forward"] = {
            k:prior.summarize(v) if search else summarize(v,grid[k]) for k,v in times.items()}
    require(ends <= duration, "study duration")
    return result


def compare(folder):
    if folder.resolve() == ARCHIVE.resolve():
        require(seal(folder) == SEAL, "changed rollout recording")
    data, duration = {}, {}
    for name in MODES:
        _,data[name],duration[name] = read(folder,name)
    result = dict(controls=controls(data), failed_tests=safety(data["tests"]))
    location = data["grid"][0]
    p = location["placement"]
    require(data["search"][0] == location and set(location) == {"cpu","sibling","placement","model","builds"}
            and location["builds"] == run.digest((folder/"builds.jsonl").read_bytes())
            and type(location["model"]) is str and location["model"].strip()
            and all(type(i) is int and i >= 0 for i in [*p["allowed"],p["selected"],location["cpu"],location["sibling"]])
            and location["cpu"] == p["selected"] != location["sibling"] and location["sibling"] in p["allowed"],
            "timing placement")
    prior.final.placement(p,p["allowed"])
    for name in ("grid","search"):
        result[name] = series(data[name][1:],location,name=="search",duration[name])
    return result


if __name__ == "__main__":
    print(encode(compare(Path(sys.argv[1]) if len(sys.argv) > 1 else ARCHIVE)))
