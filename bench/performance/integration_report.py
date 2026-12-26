"""Read Phase 44.3 without alternative tools, compilation or timed assertions."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integration_builds as builds
import integration_native as native
import integration_compare as compare
import integration_stress as stress
import history_report as previous
from integration_builds import HERE, SIDES, run, history, encode, require, json
from integration_native import cases
from report import read, number, hex_id, check_load

ARCHIVE = "82f421fe90505d89e56411924acf62077a3ee156f61bb6a65b3b670518b133d8"
FILES = ("builds.json","recorded.json","alternatives.json","live.jsonl","histories.jsonl",
         "native.jsonl","stress.jsonl","repeat.jsonl",
         *(s+"/"+k+".json" for s in SIDES for k in compare.ALL),
         *("reviewed/"+k+".json" for k in compare.EXTRA),
         *("limited-"+s+"/runs.jsonl" for s in (*SIDES,"extended")),
         *("limited-"+s+"/"+k+".json" for s in SIDES for k in compare.ORIGINAL),
         *("limited-extended/"+k+".json" for k in compare.EXTRA[:4]))


def digest(path):
    return run.digest(path.read_bytes())


def manifest(directory, archived):
    files = (*FILES, "initial.jsonl","short.jsonl") if archived else FILES
    return run.digest(encode({k:digest(directory/k) for k in files}).encode())


def identity(directory):
    meta = history.decode((directory/"builds.json").read_bytes())
    check_load(meta)
    run.report.check_environment(meta)
    reference = run.report.baseline()
    baseline = reference[2]["controls"]
    require(meta["protocol"] == digest(HERE/"integration-protocol.md") and
            meta["controls"] == {k:v for k,v in baseline.items() if k != "profile_fingerprint"},
            "reference controls")
    checks = history.decode((directory/"recorded.json").read_bytes())
    tests = checks["original"]["tests"]
    for side,rev in zip(SIDES,builds.REVS):
        build = meta["builds"][side]
        require(build["commit"] == rev and build["instrumented"] is False and
                build["locked"] == reference[1]["builds"][0]["locked"] and
                set(build["executables"]) == {run.CLI,run.ENGINE,run.PROBE} and
                set(build["images"]) == set(builds.BINS) and
                all(hex_id(v) for v in build["images"].values()) and
                all(build["images"][k] == v for k,v in build["executables"].items()), "build")
        require(checks[side]["tests"] == tests and set(tests) == set(builds.TESTS) and
                all("passed" in t for t in tests.values()), "recorded checks")
    return dict(controls=meta["controls"],tests=tests)


def complete(rows):
    last = rows[-1]
    check_load(last)
    require(last.get("completed") is True and number(last["seconds"],True), "unfinished study")
    return last["seconds"]


def metrics(row):
    require(all(number(row[k],True) for k in ("wall_ms","allocated","live_words"))
            and number(row["cpu_ms"]), "invalid metric")


def database(rows):
    result = {s:{} for s in SIDES}
    records = rows[0]["records"]
    require(hex_id(records), "record digest")
    paired = defaultdict(list)
    fingerprints = {}
    for row,(side,direct) in zip(rows[:4], ((s,d) for s in SIDES for d in (False,True)),strict=True):
        require(row["stage"] == "database" and row["side"] == side and row["direct"] is direct
                and row["plan"] == cases.plan(direct) and row["records"] == records, "plan or bytes")
        for obs,(name,expected) in zip(row["rows"],cases.DATABASE.items(),strict=True):
            metrics(obs)
            require(obs["name"] == name and (obs["status"],obs["work"],obs["bytes"]) == expected[1:]
                    and hex_id(obs["digest"]) and
                    fingerprints.setdefault(name,obs["digest"]) == obs["digest"], "database reply")
    order = ((i,s,d) for i in range(7) for s in SIDES[::1 if i%2==0 else -1]
             for d in ((True,False) if i%2 else (False,True)))
    for row,(i,side,direct) in zip(rows[4:],order,strict=True):
        require(row["stage"] == "paired" and row["pair"] == i and row["direct"] is direct
                and row["side"] == side and native.table(row["raw"]) == row["times"] and
                all(number(t,True) for t in row["times"].values()), "incomplete database pair")
        for k,t in row["times"].items():
            paired[side,k,direct].append(t)
    for side in SIDES:
        for k in cases.DATABASE:
            indexed,direct = (paired[side,k,d] for d in (False,True))
            ratios = [a/b for a,b in zip(indexed,direct)]
            result[side][k] = dict(indexed_ms=previous.distribution(indexed),
                                   direct_ms=previous.distribution(direct),
                                   indexed_over_direct=median(ratios), lower=sum(r<1 for r in ratios))
    return result


def cells(rows):
    ref = native.project_trial.replay.anchors()
    anchors = {r["case"]:r["wire_sha256"] for r in read(HERE/"signed.jsonl") if "boundaries" in r}
    anchors.update({f"{k}-{n}":ref[f"{k}-{n}"]["wire_sha256"] for k,n in run.GRID})
    require(rows[0]["grid"] == anchors and rows[0]["seeds"] == cases.SEEDS, "cumulative checks")
    for side in SIDES:
        images = rows[0]["clients"][side]
        require(set(images) == {native.CELLS,native.DATABASE} and all(map(hex_id,images.values())),
                "missing native client")
    stats = defaultdict(Counter)
    partial = {}
    requests = {}
    for row,(label,kind,n,data) in zip(rows[33:-1], cases.cells(), strict=True):
        require(row["stage"] == "cell" and (row["group"],row["series"],row["n"]) == (label,kind,n)
                and row["request"] == run.digest(history.messages(data)), "different question")
        output = row["output"]
        status = output["status"]
        cases.check(label,kind,n,output,row["bytes"])
        result = encode([output,row["proof"],row["bytes"]])
        require(requests.setdefault(row["request"],result) == result, "inconsistent duplicate")
        refused = status == "resource_limit"
        require(hex_id(row["proof"]) and (row["proof"] == run.digest(b"")) == refused
                and (row["bytes"] == 0) == refused, "proof or refusal")
        if status == "partial-work":
            partial[f"{kind}-{n}"] = [len(output["answer"]),len(output["unchecked"]),row["bytes"]]
        for side in SIDES:
            cost = row["costs"][side]
            metrics(cost)
            require(number(cost["process_ms"],True) and 0 < cost["peak_kib"] <= 768*1024,"process")
        stats[label][status] += 1
    require(len(requests) == 132,"expected 72 distinct historical requests plus 60 fresh")
    return dict(grid=len(anchors),cells=stats,partial=partial,distinct_requests=len(requests))


def histories(rows):
    seconds = complete(rows)
    frozen = previous.read(HERE/"history","first")[1:-1]
    _,targets = previous.histories(frozen)
    old = {r["name"]:r for r in frozen[1:]}
    seen = set()
    kinds = defaultdict(Counter)
    for group,name,events,case in cases.histories():
        row = rows[len(seen)]
        require(row["stage"] == "history" and row["group"] == group and row["name"] == name
                and row["requests"] == run.digest(history.messages(events)) and
                row["requests"] not in seen and hex_id(row["answers"]), "wrong history")
        seen.add(row["requests"])
        if group == "original":
            expected = old.pop(name)
            require(all(row[k] == expected[k] for k in ("answers","requests","observations")),
                    "changed history")
        else:
            versions = {}
            for event,obs in zip(events,row["observations"],strict=True):
                require(obs[0] == previous.history(event,case)[2] and len(obs) == 5 and
                        all(type(n) is int and 0 < n <= 8000000 for n in obs[1:4]) and
                        0 < obs[4] <= 16*1024**2 and versions.setdefault(event["source"],obs) == obs,
                        "changed graph or reversal")
        kinds[group].update(histories=1,observations=len(events))
    require(not old, "missing history")
    return dict(groups=kinds, **previous.costs(rows[len(seen):-1],targets,seconds))


def sessions(rows):
    complete(rows)
    items = iter(rows[:-1])
    outputs = {}
    results = {}
    for side in SIDES:
        summary = {}
        for mode in ("engine","repl"):
            repl = mode == "repl"
            raw = []
            counts = Counter()
            rates = {}
            cpu = 0
            rss = []
            peaks = []
            for index,rate in enumerate(stress.RATES):
                times = []
                elapsed = 0
                for start in range(0,1000,250):
                    row = next(items)
                    require((row["side"],row["mode"],row["rate"],row["controls"]) ==
                            (side,mode,rate,start+250) and elapsed < row["elapsed"] and
                            cpu <= row["cpu_s"] and row["fds"] == [0,1,2] and
                            0 < row["rss_kib"] <= row["peak_kib"] <= 768*1024,"session sample")
                    elapsed,cpu = row["elapsed"],row["cpu_s"]
                    rss.append(row["rss_kib"])
                    peaks.append(row["peak_kib"])
                    for i,batch in zip(range(start+1,start+251),row["times_ms"],strict=True):
                        for (kind,_),ms in zip(stress.schedule(repl,index*1000+i),batch,strict=True):
                            require(number(ms,True) and ms < 12000,"exchange")
                            counts[kind] += 1
                            raw.append(kind)
                        times.append(batch[-1])
                require(sum(times) <= elapsed*1000,"control duration")
                rates[str(rate)] = dict(controls_s=1000/elapsed,control_ms=previous.distribution(times))
            last = next(items)
            require(last["counts"] == counts == stress.totals(repl) and
                    last["group_signals"] == [False,True]*125,"exchange totals")
            require(last["side"] == side and last["mode"] == mode and outputs.setdefault(
                    mode,last["replies"]) == last["replies"], "different responses")
            frame = sha256()
            if repl:
                raw = ["ready",*raw,"quit"]
            require(set(raw) == set(last["replies"]), "reply set")
            for kind,reply in last["replies"].items():
                stress.check(repl,kind,reply.encode())
            for kind in raw:
                frame.update(last["replies"][kind].encode())
            require(frame.hexdigest() == last["transcript"],"transcript")
            summary[mode] = dict(rates=rates,counts=counts,cpu_s=cpu,
                                 rss_kib=previous.distribution(rss),peak_kib=max(peaks))
        summary["loss_ms"] = {}
        for sig in stress.LOSS:
            row = next(items)
            require(row["side"] == side and row["signal"] == sig.name and row["eof"] is True
                    and row["reaped"] == "SIGKILL" and number(row["ms"],True), "worker loss")
            summary["loss_ms"][sig.name] = row["ms"]
        results[side] = summary
    require(next(items,None) is None,"unexpected exchange")
    return results


def repeat(rows):
    stats = defaultdict(Counter)
    order = ((i,s) for i in range(3) for s in SIDES[::1 if i%2==0 else -1])
    for row,(i,side) in zip(rows,order,strict=True):
        check_load(row)
        sample = row["sample"]
        state = sample["status"]
        require(row["side"] == side and row["pair"] == i and
                row["protocol"] == digest(HERE/"integration-repeat.md") and
                number(row["cpu_s"],True) and number(sample["wall"],True),"SQLite control")
        if state == "ok":
            compare.verify.timings(sample["warm"],2)
            compare.verify.timings([sample["first"],sample["compile"],sample["peak_kib"]],3)
        else:
            require(state == "timeout" and sample["wall"] >= 12000, "SQLite failure")
        stats[side][state] += 1
    return stats


def summary(directory, archived=True):
    signature = manifest(directory,archived)
    if archived:
        require(signature == ARCHIVE,"changed Step 44.3 archive")
    rows = read(directory/"native.jsonl")
    complete(rows)
    if archived:
        first,probe,error = read(directory/"initial.jsonl")
        require(first["grid"] == rows[0]["grid"] and probe["records"] == rows[1]["records"]
                and error == {"error":"Phase 32 stream"}, "initial attempt")
    live = compare.live(directory)
    return dict(manifest=signature, **identity(directory),**cells(rows),
                database=database(rows[1:33]), live=live, limited=compare.limited(directory,live),
                repeat=repeat(read(directory/"repeat.jsonl")),
                histories=histories(read(directory/"histories.jsonl")),
                sessions=sessions(read(directory/"stress.jsonl")))


if __name__ == "__main__":
    archived = len(sys.argv) == 1
    require(archived or len(sys.argv) == 3 and sys.argv[1] == "--fresh", "expected --fresh DIRECTORY")
    folder = HERE/"integration" if archived else Path(sys.argv[2])
    require(archived or not (folder/"initial.jsonl").exists(), "use archive check")
    print(json.dumps(summary(folder,archived),indent=2,allow_nan=False))
