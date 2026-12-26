"""Re-run public workloads on the two unmodified Phase 43 releases."""
from functools import cache
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_builds as builds
import phase43_cases as fresh
from phase43_builds import (STRICT,STUDIES,profiles,ranks,cancel,pairs,transitions,
                            states,lazy,run,require,CLIENT,TOUR,LIVE,DIRECT)
from profiles_trial import digest,encode,report


def decode(raw):
    return json.loads(raw,object_pairs_hook=report.unique)


def both(work,cmd,data=b"",code=0):
    a,b = [run.invoke(work/n,cmd,data,code=code)[0] for n in STRICT]
    require(a==b,("different public response",cmd,run.digest(data)))
    return a


def compare(work,j,expected=None):
    data = (encode(j)+"\n").encode()
    line,_ = run.invoke(work/STRICT[0],[CLIENT,"check","1"],data)
    result = decode(line)["result"]
    if expected is not None:
        require(line==(encode(dict(result=expected))+"\n").encode(),"different historical bytes")
    if "wire" in result:
        data += (result["wire"]+"\n").encode()
    other,_ = run.invoke(work/STRICT[1],[CLIENT,"cross","1"],data)
    require(other==line,("different check or replay",j))
    return result


def linked(meta,exe):
    return dict(clients={n:meta["tools"][n][exe] for n in STRICT})


def holdout(work,meta,emit,seed=fresh.SEED):
    for spec in fresh.jobs(seed):
        family,i,j,want = spec
        if family=="credentials":
            result = lazy.equal(work,linked(meta,states.CLIENT),j,STRICT)
        else:
            result = compare(work,j)
        emit(dict(family=family,i=i,request=j,want=want,result=result))
        fresh.verify(spec,result)


@cache
def previous():
    prior = profiles.read(HERE/"profiles","review")[1:-1]
    require(digest(prior)==profiles.REVIEW,"prior cumulative answers")
    return prior


@cache
def historical():
    old = profiles.read(HERE/"profiles","check")[1:-1]
    # 43.4 pins the answer map and tour outputs, excluding JS timings.
    profiles.answers(old)
    return old


@cache
def study(family):
    module = STUDIES[family]
    rows = module.read(HERE/family,"check")[1:-1]
    require(digest(rows)==module.CHECKS,family+" historical rows")
    return rows


def jobs(family):
    if family=="profiles":
        for (name,j,_,_),row in zip(profiles.cases.jobs(),historical()[:-1],strict=True):
            require(name==row["name"] and digest(j)==row["input"],name)
            yield name,j,row["result"],row
        return
    module = STUDIES[family]
    rows = study(family)
    if module is ranks:
        for row in rows[1:4]:
            section = row["section"]
            name = "tour-"+section
            yield name,dict(op="tour",name=section),ranks.oracle.history()[0][name],row
    requests = list((module.oracle if module in (cancel,ranks) else module.trial.cases).jobs())
    for (name,j,*_),row in zip(requests,rows[-len(requests):],strict=True):
        require(name==row["name"] and digest(j)==row["input"],name)
        answer = ranks.oracle.history()[0][name] if module is ranks else row["result"]
        yield name,j,answer,row


def controls(work,family,name,j,result,row):
    module = STUDIES[family]
    wire = result["wire"]
    if module is cancel:
        for bad in cancel.oracle.damage(name,j,wire):
            line = both(work,[run.CLI,"replay","--json"],bad.encode(),2)
            require(decode(line)["errors"][0]["class"]=="invalid","cancellation edit")
    elif module is ranks:
        bad = ranks.oracle.damage(j,wire)
        limits = dict(j,**ranks.oracle.limits(row["trace"]),damaged=len(bad))
        data = ("\n".join([encode(limits),wire,*bad.values()])+"\n").encode()
        raw = both(work,[ranks.trial.CHECKS],data)
        require(row["boundaries"]==dict(input=run.digest(data),result=decode(raw)),"rank controls")
    elif module is pairs:
        spent = pairs.oracle.profile(row["trace"])["work"]
        data = pairs.trial.evidence(j,wire,spent)
        require(run.digest(data)==row["controls"] and
                both(work,[pairs.trial.EXTRA,"evidence"],data)==b'"ok"\n',"saturation controls")
    else:
        if module is transitions:
            ask,verify,_ = row["trace"]["before"]["totals"]
            data = module.oracle.controls(j,wire,dict(work=ask,verify=verify))
        else:
            data = module.oracle.controls(j,wire)
        raw = both(work,[module.trial.EXTRA,"budgets"],data)
        require(encode(dict(decode(raw),input=run.digest(data)))==encode(row["controls"]),
                ("budget or mutation controls",name))


