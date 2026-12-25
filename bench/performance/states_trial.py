"""Step 43.3. Measured releases are separate from the three-mode observer."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import states_builds as builds
from states_builds import BUILDS,CLIENT,run
import lazy_trial as prior
from lazy_trial import cases,digest,report,require,record,encode
from regions_trial import invoke

LIMIT = 8_000_000
BATCH = {"bound-1":64,"parity":32,"repeat-128":4,"width-12":4,"tight-width-3":32,
         "tight-width-4":16,"tight-width-5":8,"tight-width-6":6,"tight-width-8":4,"disjoint-3-4":16}
GROUPS = {"control":BUILDS[:2],"trial":BUILDS[1:3]}
MODES = ("bypass","memo","collide")


def sources():
    paths = ("states-protocol.md","states_memo.ml","states_builds.py","states_trial.py")
    return {**prior.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in paths}}


def questions():
    for name,j,_,_ in cases.jobs():
        yield name,j
    for cap in (2,3):
        for n in range(3,7):
            j = run.fixture("width",n)
            for item in j["premises"]:
                item[1] = cap
            j["goal"][1] = cap*n-1
            yield f"disjoint-{cap}-{n}",j


def events(lines,targets):
    # Capital tags are identical in all three modes, including the
    # state sequence and remaining work on both sides of each lookup.
    counts = {"search":Counter(),"verify":Counter()}
    stream = []
    pending = None
    for line in lines:
        tag,data = line[0],line[1:]
        if tag.isupper():
            stream.append(line)
        if tag in "BV":
            require(pending is None,"unfinished transition")
            phase = "search" if tag=="B" else "verify"
            side = counts[phase]
            side["branches"] += 1
            width = len(data.split())
            known,expanded,prices = {data},set(),{}
            states = 0
        elif tag=="A":
            require(data in known and data not in expanded,"unknown or repeated expansion")
            expanded.add(data)
            side["expanded"] += 1
        elif tag=="Q":
            side["frontier"] = max(side["frontier"],int(data))
        elif tag=="I":
            states += 1
            side["states"] += 1
            require(int(data)==8*states*(width+6),"index storage")
            side["index_bytes"] = max(side["index_bytes"],int(data))
        elif tag=="R":
            side["bits"] += int(data)
        elif tag=="T":
            require(pending is None and len(data.split())==width,"transition order")
            pending = data
            hit = stale = before = None
            side["lookups"] += 1
        elif tag=="W":
            before = int(data)
        elif tag=="p":
            side["cache_bytes"] = max(side["cache_bytes"],int(data))
        elif tag=="e":
            side["invalidations"] += 1
        elif tag=="c":
            side["collisions"] += 1
        elif tag=="s":
            stale = int(data)
            side["stale"] += 1
        elif tag=="h":
            hit = int(data)
            require(prices.get(pending)==hit and stale is None,"unearned membership or cost")
            side["hits"] += 1
        elif tag in "DN":
            cost = before-int(data)
            require(cost>0 and (hit is None or cost==hit),"wrong lookup charge")
            if phase=="search":
                require((pending in known)==(tag=="D"),"changed insertion")
            if tag=="N":
                require(phase=="search" and hit is stale is None,"invalid new state")
                known.add(pending)
                prices.clear()
                side["new"] += 1
            else:
                prices[pending] = cost
                side["present"] += 1
                if hit is not None:
                    targets.setdefault(phase+"-hit",(LIMIT-before,LIMIT-int(data)))
                if stale is not None and stale!=cost:
                    side["repriced"] += 1
                    targets.setdefault(phase+"-stale",(LIMIT-before,LIMIT-int(data)))
            pending = None
        else:
            raise ValueError("unexpected trace tag "+tag)
    if pending is not None:
        side["unfinished"] += 1
    for c in counts.values():
        if c:
            c["tree_lookups"] = c["lookups"]-c["hits"]
    return stream,counts


def trace(work,meta,build,mode,j):
    root = work/build
    require(run.digest((root/CLIENT).read_bytes())==meta["clients"][build],"client changed")
    raw,err = run.invoke(root,[CLIENT,"trace",str(mode)],(encode(j)+"\n").encode(),stderr_expected=True)
    first,_ = err.split(b"@end\n")
    require(build=="seen" or not first,"unexpected observer")
    return raw,first.decode().splitlines()


def compare(work,meta,j,value=None):
    raw = (encode(dict(result=prior.plain(value)))+"\n").encode() if value else None
    if raw is None:
        for name in BUILDS[:-1]:
            other,_ = trace(work,meta,name,1,j)
            if raw is None:
                raw = other
            require(raw==other,("short work",name,j))
    baseline,targets,observed = None,{},{}
    for mode,name in enumerate(MODES):
        other,lines = trace(work,meta,"seen",mode,j)
        require(raw==other,("observer result",name,j))
        stream,observed[name] = events(lines,targets if name=="memo" else {})
        if baseline is None:
            baseline = stream
        require(stream==baseline,("state order, queue, storage or work",name,j))
    output = json.loads(raw,object_pairs_hook=report.unique)["result"]
    return dict(input=digest(j),response=digest(output),stream=digest(baseline),modes=observed),targets,output


def boundaries(targets):
    require(set(targets)=={"search-hit","search-stale","verify-hit"},"missing budget control")
    return sorted({x+d for pair in targets.values() for x in pair for d in (-1,0,1)})


def check(work,meta,emit):
    old,_ = prior.history()
    results = {}
    for name,j in questions():
        value = prior.equal(work,meta,j,BUILDS,old.get(name))
        row,targets,_ = compare(work,meta,j,value)
        if name=="tight-width-6":
            target,points = j,targets
            row["targets"] = targets
        if name not in old:
            row["result"] = value
        emit(dict(name=name,**row))
        results[name] = prior.plain(value)
    for amount in boundaries(points):
        row,_,result = compare(work,meta,dict(target,budget=amount))
        emit(dict(budget=amount,result=result,**row))
    return results


def schedule():
    jobs = dict(questions())
    for name,batch in BATCH.items():
        for group,pair in GROUPS.items():
            for order in range(2):
                for i in range(9):
                    for build in pair[::(-1)**(order+i)]:
                        yield jobs[name],dict(name=name,group=group,batch=batch,order=order,i=i,build=build)


def collect(work,directory,meta,mode,results=None):
    def series(emit):
        nonlocal results
        emit(dict(meta,mode=mode,flags=run.FLAGS,sources=sources(),load=os.getloadavg(),
                  platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name"))))
        if mode=="check":
            results = check(work,meta,emit)
            return
        for j,spec in schedule():
            raw,elapsed = invoke(work,meta,spec["build"],j,"cost",spec["batch"])
            row = json.loads(raw,object_pairs_hook=report.unique)
            answer = row.pop("result")
            require(encode(answer)==encode(results[spec["name"]]),("different result",spec))
            emit(dict(spec,input=digest(j),response=digest(answer),process_ms=elapsed,**row))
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
        results = collect(work,directory,meta,"check")
        collect(work,directory,meta,"cost",results)
    import states_report
    print(json.dumps(states_report.validate(directory),indent=2,allow_nan=False))
