"""Read the final Term Logibra comparison offline. See confirmation.md."""
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirmation_gates as gates
import confirmation_install as install
import confirmation_profile as profile
import confirmation_review as review
import ground_report
import phase41_records
import reintegration_report as previous
from confirmation_review import PARENT, STRICT, cases, digest, encode, history, native, require, run
from report import baseline, check_builds, check_environment, check_load, check_sample
from report import hex_id, measures, number, paired, read, unique

ARCHIVE = HERE/"confirmation"
REVIEW = ("builds.json","questions.jsonl","cumulative.jsonl","applications.jsonl")
FILES = (*REVIEW,"packages.jsonl","clean.jsonl","comparisons.jsonl","gates.json",
         "profile.json","forward.jsonl","reverse.jsonl")
SIGNATURE = "9feaff6d90487940cd41a77878ccb73b2eefaa88682e4d7ae52680777276395b"
REFERENCE = baseline()[1]["builds"][0]
CONTROLS = {k:v for k,v in baseline()[2]["controls"].items() if k!="profile_fingerprint"}


def assemble(base):
    folder = base/"archive"
    folder.mkdir()
    for name in FILES:
        root = base/"confirmed" if name in REVIEW else base/"gates" if name=="gates.json" else base
        shutil.copyfile(root/name,folder/name)
    return folder


def signature(folder):
    return digest({name:run.digest((folder/name).read_bytes()) for name in FILES})


def load(path):
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def same(a,b):
    return encode(a)==encode(b)


def series(folder,name,token,limit):
    rows = read(folder/(name+".jsonl"))
    head,end = rows[0],rows[-1]
    check_load(head)
    check_load(end)
    key = "order" if name in profile.ORDERS else "mode"
    require(head[key]==name and head["builds"]==token and end.get("completed") is True
            and number(end["seconds"],True) and end["seconds"]<limit,"series or deadline")
    if name=="applications":
        # The transcript and cell clients launch one after another.
        # This excludes history checks, cross-replay and driver overhead.
        elapsed = sum(cost["process_ms" if "stage" in row else "wall_ms"]
                      for row in rows[1:-1] for cost in row.get("costs",{}).values())
        require(elapsed<=1000*end["seconds"],"applications shorter than processes")
    return head,rows[1:-1],end["seconds"]


def check_images(images,paths,owners):
    require(set(images)==set(paths),"missing client")
    for name,image in images.items():
        require(hex_id(image) and owners.setdefault(image,name)==name,"image role")


def builds(meta):
    check_environment(meta)
    require(meta["history"]==cases.audit.review.HISTORY and meta["revisions"]==list(review.HISTORY)
            and meta["sources"]==review.sources() and meta["seeds"]==cases.SEEDS
            and meta["predictions"]==review.INPUTS==cases.predictions()
            and meta["flags"]==run.FLAGS and same(meta["strict"],CONTROLS)
            and meta["selections"]==2 and all(meta[k] for k in ("node","cpu","python"))
            and set(meta["builds"])==set(meta["tools"])==set(meta["extra"])==set(STRICT),
            "comparison inputs")
    check_builds([meta["builds"][s] for s in STRICT],[run.BASE,PARENT],REFERENCE)
    owners = {}
    for side in STRICT:
        check_images(meta["builds"][side]["executables"],REFERENCE["executables"],owners)
        check_images(meta["tools"][side],review.builds.TOOLS,owners)
        check_images(meta["extra"][side],review.EXTRA,owners)


