"""Offline validation and per-workload decisions for Step 44.3b."""
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import utf8_trial as trial
import utf8_engine as engine
import utf8_cases as inputs
from utf8_trial import HERE, SIDES, prior, builds, old, cases, run, require, encode
from run import report

MODES = ("builds","primary","lengths","heap")
ARCHIVE = "dafb8c70b4d1114fc7c9ece00fff73d7db11745daa81be04cc4d57e2d8e4e9e0"


def envelope(mode,rows):
    header,end = rows[0],rows[-1]
    report.check_observations(rows[:-1])
    report.check_environment(header)
    report.check_load(header)
    report.check_load(end)
    require(header["mode"]==mode and header["seed"]==trial.SEED and
            header["sources"]==trial.sources() and end.get("completed") is True and
            report.number(end["seconds"],True) and end["seconds"]<=900,"study or deadline")
    if mode!="builds":
        selection = rows[2] if mode=="lengths" else rows[1]
        ticks,cpus = selection["ticks"],selection["allowed"]
        require(cpus==header["affinity"] and len(ticks)==2 and
                all(set(s)==set(map(str,cpus)) and all(len(v)==8 and
                    all(type(t) is int and t>=0 for t in v) for v in s.values()) for s in ticks)
                and trial.editor_recheck.select_cpu(ticks,cpus)==selection["selected"],"CPU choice")
    return end["seconds"]


def controls(rows):
    ref = report.baseline()
    expected = dict(ref[2]["controls"])
    expected.pop("profile_fingerprint")
    checks = rows[4]["checks"]
    require(len(rows)==6 and run.digest(encode(checks).encode())==old.CHECKS and
            report.hex_id(rows[4]["replies"]) and list(rows[4]["paused"])==list(SIDES),
            "incomplete 44.2 controls")
    images = {}
    for row,side in zip(rows[1:4],SIDES,strict=True):
        require(row["side"]==side and row["rev"]==(run.BASE if side=="fixed" else trial.PARENT)
                and row["runtime"]==(trial.WRITER if side=="trial" else old.ORIGINAL)
                and row["locked"]==ref[1]["builds"][0]["locked"] and row["suites"]==old.SUITES
                and set(row["binaries"])==set(builds.BINS)
                and all(map(report.hex_id,row["binaries"].values()))
                and (side=="fixed" or row["controls"]==expected),"build, identity or suites")
        images[side] = row["binaries"]
        paused = rows[4]["paused"][side]
        require(list(paused)==list(prior.BLOCKED),"missing pipe")
        for name,sample in paused.items():
            old.sample(sample,name,1,checks,True)
    return images,checks


def strings(data):
    require(data["sources"]==engine.sources() and list(data["linked"])==list(SIDES),"clients")
    for images in data["linked"].values():
        require(set(images)=={engine.SCALARS,engine.OBSERVER} and
                all(map(report.hex_id,images.values())),"observer identity")
    row = data["checks"]
    strings,expected = inputs.scalar_bytes()
    require(row["cases"]==strings.count(b"\n")==526 and row["input"]==run.digest(strings)
            and row["answers"]==run.digest(expected),"scalar answers")
    inputs.inspect_names(row["names"].encode())
    fresh = inputs.fresh()
    require(row["fresh"]=={k:dict(input=run.digest(x),output=run.digest(y),bytes=len(y))
                            for k,(x,y) in fresh.items()},"fresh replies")
    large = cases.wire(dict(ok=True,schema="logibra-runtime-0.1",operation="compile",
                            statements=list(cases.statements())))
    return {**{k:v for k,(_,v) in fresh.items()},"engine-tiny":cases.TINY_WIRE+b"\n",
            "engine-large":large+b"\n"}


def scores(observations,labels):
    def series(label,metric,arm,left,right):
        def value(order,pair,side):
            return observations[label,arm,order,pair,side][metric]
        return [[(value(o,p,left),value(o,p,right)) for p in range(9)] for o in range(2)]
    return {label:{m:old.ground_report.decision(series(label,m,"control","fixed","parent"),
                                              series(label,m,"trial","parent","trial"))
                   for m in keys} for label,keys in labels.items()}


