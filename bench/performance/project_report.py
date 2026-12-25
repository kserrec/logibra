"""Offline validation and paired distributions for Step 42.3."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project_trial as trial
from project_trial import BUILDS,cases,run,records,history_report as history
from common import encode,require
import ground_report
import report

MODES = ("checks","review","costs")
STAMPS = {
    "reuse":"logibra-sha256:96ff0cd978e3918a760617a31ddc21aa08d5e8ab647d27f025e9d15845de1eb2",
    "seen":"logibra-sha256:e95ddf60746206498530f4304b81c94825e918f5f9c13552e6e2fcad647eda9d",
    "seen_reuse":"logibra-sha256:d5fe8d74aafbe6764cc831de9b424f6a862f818bf8c4b59582e1331a7522d7b3",
}
ARCHIVES = {
    "checks":("ed53da8caebfc39ee55af191d91229eeb5ee837979e02d269e82a58f28f3eed5",
              "3b26911bf800da370c971a2e2395265fb19b13bb45359b30608d62aa477d7827"),
    "review":("078d10e9bf00160d83b5afa3aa65e3363d92b6b550e544809378a3c63a99385c",
              "5d4100f6d6b93d908d2f704ae777b4e1e96e93f52dee47b217eed564d5e2146a"),
    "costs":("0d84cca3edac0e9bc0e1c9ba770f86a8d9464ede6ed0cd6eca6bce20d1f66f69",
             "f03ef9847252b0921be8815ae58d76f3d9f095d52a20ac1c4d48c9a56ddcd42c"),
}
JOBS = "473578f2385d320dae7b8a658e65400ddf828b3b2976ce7d2901bb5f6b49e641"
HOLDOUT = "1352c97da0a6f311932dea2d7141cda38cadac56f901bc5e13d2068f5ebe764c"


def header(meta,mode):
    report.check_environment(meta)
    report.check_load(meta)
    base = report.baseline()
    strict = dict(base[2]["controls"])
    del strict["profile_fingerprint"]
    private = {n:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for n,s in STAMPS.items()}
    require(meta["mode"]==mode and meta["sources"]==trial.sources() and meta["flags"]==run.FLAGS
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and history.same(meta["strict"],strict) and history.same(meta["private"],private)
            and meta["seed"]==cases.SEED and meta["tag"]==trial.builds.TAG
            and report.hex_id(meta["installed"]),"experiment metadata")
    builds = meta["builds"]
    require(set(builds)==set(meta["clients"])==set(BUILDS) and
            set(meta["history"])==set(BUILDS[:2]),"build roles")
    owners = records.known().copy()
    history.register(owners,history.read(HERE/"history","first")[0])
    for observer in BUILDS[3:]:
        report.check_builds([builds[n] for n in ("original","reviewed",observer,"reuse")],
                            [run.BASE]+[trial.PARENT]*3,base[1]["builds"][0])
    for name,stamp in trial.compilers(meta).items():
        images = dict(builds[name]["executables"])
        images[trial.CLIENT] = meta["clients"][name]
        if name in meta["history"]:
            images[trial.h.CLIENT] = meta["history"][name]
        for path,digest in images.items():
            role = path,stamp
            require(report.hex_id(digest) and owners.setdefault(digest,role)==role,"different executable role")
    return {k:v for k,v in meta.items() if k not in ("load","mode")}


def roster(meta,observed):
    engines = {"installed":meta["installed"]}
    engines.update({n:meta["builds"][n]["executables"][run.ENGINE] for n in BUILDS[:3]})
    require(set(observed) in (set(engines),set(engines)|{"active"}),"roster clients")
    for name,info in observed.items():
        if name=="active":
            require(report.hex_id(info["engine"]) and report.hex_id(info["output"])
                    and type(info["exit"]) is int,"active installation")
            if info["status"]!="ok":
                require(info["status"] in ("failed","unsupported") and info["error"]
                        and (info["status"]!="unsupported" or 'unknown cmd "embed"' in info["error"]),
                        "ambient result")
                continue
        require(history.same(info,dict(status="ok",exit=0,engine=engines.get(name,info["engine"]),
                                       output=run.digest(trial.roster_text()))),"roster result")


def profile(trace):
    stats = Counter()
    seen = Counter()
    for item in trace:
        if item.startswith("@"):
            continue
        kind,text = item.split(" ",1)
        stats[kind] += 1
        if kind=="read":
            stats["bytes_read"] += int(text.split()[-1])
        if kind=="compile":
            stats["compiled_bytes"] += int(text.split()[0])
            seen[text] += 1
    stats["repeated_compilations"] = sum(n-1 for n in seen.values())
    return dict(stats)


def error(name,j,f,want,row):
    d = row["error_detail"]
    require(d["kind"]==want and d["message"] and "wire_sha256" not in row and
            row["traces"]["seen"]==row["traces"]["seen_reuse"],"different refusal")
    if f is None:
        key = [d[k] for k in ("record","field","line","column")]
        expected = {"csv-bad":[2,"reads",3,2],"json-bad":[2,"reads",None,None],
                    "import-over":[None]*4}
        require(history.same(key,expected[name]),"data error location")
        return
    path = {"missing-import":cases.ENTRY,"precedence":"people.tfl"}.get(name,j["path"])
    require(d["path"]==path,"diagnostic path")
    token = {"missing-import":'@import People ".././people.tfl"',"precedence":"Missing",
             "missing-data":'"roster.csv"',"duplicate":'"./roster.csv"',"overlap":'"./people.tfl"',
             "outside":'"../main.tfl"',"data-over":'"roster.csv"'}.get(name)
    if token:
        text = f[cases.MANIFEST] if path==j["path"] else f[path]
        index = text.index(token)
        line = text[:index].count("\n")+1
        start = index-text.rfind("\n",0,index)
        stop = len(token)
        expected = [line,start,[[index,line,start],[index+stop,line,start+stop]],text.splitlines()[line-1]]
    else:
        expected = [None]*4
    require(history.same([d[k] for k in ("line","column","span","excerpt")],expected),
            "wrong diagnostic location "+name)


def sample(meta,row,name,j,f,want):
    require(row["name"]==name and row["input"]==trial.dig([j,f]) and report.hex_id(row["raw"])
            and set(row["traces"])==set(BUILDS[3:]),"different input")
    if want in ("file","name_resolution","resource_limit","syntactic"):
        error(name,j,f,want,row)
        return dict(refusal=want)
    req = cases.expected_request(j,f,want)
    raw = encode(req).encode()
    expected = {b:cases.fingerprint(c,f) for b,c in trial.compilers(meta).items()} if f else {}
    require(row["source_id"]=="sha256:"+run.digest(b"logibra-evidence-1\0"+raw)
            and row["operation"]==req[0] and row["request_bytes"]==len(raw)
            and row["pins"]==expected and row["state"]==cases.outcome(want)
            and row["snapshot"]==(None if f else cases.snapshot(j)),"identity or state "+name)
    require(len(row["work"])==2 and all(history.positive(x) and x<=8000000 for x in row["work"])
            and (f or row["work"][0]==abs(want)) and history.positive(row["evidence_bytes"])
            and row["evidence_bytes"]+len(raw)<row["bytes"]<=16*1024**2
            and report.hex_id(row["wire_sha256"]),"bad work or size")
    for build,trace in row["traces"].items():
        require(trace==cases.trace(j,f,want,build=="seen_reuse"),"wrong parser or read sequence")
    return dict(state=row["state"],work=row["work"],bytes=row["bytes"],
                **{n:profile(log) for n,log in row["traces"].items()})


def checks(meta,rows):
    roster(meta,rows[0]["roster"])
    summaries = {}
    for r,spec in zip(rows[1:-1],cases.jobs(),strict=True):
        summaries[spec[0]] = sample(meta,r,*spec)
    by_name = {r["name"]:r for r in rows[1:-1]}
    common = by_name["shared"]
    for name in ("relocated","normalized","manifest-limit","data","json","data-limit","edited",
                 "moved","reordered"):
        row = by_name[name]
        require((row["pins"]==common["pins"])==(name in ("relocated","normalized","manifest-limit"))
                and (row["wire_sha256"]==common["wire_sha256"])==(name not in ("edited","moved","reordered")),
                "changed equivalence class "+name)
    for size in ("2","changed","16","64"):
        a,b = (by_name[fmt+"-"+size] for fmt in ("csv","json"))
        require(a["wire_sha256"]==b["wire_sha256"] and a["snapshot"]!=b["snapshot"],"roster pair")
    cli = [[n,b,by_name[n]["wire_sha256"]] for n in
           ("shared","relocated","data","edited","moved","reordered","json") for b in BUILDS[:3]]
    require(rows[-1]==dict(cli=cli),"CLI checks")
    require(trial.dig(rows[1:])==JOBS,"changed answers or work")
    return summaries,by_name


def review(rows):
    anchors = trial.replay.anchors()
    signed = {r["case"]:r["wire_sha256"] for r in report.read(HERE/"signed.jsonl") if "boundaries" in r}
    expected = {name:signed[name] for name in trial.signed_scan.CASES}
    for kind,size in run.GRID:
        name = f"{kind}-{size}"
        expected[name] = anchors[name]["wire_sha256"]
    require(history.same(rows[0],dict(grid=expected,suffix=trial.suffix_report.validate(HERE/"suffix")["total"])),
            "earlier controls")
    frozen = history.read(HERE/"history","first")[2:-1]
    for old,r in zip(frozen,rows[1:1+len(frozen)],strict=True):
        require(history.same(r,{k:old[k] for k in ("name","answers","requests","observations")}),
                "application history")
    fresh = rows[1+len(frozen):]
    total = Counter()
    for r,(name,events,case) in zip(fresh,trial.holdout(),strict=True):
        require(name==r["name"] and r["requests"]==run.digest(trial.h.messages(events))
                and report.hex_id(r["answers"]),"holdout identity")
        for e,obs in zip(events,r["observations"],strict=True):
            state = history.history(e,case)[2]
            require(len(obs)==5 and obs[0]==state and all(map(history.positive,obs[1:]))
                    and max(obs[1:4])<=8000000 and obs[-1]<=16*1024**2,"holdout observation")
            total[state] += 1
    require(trial.dig(fresh)==HOLDOUT,"holdout work or proof")
    return dict(grid=len(expected),histories=len(frozen),events=sum(len(r["observations"]) for r in frozen),
                holdout=len(fresh),states=total)


def measurement(row,spec,reference):
    expected = dict(spec,input=reference["input"],identity=reference["work"])
    require(set(row)==set(expected)|{"metrics","live","peak"} and
            history.same(expected,{k:row[k] for k in expected}),"job order or charges")
    trial.suffix_report.memory(row["live"],row["peak"])
    values = dict(live=row["live"],peak=row["peak"])
    metrics = row["metrics"]
    require(set(metrics)=={"prepare","apply","full"},"missing stage")
    for name,stage in metrics.items():
        require(set(stage)=={"allocated","cpu_ms","wall_ms","major_gc","minor_gc"} and
                all(type(stage[k]) is int and stage[k]>=0 for k in ("major_gc","minor_gc")),
                "stage fields or collection counts")
        for k in ("allocated","cpu_ms","wall_ms"):
            require(report.number(stage[k],True),"invalid measurement")
            values[name+"."+k] = stage[k]
    elapsed = records.duration(metrics.values(),spec["batch"])
    require(elapsed<=12000,"child duration")
    return elapsed,values


def costs(rows,seconds,jobs):
    samples = {}
    elapsed = 0
    for spec,r in zip(trial.schedule(),rows,strict=True):
        key = spec["case"],spec["group"],spec["series"],spec["repeat"],spec["build"]
        span,samples[key] = measurement(r,spec,jobs[spec["case"]])
        elapsed += span
    require(elapsed<=seconds*1000,"impossible total duration")
    def pairs(case,metric,group,builds):
        return [[[samples[case,group,i,k,b][metric] for b in builds]
                 for k in range(9)] for i in range(2)]
    def compare(case,metric):
        return ground_report.decision(pairs(case,metric,"control",BUILDS[:2]),
                                      pairs(case,metric,"trial",BUILDS[1:3]))
    return {case:{metric:compare(case,metric) for metric in next(iter(samples.values()))}
            for case in cases.TIMED}


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,digest = records.read(path)
    require(report.number(rows[-1]["seconds"],True) and rows[-1]["seconds"]<900,"run duration")
    key,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"project"/path.name or history.key(rows[0])==key:
        require(digest==archive,"changed archived recording")
    return rows


def validate(directory):
    series = {mode:read(directory,mode) for mode in MODES}
    a,b,c = (series[k] for k in MODES)
    headers = [header(rows[0],mode) for mode,rows in series.items()]
    require(all(history.same(x,headers[0]) for x in headers),"mixed experiments")
    outcomes,jobs = checks(a[0],a[1:-1])
    summary = review(b[1:-1])
    timings = costs(c[1:-1],c[-1]["seconds"],jobs)
    return dict(roster=a[1]["roster"],outcomes=outcomes,review=summary,metrics=timings,
                seconds={mode:rows[-1]["seconds"] for mode,rows in series.items()})


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
