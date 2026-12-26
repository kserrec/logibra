"""Check Step 44.3c from the saved inputs. No Dune, timers or optional competitors."""
from collections import Counter
from pathlib import Path
import json
import shutil
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reintegration as study
import reintegration_new as fresh
import integration_report as old
from integration_report import builds, cases, history, read, number, hex_id
from reintegration import SIDES, run, encode, require

PRIOR = HERE/"integration"
ARCHIVE = HERE/"reintegration"
SIGNATURE = "de8d82ed54a7836ab993ac56e1ad2e1387bbb24e431a161634f6239069c481ce"
FILES = (*old.FILES, "fresh.jsonl", *("meta/"+s+".jsonl" for s in study.STAGES))


def assemble(base):
    """Combine the two parts of the original schedule in the reader's order."""
    data,out = base/"results",base/"archive"
    out.mkdir()
    for name in FILES:
        path = out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        if name=="live.jsonl":
            grids = read(data/"grids.jsonl")
            others = read(data/"others.jsonl")
            require(len(grids)==2 and len(others)==11,"missing comparison")
            rows = [grids[0],*others[:3],grids[1],*others[3:]]
            path.write_text("".join(encode(r)+"\n" for r in rows))
        else:
            source = base/"results-meta"/path.name if name.startswith("meta/") else data/name
            shutil.copyfile(source,path)
    return out


def signature(folder):
    return run.digest(encode({k:old.digest(folder/k) for k in FILES}).encode())


def stages(metadata):
    sources = study.sources()
    intervals = {}
    for name in study.STAGES:
        header,end = metadata[name]
        old.check_load(header)
        old.check_load({k:v for k,v in end.items() if k!="end"})
        a,b = header["start"],end["end"]
        require(header["stage"]==name and header["revisions"]==list(study.REVS)
                and header["seeds"]==study.SEEDS and header["sources"]==sources and
                end.get("completed") is True and number(a) and number(b) and
                b>a and end["seconds"]==b-a,"phase, sources or duration")
        intervals[name] = (a,b)
    for stage in ("build","recorded","grids","native","stress","repeat"):
        a,b = intervals[stage]
        for other,(left,right) in intervals.items():
            if stage!=other:
                require(right<=a or left>=b,("overlap",stage,other))
    require(intervals["build"][1]<=intervals["recorded"][0] and
            min(a for k,(a,b) in intervals.items() if k not in ("build","recorded"))
            >=intervals["recorded"][1] and
            intervals["native"][1]<=intervals["fresh"][0] and
            max(b for k,(a,b) in intervals.items() if k!="repeat")<=intervals["repeat"][0],
            "schedule")
    return {k:b-a for k,(a,b) in intervals.items()}


def deterministic(rows):
    # Match evidence and cost in work units, never physical measurements.
    yield rows[0]["grid"]
    for r in rows[1:5]:
        yield r["records"]
        for v in r["rows"]:
            yield [v[k] for k in ("name","batch","status","work","bytes","digest")]
    for r in rows[33:-1]:
        yield {k:v for k,v in r.items() if k!="costs"}


def historical(native,histories,sessions):
    def matches(a,b,label):
        for x,y in zip(a,b,strict=True):
            require(encode(x)==encode(y),label)
    matches(deterministic(native),deterministic(read(PRIOR/"native.jsonl")),"changed answer or proof")
    def sequences(rows):
        return (r for r in rows if r.get("stage")=="history")
    matches(sequences(histories),sequences(read(PRIOR/"histories.jsonl")),"changed history")
    def transcripts(rows):
        return (r for r in rows if "transcript" in r)
    matches(transcripts(sessions),transcripts(read(PRIOR/"stress.jsonl")),"changed stress transcript")


def new_cells(rows,prior):
    seen = {r["request"] for r in prior[33:-1]}
    groups = {group:Counter() for group in study.SEEDS}
    for row,(group,kind,n,data) in zip(rows,fresh.cells(),strict=True):
        request = run.digest(history.messages(data))
        require(request not in seen and row["stage"]=="cell" and
                (row["group"],row["series"],row["n"],row["request"])==(group,kind,n,request),
                "wrong or reused request")
        seen.add(request)
        cases.check(group,kind,n,row["output"],row["bytes"])
        require(hex_id(row["proof"]) and row["proof"]!=run.digest(b"") and
                set(row["costs"])==set(SIDES),"missing proof or side")
        for cost in row["costs"].values():
            old.metrics(cost)
            require(0<cost["peak_kib"]<=768*1024 and
                    cost["wall_ms"]<=cost["process_ms"]<=12000,"process measurement")
        groups[group][kind] += 1
    require(len(seen)==192 and all(v==Counter({k:3 for k in fresh.scale.SERIES})
                                   for v in groups.values()),"fresh coverage")
    return groups


def new_histories(rows,prior):
    seen = {r["requests"] for r in prior if r.get("stage")=="history"}
    groups = {group:Counter() for group in study.SEEDS}
    for row,(group,name,events,case) in zip(rows,fresh.histories(),strict=True):
        digest = run.digest(history.messages(events))
        require(row["stage"]=="history" and (row["group"],row["name"])==(group,name)
                and digest==row["requests"] and digest not in seen and hex_id(row["answers"]),
                "different history")
        seen.add(digest)
        versions = {}
        for event,values in zip(events,row["observations"],strict=True):
            state,*work,size = values
            require(len(work)==3 and state==old.previous.history(event,case)[2] and
                    all(type(n) is int and 0<n<=8000000 for n in work) and
                    type(size) is int and 0<size<=16*1024**2 and
                    versions.setdefault(event["source"],values)==values,"graph observation")
        groups[group].update(histories=1,observations=len(events))
    require(len(seen)==456,"fresh history coverage")
    return groups