def questions(rows):
    old = [dict(previous=digest(r)) for _,r in cases.earlier()]
    require(len(old)==216 and rows[:216]==old,"historical question")
    groups = {group:Counter() for group in cases.SEEDS}
    costs = {}
    for row,(group,spec) in zip(rows[216:],cases.questions(),strict=True):
        family,i,j,want = spec
        result = row["result"]
        require(same(row,dict(group=group,family=family,i=i,request=j,want=want,result=result)),
                "wrong question")
        cases.fresh.verify(spec,result)
        groups[group][result["status"]] += 1
        wire = result["wire"]
        data = history.decode(wire)["evidence"][1]
        costs[f"{group}-{family}-{i}"] = dict(bytes=len(wire.encode()),status=result["status"],
            work=result.get("work",data.get("work")),verify_work=result.get("verify_work"))
    require(len(costs)==144,"missing profile")
    return dict(earlier=len(old),outcomes=groups,cases=costs)


def cumulative(rows):
    old = cases.audit.review
    require(len(rows)==1108 and same(rows,old.read(old.ARCHIVE,"review")[1:-1]),"cumulative replay")
    return old.prior(rows)


def cells(rows,prior):
    def fixed(row):
        return {k:v for k,v in row.items() if k!="costs"}
    require(len(prior)==194 and len(rows)==254 and
            all(same(fixed(r),fixed(p)) for r,p in zip(rows[:194],prior,strict=True)),"old cells")
    for row,(group,kind,n,j) in zip(rows[194:],cases.cells(),strict=True):
        require(row["stage"]=="cell" and (row["group"],row["series"],row["n"])==(group,kind,n)
                and row["request"]==run.digest(history.messages(j)),"cell input")
        native.cases.check(group,kind,n,row["output"],row["bytes"])
        require(hex_id(row["proof"]) and row["proof"]!=run.digest(b"") and
                type(row["bytes"]) is int and 0<row["bytes"]<=16*1024**2,"missing proof")
    for row in rows:
        require(set(row["costs"])==set(STRICT),"missing comparison")
        for cost in row["costs"].values():
            previous.old.metrics(cost)
            require(0<cost["peak_kib"]<=768*1024 and
                    max(cost["wall_ms"],cost["cpu_ms"])<=cost["process_ms"]<=12000,"cell resources")
    return Counter(r["output"]["status"] for r in rows)


def histories(rows,prior):
    require(len(prior)==456 and rows[:456]==[dict(previous=digest(r)) for r in prior],"old histories")
    groups = {group:Counter() for group in cases.SEEDS}
    for row,(group,name,events,case) in zip(rows[456:],cases.histories(),strict=True):
        require(row["stage"]=="history" and (row["group"],row["name"])==(group,name)
                and row["requests"]==run.digest(history.messages(events))
                and hex_id(row["answers"]),"history input")
        versions = {}
        for event,values in zip(events,row["observations"],strict=True):
            state,*work,size = values
            require(state==native.history_report.history(event,case)[2] and len(work)==3
                    and all(type(n) is int and 0<n<=8000000 for n in work)
                    and type(size) is int and 0<size<=16*1024**2
                    and same(versions.setdefault(event["source"],values),values),"graph observation")
        groups[group].update(histories=1,observations=len(events))
    return dict(earlier=len(prior),observations=sum(len(r["observations"]) for r in prior),new=groups)


def applications(rows):
    old,events,clients = cases.previous()
    require(len(rows)==800 and len(clients)==6 and all(r["output"]==c["output"]
            for r,c in zip(rows[:6],clients,strict=True)),"applications or earlier client")
    # Reuse the 44.3c transcript and measurement checks with this step's inputs.
    with patch.object(previous.fresh,"clients",return_value=list(cases.clients())):
        checked = previous.clients(rows[:10])
    return dict(clients=checked,cells=cells(rows[10:264],old),histories=histories(rows[264:],events))


def correctness(folder):
    meta = load(folder/"builds.json")
    builds(meta)
    result = dict(seconds={},seeds=cases.SEEDS,selection_tests=meta["selections"])
    for check in (questions,cumulative,applications):
        name = check.__name__
        _,rows,seconds = series(folder,name,digest(meta),1800)
        result[name] = check(rows)
        result["seconds"][name] = seconds
    return result


