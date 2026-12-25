"""Offline reader for Step 43.4. Timing thresholds are reporting rules only."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_trial as trial
import profiles_supplement as extra
from profiles_trial import cases,digest,report,review,oracle,run,BUILDS,require,encode
import phase41_records as records
from regions_report import bind,key,same
import study

STAMPS = {
    "counts":"logibra-sha256:52deba848794f48eb18e464bb65a6060158621c7f3df49f28d094bd94566120d",
    "timed":"logibra-sha256:f9ffc6fbf959bf5f8432e59e60be3f762050e5dc2916b4f055c813531347c636",
}
SPLIT = {
    "counts":"logibra-sha256:c688617f958d2c0a3964ca5bcc0d859d03fca0b457f1f757b16139389f8c2b46",
    "timed":"logibra-sha256:160ffbbd8c2835c4f33cb9a15ce33a60186f7fa4c814055eb9b3df26f58bbc2f",
}
ARCHIVES = {
    "supplement":("4ef4fb066f69495426c1a62b9d092d697c7334d518f4bb5fa68dd9d4057dd325",
                  "ca748b54ce9bab1358d996ce61254dd4e34033f5ee6cdd52544e3e3b976c6219"),
    "cost":("abdfebae27c88a5409257a5f5701cc0227057db72db6aff89bb0ed4960def4f9",
            "23b1f8564a741eeb79626d14c651272d49be8c610679f118209573e10bcced03"),
    "profile":("283fc281f3b608d7e6414724dbeeeca2efada3f4319b391f856e60923da66c72",
               "e84df683ceba7ec39f927ac36ecb5d6ca252bdbb396de802ddb8de94f99d0cf0"),
    "check":("b28a22e2a7148a9da15c7cf020c9046d2841a88dcf37432a1d7c7625844783db",
             "69b2ef036bbfc01d0edcd5c23e63a936de538e93e9fdfca5a2cea44221f9da46"),
    "review":("4d6db420f08c9e7803d849ecfc040464b6f8b79f7d09d218730a8a5d65bb62a7",
              "3dcebe803346b10e1b71b4a50ab6a352a9fef30bed36324d52dfdc9118852190"),
}
REVIEW = "864255646f3b08bbfb68cd6574e2ea833ea05ab1500d8ff37612980cf11369dd"
CHECKS = "a9d15896e5d179d62206a16864de1812ea610500967e30827062759bdebc9733"
TRACES = "9637b86f86a6b492237926f5bcefd2b1b187cdf9d948cdf01a982f2daca417c2"


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    header,expected = ARCHIVES[mode]
    if path.resolve()==HERE/"profiles"/path.name or key(rows[0])==header:
        require(checksum==expected,"changed archived recording")
    seconds = rows[-1]["seconds"]
    require(report.number(seconds,True) and seconds<(1800 if mode=="review" else 900),"duration")
    report.check_load(rows[0])
    return rows


def header(meta,mode):
    report.check_environment(meta)
    require(meta["mode"]==mode and meta["sources"]==trial.sources()
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python","node")),"metadata")
    images(meta,STAMPS)
    return {k:v for k,v in meta.items() if k not in ("mode","load")}


def images(meta,stamps):
    report.check_load(meta)
    frozen = report.baseline()
    controls = dict(frozen[2]["controls"])
    del controls["profile_fingerprint"]
    private = {b:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for b,s in stamps.items()}
    require(meta["flags"]==run.FLAGS and same(meta["strict"],controls)
            and same(meta["private"],private),"metadata")
    builds = meta["builds"]
    require(set(builds)==set(meta["clients"])==set(BUILDS) and set(meta["tours"])==set(BUILDS[:2]),
            "missing build")
    for n in BUILDS[2:]:
        report.check_builds([builds[k] for k in (*BUILDS[:2],n)],
                            [run.BASE,cases.PARENT,cases.PARENT],frozen[1]["builds"][0])
    owners = records.known().copy()
    for n in BUILDS:
        tools = dict(builds[n]["executables"])
        tools[trial.CLIENT] = meta["clients"][n]
        if n in BUILDS[:2]:
            tools[trial.builds.TOUR] = meta["tours"][n]
            if "live" in meta:
                tools[extra.LIVE] = meta["live"][n]
        if n=="timed":
            tools[trial.builds.CLOCK] = meta["clock"]
        for path,image in tools.items():
            role = path,stamps.get(n,records.ORIGINAL)
            require(report.hex_id(image) and owners.setdefault(image,role)==role,"image role")


def cumulative(rows,meta):
    info = rows[0]
    require(info["seed"]==cases.SEED and info["sources"]==review.sources()
            and same(info["strict"],meta["strict"]) and set(info["clients"])==set(BUILDS[:2])
            and same(info["builds"],{n:meta["builds"][n] for n in BUILDS[:2]}),"review build")
    for clients in info["clients"].values():
        require(set(clients)=={review.states.CLIENT,review.lazy.EXTRA,review.projects.CLIENT,
                               review.projects.h.CLIENT} and all(map(report.hex_id,clients.values())),
                "review clients")
    old = list(review.reference())
    require(len(old)==763 and same(rows[1:-25],old),"prior answers")
    counts = Counter()
    for row,(name,j,want) in zip(rows[-25:-1],cases.holdout(),strict=True):
        require(name==row["name"] and row["input"]==digest(j),"holdout question")
        review.holdout(j,want,row["result"])
        counts[row["result"]["status"]] += 1
    require(digest(rows[1:-1])==REVIEW,"changed cumulative check")
    return dict(previous=len(old),holdout=counts,seconds=rows[-1]["seconds"])


def answers(rows):
    results,summary = {},{}
    for row,(name,j,want,_) in zip(rows[:-1],cases.jobs(),strict=True):
        require(name==row["name"] and row["input"]==digest(j),"wrong question")
        result = row["result"]
        oracle.check(name,j,want,result)
        ref = dict(input=digest(j),response=digest(result),status=want,op=j["op"])
        if "wire" in result:
            ref["bytes"] = len(result["wire"].encode())
            evidence = json.loads(result["wire"])["evidence"][1]
            if "work" in evidence:
                ref["reported_work"] = evidence["work"]
        if "rows" in result:
            ref["bytes"] = sum(len(w.encode()) for op,_,w in result["rows"] if op!="refused")
        if j["op"]=="legacy":
            oracle.reference(name,want,row["js"])
            ref["js"] = row["js"]
        if j["op"]=="core":
            ref["contract"] = next(c["expected"] for c in cases.CORPUS if c["id"]==j["name"])
        summary[name] = ref
        results[name] = result
    require(rows[-1]["records"]==run.digest(oracle.tour(results)),"tour records")
    require(digest([results,rows[-1]])==CHECKS,"changed record, refusal or tour")
    return summary


def memory(row):
    require(type(row["live_words"]) is type(row["peak_kib"]) is int and
            0<row["live_words"]*8<=row["peak_kib"]*1024<=768*1024**2,"memory")


def costs(rows,summary,seconds):
    values = {}
    elapsed = 0
    for (_,spec),row in zip(trial.schedule("cost"),rows,strict=True):
        name = spec["name"]
        ref = summary[name]
        bind(row,spec,ref,{"stages","peak_kib","live_words"})
        memory(row)
        stages = {"ask"}
        if "bytes" in ref and ref["op"]!="tour":
            stages.update(("check","export","replay"))
        require(set(row["stages"])==stages,"missing stage")
        report.check_stages(row["stages"],name,spec["batch"],row["process_ms"])
        records.check_duration(row)
        elapsed += row["process_ms"]
        values[name,spec["order"],spec["i"],spec["build"]] = dict(report.measures(row))
    require(elapsed<=seconds*1000,"impossible cost duration")
    for name,ref in summary.items():
        def compare(metric):
            pairs = [[[values[name,o,i,b][metric] for b in BUILDS[:2]] for i in range(9)] for o in range(2)]
            control = study.calibration(pairs) if all(a for series in pairs for a,_ in series) else None
            return dict(control=control,series=[report.paired(p,False) for p in pairs])
        ref["costs"] = {k:compare(k) for k in values[name,0,0,BUILDS[0]]}


# Group only operations using a common kernel. Keep raw costs separate.
KERNELS = {
    "saturation":{"saturate":"pairs"},
    "categorical":{"closure":"lookups"},
    "display":{"display":"nodes"},
    "equivalence":{"equivalence":"rows"},
    "interpretations":{"finite":"unrank","recheck":"unrank"},
    "counts":{"counts":"children"},
    "binary":{"binary":"steps","binary_check":"steps"},
    "modal":{"modal":"paths","modal_check":"checks"},
    "enumeration":{"paths":"arms"},
    "path replay":{"path_check":"opposed"},
    "path model":{"path_model":"opposed"},
    "substitutions":{"synthetic":"trials","instantiate":"trials"},
}
FLOORS = {"cpu_ms":1,"allocated":2**20}


def overhead(rows):
    for i,row in zip(range(9),rows,strict=True):
        require(row["first"]==("wrapped" if i%2 else "plain") and row["plain"]["inside_us"]==0,
                "clock order")
        for label in ("wrapped","plain"):
            sample = row[label]
            require(set(sample)=={"us","bytes","inside_us"} and
                    all(map(report.number,sample.values())) and 0<sample["us"]>=sample["inside_us"],
                    "empty span")
    return dict(cpu_ms=max(row["wrapped"]["us"] for row in rows)/1000,
                allocated=max(row["wrapped"]["bytes"] for row in rows))


def stages(row,counting,additional=()):
    metrics = ("cpu_ms","allocated")
    require(all(report.number(row[k],True) for k in metrics)
            and row["cpu_ms"]*row["batch"]<=row["process_ms"],"profile total")
    known = set().union(*KERNELS.values())|{"other"}|set(additional)
    require(set(row["stages"])<=known,"unknown stage")
    counts = {}
    for name,stage in row["stages"].items():
        require(set(stage)=={"calls","cpu_ms","allocated","events"} and
                type(stage["calls"]) is int and stage["calls"]>=0 and
                (stage["calls"]==0)==(name=="other") and all(report.number(stage[k]) for k in metrics),
                "stage value")
        events = stage["events"]
        require(type(events) is dict and all(type(x) is int and x>=0 for x in events.values())
                and (counting or not events),"event count")
        counts[name] = dict(calls=stage["calls"],**events)
    require(all(sum(s[k] for s in row["stages"].values())<=row[k]+1e-8 for k in metrics),
            "overlapping profile")
    return counts


def profiles(rows,summary,seconds):
    empty = overhead(rows[:9])
    elapsed = 0
    events = {}
    for (_,spec),row in zip(trial.schedule("profile"),rows[9:],strict=True):
        name = spec["name"]
        ref = summary[name]
        bind(row,spec,ref,{"stages","peak_kib","live_words","cpu_ms","allocated"})
        elapsed += row["process_ms"]
        memory(row)
        counting = spec["build"]=="counts"
        counts = stages(row,counting)
        if counting:
            events[name] = ref["events"] = counts
            ref["charged"] = sum(s.get("work",0) for s in counts.values())
            if "reported_work" in ref:
                require(ref["reported_work"]==ref["charged"],"reported work")
            ref["profiles"] = []
        else:
            require({k:s["calls"] for k,s in counts.items()}==
                    {k:s["calls"] for k,s in ref["events"].items() if s["calls"]},"span counts")
            ref["profiles"].append({k:row[k] for k in ("stages","cpu_ms","allocated")})
    require(elapsed<=seconds*1000,"impossible profile duration")
    require(digest(events)==TRACES,"different operations or charges")
    return empty


def screen(ref,empty):
    # Ratios come only from within a process, never from a timer
    # divided by another build's total. CPU zeros keep small cases cold.
    counts = ref["events"]
    spans = sum(s["calls"] for s in counts.values())
    def value(row,field,k):
        return row["stages"].get(field,{}).get(k,0)
    result = {}
    for metric,floor in FLOORS.items():
        strict = [s["candidate"][1] for s in ref["costs"]["ask."+metric]["series"]]
        profiles = ref["profiles"]
        remaining = [1-sum(s[metric] for s in p["stages"].values())/p[metric] for p in profiles]
        cost = [empty[metric]*spans/p[metric] for p in profiles]
        hits = []
        groups = {}
        for kernel,points in KERNELS.items():
            if counts.keys().isdisjoint(points):
                continue
            events = sum(counts.get(k,{}).get(e,0) for k,e in points.items())
            shares = [sum(value(p,k,metric) for k in points)/p[metric] for p in profiles]
            groups[kernel] = dict(events=events,shares=shares)
            if min(strict)>=floor and min(shares)>.5 and events>=32 and max(cost)<.1:
                hits.append(kernel)
        result[metric] = dict(medians=strict,residual=remaining,overhead=cost,groups=groups,
                              above=min(strict)>=floor,hits=hits)
    return result


def assess(summary,empty):
    hits,large = {},[]
    for name,ref in summary.items():
        scores = ref["screen"] = screen(ref,empty)
        if ref["op"]=="tour" or ref["status"] in ("outside_fragment","resource_limit"):
            continue
        for metric,s in scores.items():
            if s["above"] and not s["hits"]:
                large.append([name,metric])
            for kernel in s["hits"]:
                hits.setdefault(kernel,{}).setdefault(name,[]).append(metric)
    return dict(hits=hits,inspect=large,empty=empty)


def supplement(rows,summary):
    meta = rows[0]
    require(meta["parent"]==cases.PARENT and meta["sources"]==extra.sources() and
            set(meta["live"])==set(BUILDS[:2]),"supplement metadata")
    images(meta,SPLIT)
    elapsed = 0
    for (_,spec),row in zip(extra.schedule(),rows[1:-1],strict=True):
        name = spec["name"]
        ref = summary[name]
        build = spec["build"]
        elapsed += row["process_ms"]
        if build in BUILDS[:2]:
            bind(row,spec,ref,{"words"})
            before,held,after = row["words"]
            require(all(type(x) is int and 0<x<768*1024**2//8 for x in row["words"]),"live words")
            sample = dict(held_delta=held-before,released_delta=after-before)
            ref.setdefault("live_deltas",{}).setdefault(build,[]).append(sample)
            continue
        bind(row,spec,ref,{"stages","peak_kib","live_words","cpu_ms","allocated"})
        memory(row)
        counts = stages(row,build=="counts",("rebuild",))
        expected = int(ref["status"]=="yes")
        require(all(counts.get(k,{}).get("calls",0)==expected for k in ("counts","rebuild")),
                "split coverage")
        if build=="counts":
            if expected:
                require(counts["counts"]==counts["rebuild"],"different reconstruction")
            ref["split"] = dict(events=counts.copy(),profiles=[])
            if expected:
                combined = Counter(counts["counts"])+Counter(counts.pop("rebuild"))
                counts["counts"] = dict(combined)
            require(same(counts,ref["events"]),"combined counts")
        else:
            ref["split"]["profiles"].append(row["stages"])
    require(elapsed<=rows[-1]["seconds"]*1000,"supplement duration")


def validate(directory):
    check = read(directory,"check")
    meta = header(check[0],"check")
    summary = answers(check[1:-1])
    prior = cumulative(read(directory,"review"),meta)
    elapsed = dict(check=check[-1]["seconds"])
    for mode in ("profile","cost"):
        rows = read(directory,mode)
        require(same(header(rows[0],mode),meta),"different builds")
        elapsed[mode] = rows[-1]["seconds"]
        if mode=="profile":
            empty = profiles(rows[1:-1],summary,elapsed[mode])
        else:
            costs(rows[1:-1],summary,elapsed[mode])
    if directory.resolve()==HERE/"profiles" or (directory/"supplement.jsonl").is_file():
        rows = read(directory,"supplement")
        supplement(rows,summary)
        elapsed["supplement"] = rows[-1]["seconds"]
    return dict(assessment=assess(summary,empty),seconds=elapsed,cumulative=prior,cases=summary)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
