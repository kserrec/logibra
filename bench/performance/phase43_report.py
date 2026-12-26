"""Offline validation for Step 43.11. See phase43-protocol.md."""
from collections import Counter
import importlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import phase43_review as trial
import phase43_gates as gates
import phase41_records as records
from phase43_review import builds,fresh,digest,encode,report,run,require,STRICT
from regions_report import same,key

ARCHIVE = HERE/"phase43"
ARCHIVES = {
    "cost":("d9ffe9ab9a74c75beccbe69b9d665c3a08f3da104f94817a16c29564c0ceffdd",
              "b9d5438bf6f8a273cbb0591c6124f4a36619d909f89d10f1a341d6d64f9f50dc"),
    "review":("520c70cad1d36a145724406714395a43d2a64e18db77c2adc0c7f78c8ba0922a",
              "7015aad7ec67255ef23231b92655d03eac99fbb2985476db411401ff47cf967d"),
    "recheck":("549fab70a9b640ecbbfba989036302d4a1c100104d8020ec5fa3e84aec2cfbd5",
              "068ca2ad5f511cff838918804ec78eeedb4d8b34d7029a1960fb13f4406e34a4"),
    "holdout":("492658a14f377b016f869d6d0a2d15ee153a74cfbb81f42bf072f7b9d67fe81c",
              "4e2e91e0a72f7f5c6930d2c679f167fa8c441dc7b40de1215098b289ac6e12ef"),
}
HISTORY = [
    "519f7321f596cda527cdedf40b7728c35f138987","bee45bf6c1672e9f3af4a53dbcf396e175cdd8c0",
    "3aa137b6e45fb1c6e3ff673713bf10c9631737ab","e81af97aa547ff0868ab275eaf7d86f7866ad7d5",
    "391fa9e5616c7b8ff46da81ec7c8cd1a38eed1b7","45cbc0e2cced424a0ce55f3646e5cef11f5d8bfe",
    "d507dcf93ffa466dfec0cbe1d54a83d0bf7c9e08","b4f5e9c685c956a0843bb8eeb79e212c447cd21f",
    "f749f57a3e88ee4a432a1f8843b366b83fd16253",builds.PARENT]
INPUTS = {
    "holdout":"6d31bb91ba46801493847ebd53cc81f865b50327417c9e79ff65eefbb6e03c7c",
    "recheck":"9c36bd3d681e8aaafcf0ddd442171ee0db382aff327506bd7299d1b487fbadc4",
}
ANSWERS = {
    "holdout":"bdf2f94a3eb82811ec728d0deee9544cd5d7abaaa387b68fa9d819d2742fcb50",
    "recheck":"6de6812fc28d67549dadb5113f99853709c7b48ea377f21a62d352a72e961afb",
}
STOPPED = "33eda8eaa3ea0de7e456b4ffef72c022861660af5c358bdad61e3a9599e5ea05"
FOCUS = {
    "lazy":"width-13","states":"tight-width-6","ranks":"finite-3","cancel":"chain-16",
    "pairs":"abstain-8","transitions":"general-32","flags":"copies-8","triples":"transfer-E-24",
}


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    if mode in ARCHIVES:
        first,expected = ARCHIVES[mode]
        if path.resolve()==ARCHIVE/path.name or key(rows[0])==first:
            require(checksum==expected,"changed archive")
    seconds = rows[-1]["seconds"]
    require(report.number(seconds,True) and seconds<(900 if mode=="cost" else 1800),"duration")
    return rows


