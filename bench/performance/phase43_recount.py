"""Recalculate the Phase 43 decisions without the original pairing or scoring code."""
from collections import Counter,defaultdict
import importlib
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from phase43_audit import builds,require

CANDIDATES = dict(lazy="lazy",states="memo",ranks="rank",cancel="pruned",pairs="pruned",
                  transitions="memo",flags="compact",triples="guard")
PROFILES = ("regions","profiles")


def metrics(study,row):
    result = {"process_ms":row["process_ms"]}
    if study=="regions":
        result.update(peak=row["peak"],live=row["live"])
    elif study in ("lazy","states"):
        result.update(peak_kib=row["peak"],live_words=row["live"])
    else:
        result["peak_kib"] = row["peak_kib"]
        if study=="profiles":
            result["live_words"] = row["live_words"]
    for stage,reading in row["stages"].items():
        for k in ("cpu_ms","wall_ms","allocated"):
            result[stage+"."+k] = reading[k]
    return result


def regroup(study,rows):
    pairs = defaultdict(dict)
    for row in rows:
        key = row["name"],row.get("group","control"),row["order"],row["i"]
        build = row["build"]
        require(build not in pairs[key],"duplicate measurement")
        pairs[key][build] = row
    matrix = defaultdict(dict)
    for (name,group,order,i),pair in pairs.items():
        if group=="control":
            a,b = "original","reviewed"
        elif group=="trial":
            a,b = "reviewed",CANDIDATES[study]
        else:
            require(study=="lazy" and group==name=="capacity","unknown comparison")
            a,b = "wide","wide_lazy"
        require(list(pair)==([a,b] if (order+i)%2==0 else [b,a]),"wrong launch order or build")
        require(all(pair[a][k]==pair[b][k] for k in ("batch","response","input")),"unequal jobs")
        left,right = [metrics(study,pair[n]) for n in (a,b)]
        require(left.keys()==right.keys(),"different stages")
        for k,x in left.items():
            matrix[name,k][group,order,i] = x,right[k]
    return matrix


def summarize(samples,groups):
    require(set(samples)=={(g,o,i) for g in groups for o in [0,1] for i in range(9)},
            "missing or extra pair")
    def series(group):
        return [[samples[group,o,i] for i in range(9)] for o in [0,1]]
    def span(xs):
        return [min(xs),median(xs),max(xs)]
    def observation(points):
        x,y = zip(*points)
        ratios = [b/a for a,b in points] if all(x) else None
        return dict(reference=span(x),candidate=span(y),lower=sum(a>b for a,b in points),
                    median_ratio=median(ratios) if ratios else None,margin=None)
    records = [observation(p) for p in series(groups[-1])]
    result = dict(series=records)
    if "control" in groups:
        bands = []
        for points in series("control"):
            errors = sorted(abs(b-a)/a for a,b in points if a)
            if len(errors)==9:
                bands.append(dict(median=errors[4],eighth=errors[7]))
        noise = max(b["eighth"] for b in bands) if len(bands)==2 else None
        margin = max(0.05,noise) if noise is not None and noise<=0.10 else None
        result["control"] = dict(series=bands,noise=noise,margin=margin) if noise is not None else None
    if "trial" in groups:
        ratios = [r["median_ratio"] for r in records]
        if margin is None or None in ratios:
            verdict = "inconclusive"
        elif max(ratios)>1+margin:
            verdict = "investigate"
        elif max(ratios)<1-margin and min(r["lower"] for r in records)>=8:
            verdict = "gain"
        else:
            verdict = "no confirmed gain"
        result["decision"] = verdict
    return result