def installation(folder,platform):
    sources = ["release/build.py","release/check.sh","test/installed/consumer.ml","test/installed/dune",
               "bench/performance/confirmation_install.py","bench/performance/confirmation-protocol.md"]
    files = {s:run.digest((run.ROOT/s).read_bytes()) for s in sources}
    times = {}
    def checks(mode,count):
        head,*rows = read(folder/(mode+".jsonl"))
        run.report.check_observations([head,*rows])
        require(head==dict(mode=mode,sources=files,image=install.IMAGE,platform=platform)
                and len(rows)==count and all(number(r["seconds"],True) and r["seconds"]<=600
                                             for r in rows),"installation run")
        times[mode] = [r["seconds"] for r in rows]
        return rows
    rows = checks("packages",8)
    archives = {}
    programs = run.build.PROGRAMS
    libraries = {p:["libc.so.6","libm.so.6"] for p in programs}
    for row,(side,rev) in zip(rows[:4],install.ROLES.items(),strict=True):
        manifest = dict(commit=rev,platform="Ubuntu 24.04 x86-64",product="Term Logibra",
                        version="1.0.0",locked_build_packages=REFERENCE["locked"],
                        dynamic_libraries=libraries)
        require(row["side"]==side and row["revision"]==rev and row["manifest"]==manifest
                and hex_id(row["archive"]),"distribution manifest")
        check_images(row["programs"],programs,{})
        archives[side] = row["archive"]
    require(archives["tag"]==install.PUBLISHED and archives["parent"]==archives["repeat"]
            and len(set(archives.values()))==3
            and rows[1]["programs"]==rows[2]["programs"]==rows[3]["programs"],"release bytes")
    sides = ("tag","base","parent")
    for side,row in zip(sides,rows[4:7],strict=True):
        require(row["side"]==side and row["source"]==files["test/installed/consumer.ml"]
                and row["consumer"]=="Installed Logibra library checks passed","outside consumer")
        check_images(row["commands"],install.COMMANDS,{})
    pair = rows[-1]
    expected = [[a,b,"yes","different_request"] for a in sides for b in sides]
    require(pair["readers"]==expected and pair["bytes"]==41322 and pair["wire"]==CONTROLS["project_wire"]
            and pair["pin"]==CONTROLS["fingerprint"] and pair["stale"]==pair["pin"][:-1]+"0",
            "installed project request or identity")
    for mode in ("clean","comparisons"):
        for side,row in zip(sides,checks(mode,3),strict=True):
            require(row["side"]==side and row["mode"]==mode and row["archive"]==archives[side]
                    and hex_id(row["output"]) and row["records"]==[96,52]
                    and row["comparisons"] is (mode=="comparisons")
                    and row["result"]=="Install, tutorial, project, replay and uninstall passed.",
                    "distribution check")
    return dict(archives=archives,installed=list(sides),request_pairs=len(expected),
                project_bytes=pair["bytes"],seconds=times)


def environment(meta):
    check_environment(meta)
    require(meta["sources"]==profile.sources() and meta["flags"]==run.FLAGS
            and meta["python"] and meta["cpu"] and meta["controls"]==dict.fromkeys("BCD",CONTROLS)
            and set(meta["builds"])==set(meta["images"])==set(profile.REVISIONS)
            and len(set(meta["images"].values()))==1 and hex_id(meta["images"]["A"]),
            "profiling inputs")
    owners = {}
    for name,revision in profile.REVISIONS.items():
        check_builds([meta["builds"][name]],[revision],REFERENCE)
        check_images(meta["builds"][name]["executables"],REFERENCE["executables"],owners)


def placement(head,cpus):
    ticks = head["ticks"]
    require(cpus==head["allowed"] and cpus and cpus==sorted(set(cpus)) and len(ticks)==2
            and all(set(snapshot)==set(map(str,cpus)) and all(len(row)==8 and
                    all(type(t) is int and t>=0 for t in row) for row in snapshot.values())
                    for snapshot in ticks),"CPU counters")
    for key,start in ticks[0].items():
        end = ticks[1][key]
        elapsed = sum(end)-sum(start)
        require(elapsed>0 and 0<=end[3]-start[3]<=elapsed,"CPU interval")
    require(head["selected"]==profile.editor_recheck.select_cpu(ticks,cpus),"profiling CPU")