def header(info,mode):
    report.check_load(info)
    report.check_environment(info)
    seed = fresh.RECHECK if mode=="recheck" else fresh.SEED
    ref = report.baseline()
    controls = dict(ref[2]["controls"])
    del controls["profile_fingerprint"]
    require(info["mode"]==mode and info["seed"]==seed and roles.sources(info["sources"],builds.sources())
            and info["history"]==HISTORY and info["flags"]==run.FLAGS
            and set(info["builds"])==set(info["tools"])==set(STRICT)
            and same(info["strict"],controls)
            and all(isinstance(info[k],str) and info[k] for k in ("cpu","node","python")),"metadata")
    report.check_builds([info["builds"][n] for n in STRICT],[run.BASE,builds.PARENT],ref[1]["builds"][0])
    owners = roles.known().copy()
    for n in STRICT:
        require(set(info["tools"][n])==set(builds.TOOLS),"missing client")
        for path,image in {**info["tools"][n],**info["builds"][n]["executables"]}.items():
            role = path,records.ORIGINAL
            require(report.hex_id(image) and owners.setdefault(image,role)==role,"image role")
    return {k:v for k,v in info.items() if k not in ("mode","load","seed")}


def prior(rows):
    it = iter(rows)
    for expected in trial.previous():
        require(next(it,None)==dict(prior=digest(expected)),"43.4 cumulative replay")
    groups,edits = {},Counter()
    inputs = set()
    for family in ("profiles",*trial.STUDIES):
        counts = Counter()
        for name,j,result,old in trial.jobs(family):
            row = next(it,None)
            require(same(row,trial.row_for(family,name,j,result,old)),("named case",family,name))
            counts[row["status"]] += 1
            inputs.add(row["input"])
            if "controls" in row:
                damage = trial.STUDIES[family].oracle.damage
                wire = result["wire"]
                if family=="ranks":
                    edits[family] += len(damage(j,wire))
                elif family=="cancel":
                    edits[family] += len(damage(name,j,wire))
                else:
                    edits[family] += len(damage(wire))
        groups[family] = counts
    require(next(it,None)==trial.historical()[-1],"standalone tour")
    grid = {}
    for family,data,expected,_,count in trial.special():
        require(same(next(it,None),dict(direct=family,count=count,input=run.digest(data),
                                        response=run.digest(expected))),"direct controls")
        grid[family] = count
    require(next(it,None) is None,"extra comparison")
    return dict(earlier=len(trial.previous()),named=groups,distinct_inputs=len(inputs),
                damaged=edits,direct=grid)


def stopped(holdout):
    raw = (ARCHIVE/"stopped.jsonl").read_bytes()
    require(run.digest(raw)==STOPPED,"stopped recording")
    rows = [trial.decode(line) for line in raw.splitlines()]
    require(rows[-1]==dict(completed=False,error="parents",timeout=False)
            and len(rows)==44 and encode(rows[1:-1])==encode(holdout[:42]),"different prefix")
    return len(rows)-2


def questions(mode,rows):
    specs = list(fresh.jobs(fresh.RECHECK if mode=="recheck" else fresh.SEED))
    require(digest(specs)==INPUTS[mode],"changed predictions")
    summary = {}
    for row,spec in zip(rows,specs,strict=True):
        family,i,j,want = spec
        r = row["result"]
        require(encode(row)==encode(dict(family=family,i=i,request=j,want=want,result=r)),"case order or input")
        fresh.verify(spec,r)
        ref = dict(input=digest(j),response=digest(r),status=r["status"])
        if "wire" in r:
            data = trial.decode(r["wire"])["evidence"][1]
            ref["bytes"] = len(r["wire"].encode())
            if "work" in r or "work" in data:
                ref["work"] = r.get("work",data.get("work"))
            if "verify_work" in r:
                ref["verify_work"] = r["verify_work"]
        summary[f"{family}-{i}"] = ref
    require(digest(rows)==ANSWERS[mode],"changed answers")
    return dict(outcomes=Counter(r["status"] for r in summary.values()),
                bytes=sum(r.get("bytes",0) for r in summary.values()),cases=summary)


