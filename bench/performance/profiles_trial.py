"""Step 43.4. Run with a new destination, on a checkout with full history."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as builds
import profiles_oracle as oracle
import profiles_review as review
from profiles_builds import cases,run,BUILDS,CLIENT,require
from regions_trial import digest,encode,report,record

ENGINE = ("engine/tfl.js","engine/shim.js","engine/oracle.js")
TESTS = ("test/test_conformance.ml","test/harness.ml")


def sources():
    extra = ("profiles_trial.py","profiles_builds.py","profiles_meter.ml","profiles_probe.ml",
             "profiles_oracle.py","profiles-control.md","regions_clock.ml","probe.ml","capacity.py",
             "run.py","bindings.py","../../data/conformance/core-0.1.json",
             *("../../"+f for f in (*ENGINE,*TESTS)))
    return {**review.sources(),**{f:run.digest((HERE/f).read_bytes()) for f in extra}}


def invoke(work,meta,build,j,mode,batch,wire=None):
    data = (encode(j)+"\n").encode()
    if wire is not None:
        data += (wire+"\n").encode()
    root = work/build
    require(run.digest((root/CLIENT).read_bytes())==meta["clients"][build],"changed image")
    start = monotonic()
    raw,_ = run.invoke(root,[CLIENT,mode,str(batch)],data)
    return raw,(monotonic()-start)*1000


def check(work,meta,emit):
    for file in ENGINE:
        require(run.committed(cases.PARENT,file)==(run.ROOT/file).read_bytes(),"reference changed")
    results = {}
    for name,j,want,_ in cases.jobs():
        raw,_ = invoke(work,meta,"original",j,"check",1)
        result = json.loads(raw,object_pairs_hook=report.unique)["result"]
        for build in BUILDS[1:]:
            other,_ = invoke(work,meta,build,j,"cross",1,result.get("wire"))
            require(other==raw,("comparison",name,build))
        row = dict(name=name,input=digest(j),result=result)
        if j["op"]=="legacy":
            try:
                row["js"] = oracle.js(run.ROOT,j)
            except subprocess.TimeoutExpired as exc:
                row["js"] = dict(timed_out=exc.timeout,output=len(exc.stdout or b""))
        emit(row)
        oracle.check(name,j,want,result)
        if "js" in row:
            oracle.reference(name,want,row["js"])
        results[name] = result
    records = oracle.tour(results)
    outputs = {}
    for mode,flags in (("human",[]),("records",["--records"])):
        a,b = [run.invoke(work/n,[builds.TOUR,*flags])[0] for n in BUILDS[:2]]
        require(a and a==b and (flags==[] or a==records),"tour "+mode)
        outputs[mode] = run.digest(a)
    emit(outputs)
    return results


def schedule(mode):
    for name,j,_,batch in cases.jobs():
        if mode=="profile":
            yield j,dict(name=name,batch=1,i=0,build="counts")
            for i in range(3):
                yield j,dict(name=name,batch=batch,i=i,build="timed")
        else:
            for order in range(2):
                for i in range(9):
                    for build in BUILDS[:2][::1 if (order+i)%2==0 else -1]:
                        yield j,dict(name=name,batch=batch,order=order,i=i,build=build)


def measure(work,meta,mode,emit,results):
    if mode=="profile":
        require(run.digest((work/"timed"/builds.CLOCK).read_bytes())==meta["clock"],"clock image")
        for i in range(9):
            first = "wrapped" if i%2 else "plain"
            raw,_ = run.invoke(work/"timed",[builds.CLOCK,first])
            emit(dict(first=first,**json.loads(raw)))
    for j,spec in schedule(mode):
        label = "count" if spec["build"]=="counts" else mode
        raw,ms = invoke(work,meta,spec["build"],j,label,spec["batch"])
        row = json.loads(raw,object_pairs_hook=report.unique)
        result = row.pop("result")
        require(encode(result)==encode(results[spec["name"]]),("answer changed",spec))
        emit(dict(spec,input=digest(j),response=digest(result),process_ms=ms,**row))


def collect(work,directory,meta,mode,results=None):
    def series(emit):
        nonlocal results
        emit(dict(meta,mode=mode,flags=run.FLAGS,sources=sources(),load=os.getloadavg(),
                  platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                  node=run.invoke(run.ROOT,["node","--version"])[0].decode().strip(),
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name"))))
        if mode=="check":
            results = check(work,meta,emit)
        else:
            measure(work,meta,mode,emit,results)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as f:
        print(run.digest(path.read_bytes()),file=f)
    return results


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    subprocess.run(["git","diff","--exit-code",run.BASE,cases.PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*TESTS,*ENGINE,*run.build.EXCLUDE],check=True)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        images = {n:run.prepare(work/n,run.BASE if n=="original" else cases.PARENT) for n in BUILDS}
        review.collect(work,directory,images)
        for name in BUILDS[2:]:
            builds.instrument(work/name,name=="counts")
        meta = builds.finish(work,images)
        answers = collect(work,directory,meta,"check")
        for mode in ("profile","cost"):
            collect(work,directory,meta,mode,answers)
    import profiles_report
    print(json.dumps(profiles_report.validate(directory),indent=2,allow_nan=False))