def samples(head,rows,meta,order):
    placement(head,meta["affinity"])
    ref = baseline()
    result = {}
    records = iter(rows)
    for i,answer in enumerate(ref):
        if "wire_sha256" not in answer:
            continue
        case = answer["case"]
        samples = {}
        for pair,side in profile.launches(order):
            row = next(records,None)
            cross = ("A" if side=="D" else "D") if answer["bytes"] else None
            require(row and (row["case"],row["pair"],row["side"])==(case,pair,side)
                    and row["binary"]==meta["images"][side] and row["cross"]==cross
                    and same(row["answer"],answer),"launch, answer or replay")
            check_sample(row,answer["batch"],(case,pair,side))
            phase41_records.check_duration(dict(row,batch=answer["batch"]))
            require(set(row["stages"])==set(ref[i+1]["stages"]) and row["process_ms"]<=12000
                    and row["peak_kib"]<=768*1024,"stages or resources")
            samples[pair,side] = dict(measures(row))
        result[case] = samples
    require(next(records,None) is None,"extra samples")
    return result


def score(samples,metric,side):
    def pairs(left,right):
        return [[(rows[i,left][metric],rows[i,right][metric]) for i in range(9)] for rows in samples]
    controls = pairs("A","B")
    values = pairs(side,"D")
    if any(x==0 for order in controls for x,_ in order):
        return dict(decision="inconclusive",series=[paired(v,False) for v in values],control=None)
    return ground_report.decision(controls,values)


def timings(folder,meta):
    environment(meta)
    token = run.digest((folder/"profile.json").read_bytes())
    orders = []
    counts = {name:Counter() for name in ("A","C")}
    schedule,workloads = {},{}
    for order in profile.ORDERS:
        head,rows,seconds = series(folder,order,token,900)
        orders.append(samples(head,rows,meta,order))
        require(sum(r["process_ms"] for r in rows)<=seconds*1000,"order shorter than processes")
        schedule[order] = dict(seconds=seconds,cpu=head["selected"],samples=len(rows))
    for answer in baseline():
        if "wire_sha256" not in answer:
            continue
        case = answer["case"]
        series_by_order = [order[case] for order in orders]
        metrics = {}
        for metric in series_by_order[0][0,"A"]:
            comparisons = {}
            for name in counts:
                result = score(series_by_order,metric,name)
                counts[name][result["decision"]] += 1
                comparisons[name] = result
            metrics[metric] = comparisons
        workloads[case] = dict(answer=answer,metrics=metrics)
    return dict(references=profile.REVISIONS,binary=meta["images"]["A"],schedule=schedule,
                pairs_per_order=9,decisions=counts,workloads=workloads)


def summary(folder,fresh=False):
    token = signature(folder)
    require(token==SIGNATURE or fresh and folder.resolve()!=ARCHIVE,"changed final archive")
    meta = load(folder/"profile.json")
    require(meta["platform"]==load(folder/"builds.json")["platform"],"mixed installations")
    return dict(signature=token,protocol=profile.sources()[cases.PROTOCOL],
                gate_protocol=run.digest((HERE/"confirmation-gates.md").read_bytes()),
                gates=gates.validate(load(folder/"gates.json")),
                installation=installation(folder,meta["platform"]),
                correctness=correctness(folder),profile=timings(folder,meta))


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--assemble",action="store_true",help="read fresh collector output")
    args = parser.parse_args()
    folder = assemble(args.directory) if args.assemble else args.directory
    print(json.dumps(summary(folder,args.assemble),ensure_ascii=False,indent=2,allow_nan=False))