def costs(rows,cases,results,seconds):
    it = iter(rows)
    total = 0
    for idx,(family,i,j,_) in enumerate(fresh.jobs()):
        ref = cases[f"{family}-{i}"]
        ref["observations"] = {}
        result = results[idx]
        numerical = family=="credentials"
        if numerical:
            result = trial.lazy.plain(result)
        for build in STRICT[::1 if idx%2==0 else -1]:
            row = next(it,None)
            keys = ("family","i","build","input","response","batch")
            spec = dict(family=family,i=i,build=build,input=digest(j),response=digest(result),batch=4)
            memory = {"live","peak"} if numerical else {"words","live_words","peak_kib"}
            require(row is not None and same({k:row.get(k) for k in keys},spec) and
                    set(row)==set(keys)|memory|{"stages","process_ms"},"diagnostic binding")
            ms = row["process_ms"]
            require(report.number(ms,True) and ms<=12000,"process duration")
            total += ms
            stages = {"ask"}
            if "wire" in result:
                stages.update(("check","export","replay"))
                if numerical:
                    stages.add("verify")
            require(set(row["stages"])==stages,"diagnostic stages")
            report.check_stages(row["stages"],family,4,ms)
            records.check_duration(row)
            if numerical:
                trial.profiles.memory(dict(live_words=row["live"],peak_kib=row["peak"]))
            else:
                trial.profiles.memory(row)
                require(len(row["words"])==3 and all(type(x) is int and 0<x<768*1024**2//8
                                                      for x in row["words"]),"retention")
            ref["observations"][build] = {k:v for k,v in row.items() if k not in keys}
    require(next(it,None) is None and total<=seconds*1000,"diagnostic coverage or duration")


def studies(meta):
    # No reinterpretation of the older timing rules or the private
    # capacity ceiling. Read each original report using its own code.
    result = {}
    parents = [builds.START,*HISTORY[:-1]]
    for step,parent,revision in zip(builds.STEPS,parents,HISTORY,strict=True):
        reader = importlib.import_module(step+"_report")
        data = reader.validate(HERE/step)
        h = reader.read(HERE/step,"check")[0]
        require(h["builds"]["original"]["commit"]==run.BASE and h["builds"]["reviewed"]["commit"]==parent
                and same(h["strict"],meta["strict"]),"historical comparator")
        info = dict(commit=revision,parent=parent,cases=len(data["cases"]))
        if step=="profiles":
            info["hotspots"] = data["assessment"]["hits"]
        if step in FOCUS:
            variant = list(h["builds"])[2]
            private = h["private"][variant]
            require(private["old_pin"]=="different_build" and
                    private["fingerprint"]!=meta["strict"]["fingerprint"],"compiler identity")
            case = data["cases"][FOCUS[step]]
            first = "costs" if step in ("lazy","states") else "cost"
            info.update(candidate=variant,private=private,focus=FOCUS[step],
                        metrics={series:{k:case[series][k] for k in ("ask.allocated","ask.wall_ms")}
                                 for series in (first,"repeat")})
            if step in trial.STUDIES:
                require(data["strict_v1"] is False,"changed adoption decision")
                info.update(alerts=data["alerts"],targets=data["targets"])
        result[step] = info
    return result


def validate(directory):
    data = {m:read(directory,m) for m in trial.MODES}
    headers = [header(rows[0],m) for m,rows in data.items()]
    require(all(same(h,headers[0]) for h in headers),"different builds")
    meta = headers[0]
    seconds = {m:rows[-1]["seconds"] for m,rows in data.items()}
    review = prior(data["review"][1:-1])
    samples = {m:questions(m,data[m][1:-1]) for m in INPUTS}
    fresh_inputs = {c["input"] for s in samples.values() for c in s["cases"].values()}
    earlier = {r["input"] for r in [*trial.previous(),*data["review"]] if "input" in r}
    require(len(fresh_inputs)==144 and not fresh_inputs.intersection(earlier),"overlap")
    prefix = stopped(data["holdout"][1:-1])
    answers = [r["result"] for r in data["holdout"][1:-1]]
    costs(data["cost"][1:-1],samples["holdout"]["cases"],answers,seconds["cost"])
    return dict(strict=meta["strict"],history=studies(meta),review=review,
                holdouts=samples,stopped_prefix=prefix,seconds=seconds,archived_gates=gates.archived())


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
