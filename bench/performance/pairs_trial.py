"""Step 43.7. Collect the complete comparison in a new directory."""
from pathlib import Path
import json
import os
import platform
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pairs_builds as builds
import pairs_oracle as oracle
from pairs_oracle import cases
import profiles_trial as prior
from pairs_builds import BUILDS,CLIENT,EXTRA,run,require
from profiles_trial import digest,encode,report,record

LIVE = builds.retention.LIVE
PAIRS = dict(control=BUILDS[:2],trial=BUILDS[1:3])


def sources():
    paths = ("pairs-protocol.md","pairs_builds.py","pairs_trial.py","pairs_cases.py",
             "pairs_oracle.py","pairs_guard.ml","pairs_checks.ml","pairs_trace.ml",
             "profiles_report.py","profiles/check.jsonl","profiles/profile.jsonl",
             "ground_report.py","study.py")
    return {**builds.retention.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def observed(work,meta,exe,data):
    for n in BUILDS[3:]:
        tools = "tools" if exe==EXTRA else "clients"
        require(run.digest((work/n/exe).read_bytes())==meta[tools][n],"observer image")
        yield run.invoke(work/n,[exe,"trace","1"],data,stderr_expected=True)


def boards(work,meta):
    recovery = []
    for name,j,want in cases.boards():
        data = (encode(j)+"\n").encode()
        (a,left),(b,right) = observed(work,meta,EXTRA,data)
        require(a==b,("different saturation board",name))
        result = json.loads(a,object_pairs_hook=report.unique)
        trace = oracle.compare([left,right])
        oracle.board(name,j,want,result,trace)
        if name.startswith("work-") or name=="recovery":
            recovery.append((data,a,oracle.split(left)[0]))
        yield dict(name=name,input=digest(j),result=result,trace=trace)
    # Rerun work cutoffs and the final success in a single live client.
    requests,answers,traces = (b"".join(parts) for parts in zip(*recovery))
    for output,log in observed(work,meta,EXTRA,requests):
        require(output==answers and oracle.split(log)[0]==traces,"work recovery")


def evidence(j,wire,spent):
    altered = oracle.damage(wire)
    req = dict(j,spent=spent,damaged=len(altered))
    return ("\n".join([encode(req),wire,*altered])+"\n").encode()


def check(work,meta,emit,tests):
    emit(dict(native=tests))
    for row in boards(work,meta):
        emit(row)
    results = {}
    for name,j,want,_ in cases.jobs():
        raw,_ = prior.invoke(work,meta,"original",j,"check",1)
        result = json.loads(raw,object_pairs_hook=report.unique)["result"]
        wire = result.get("wire")
        for n in BUILDS[1:]:
            other,_ = prior.invoke(work,meta,n,j,"cross",1,wire)
            require(other==raw,("answer or replay",name,n))
        data = (encode(j)+"\n").encode()
        (a,left),(b,right) = observed(work,meta,CLIENT,data)
        require(a==b==raw,("observed answer",name))
        trace = oracle.compare([left,right],3 if wire else 1)
        stats = oracle.answer(name,j,want,result,trace)
        output = dict(name=name,input=digest(j),result=result,trace=trace)
        if wire:
            data = evidence(j,wire,stats["work"])
            for n in BUILDS[3:]:
                reply,_ = run.invoke(work/n,[EXTRA,"evidence"],data)
                require(reply==b'"ok"\n',("damage or budget",name,n))
            output["controls"] = run.digest(data)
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
            batch = 4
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
    import pairs_report as reader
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
