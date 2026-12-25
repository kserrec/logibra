"""Validate recorded Term Logibra histories without running the native clients."""
from collections import Counter,defaultdict
from dataclasses import replace
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import history_cases as cases
import history_reverse
import history_trial as trial
import phase41_records as records
import report
import run
from common import encode,require

MODES = ("first","second","costs")
METRICS = ("fresh","compiled","cached","edit","failed","ask","evidence","replay")
PRIVATE = "logibra-sha256:e3399fa45499b457bf3309d35d27982f0f73c9eec5cd1e48495ed761a412ed52"
ARCHIVES = {
    "first":("aa1e0d5db52b3efb23bce646ea7d8ed593471c69c9ea1aa2cf123b198fbc51ec",
             "8093addf0ccb74a901286b0bb6818e75503a23b06d5e431aaf0e233acce80807"),
    "second":("8ee6d5f129f26b004c7be37497a6c884e6dd0d844a17a7b741c30281ba9c5aa7",
              "d7c77b0c0e910ad30825d91cc631144566dfd46bf401158a2997b270c532ccd2"),
    "costs":("1212fe24ffaf3cd673a05f4dcb34f3f7c4270e7462b84fd5d0fdf6d061765d8c",
             "9c747b34d0fe948cc018b2390389f1c21a510127f63ce41812790892b7f896fb"),
    "reverse":("41051219181510c227ce5056a49706e8d186f1282fe16d46dedfeed6ba170055",
               "e66f125942491741b414a717e8a8569e7623c82fe98042da1ca72193d60f59b1"),
}
FROZEN = "637e9a9e0c55771764ed601716b7fecda773e2baf4dcce101a886cfdb9112bb8"


def same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def positive(n):
    return type(n) is int and n>0


def register(owners,meta):
    require(set(meta["clients"])==set(trial.BUILDS),"client roles")
    for name,build in zip(trial.BUILDS,meta["builds"],strict=True):
        images = {**build["executables"],trial.CLIENT:meta["clients"][name]}
        for path,digest in images.items():
            role = path,PRIVATE if name=="observed" else records.ORIGINAL
            require(report.hex_id(digest) and owners.setdefault(digest,role)==role,"executable identity")


def validate_header(meta,mode):
    report.check_environment(meta)
    report.check_load(meta)
    ref = report.baseline()
    strict = dict(ref[2]["controls"])
    del strict["profile_fingerprint"]  # Step 40.1's separate profiling build
    require(meta["mode"]==mode and meta["sources"]==trial.sources() and
            meta["flags"]==run.FLAGS and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and same(meta["strict"],strict) and
            meta["private"]==dict(compiler=PRIVATE,fingerprint=run.identity.fingerprint(PRIVATE),
                                   old_pin="different_build"),"wrong series or build controls")
    builds = meta["builds"]
    report.check_builds(builds,[run.BASE,trial.PARENT,trial.PARENT],ref[1]["builds"][0])
    owners = records.known().copy()
    raw = (HERE/"history/first.jsonl").read_bytes()
    require(run.digest(raw)==ARCHIVES["first"][1],"changed reference clients")
    register(owners,trial.decode(raw.split(b"\n",1)[0]))
    register(owners,meta)
    if mode=="reverse":
        require(meta["extra"]==history_reverse.extra(),"changed reverse control")
    else:
        require("extra" not in meta,"unexpected reverse control")
    return {k:v for k,v in meta.items() if k not in ("mode","load","extra")}


def history(event,case):
    # Predict the keys read by each pass independently of the OCaml
    # cache. The 40.3 model also gives the last round with no new key.
    if case:
        facts = case.facts
        if event["kind"]=="remove":
            facts = facts[1:]
        elif event["kind"]=="duplicate":
            facts = [*facts,facts[-1]]
        current = replace(case,facts=facts)
        canonical,_ = cases.model.canonicalizer(current)
        domain = [canonical(("+=",x,x)) for x in case.names]
        result = cases.model.predict(current)
        passes = [[(k,parent) for k,parent,_ in reads] for _,_,_,reads in result["passes"]]
        return domain,passes,result["rows"][len(case.names)-1][-1]
    # Payments have one assignment and acyclic rules. Read even missing
    # conditions. A fired rule has no body reads on later passes.
    steps,states = cases.approval(event)
    ids = {tuple(k):i for i,k,r in steps if r[0]=="written"}
    fired = {r[2]:(r[1],i,tuple(k)) for i,k,r in steps if r[0]=="applied"}
    passes = []
    for turn in range(1,2+max((r[0] for r in fired.values()),default=0)):
        for i,rule in enumerate(event["rules"],1):
            keys = [(s.removeprefix("±?x").replace("−","-"),"pay") for s in rule["body"]]
            passes.append([] if i in fired and fired[i][0]<turn else [(k,ids.get(k)) for k in keys])
        for when,i,k in fired.values():
            if when==turn:
                ids[k] = i
    return ["pay"],passes,states[0]