def clients(rows):
    seen = set()
    result = []
    for row,(group,tool,request,expected) in zip(rows,fresh.clients(),strict=True):
        token = run.digest(request)
        require((row["group"],row["tool"],row["input"])==(group,tool,token)
                and token not in seen and set(row["costs"])==set(SIDES),"client order or input")
        seen.add(token)
        output = row["output"].encode()
        fresh.validate(group,tool,request,expected,output)
        for side,values in row["costs"].items():
            require(values["wire"]==run.digest(output) and
                    all(number(values[k]) for k in ("user_s","system_s"))
                    and 0<values["wall_ms"]<=12000 and 0<values["peak_kib"]<=768*1024,
                    "client output or measurement")
        result.append(dict(group=group,tool=tool,request=token,response=run.digest(output),
                           bytes=len(output),frames=len(expected) if tool=="server" else 3))
    return result


def supplementary(rows,meta,native,histories):
    header = rows[0]
    require(old.complete(rows)<900 and header["sources"]==fresh.sources()
            and header["seeds"]==study.SEEDS and set(header["programs"])==set(SIDES),
            "fresh inputs or deadline")
    for side,programs in header["programs"].items():
        builds = meta["builds"][side]["images"]
        server = programs[fresh.editor.builds.LSP]
        require(hex_id(server) and programs=={
            fresh.editor.builds.LSP:server,run.ENGINE:builds[run.ENGINE],
            history.CLIENT:builds[history.CLIENT],
            old.native.CELLS:native[0]["clients"][side][old.native.CELLS]},
            "wrong supplementary executable")
    return dict(clients=clients(rows[1:7]),cells=new_cells(rows[7:67],native),
                histories=new_histories(rows[67:-1],histories))


def stops(rows):
    """Derive the expected targets and stop positions without the scheduler."""
    totals = {}
    for side in SIDES:
        counts = Counter()
        for mode in ("engine","repl"):
            samples = [r for r in rows if r.get("side")==side and r.get("mode")==mode]
            require(len(samples)==13,"missing samples")
            times = [batch for r in samples[:-1] for batch in r["times_ms"]]
            require(len(times)==3000,"controls")
            interrupts = []
            for i,t in enumerate(times,1):
                if i%12==0:
                    interrupts.append(i%24==0)
                    counts["interrupts"] += 1
                    size = 2
                elif i%(3 if mode=="engine" else 4)==0:
                    counts["timeouts" if mode=="engine" else "rejections"] += 1
                    size = 2
                else:
                    size = 1
                require(len(t)==size,"stop position")
                counts["exchanges"] += size
            require(samples[-1]["group_signals"]==interrupts,"signal targets")
        require(counts==dict(exchanges=7750,timeouts=750,rejections=500,interrupts=500),
                "stop coverage")
        totals[side] = counts
    return totals


def sqlite(folder):
    observed = {}
    for side in SIDES:
        rows = history.decode((folder/side/"scale.json").read_bytes())["series"]
        dense = {}
        for row in rows:
            if row["tool"]=="SQLite" and row["series"]=="dense" and row["n"]>=128:
                dense[str(row["n"])] = [[s["status"],s["wall"]] for s in row["samples"]]
        require(set(dense)=={"128","256"},"missing dense control")
        observed[side] = dense
    return observed


def summary(folder):
    digest = signature(folder)
    metadata = {stage:read(folder/"meta"/(stage+".jsonl")) for stage in study.STAGES}
    if folder.resolve()==ARCHIVE or (ARCHIVE.exists() and
            metadata["build"][0]==read(ARCHIVE/"meta/build.jsonl")[0]):
        require(digest==SIGNATURE,"changed Step 44.3c archive")
    require(old.manifest(PRIOR,True)==old.ARCHIVE,"changed comparison reference")
    durations = stages(metadata)
    native,histories,sessions,new = [read(folder/(s+".jsonl"))
                                   for s in ("native","histories","stress","fresh")]
    historical(native,histories,sessions)
    require(old.complete(native)<900 and old.complete(histories)<900,"native study duration")
    with patch.object(builds,"REVS",study.REVS):
        result = old.summary(folder,archived=False)
    previous = history.decode((PRIOR/"report.json").read_bytes())
    for field in ("controls","tests","cells","grid","distinct_requests","partial"):
        require(result[field]==previous[field],("changed control",field))
    for suite in ("policies","holdout"):
        for tool in ("Python","Logibra","ZEN","Z3"):
            require(result["live"][suite][tool]==previous["live"][suite][tool],
                    ("complete policy outcome",suite,tool))
    for name in ("baselines","explanations","approvals"):
        require(result["live"][name]==previous["live"][name],("extended study",name))
    for row in read(folder/"live.jsonl"):
        if row["study"]=="scale":
            require(row["seconds"]<=durations["grids"],"grid duration")
    meta = history.decode((folder/"builds.json").read_bytes())
    require(history.decode((folder/"alternatives.json").read_bytes())==
            history.decode((PRIOR/"alternatives.json").read_bytes()),"different external tools")
    return dict(signature=digest,seconds=durations,seeds=study.SEEDS,
                historical=result,stops=stops(sessions),dense=sqlite(folder),
                fresh=supplementary(new,meta,native,histories))


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--assemble":
        folder = assemble(Path(sys.argv[2]))
    else:
        require(len(sys.argv)==2,"expected archive directory or --assemble BASE")
        folder = Path(sys.argv[1])
    print(json.dumps(summary(folder),ensure_ascii=False,allow_nan=False,indent=2))
