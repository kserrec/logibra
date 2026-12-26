"""Offline Step 44.4a reader. No threshold for the speed of this machine."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirmation_report as final
import reliability_clock as trial
import reliability_joins as joins
from reliability_clock import run, require, encode, REV, PROTOCOL, BATCHES

ARCHIVE = HERE/"reliability"
FILES = ("joins.jsonl","fallback.jsonl","clock.jsonl","stacks.jsonl","closures.jsonl")
SIGNATURE = "fd558336dc70b3e99bf87b3183efa11659e760b3db2ca811ca966232f5514cf8"
RATIOS = (.75,.90,1,1.10,1.25,2)
# SHA-256 of each support.ml, regenerated with joins.source on the
# committed templates. Keep the offline reader independent of Git history.
SUPPORT = {
    "release":"729858dc4a0c1db527f4f9a72e94d5f0fc0d9c37a3016c0aeabcdf2b3fd5b0f3",
    "slots":"cd1006763a0090c905d408d687655783c11a437e633220dab87138b846f670a9",
    "indexed":"2c096866d709b9229c9c69f066f6b8f838eddfbe4c062e796d1279fb125574a1",
    "delta":"4e82d151a647c7808a31be551d57c4892f9a8277c9b4df8bddfd33a089667e71",
    "indexed-fallback":"90484c88c8b6368fcdc1115ecac6f39e0e8af39ba65c88923a8fac18c8f4ddc8",
    "delta-fallback":"2895c5312e315c6862e5a34916fbd8f223e51db7e26ebec7486278da9d63e8e8",
}


def signature(folder):
    return final.digest({n:run.digest((folder/n).read_bytes()) for n in FILES})


def join_grid(original,guarded):
    refs = {}
    results = {}
    images = set()
    grid = list(joins.cases())
    expected = {c.name:joins.expected(c) for c in grid}
    require(len(expected)==72,"join coverage")
    for rows,sides in ((original,joins.VARIANTS),(guarded,joins.GUARDED)):
        entries = iter(rows)
        for side in sides:
            counts = Counter()
            misses = []
            for case in grid:
                row = next(entries,None)
                require(row and (row["side"],row["case"])==(side,case.name) and
                        row["request"]==run.digest(encode(case.request()).encode()),"join request")
                answer = row["answer"]
                if side=="release":
                    require(answer["rows"]==expected[case.name] and answer["status"]=="ok" and
                            final.hex_id(row["proof"]) and row["bytes"]>0,"release vs model")
                    refs[case.name] = row
                reference = refs[case.name]
                if final.same(row,dict(reference,side=side)):
                    counts["matched"] += 1
                else:
                    require(side in ("indexed","delta") and "proof" not in row,"unexpected join result")
                    if answer.get("status")=="internal":
                        counts["internal"] += 1
                    else:
                        require(answer.get("status")=="ok" and answer["rows"]!=expected[case.name],
                                "unexplained join mismatch")
                        counts["wrong"] += 1
                    misses.append(case.name)
            end = next(entries,None)
            require(end and end["completed"]==side and end["build"]["support"]==SUPPORT[side],
                    "join build")
            for key in ("ask","observer"):
                image = end["build"][key]
                require(final.hex_id(image) and image not in images,"join executable")
                images.add(image)
            results[side] = dict(counts=counts,discrepancies=misses)
        require(next(entries,None) is None,"extra join results")
    return results


def historical():
    require(final.signature(final.ARCHIVE)==final.SIGNATURE,"changed historical comparison")
    meta = final.load(final.ARCHIVE/"profile.json")
    groups = []
    for name in trial.ORDERS:
        head,*rows = final.read(final.ARCHIVE/(name+".jsonl"))[:-1]
        groups.append(final.samples(head,rows,meta,name))
    scores = {}
    for ratio in RATIOS:
        counts = Counter()
        for case in groups[0]:
            columns = groups[0][case][0,"A"]
            for metric in columns:
                if not metric.endswith("_ms"):
                    continue
                samples = [{key:{metric:values[metric]*(ratio if key[1]=="D" else 1)}
                            for key,values in group[case].items()} for group in groups]
                for ref in ("A","C"):
                    counts[final.score(samples,metric,ref)["decision"]] += 1
        ideal = [{(i,s):{"cost":ratio if s=="D" else 1} for i in range(9) for s in "ABCD"}
                 for _ in range(2)]
        scores[str(ratio)] = dict(recorded=counts,ideal=final.score(ideal,"cost","A")["decision"])
    return scores


def bounds(values):
    return [min(values),median(values),max(values)] if values else None


def telemetry(rows):
    def delta(row,key):
        a,b = row["before"][key],row["after"][key]
        return None if a is None or b is None else b-a
    result = {}
    for key in ("load","khz","temp_mC"):
        values = [row[t][key] for row in rows for t in ("before","after")]
        result[key] = bounds([v[0] if key=="load" else v for v in values if v is not None])
    for key in ("package_count","package_ms","core_count"):
        changes = [delta(row,key) for row in rows]
        result[key] = None if None in changes else sum(changes)
    return result


def diagnostic(rows,cpu,sibling):
    data = {}
    plan = [c for block in permutations(trial.CONDITIONS) for c in block]
    for entry,condition in zip(rows,plan,strict=True):
        require(entry["condition"]==condition and entry["worker"]==
                dict(ambient=None,logical=cpu,sibling=sibling)[condition],"load placement")
        for i,row in enumerate(entry["rows"],1):
            require(row["i"]==i and row["refusal"] is True and
                    row["fast"] is (row["cpu"]<1) and final.number(row["cpu"],True)
                    and final.number(row["wall"],True),"search observation")
        require(len(entry["rows"])==4,"incomplete quartet")
        require(sum(max(r["cpu"],r["wall"]) for r in entry["rows"])<=30,"quartet deadline")
    for condition in trial.CONDITIONS:
        subset = [r for r in rows if r["condition"]==condition]
        inputs = []
        for samples in zip(*(r["rows"] for r in subset),strict=True):
            inputs.append(dict(cpu=bounds([r["cpu"] for r in samples]),
                               wall=bounds([r["wall"] for r in samples]),
                               over=sum(not r["fast"] for r in samples)))
        data[condition] = dict(inputs=inputs,telemetry=telemetry(subset))
    return data


def batches(rows):
    entries = iter(rows)
    orders,sensors = [],[]
    ref = next(r for r in run.report.baseline() if r.get("case")=="path-4" and "work" in r)
    expected = {k:v for k,v in ref.items() if k not in ("case","batch","input_sha256")}
    for order in trial.ORDERS:
        values = {}
        total = 0
        for pair,side in trial.launches(order):
            row = next(entries,None)
            n = BATCHES[side]
            require(row and (row["order"],row["pair"],row["side"],row["batch"])==(order,pair,side,n)
                    and final.same(row["answer"],expected),"wrong batch or answer")
            run.report.check_stages(row["stages"],order,n,row["process_ms"])
            final.phase41_records.check_duration(row)
            require(0<row["process_ms"]<=12000 and
                    set(row["stages"])=={"solve","compile","check","export","replay","full"},
                    "process cost or stages")
            total += row["process_ms"]
            sensors.append(row)
            values[pair,side] = {k:n*row["stages"]["full"][k] for k in ("allocated","wall_ms","cpu_ms")}
        end = next(entries,None)
        require(end and end["finished"]==order and total/1000<=end["seconds"]<900,"batch series")
        orders.append(values)
    require(next(entries,None) is None,"unexpected samples")
    def pairs(metric,side):
        return [[(group[i,"A"][metric],group[i,side][metric]) for i in range(9)] for group in orders]
    scores = {m:{s:final.ground_report.decision(pairs(m,"B"),pairs(m,s)) for s in "NLH"}
              for m in ("allocated","wall_ms","cpu_ms")}
    return dict(scores=scores,telemetry=telemetry(sensors))


def test_runs(rows):
    results = []
    for row,name in zip(rows,trial.TESTS*3,strict=True):
        require(row["test"]==name and type(row["exit"]) is int and
                0<row["seconds"]<=180 and row["output"],"test run")
        lines = row["output"]
        if name=="test_safe":
            seed, = [int(s.split()[-1]) for s in lines if s.startswith("random seed: ")]
            groups = [int(s.split()[1]) for s in lines if s.startswith("[✓]")]
            require(groups==[30000,20000,30000,10000,2000,10000] and
                    "success (ran 6 tests)" in lines and
                    any(s.startswith("adversarial inputs: 102000,") for s in lines),"fuzz checks")
            failures = [s for s in lines if "✗" in s or "Failure(" in s]
            if row["exit"]==1:
                require("safe contract: 15 passed, 1 failed" in lines and
                        failures==["✗ repeated comparisons of short compound lines remain bounded",lines[-1]]
                        and lines[-1].strip().startswith('Failure("comparison search used '),
                        "unexpected failure")
            else:
                require(row["exit"]==0 and not failures and
                        "safe contract: 16 passed, 0 failed" in lines,"safe suite")
            require(sum(s.startswith("safe contract:") for s in lines)==1,"multiple summaries")
            results.append(dict(test=name,seed=seed,exit=row["exit"],seconds=row["seconds"],
                                failure=lines[-1].strip() if row["exit"] else None))
        else:
            require(row["exit"]==0 and lines==["resource_limits: 8 passed, 0 failed"],"owner scans")
            results.append(dict(test=name,exit=0,seconds=row["seconds"]))
    return results


def clocks(rows):
    require(rows[-1]==dict(completed=True),"incomplete clock run")
    run.report.check_observations(rows[:-1])
    header = rows[0]
    require(header["revision"]==REV and header["protocol"]==run.digest((HERE/PROTOCOL).read_bytes())
            and header["locked"]==final.REFERENCE["locked"],"diagnostic inputs")
    run.report.check_builds([header["probe"]],[REV],final.REFERENCE)
    owners = {}
    final.check_images(header["tests"],[trial.COSTS,*map(trial.program,trial.TESTS)],owners)
    final.check_images(header["probe"]["executables"],final.REFERENCE["executables"],owners)
    placed,sibling = rows[7]["placement"],rows[7]["sibling"]
    final.placement(placed,placed["allowed"])
    cpu = placed["selected"]
    require(sibling in placed["allowed"] and sibling!=cpu,"sibling")
    return dict(cpu=cpu,sibling=sibling,suites=test_runs(rows[1:7]),
                costs=diagnostic(rows[8:26],cpu,sibling),sensitivity=batches(rows[26:-1]))


def stacks(rows,cpu,nested):
    source = run.digest(trial.stack_source(nested).encode())
    counts = []
    for i,row in enumerate(rows):
        require(row["attempt"]==i and row["cpu"]==cpu and row["source"]==source
                and len(row["inputs"])==4,"profile identity")
        samples = []
        for observations in row["inputs"]:
            names,paths = Counter(),Counter()
            for name,path,n in observations:
                require(name and path in ("donate","add","other","unknown") and
                        type(n) is int and n>0,"stack sample")
                if nested:
                    for rule in ("donate","add"):
                        prefix = "Tfl__Rules."+rule
                        if name==prefix or name.startswith(prefix+"."):
                            require(path==rule,"misclassified rule")
                names[name] += n
                paths[path] += n
            require(names,"no samples")
            samples.append(dict(total=names.total(),paths=paths,nearest=names.most_common(4)))
        counts.append(samples)
    require(len(counts)==3,"missing stack profile")
    return counts


def summary(folder,fresh=False):
    token = signature(folder)
    require(token==SIGNATURE or fresh and folder.resolve()!=ARCHIVE,"changed reliability archive")
    original,guarded,observations,profiles,repeat = [final.read(folder/n) for n in FILES]
    measured = clocks(observations)
    return dict(signature=token,revision=REV,joins=join_grid(original,guarded),
                observations=measured,historical=historical(),
                stacks=stacks(profiles,measured["cpu"],False),
                closures=stacks(repeat,measured["cpu"],True))


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",default=ARCHIVE,type=Path)
    parser.add_argument("--fresh",action="store_true")
    args = parser.parse_args()
    print(json.dumps(summary(args.folder,args.fresh),indent=2,ensure_ascii=False,allow_nan=False))