def check(study,mode,rows,data):
    field = "costs" if mode=="cost" and study in (*PROFILES,"lazy","states") else mode
    cases = dict(data["cases"])
    if study=="lazy" and mode=="cost":
        cases["capacity"] = data["capacity"]
    expected = {(n,k):m for n,c in cases.items() for k,m in c.get(field,{}).items()}
    samples = regroup(study,rows)
    require(samples.keys()==expected.keys(),"metric coverage")
    counts = Counter()
    for key,points in samples.items():
        name,k = key
        groups = ["control"] if study in PROFILES else ["control","trial"]
        if name=="capacity":
            groups = ["capacity"]
        actual = summarize(points,groups)
        require(actual==expected[key],("paired result",study,mode,name,k))
        counts[actual.get("decision",groups[0])] += 1
    return dict(processes=len(rows),metrics=len(samples),counts=counts)


def regions(rows,cases):
    shares = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["build"]=="timed":
            for stage,value in row["profile"]["stages"].items():
                shares[row["name"]][stage].append(value["cpu_ms"]/row["cpu_ms"])
    require(shares.keys()==cases.keys(),"regional coverage")
    for name,stages in shares.items():
        require(set(stages)|{"other"}==set(cases[name]["stages"]),"regional stages")
        for stage,values in stages.items():
            require(len(values)==3 and sorted(values)==cases[name]["stages"][stage]["cpu_share"],
                    ("region CPU",name,stage))
    return {k:median(shares[k]["matrix"]) for k in ("width-13","tight-width-6")}


def profiles(rows,costs,data):
    # Use the study's mapping from counters to kernels, but recompute
    # the thresholds from individual samples rather than summary fields.
    from profiles_report import KERNELS
    spans = [r["wrapped"] for r in rows if "wrapped" in r]
    empty = {"cpu_ms":max(s["us"] for s in spans)/1000,"allocated":max(s["bytes"] for s in spans)}
    timed = defaultdict(list)
    for row in rows:
        if row.get("build")=="timed":
            timed[row["name"]].append(row)
    strict = defaultdict(list)
    for row in costs:
        if row["build"]=="reviewed":
            strict[row["name"],row["order"]].append(row["stages"]["ask"])
    hits = defaultdict(dict)
    for row in rows:
        if row.get("build")!="counts":
            continue
        name = row["name"]
        case = data["cases"][name]
        if case["op"]=="tour" or case["status"] in ("resource_limit","outside_fragment"):
            continue
        counted = row["stages"]
        calls = sum(v["calls"] for v in counted.values())
        for metric,floor in (("cpu_ms",1),("allocated",1048576)):
            if any(median(v[metric] for v in strict[name,o])<floor for o in [0,1]):
                continue
            for kernel,points in KERNELS.items():
                events = sum(counted[k]["events"].get(event,0)
                             for k,event in points.items() if k in counted)
                if events<32:
                    continue
                def hit(sample):
                    cost = sum(v[metric] for k,v in sample["stages"].items() if k in points)
                    return cost>sample[metric]/2 and empty[metric]*calls<sample[metric]/10
                if len(timed[name])==3 and all(map(hit,timed[name])):
                    hits[kernel].setdefault(name,[]).append(metric)
    require(hits==data["assessment"]["hits"],"profile attribution")
    return {k:len(v) for k,v in hits.items()}


def recount():
    studies = {}
    totals = Counter()
    processes = 0
    for study in builds.STEPS:
        reader = importlib.import_module(study+"_report")
        data = reader.validate(HERE/study)
        summary = studies[study] = {}
        for mode in (["cost"] if study in PROFILES else ["cost","repeat"]):
            rows = reader.read(HERE/study,mode)[1:-1]
            result = summary[mode] = check(study,mode,rows,data)
            totals.update(result["counts"])
            processes += len(rows)
        if study in PROFILES:
            observed = reader.read(HERE/study,"profile")[1:-1]
            if study=="regions":
                summary["matrix_share"] = regions(observed,data["cases"])
            else:
                summary["hits"] = profiles(observed,rows,data)
    return dict(studies=studies,processes=processes,counts=totals)


if __name__=="__main__":
    print(json.dumps(recount(),indent=2,allow_nan=False))