def row_for(family,name,j,result,row):
    info = dict(family=family,name=name,input=digest(j),response=digest(result),status=result["status"])
    if "wire" in result:
        info["bytes"] = len(result["wire"].encode())
        if family!="profiles":
            info["controls"] = digest(row.get("controls",row.get("boundaries")))
    return info


def direct():
    # The remaining census caps require a modified solver.
    inputs,expected = [],[]
    for j,(answer,_) in cancel.oracle.census():
        if j["cap"]==cancel.oracle.CAP:
            inputs.append(encode(j["props"]))
            expected.append(encode(answer).replace("-","−"))
    require(len(inputs)==1558,"default cancellation cap")
    return tuple(("\n".join(rows)+"\n").encode() for rows in (inputs,expected))


def special():
    # One call per group also checks recovery across work cutoffs.
    data,expected = direct()
    yield "cancel",data,expected,[DIRECT],1558
    boards = list(pairs.trial.cases.boards())
    cases = transitions.trial.cases.questions()
    for family,items,command in (
            ("pairs",[j for _,j,_ in boards],[pairs.trial.EXTRA,"board"]),
            ("transitions",[spec[0] for spec in cases],[transitions.trial.EXTRA,"small"])):
        rows = study(family)[1:len(items)+1]
        for j,row in zip(items,rows,strict=True):
            require(digest(j)==row["input"],"direct inputs")
        data = "".join(encode(j)+"\n" for j in items).encode()
        expected = "".join(encode(row["result"])+"\n" for row in rows).encode()
        yield family,data,expected,command,len(items)


def workload(work,meta,emit):
    # Store hashes of already archived data and keep the new answers in full.
    old = iter(previous())
    def check(row):
        require(encode(row)==encode(next(old)),"different prior review row")
        emit(dict(prior=digest(row)))
    profiles.review.review(work,linked(meta,states.CLIENT),check)
    require(next(old,None) is None,"prior coverage")
    for family in ("profiles",*STUDIES):
        for name,j,expected,row in jobs(family):
            result = compare(work,j,expected)
            if family!="profiles" and "wire" in result:
                controls(work,family,name,j,result,row)
            emit(row_for(family,name,j,result,row))
    outputs = {kind:run.digest(both(work,[TOUR,*args]))
               for kind,args in (("human",[]),("records",["--records"]))}
    require(outputs==historical()[-1],"standalone tour")
    emit(outputs)
    for family,data,expected,command,count in special():
        raw = both(work,command,data)
        require(raw==expected,("direct cases",family))
        emit(dict(direct=family,count=count,input=run.digest(data),response=run.digest(raw)))


def diagnostics(work,meta,emit):
    for idx,spec in enumerate(fresh.jobs()):
        family,i,j,_ = spec
        numerical = family=="credentials"
        exe = states.CLIENT if numerical else CLIENT
        data = (encode(j)+"\n").encode()
        for n in STRICT[::1 if idx%2==0 else -1]:
            start = monotonic()
            raw,_ = run.invoke(work/n,[exe,"cost","4"],data)
            elapsed = (monotonic()-start)*1000
            fields = decode(raw)
            result = fields.pop("result")
            if not numerical:
                live,_ = run.invoke(work/n,[LIVE],data)
                response,words = live.splitlines()
                require(encode(decode(response))==encode(result),"different retained answer")
                fields["words"] = decode(words)
            emit(dict(family=family,i=i,input=digest(j),build=n,response=digest(result),
                      batch=4,process_ms=elapsed,**fields))


def recheck(work,meta,emit):
    holdout(work,meta,emit,fresh.RECHECK)


MODES = {"review":workload,"holdout":holdout,"recheck":recheck,"cost":diagnostics}


def collect(work,directory,meta,mode):
    builds.verify(work,meta)
    path = directory/(mode+".jsonl")
    cap = 900 if mode=="cost" else 1800
    with path.open("x") as out:
        start = monotonic()
        def emit(row):
            print(encode(row),file=out,flush=True)
            require(monotonic()-start<cap,"recording cap")
        try:
            seed = fresh.RECHECK if mode=="recheck" else fresh.SEED
            emit(dict(meta,mode=mode,seed=seed,sources=builds.sources(),load=os.getloadavg()))
            MODES[mode](work,meta,emit)
            builds.verify(work,meta)
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            print(encode(dict(completed=False,error=str(exc)[:500],
                              timeout=isinstance(exc,subprocess.TimeoutExpired))),file=out)
            raise
    with path.with_suffix(".sha256").open("x") as sidecar:
        print(run.digest(path.read_bytes()),file=sidecar)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        for mode in MODES:
            collect(work,directory,meta,mode)
    import phase43_report as reader
    print(json.dumps(reader.validate(directory),indent=2,allow_nan=False))
