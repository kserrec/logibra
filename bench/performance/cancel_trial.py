"""Step 43.6. Collect the complete comparison in a new directory."""
from pathlib import Path
import json
import os
import platform
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cancel_builds as builds
import cancel_oracle as oracle
import profiles_trial as prior
from cancel_builds import BUILDS,CLIENT,EXTRA,run,require
from profiles_trial import digest,encode,report,record

LIVE = builds.retention.LIVE
PAIRS = dict(control=BUILDS[:2],trial=BUILDS[1:3])


def sources():
    paths = ("cancel-protocol.md","cancel-safety.md","cancel/safe-probes.jsonl",
             "cancel_builds.py","cancel_trial.py","cancel_oracle.py","cancel_skip.ml",
             "cancel_checks.ml","cancel_trace.ml","profiles_report.py",
             "profiles/check.jsonl","profiles/profile.jsonl","ground_report.py","study.py")
    return {**builds.retention.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def extra(work,meta,n,data,mode):
    path = [LIVE] if mode=="live" else [EXTRA,mode]
    root = work/n
    require(run.digest((root/path[0]).read_bytes())==meta["tools"][n],"control client changed")
    start = monotonic()
    raw,_ = run.invoke(root,path,data)
    return raw,(monotonic()-start)*1000


def census(work,meta):
    inputs = list(oracle.census())
    data = "".join(encode(j)+"\n" for j,_ in inputs).encode()
    outputs = [extra(work,meta,n,data,"direct")[0] for n in BUILDS[3:]]
    values = [[json.loads(line,object_pairs_hook=report.unique) for line in raw.splitlines()]
              for raw in outputs]
    return dict(input=run.digest(data),outputs=list(map(run.digest,outputs)),
                totals=oracle.direct(inputs,*values))


def check(work,meta,emit,tests):
    emit(dict(native=tests,census=census(work,meta)))
    results = {}
    for name,j,_ in oracle.jobs():
        raw,_ = prior.invoke(work,meta,"original",j,"check",1)
        result = json.loads(raw,object_pairs_hook=report.unique)["result"]
        want = oracle.answer(name,j,result)
        wire = result["wire"]
        for n in BUILDS:
            other,_ = prior.invoke(work,meta,n,j,"cross",1,wire)
            require(raw==other,("different answer",name,n))
        bad = oracle.damage(name,j,wire)
        data = ("\n".join([encode(dict(j,damaged=len(bad))),wire,*bad])+"\n").encode()
        left,right = [json.loads(extra(work,meta,n,data,"legacy")[0],object_pairs_hook=report.unique)
                      for n in BUILDS[3:]]
        oracle.compare(left,right,want)
        charges = left.pop("charges")
        del right["charges"]
        emit(dict(name=name,input=digest(j),result=result,controls=run.digest(data),
                  charges=digest(charges),debits=len(charges),work=sum(charges),before=left,after=right))
        results[name] = result
    return results


def schedule(mode):
    for name,j,batch in oracle.jobs():
        if not batch:
            continue
        if mode=="live":
            for i in range(3):
                for n in BUILDS[:3][::1 if i%2==0 else -1]:
                    yield j,dict(name=name,build=n,i=i,batch=1)
            continue
        if mode=="repeat":
            if name not in oracle.TARGETS:
                continue
            batch = 64 if name=="chain-8" else 6
        for group,pair in PAIRS.items():
            for order in range(2):
                for i in range(9):
                    for n in pair[::1 if (i+order)%2==0 else -1]:
                        yield j,dict(name=name,group=group,build=n,order=order,i=i,batch=batch)


def measure(work,meta,emit,mode,results):
    for j,spec in schedule(mode):
        name,n = spec["name"],spec["build"]
        if mode=="live":
            raw,ms = extra(work,meta,n,(encode(j)+"\n").encode(),"live")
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
    import cancel_report as reader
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
