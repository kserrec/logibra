"""Step 43.2. Native comparisons in disposable builds, with byte-level controls."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lazy_builds as builds
from lazy_builds import CLIENT,BUILDS,run
import regions_trial as prior
from regions_trial import cases,digest,report,encode,require,record
import regions_report as earlier

NORMAL = BUILDS[:4]
EXTRA = "_build/default/extra/client.exe"
BATCH = {"bound-1":32,"width-8":16,"width-12":4,"width-13":2,"width-14":2,
         "width-15":2,"width-16":2,"tight-width-6":2,"tight-width-8":2,"repeat-128":4,"parity":16}
GROUPS = {"control":BUILDS[:2],"trial":BUILDS[1:3],"capacity":BUILDS[4:]}


def sources():
    paths = ("regions_report.py","regions_oracle.py","regions/check.jsonl","regions/profile.jsonl",
             "lazy-protocol.md","lazy_columns.ml","lazy_builds.py","lazy_extra.ml","lazy_trial.py")
    return {**prior.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def extras(work,meta):
    meta["extra"] = {}
    for name in NORMAL:
        root = work/name
        path = root/"extra"
        path.mkdir()
        (path/"client.ml").write_bytes((HERE/"lazy_extra.ml").read_bytes())
        (path/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
        subprocess.run(["dune","build",*run.FLAGS,"extra/client.exe"],cwd=root,check=True,timeout=600)
        meta["extra"][name] = run.digest((root/EXTRA).read_bytes())


def extra(work,meta,mode,data=b""):
    outputs = []
    for name in NORMAL:
        require(run.digest((work/name/EXTRA).read_bytes())==meta["extra"][name],"extra client")
        raw,_ = run.invoke(work/name,[EXTRA,mode],data)
        outputs.append(raw)
    require(len(set(outputs))==1,mode)
    return [json.loads(x,object_pairs_hook=report.unique) for x in outputs[0].splitlines()]


def history():
    rows = earlier.read(HERE/"regions","check")[1:-1]
    answers = earlier.answers(rows)
    profiles = earlier.read(HERE/"regions","profile")
    earlier.profiles(profiles[1:-1],answers,profiles[-1]["seconds"])
    return {row["name"]:row["result"] for row in rows},answers


def signed():
    for i in range(256):
        terms = [("+" if i>>k&1 else "−")+a for k,a in enumerate("ABCDEFGH")]
        yield i,"+("+"".join(terms[:7])+")"+terms[7]
    yield 256,"+(−(+A+B)−(+C+D)−(+E+F)−(+G+H))−H"


def question(body):
    return dict(task="counts",premises=[],goal=["count",1,body])


def limits(ref):
    for n in range(12,17):
        name = f"width-{n}"
        case = ref[name]
        matrix = case["stages"]["matrix"]["work"]
        # For these open fixtures the only charges after the witness
        # outside named stages are the final branch's model conversion.
        m = n+1
        prefix = case["spent"]-matrix
        if "work" in case:
            prefix -= sum(case["stages"][s]["work"] for s in ("single","check","model"))+16+n+4*m
        reserve = prefix+(1<<m)*(12+4*m)
        points = {builds.PUBLIC}
        if reserve<=builds.PUBLIC:
            points.add(reserve)
        if "work" in case:
            points.update((prefix+matrix,prefix+matrix+8*m,case["work"]))
        amounts = {x+d for x in points for d in (-1,0,1)}|{1}
        if n==16:
            amounts.add(builds.PRIVATE)
        for a in sorted(amounts):
            yield name,dict(run.fixture("width",n),budget=a)


def plain(value):
    return {k:v for k,v in value.items() if k!="verify_work"}


def equal(work,meta,j,names=NORMAL,expected=None):
    for build in names:
        wire = expected.get("wire") if expected else None
        raw,_ = prior.invoke(work,meta,build,j,"check",1,wire)
        if expected is None:
            expected = json.loads(raw,object_pairs_hook=report.unique)["result"]
        require(raw==(encode(dict(result=expected))+"\n").encode(),("different check",build,j))
    return expected


def trace(work,meta,j,expected=None):
    # Stop at the first solve, before the retry on error or record export.
    for name in (NORMAL if expected is None else ("seen",)):
        root = work/name
        require(run.digest((root/CLIENT).read_bytes())==meta["clients"][name],"client changed")
        raw,err = run.invoke(root,[CLIENT,"trace","1"],(encode(j)+"\n").encode(),stderr_expected=True)
        if expected is None:
            expected = json.loads(raw,object_pairs_hook=report.unique)["result"]
        require(raw==(encode(dict(result=plain(expected)))+"\n").encode(),("trace answer",name,j))
        if name!="seen":
            require(err==b"@end\n","unexpected trace")
    first,_ = err.split(b"@end\n")
    search,sep,checker = first.decode().partition("K")
    require(set(search)<=set("MVCPSHFDL") and set(checker)<=set("MVC"),"unknown event")
    return dict(input=digest(j),response=digest(expected),search=dict(Counter(search)),
                verify=dict(Counter(checker)) if sep else None)


def capacity():
    return dict(run.fixture("width",16),budget=builds.PRIVATE)


def check(work,meta,emit):
    results,ref = history()
    for name,j,_,_ in cases.jobs():
        value = equal(work,meta,j,BUILDS if name=="width-16" else NORMAL,results[name])
        emit(dict(name=name,**trace(work,meta,j,value)))
    for i,body in signed():
        j = question(body)
        value = equal(work,meta,j)
        emit(dict(pattern=i,result=value,**trace(work,meta,j,value)))
    for name,j in limits(ref):
        emit(dict(name=name,budget=j["budget"],**trace(work,meta,j)))
    emit(dict(profiles=extra(work,meta,"profiles")))
    value = equal(work,meta,capacity(),GROUPS["capacity"])
    require(not extra(work,meta,"replay",(value["wire"]+"\n").encode()),"ordinary replay")
    emit(dict(name="capacity",input=digest(capacity()),result=value))
    return dict(results,capacity=value)


def schedule():
    questions = {n:j for n,j,_,_ in cases.jobs()}
    for name,batch in [*BATCH.items(),("capacity",1)]:
        j = capacity() if name=="capacity" else questions[name]
        for group,pair in GROUPS.items():
            if (group=="capacity")!=(name=="capacity"):
                continue
            for order in range(2):
                for i in range(9):
                    for build in pair[::(-1)**(order+i)]:
                        yield j,dict(name=name,group=group,batch=batch,order=order,i=i,build=build)


def measure(work,meta,emit,answers):
    for j,spec in schedule():
        raw,elapsed = prior.invoke(work,meta,spec["build"],j,"cost",spec["batch"])
        row = json.loads(raw,object_pairs_hook=report.unique)
        answer = row.pop("result")
        require(encode(answer)==encode(plain(answers[spec["name"]])),("different answer",spec))
        emit(dict(spec,input=digest(j),response=digest(answer),process_ms=elapsed,**row))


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
            measure(work,meta,emit,results)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as checksum:
        print(run.digest(path.read_bytes()),file=checksum)
    return results


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        extras(work,meta)
        results = collect(work,directory,meta,"check")
        collect(work,directory,meta,"cost",results)
    import lazy_report
    print(json.dumps(lazy_report.validate(directory),indent=2,allow_nan=False))