def predict_trace(previous,event,domain,passes):
    if previous is None:
        return "-"+"C"*len(passes)
    old,prior,reads = previous
    index = "+" if old["source"]==event["source"] else "-"
    if domain!=prior:
        return index+"D"*len(passes)
    discarded = set()
    result = []
    for j,observations in enumerate(passes):
        rule = j%len(event["rules"])
        if old["rules"][rule]!=event["rules"][rule]:
            reason = "Q"
        elif rule in discarded:
            reason = "S"
        elif j>=len(reads):
            reason = "N"
        elif observations!=reads[j]:
            reason = "R"
            discarded.add(rule)
        else:
            reason = "H"
        result.append(reason)
    return index+"".join(result)


def compare(row,name,events,case):
    require(row["name"]==name and row["requests"]==run.digest(trial.messages(events)) and
            report.hex_id(row["answers"]),"wrong history or requests")
    prior = {}
    versions = {}
    for i,(event,trace,data) in enumerate(zip(events,row["traces"],row["observations"],strict=True)):
        slot = event["client"]
        domain,passes,state = history(event,case)
        want = predict_trace(prior.get(slot),event,domain,passes)
        require(want==trace,("unexpected cache decision",name,i,want,trace))
        prior[slot] = event,domain,passes
        require(len(data)==5 and data[0]==state and all(map(positive,data[1:])) and
                max(data[1:4])<=8000000 and data[-1]<=16*1024**2,"answer or charges")
        version = event["source"],event.get("version")
        require(versions.setdefault(version,data)==data,"changed answer after reversal")


def suffix_counts(events,traces):
    # S marks a pass in the *new* evaluation after an earlier mismatch.
    # Count retained entries in the old evaluation separately. A change
    # can add rounds or stop the new evaluation before the old end.
    counts = Counter()
    previous = {}
    for event,trace in zip(events,traces,strict=True):
        old = previous.get(event["client"],"")
        width = len(event["rules"])
        for j,reason in enumerate(trace[1:],1):
            if reason=="R":
                counts["discarded"] += len(old[j+width::width])
            elif reason=="S":
                counts["revisited" if j<len(old) else "new"] += 1
        previous[event["client"]] = trace
    return counts


def histories(rows):
    require(same(rows[0],dict(cancelled=list(trial.BUILDS[:2]),recovered=True)),"cancellation")
    counts = {"1":Counter(),"2":Counter()}
    by_kind = defaultdict(Counter)
    by_family = defaultdict(Counter)
    suffix = Counter()
    targets = {}
    for row,(name,events,case) in zip(rows[1:],cases.histories(),strict=True):
        compare(row,name,events,case)
        suffix.update(suffix_counts(events,row["traces"]))
        family = case.family if case else "approval"
        for e,trace,obs in zip(events,row["traces"],row["observations"],strict=True):
            if not case and e["kind"]=="open":
                counts[str(e["version"])][obs[0]] += 1
            for stats in (by_kind[e["kind"]],by_family[family]):
                stats.update(trace)
                stats["events"] += 1
                stats["bytes"] += obs[-1]
                stats["work"] += obs[1]
        if name in ("pay-239","diamond-40031"):
            target = "dispute" if not case else "diamond"
            start,changed = cases.target(target)
            targets[target] = tuple(row["observations"][events.index(e)] for e in (start,changed))
    require([list(counts[v][k] for k in cases.payment.STATES) for v in counts]==
            [[174,18,58,6],[177,15,59,5]],"state distribution")
    digest = run.digest(encode(rows).encode())
    require(digest==FROZEN,"changed history, charged work or proof")
    return dict(counts=counts,events=by_kind,families=by_family,suffix=suffix),targets

def distribution(values):
    return [min(values),median(values),max(values)]


