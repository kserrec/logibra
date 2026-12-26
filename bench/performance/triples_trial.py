"""Step 43.10. Collect the complete comparison in a new directory."""
from pathlib import Path
import json
import os
import platform
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import triples_builds as builds
import triples_oracle as oracle
from triples_oracle import cases
import profiles_trial as prior
from triples_builds import BUILDS,CLIENT,EXTRA,run,require
from profiles_trial import digest,encode,report,record

LIVE = builds.retention.LIVE
PAIRS = dict(control=BUILDS[:2],trial=BUILDS[1:3])


def sources():
    paths = ("triples-protocol.md","triples_builds.py","triples_trial.py",
             "triples_cases.py","triples_oracle.py","triples_guard.ml","triples_trace.py",
             "triples_checks.ml","triples_trace.ml","profiles_cases.py",
             "profiles_report.py","profiles/check.jsonl","profiles/profile.jsonl",
             "ground_report.py","study.py","profiles_supplement.py")
    return {**builds.retention.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def observed(work,meta,n,mode,data):
    exe,key = (CLIENT,"clients") if mode=="trace" else (EXTRA,"tools")
    require(run.digest((work/n/exe).read_bytes())==meta[key][n],"observer image")
    return run.invoke(work/n,[exe,mode,"1"],data,stderr_expected=mode!="budgets")


def both(work,meta,mode,data):
    return [observed(work,meta,n,mode,data) for n in BUILDS[3:]]


def check(work,meta,emit,tests):
    emit(dict(native=tests))
    results = {}
    for name,j,want,_ in cases.jobs():
        raw,_ = prior.invoke(work,meta,"original",j,"check",1)
        result = json.loads(raw,object_pairs_hook=report.unique)["result"]
        wire = result.get("wire")
        for n in BUILDS[1:]:
            other,_ = prior.invoke(work,meta,n,j,"cross",1,wire)
            require(other==raw,("answer or replay",name,n))
        (a,left),(b,right) = both(work,meta,"trace",(encode(j)+"\n").encode())
        require(a==b==raw,("observed answer",name))
        trace = oracle.observer.compare([left,right],j,3 if wire else 1)
        case = oracle.answer(name,j,want,result,trace)
        output = dict(name=name,input=digest(j),result=result,trace=trace)
        if name in cases.EDGES:
            stops = []
            for k in oracle.observer.cutoffs(j):
                data = (encode(dict(j,cutoff=k))+"\n").encode()
                traces = []
                for n in BUILDS[3:]:
                    require(run.digest((work/n/EXTRA).read_bytes())==meta["tools"][n],"budget observer")
                    line,events = run.invoke(work/n,[EXTRA,"trace"],data,stderr_expected=True)
                    require(line==b"limit\n","stop")
                    traces.append(events)
                stops.append(oracle.observer.compare(traces,j,1,k))
            oracle.observer.boundaries(j,stops)
            output["stops"] = stops
        if wire:
            data = oracle.controls(j,wire)
            x,y = both(work,meta,"budgets",data)
            require(x==y,("different refusals",name))
            controls = dict(json.loads(x[0],object_pairs_hook=report.unique),input=run.digest(data))
            oracle.budgets(controls,data,case,trace)
            output["controls"] = controls
        emit(output)
        results[name] = result
    return results


def schedule(mode):
    for name,j,_,batch in cases.jobs():
        if not batch:
            continue
        if mode=="live":
            for i in range(3):
                for n in BUILDS[:3][::1 if i%2==0 else -1]:
                    yield j,dict(name=name,build=n,i=i,batch=1)
            continue
        if mode=="repeat":
            if name not in cases.TARGETS:
                continue
            batch *= 4
        for group,pair in PAIRS.items():
            for order in range(2):
                for i in range(9):
                    for n in pair[::1 if (i+order)%2==0 else -1]:
                        yield j,dict(name=name,group=group,build=n,order=order,i=i,batch=batch)


def measure(work,meta,emit,mode,results):
    for j,spec in schedule(mode):
        name,n = spec["name"],spec["build"]
        if mode=="live":
            root = work/n
            require(run.digest((root/LIVE).read_bytes())==meta["tools"][n],"retention client")
            start = monotonic()
            raw,_ = run.invoke(root,[LIVE],(encode(j)+"\n").encode())
            ms = (monotonic()-start)*1000
            line,words = raw.splitlines()
            result = json.loads(line,object_pairs_hook=report.unique)
            fields = dict(words=json.loads(words))
        else:
            raw,ms = prior.invoke(work,meta,n,j,"cost",spec["batch"])
            fields = json.loads(raw,object_pairs_hook=report.unique)
            result = fields.pop("result")
        require(encode(result)==encode(results[name]),("changed answer",spec))
        emit(dict(spec,input=digest(j),response=digest(result),process_ms=ms,**fields))


def collect(work,directory,meta,mode,tests=None,results=None):
    def series(emit):
        nonlocal results
        emit(dict(meta,mode=mode,sources=sources(),flags=run.FLAGS,load=os.getloadavg(),
                  platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name"))))
        if mode=="check":
            results = check(work,meta,emit,tests)
        else:
            measure(work,meta,emit,mode,results)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as f:
        print(run.digest(path.read_bytes()),file=f)
    return results


if __name__=="__main__":
    import triples_report as reader
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        results = collect(work,directory,meta,"check",builds.native(work))
        for mode in ("live","cost"):
            collect(work,directory,meta,mode,results=results)
        if reader.needs_repeat(directory):
            collect(work,directory,meta,"repeat",results=results)
    print(json.dumps(reader.validate(directory),indent=2,allow_nan=False))
