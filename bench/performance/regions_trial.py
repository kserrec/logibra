"""Step 43.1. Collect native checks, profiles and strict timing controls."""
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import regions_builds as builds
from regions_builds import BUILDS,CLIENT,run
import regions_cases as cases
import regions_oracle as oracle
import replay_trial
from capacity import record
from common import encode,require
import report


def sources():
    paths = ("regions-protocol.md","regions_trial.py","regions_builds.py","regions_cases.py",
             "regions_probe.ml","regions_meter.ml","../trials/counts.json","../compare/results/scale.json",
             "replay_trial.py")
    return {**replay_trial.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def digest(obj):
    return run.digest(encode(obj).encode())


def invoke(work,meta,build,j,mode,batch,wire=None):
    source = (encode(j)+"\n").encode()
    if wire is not None:
        source += (wire+"\n").encode()
    root = work/build
    require(run.digest((root/CLIENT).read_bytes())==meta["clients"][build],"client changed")
    start = monotonic()
    raw,_ = run.invoke(root,[CLIENT,mode,str(batch)],source)
    elapsed = (monotonic()-start)*1000
    return raw,elapsed


def schedule():
    for name,j,_,batch in cases.jobs():
        for order in range(2):
            for i in range(9):
                for build in BUILDS[:2][::1 if (order+i)%2==0 else -1]:
                    yield j,dict(name=name,batch=batch,order=order,i=i,build=build)


def check(work,meta,emit):
    results = {}
    for name,j,want,_ in cases.jobs():
        data,_ = invoke(work,meta,BUILDS[0],j,"check",1)
        result = json.loads(data,object_pairs_hook=report.unique)["result"]
        for build in BUILDS[1:]:
            other,_ = invoke(work,meta,build,j,"check",1,result.get("wire"))
            require(other==data,("comparison",name,build))
        emit(dict(name=name,input=digest(j),result=result))
        oracle.verify(name,j,want,result)
        results[name] = {k:v for k,v in result.items() if k!="verify_work"}
    return results


def measure(work,meta,emit,results,mode):
    def sample(j,spec):
        raw,elapsed = invoke(work,meta,spec["build"],j,mode,spec["batch"])
        row = json.loads(raw,object_pairs_hook=report.unique)
        answer = row.pop("result")
        require(encode(answer)==encode(results[spec["name"]]),("answer changed",spec))
        emit(dict(spec,input=digest(j),response=digest(answer),process_ms=elapsed,**row))
    if mode=="cost":
        for j,spec in schedule():
            sample(j,spec)
    else:
        for name,j,_,batch in cases.jobs():
            sample(j,dict(name=name,build="observed",batch=1,i=0))
            for i in range(3):
                sample(j,dict(name=name,build="timed",batch=4*batch,i=i))


def collect(work,directory,meta,mode,results=None):
    def series(emit):
        nonlocal results
        emit(dict(meta,mode=mode,flags=run.FLAGS,sources=sources(),load=os.getloadavg(),
                  platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name"))))
        if mode=="check":
            results = check(work,meta,emit)
        else:
            measure(work,meta,emit,results,mode)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as checksums:
        print(run.digest(path.read_bytes()),file=checksums)
    return results


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        results = collect(work,directory,meta,"check")
        for mode in ("profile","cost"):
            collect(work,directory,meta,mode,results)
    import regions_report
    print(json.dumps(regions_report.validate(directory),indent=2,allow_nan=False))