def costs(rows,targets,seconds,reverse=False):
    groups = defaultdict(list)
    events = history_reverse.reverse if reverse else cases.target
    inputs = {name:run.digest(trial.messages(events(name))) for name in cases.TARGETS}
    order = list(trial.schedule())
    require(len(rows)==len(order)+(0 if reverse else 6),"incomplete measurement")
    elapsed = 0
    for spec,row in zip(order,rows[:len(order)],strict=True):
        name = spec["target"]
        original,changed = targets[name]
        if reverse:
            original,changed = changed,original
        expected = dict(spec,requests=inputs[name],work=original[1],changed=changed[1],
                        ask=original[2],bytes=original[-1])
        require(set(row)==set(expected)|{"metrics","live","peak"} and
                same({k:row[k] for k in expected},expected),"wrong workload, order or charges")
        require(positive(row["live"]) and positive(row["peak"]) and
                row["live"]<=128*row["peak"]<=128*768*1024,"process memory")
        metrics = row["metrics"]
        require(set(metrics)==set(METRICS),"missing operation")
        for stage in metrics.values():
            require(set(stage)=={"allocated","cpu_ms","wall_ms","major_gc","minor_gc"} and
                    all(report.number(stage[k],True) for k in ("allocated","cpu_ms","wall_ms")) and
                    all(type(stage[k]) is int and stage[k]>=0 for k in ("major_gc","minor_gc")),
                    "invalid measurement")
        span = records.duration(metrics.values(),row["batch"])
        require(span<=12000,"process duration")
        elapsed += span
        groups[name,row["build"]].append(row)
    require(elapsed<=seconds*1000,"measurement duration")
    target = {}
    for (name,build),observations in groups.items():
        summary = {}
        for op in METRICS:
            d = {k:distribution([r["metrics"][op][k] for r in observations])
                 for k in ("wall_ms","cpu_ms","allocated")}
            summary[op] = dict(d,per_second=1000/d["wall_ms"][1])
        target.setdefault(name,{})[build] = dict(metrics=summary,
            live=distribution([r["live"] for r in observations]),
            peak=distribution([r["peak"] for r in observations]),
            work=observations[0]["work"],changed=observations[0]["changed"],
            ask=observations[0]["ask"],bytes=observations[0]["bytes"])
    if reverse:
        return target
    digest = run.digest(b"".join(map(trial.messages,cases.long_run())))
    heap = defaultdict(list)
    schedule = [(i,n) for i in range(3) for n in trial.BUILDS[:2][::1 if i%2==0 else -1]]
    for (i,n),row in zip(schedule,rows[len(order):],strict=True):
        require(same(row,dict(repeat=i,build=n,requests=digest,heap=row["heap"])),"heap order")
        for step,(k,live,peak) in zip(range(0,1025,64),row["heap"],strict=True):
            require(type(k) is int and k==step and positive(live) and positive(peak) and
                    live<=128*peak<=128*768*1024,"heap checkpoint")
        words = [x[1] for x in row["heap"]]
        heap[n].append(dict(start=words[0],end=words[-1],max=max(words),
                            peak=max(x[2] for x in row["heap"])))
    return dict(timings=target,heap=heap)


def key(meta):
    return run.digest(json.dumps(meta,sort_keys=True).encode())


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,digest = records.read(path)
    require(report.number(rows[-1]["seconds"],True) and rows[-1]["seconds"]<900,"expired run")
    header,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"history"/path.name or key(rows[0])==header:
        require(digest==archive,"changed archived recording")
    return rows


def validate(directory):
    series = {m:read(directory,m) for m in MODES}
    if directory.resolve()==HERE/"history" or (directory/"reverse.jsonl").exists():
        series["reverse"] = read(directory,"reverse")
    headers = [validate_header(rows[0],mode) for mode,rows in series.items()]
    require(all(same(h,headers[0]) for h in headers),"mixed experiments")
    checks = series["first"][1:-1]
    require(same(checks,series["second"][1:-1]),"different deterministic passes")
    summary,targets = histories(checks)
    if "reverse" in series:
        extra = series["reverse"]
        summary["reverse"] = costs(extra[1:-1],targets,extra[-1]["seconds"],reverse=True)
    times = series["costs"]
    return dict(**summary,**costs(times[1:-1],targets,times[-1]["seconds"]),
                seconds={mode:rows[-1]["seconds"] for mode,rows in series.items()})


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
