"""Cumulative controls and the held-out Step 43.4 requests."""
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_cases as cases
import project_trial as projects
import project_report
import states_trial as states
import states_report
import lazy_trial as lazy
import lazy_report
import regions_oracle
from states_trial import run,require,encode,digest

STRICT = ("original","reviewed")


def sources():
    return {**projects.sources(),**states.sources(),**{path:run.digest((HERE/path).read_bytes())
            for path in ("profiles-gates.md","profiles-protocol.md","profiles_cases.py",
                         "profiles_review.py","project_report.py","lazy_report.py","states_report.py")}}


def clients(work):
    clients = {}
    for name in STRICT:
        root = work/name
        projects.builds.link(root)
        projects.h.link(root)
        states.builds.client(root)
        path = root/"extra"
        path.mkdir()
        (path/"client.ml").write_bytes((HERE/"lazy_extra.ml").read_bytes())
        (path/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
        subprocess.run(["dune","build",*run.FLAGS,"extra/client.exe"],cwd=root,check=True,timeout=600)
        clients[name] = {exe:run.digest((root/exe).read_bytes()) for exe in
                         (states.CLIENT,lazy.EXTRA,projects.CLIENT,projects.h.CLIENT)}
    return clients


def archived():
    history = project_report.read(HERE/"project","review")[1:-1]
    projects_old = project_report.read(HERE/"project","checks")[2:-2]
    previous = lazy_report.read(HERE/"lazy","check")[1:-1]
    last = states_report.read(HERE/"states","check")[1:-1]
    return history,projects_old,previous,last


def requests(previous,last):
    old,ref = lazy.history()
    for (name,j),row in zip(states.questions(),last[:58],strict=True):
        require(name==row["name"] and digest(j)==row["input"],name)
        yield "grid",name,j,old.get(name,row.get("result")),row
    for (i,body),row in zip(lazy.signed(),previous[50:307],strict=True):
        require(row["pattern"]==i,"pattern")
        yield "pattern",i,lazy.question(body),row["result"],row
    for (name,j),row in zip(lazy.limits(ref),previous[307:-2],strict=True):
        yield "limit",name,j,None,row
    for row in last[58:]:
        j = dict(dict(states.questions())["tight-width-6"],budget=row["budget"])
        yield "state",row["budget"],j,None,row


def reference():
    histories,old,previous,last = archived()
    for row in histories:
        yield dict(history=digest(row))
    for row in old:
        yield dict(project=row["name"],input=row["input"],raw=row["raw"])
    for kind,name,j,expected,row in requests(previous,last):
        yield dict(group=kind,case=name,input=row["input"],answer=row["response"])
    yield previous[-2]


def holdout(j,want,value):
    require(value["status"] in (want,"resource_limit"),"holdout outcome")
    if value["status"]==want:
        require(set(value)=={"work","verify_work","wire","status"}
                and 0<value["verify_work"]<value["work"]<=states.LIMIT,"work")
        regions_oracle.certificate(j,want,value["wire"])
    else:
        require(value["message"] and "wire" not in value,"refusal")


def review(work,meta,emit):
    def same(client,mode,data=b""):
        a,b = [run.invoke(work/n,[client,mode],data)[0] for n in STRICT]
        require(a==b,"cumulative answers")
        return a
    projects.review(work,None,lambda row:emit(dict(history=digest(row))))
    for name,j,f,_ in projects.cases.jobs():
        if f:
            for n in STRICT:
                projects.write_files(work/n,j,f)
        raw = same(projects.CLIENT,"check",projects.h.messages(j))
        emit(dict(project=name,input=digest([j,f]),raw=run.digest(raw)))
    previous,last = archived()[2:]
    for kind,name,j,expected,_ in requests(previous,last):
        if expected is None:
            a,b = (states.trace(work,meta,n,1,j)[0] for n in STRICT)
            require(a==b,"budget reply")
            result = json.loads(a)["result"]
        else:
            result = lazy.equal(work,meta,j,STRICT,expected)
            if kind=="grid":
                result = lazy.plain(result)
        emit(dict(group=kind,case=name,input=digest(j),answer=digest(result)))
    emit(dict(profiles=[json.loads(s) for s in same(lazy.EXTRA,"profiles").splitlines()]))
    for name,j,want in cases.holdout():
        value = lazy.equal(work,meta,j,STRICT)
        emit(dict(name=name,input=digest(j),result=value))
        holdout(j,want,value)


def collect(work,directory,builds):
    hashes = clients(work)
    meta = dict(clients={n:hashes[n][states.CLIENT] for n in STRICT})
    strict,other = run.check_processes([work/n for n in STRICT])
    require(other is None,"strict compiler")
    path = directory/"review.jsonl"
    expected = list(reference())
    with path.open("x") as out:
        start = monotonic()
        count = 0
        def emit(row):
            nonlocal count
            print(encode(row),file=out,flush=True)
            if count<len(expected):
                require(encode(row)==encode(expected[count]),("archive mismatch",count))
            count += 1
            require(monotonic()-start<1800,"review cap")
        try:
            print(encode(dict(sources=sources(),strict=strict,builds={n:builds[n] for n in STRICT},
                              clients=hashes,seed=cases.SEED,load=os.getloadavg())),file=out,flush=True)
            review(work,meta,emit)
            require(count==len(expected)+24,"coverage")
            print(encode(run.completion(monotonic()-start)),file=out)
        except Exception as exc:
            print(encode(dict(completed=False,error=str(exc)[:500],
                              timeout=isinstance(exc,subprocess.TimeoutExpired))),file=out)
            raise
    path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")