def measured(rows,images,checks,extra):
    if extra:
        workloads = trial.SUPPLEMENT
        order = trial.schedule(workloads)
        samples = rows[3:-1]
    else:
        workloads = {k:(k,v) for k,v in prior.BATCHES.items()}
        order = prior.schedule()
        samples = rows[2:-1]
    elapsed = 0
    observations = {}
    labels = {}
    for key,row in zip(order,samples,strict=True):
        name,n = workloads[key[0]]
        program = run.ENGINE if name in trial.FRESH else prior.binary(name)
        require(encode(row["key"])==encode(key) and type(row["batch"]) is int and
                row["batch"]==n and row["binary"]==images[key[-1]][program],"wrong launch")
        old.sample(row,name,n,checks)
        observations[tuple(key)] = {**row,**row.get("stage",{})}
        labels[key[0]] = (("wall_ms","cpu_ms","allocated","peak_kib","live_words")
                          if name in prior.NATIVE else ("wall_ms","process_cpu_ms","peak_kib"))
        elapsed += row["process_ms"]
    require(elapsed<=1000*rows[-1]["seconds"],"impossible duration")
    return scores(observations,labels)


def memory(rows,linked,replies):
    observations = {}
    groups = {}
    elapsed = 0
    for key,row in zip(trial.schedule(trial.ENGINE),rows[2:-1],strict=True):
        label,arm,order,pair,side = key
        name,n = trial.ENGINE[label]
        require(encode(row["key"])==encode(key) and row["binary"]==linked[side][engine.OBSERVER]
                and row["reply"]==run.digest(replies[name]) and row["batch"]==row["count"]==n
                and set(row)=={"key","batch","binary","count","allocated","minor_gc",
                               "major_gc","live_words","reply","process_ms"},"wrong observer")
        require(all(type(row[k]) is int and row[k]>=0 for k in
                    ("count","batch","allocated","minor_gc","major_gc","live_words"))
                and 0<row["live_words"]<=128*768*1024 and row["allocated"]>0
                and report.number(row["process_ms"],True) and row["process_ms"]<=12000,"heap")
        elapsed += row["process_ms"]
        obs = dict(row,allocated=row["allocated"]/n)
        observations[tuple(key)] = obs
        if arm=="trial":
            groups.setdefault(label,{}).setdefault(side,[]).append(obs)
    require(elapsed<=1000*rows[-1]["seconds"],"heap duration")
    medians = {k:{s:{f:median(r[f] for r in values) for f in
                     ("allocated","live_words","major_gc","minor_gc")}
                  for s,values in sides.items()} for k,sides in groups.items()}
    return scores(observations,{k:("allocated","live_words") for k in trial.ENGINE}),medians


def verdict(primary,extra,heap):
    blockers = old.decision(primary)["blockers"]
    for group,results in (("lengths",extra),("heap",heap)):
        for label,metrics in results.items():
            for metric,value in metrics.items():
                if value["decision"] in ("investigate","inconclusive"):
                    reason = "adverse" if value["decision"]=="investigate" else "unresolved"
                    blockers.append([group+"/"+label,metric,reason])
    counts = Counter(v["decision"] for section in (primary,extra,heap)
                     for metrics in section.values() for v in metrics.values())
    return dict(decision="private" if blockers else "reprofile",blockers=blockers,outcomes=counts)


def summary(data):
    durations = {k:envelope(k,data[k]) for k in MODES}
    require(all(rows[0][k]==data["builds"][0][k] for rows in data.values()
                for k in ("platform","cpu","python")),"mixed environments")
    images,checks = controls(data["builds"])
    extra = data["lengths"][1]
    replies = strings(extra)
    extended = dict(checks,peers={**checks["peers"],**{k:len(v) for k,v in replies.items()}})
    primary = measured(data["primary"],images,checks,False)
    lengths = measured(data["lengths"],images,extended,True)
    heap,medians = memory(data["heap"],extra["linked"],replies)
    return dict(**verdict(primary,lengths,heap),seconds=durations,
                primary=primary,lengths=lengths,heap=heap,observer_medians=medians)


def signature(folder):
    return run.digest(encode({k:run.digest((folder/(k+".jsonl")).read_bytes()) for k in MODES}).encode())


def read(folder):
    data = {k:report.read(folder/(k+".jsonl")) for k in MODES}
    if folder.resolve()==HERE/"utf8" or data["builds"][0]==report.read(HERE/"utf8/builds.jsonl")[0]:
        require(signature(folder)==ARCHIVE,"changed Step 44.3b archive")
    return summary(data)


if __name__=="__main__":
    print(encode(read(Path(sys.argv[1]))))
