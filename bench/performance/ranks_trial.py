"""Step 43.5. Collect the private rank trial from a full-history checkout."""
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_trial as prior
import ranks_builds as builds
import ranks_oracle as oracle
from ranks_builds import BUILDS,CLIENT,CHECKS,run,require
from profiles_trial import digest,encode,report,record

LIVE = builds.retention.LIVE
PAIRS = dict(control=BUILDS[:2],trial=BUILDS[1:3])
SECTIONS = ("relations","finite","teachers")


def sources():
    paths = ("ranks-protocol.md","ranks_trial.py","ranks_builds.py","ranks_view.ml",
             "ranks_trace.ml","ranks_checks.ml","ranks_oracle.py","profiles_report.py")
    return {**builds.retention.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def control(work,meta,exe,n,data):
    root = work/n
    require(run.digest((root/exe).read_bytes())==meta["extra"][n][exe],"changed client")
    start = monotonic()
    raw,_ = run.invoke(root,[exe],data)
    return raw,(monotonic()-start)*1000


def boundaries(work,meta,j,row,wire):
    mutations = oracle.damage(j,wire)
    requests = dict(j,**oracle.limits(row),damaged=len(mutations))
    data = ("\n".join([encode(requests),wire,*mutations.values()])+"\n").encode()
    replies = [control(work,meta,CHECKS,n,data)[0] for n in BUILDS[:3]]
    require(len(set(replies))==1,"different boundary or damage result")
    value = json.loads(replies[0],object_pairs_hook=report.unique)
    oracle.controls(row,requests,value)
    return dict(input=run.digest(data),result=value)


def controls(work,meta,j,name,want):
    expected = oracle.history()[0][name]
    ranks = oracle.check_answer(name,j,want,expected)
    wire = expected.get("wire")
    for n in BUILDS:
        raw,_ = prior.invoke(work,meta,n,j,"cross",1,wire)
        require(raw==(encode(dict(result=expected))+"\n").encode(),("different response",n,name))
    output = dict(name=name,input=digest(j),response=digest(expected),first=ranks)
    for mode in ("trace","census"):
        if mode=="census" and j["n"]>2:
            continue
        data = (encode(j)+"\n").encode()
        (a,left),(b,right) = [run.invoke(work/n,[CLIENT,mode,"1"],data,stderr_expected=True)
                              for n in BUILDS[3:]]
        require(a==b,"different observed answer")
        if mode=="census":
            require(a==b"".join((encode(oracle.decode(j,i))+"\n").encode() for i in range(oracle.size(j))),
                    "independent interpretation census")
            output["enumeration"] = run.digest(a)
        else:
            require(raw==a,"observed response")
        values = oracle.compare(j,ranks,[left,right],mode=="census")
        oracle.inspect(name,j,ranks,values,mode=="census")
        output[mode] = values
    if wire:
        output["boundaries"] = boundaries(work,meta,j,output["trace"],wire)
    return output


def check(work,meta,emit,tests):
    emit(dict(native=tests))
    for section in SECTIONS:
        j = dict(op="tour",name=section)
        result = oracle.history()[0]["tour-"+section]
        for n in BUILDS:
            raw,_ = prior.invoke(work,meta,n,j,"check",1)
            require(raw==(encode(dict(result=result))+"\n").encode(),("changed section",section,n))
        emit(dict(section=section,response=digest(result)))
    for name,j,want,_ in oracle.jobs():
        emit(controls(work,meta,j,name,want))


def schedule(mode):
    for name,j,_,batch in oracle.jobs():
        if mode=="live":
            for i in range(3):
                for n in BUILDS[:3][::1 if i%2==0 else -1]:
                    yield j,dict(name=name,build=n,i=i,batch=1)
        else:
            for group,pair in PAIRS.items():
                for order in range(2):
                    for i in range(9):
                        for n in pair[::1 if (i+order)%2==0 else -1]:
                            yield j,dict(name=name,group=group,build=n,order=order,i=i,batch=batch)


def measure(work,meta,emit,mode):
    for j,spec in schedule(mode):
        name,n = spec["name"],spec["build"]
        if mode=="live":
            raw,ms = control(work,meta,LIVE,n,(encode(j)+"\n").encode())
            line,words = raw.splitlines()
            result = json.loads(line,object_pairs_hook=report.unique)
            fields = dict(words=json.loads(words))
        else:
            raw,ms = prior.invoke(work,meta,n,j,mode,spec["batch"])
            fields = json.loads(raw,object_pairs_hook=report.unique)
            result = fields.pop("result")
        require(encode(result)==encode(oracle.history()[0][name]),("timing answer",spec))
        emit(dict(spec,input=digest(j),response=digest(result),process_ms=ms,**fields))


def collect(work,directory,meta,mode,tests=None):
    def series(emit):
        emit(dict(meta,mode=mode,sources=sources(),flags=run.FLAGS,load=os.getloadavg(),
                  platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name"))))
        if mode=="check":
            check(work,meta,emit,tests)
        else:
            measure(work,meta,emit,mode)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as f:
        print(run.digest(path.read_bytes()),file=f)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        collect(work,directory,meta,"check",builds.native(work))
        for mode in ("live","cost"):
            collect(work,directory,meta,mode)
    import ranks_report
    print(json.dumps(ranks_report.validate(directory),indent=2,allow_nan=False))
