"""Rebuild each uninstrumented Phase 43 prototype separately. Local use only."""
import importlib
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
import phase43_report as review
from phase43_report import builds,fresh,run,trial,encode,digest,require,STRICT

PARENT = "1f13e2b1a921927698be2642c4085782d1a62ee9"
SEED = 8341583716092608585
INPUT = "8ef73b0db94a034e760079a8c8425eacfaa2f5ec8db58735e296f93933f6b0a0"
NAMES = (*STRICT,*review.FOCUS)
CLIENTS = (builds.states.CLIENT,builds.CLIENT)
SETS = {"holdout":fresh.SEED,"recheck":fresh.RECHECK,"new":SEED}


def references():
    controls = review.read(review.ARCHIVE,"review")[0]["strict"]
    result = {}
    for name in review.FOCUS:
        module = importlib.import_module(name+"_builds")
        reader = importlib.import_module(name+"_report")
        header = reader.read(HERE/name,"check")[0]
        variant = module.BUILDS[2]
        require(header["builds"][variant]["commit"]==module.PARENT and
                header["strict"]==controls,"wrong historical control")
        result[name] = header["private"][variant]
    return controls,result


def prepare(work):
    # The earlier long tests were run at the parent of Step 43.11.
    subprocess.run(["git","diff","--exit-code",builds.PARENT,PARENT,"--",
                    *run.build.INPUTS,"test","engine",*run.build.EXCLUDE],cwd=run.ROOT,check=True)
    builds.revisions()
    controls,private = references()
    images = {}
    for name in NAMES:
        root = work/name
        if name in STRICT:
            rev = run.BASE if name==STRICT[0] else PARENT
        else:
            module = importlib.import_module(name+"_builds")
            rev = module.PARENT
        image = run.prepare(root,rev)
        if name in ("lazy","ranks"):
            module.prototype(root/"lib/tfl")
        elif name=="states":
            module.prototype(root/"lib/tfl",module.BUILDS[2])
        elif name not in STRICT:
            module.patch(root,module.BUILDS[2])
        builds.states.builds.client(root)
        builds.link(root,rev,name)
        old = image["executables"]
        current = builds.hashes(root,old)
        require(name not in STRICT or current==old,"release drift")
        images[name] = dict(image,executables=current,clients=builds.hashes(root,CLIENTS))
        if name!=STRICT[0]:
            actual,change = run.check_processes([work/STRICT[0],root],name not in STRICT)
            require(actual==controls and change==private.get(name),("process controls",name))
        print("built",name,flush=True)
    return dict(builds=images,strict=controls,private=private,flags=run.FLAGS,
                platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name")))


def inputs():
    seen = {r["input"] for r in [*trial.previous(),*review.read(review.ARCHIVE,"review")] if "input" in r}
    for group,seed in SETS.items():
        specs = list(fresh.jobs(seed))
        require(digest(specs)==review.INPUTS.get(group,INPUT),"changed questions")
        old = review.read(review.ARCHIVE,group)[1:-1] if group!="new" else [None]*len(specs)
        for spec,saved in zip(specs,old,strict=True):
            key = digest(spec[2])
            require(key not in seen,"repeated request")
            seen.add(key)
            yield group,spec,saved


def response(root,spec,reference=None):
    family,_,j,_ = spec
    data = (encode(j)+"\n").encode()
    if reference is not None:
        data += (reference["wire"]+"\n").encode()
    numerical = family=="credentials"
    mode = "check" if numerical or reference is None else "cross"
    cmd = [CLIENTS[0 if numerical else 1],mode,"1"]
    return run.invoke(root,cmd,data)[0]


def image_check(work,meta):
    for name,image in meta["builds"].items():
        for key in ("clients","executables"):
            files = image[key]
            require(builds.hashes(work/name,files)==files,("image changed",name))


def sources():
    return builds.hashes(HERE,("phase43-audit-protocol.md","phase43_audit.py",
                               "phase43_builds.py","phase43_cases.py","phase43_review.py"))


def collect(work,meta,folder):
    path = folder/"comparison.jsonl"
    with path.open("x") as output:
        def emit(row):
            print(encode(row),file=output,flush=True)
        emit(dict(meta,sources=sources(),load=os.getloadavg()))
        try:
            original = []
            for repeat in range(3):
                image_check(work,meta)
                start = monotonic()
                for index,(group,spec,saved) in enumerate(inputs()):
                    family,i,j,want = spec
                    key = dict(group=group,family=family,i=i,input=digest(j))
                    raw = response(work/STRICT[0],spec)
                    result = trial.decode(raw)["result"]
                    row = dict(family=family,i=i,request=j,want=want,result=result)
                    require(raw==(encode(dict(result=result))+"\n").encode(),"response shape")
                    require(saved is None or encode(row)==encode(saved),("prior answer",key))
                    if not repeat:
                        original.append(raw)
                        if group=="new":
                            emit(dict(new=row))
                    require(raw==original[index],("repeat",key))
                    fresh.verify(spec,result)
                    require(result["status"]==want,("prediction",key))
                    for name in NAMES[1:]:
                        other = response(work/name,spec,result)
                        if other!=raw:
                            emit(dict(key,build=name,expected=raw.decode(),actual=other.decode()))
                            raise ValueError(("changed result",name,key))
                    emit(dict(key,repeat=repeat,response=run.digest(raw)))
                    require(monotonic()-start<900,"pass timeout")
                image_check(work,meta)
                seconds = monotonic()-start
                require(seconds<900,"pass timeout")
                emit(dict(repeat=repeat,seconds=seconds))
                print("pass",repeat+1,seconds,flush=True)
        except Exception as error:
            emit(dict(completed=False,error=str(error),timeout=isinstance(error,subprocess.TimeoutExpired)))
            raise
        emit(dict(completed=True,load=os.getloadavg()))
    path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")


if __name__=="__main__":
    destination = Path(sys.argv[1]).resolve()
    destination.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        collect(root,prepare(root),destination)
