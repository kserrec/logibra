"""Read and independently validate the Step 43.1 archives without OCaml."""
from pathlib import Path
from statistics import median
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import regions_trial as trial
from regions_trial import BUILDS,cases,oracle,report,run,require
import regions_clock as clock
import phase41_records as records
import study

ARCHIVES = {
    "check":("dd0be30fd4844c8059e4fe3f195969ca4114e4a98c9e2f16c72a95d060c2b7df",
             "1da4b3f98f94eb9e2688add0d3d5d4db07addee31abc722a311f185c4e618a40"),
    "profile":("5663b13945b12cc9fe27d5beedb9f90277a3326e26afb8f32e1afb0489c62908",
               "3ccb23f802c57e6e7961f4fde60c1c0ed41457d8436c850b78d56dab59f14ee7"),
    "cost":("358770796ef01507829e282b337ca04c9cab1267cf3b9d473a5484ca30b57af7",
            "18004751a5300c39b809bd3d253d1cadc19d4651c98b5b1b69aaa76e6d0a93da"),
    "clock":("a14ebb5e88c10253f4cb419f9135d46c251f5bf97ea79310ca16762e658b2665",
             "b13aa6700dbebd9762a8d839994f8d0971e2263ca6fd3c0206a757b2cd1ac895"),
}
CHECKS = "1db4429c1b478fba00e9627387df043375b19c06e155d7e92cb19aa12b0a50fa"
TRACES = "9c0a9b28ceae9444792a764be1718bcaa217dea66492dc43ebe682bd9712113d"
STAMPS = {
    "observed":"logibra-sha256:92b67bef3c0660bd69de8df6c9ff6c43f5cba8e58d1d98d2a021ee499ea85a27",
    "timed":"logibra-sha256:8b7d224d81910329b5f6678bee3c315c25af95edb28767ab865343de50c134d4",
}
PHASES = ("matrix","single","reduce","digits","search","reconstruct","model","check")


def same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def key(meta):
    return run.digest(json.dumps(meta,sort_keys=True).encode())


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,digest = records.read(path)
    header,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"regions"/path.name or key(rows[0])==header:
        require(digest==archive,"changed archived recording")
    duration = rows[-1]["seconds"]
    require(report.number(duration,True) and duration<900,"duration")
    return rows


def header(meta,mode):
    report.check_environment(meta)
    report.check_load(meta)
    frozen = report.baseline()
    controls = dict(frozen[2]["controls"])
    del controls["profile_fingerprint"]
    private = {b:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for b,s in STAMPS.items()}
    require(meta["mode"]==mode and meta["sources"]==trial.sources() and meta["flags"]==run.FLAGS
            and same(meta["strict"],controls) and same(meta["private"],private)
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python")),"metadata")
    builds = meta["builds"]
    require(set(builds)==set(meta["clients"])==set(BUILDS),"missing build")
    for n in BUILDS[2:]:
        report.check_builds([builds[k] for k in (*BUILDS[:2],n)],
                            [run.BASE,trial.builds.PARENT,trial.builds.PARENT],frozen[1]["builds"][0])
    owners = roles.known().copy()
    for n in BUILDS:
        images = dict(builds[n]["executables"])
        images[trial.CLIENT] = meta["clients"][n]
        for path,digest in images.items():
            role = path,STAMPS.get(n,records.ORIGINAL)
            require(report.hex_id(digest) and owners.setdefault(digest,role)==role,"image role")
    return {k:v for k,v in meta.items() if k not in ("mode","load")}


def answers(rows):
    summary = {}
    for r,(name,j,want,_) in zip(rows,cases.jobs(),strict=True):
        require(set(r)=={"name","input","result"} and r["name"]==name and
                r["input"]==trial.digest(j),"question")
        value = r["result"]
        summary[name] = dict(input=r["input"],response=trial.digest({k:v for k,v in value.items()
                             if k!="verify_work"}),**oracle.verify(name,j,want,value))
    require(trial.digest(rows)==CHECKS,"changed work, diagnostic or record")
    return summary


def bind(row,spec,ref,extra):
    expected = dict(spec,input=ref["input"],response=ref["response"])
    require(set(row)==set(expected)|extra|{"process_ms"} and
            same({k:row[k] for k in expected},expected),"order, case or answer")
    require(report.number(row["process_ms"],True) and row["process_ms"]<=12000,"process duration")


def trace(j,ref,p):
    events = p["events"]
    require(all(type(x) is int and x>=0 for x in events.values()),"operation count")
    for prefix in ("","check_"):
        def n(k):
            return events.get(prefix+k,0)
        require(n("completed")<=n("visited")<=n("reserved")<=n("matrices")*2**len(cases.names(j))
                and n("kept")<=n("completed") and n("singles")<=n("completed")
                and n("expanded")<=n("states") and n("duplicates")<=n("transitions"),"region counts")
        if "work" in ref:
            require(n("completed")==n("visited")==n("reserved")==n("matrices")*2**len(cases.names(j)),
                    "unfinished matrix")
    if "work" in ref:
        proofs = ref["closures"]
        require(p["spent"]==ref["work"] and not p["stopped"] and
                events.get("check_states",0)==sum(a for a,b,c in proofs) and
                events.get("check_transitions",0)==sum(a*b for a,b,c in proofs) and
                events.get("check_kept",0)==sum(c for a,b,c in proofs) and
                events.get("check_sums",0)==sum(b for a,b,c in proofs),"certificate replay counts")
    else:
        require(p["stopped"] in ("","matrix","search") and not events.get("check_states"),"stop stage")


def span(values):
    return [min(values),median(values),max(values)]


def profiles(rows,summary,seconds):
    require(len(rows)==4*len(summary),"profile count")
    elapsed = 0
    for i,(name,j,_,batch) in enumerate(cases.jobs()):
        ref = summary[name]
        group = rows[4*i:4*i+4]
        first = group[0]["profile"]
        trace(j,ref,first)
        for k,row in enumerate(group):
            spec = dict(name=name,build="timed" if k else "observed",batch=4*batch if k else 1,i=max(0,k-1))
            bind(row,spec,ref,{"profile","cpu_ms","allocated"})
            elapsed += row["process_ms"]
            p = row["profile"]
            stages = p["stages"]
            require(set(p)=={"spent","events","stopped","stages"} and (not k or not p["events"])
                    and set(stages)==set(PHASES) and p["stopped"]==first["stopped"] and
                    type(p["spent"]) is int and 0<p["spent"]==first["spent"]<=8000000,"profile layout")
            for stage,x in stages.items():
                require(set(x)=={"allocated","cpu_ms","work"} and type(x["work"]) is int
                        and x["work"]==first["stages"][stage]["work"] and x["work"]>=0
                        and all(report.number(x[m]) for m in ("cpu_ms","allocated")),"stage accounting")
            require(report.number(row["cpu_ms"],True) and report.number(row["allocated"],True)
                    and row["cpu_ms"]*row["batch"]<=row["process_ms"]
                    and sum(x["work"] for x in stages.values())<=p["spent"]
                    and all(sum(x[m] for x in stages.values())<=row[m]+1e-8
                            for m in ("cpu_ms","allocated")),"profile totals")
        ref.update(events=first["events"],spent=first["spent"],stopped=first["stopped"],
                   bits=max(first["events"].get(k,0) for k in ("magnitude","check_magnitude")).bit_length())
        breakdown = {}
        for stage in (*PHASES,"other"):
            def metric(row,m):
                p = row["profile"]
                if stage=="other":
                    total = p["spent"] if m=="work" else row[m]
                    return total-sum(s[m] for s in p["stages"].values())
                return p["stages"][stage][m]
            breakdown[stage] = dict(work=metric(group[0],"work"),
                allocated=span([metric(r,"allocated") for r in group[1:]]),
                cpu_ms=span([metric(r,"cpu_ms") for r in group[1:]]),
                cpu_share=span([metric(r,"cpu_ms")/r["cpu_ms"] for r in group[1:]]))
        ref.update(stages=breakdown,profile_cpu_ms=span([r["cpu_ms"] for r in group[1:]]),
                   dominant=[k for k,v in breakdown.items() if v["cpu_share"][0]>.5])
    require(elapsed<=seconds*1000,"impossible profile duration")
    def counts(p):
        return [p["spent"],p["stopped"],p["events"],{k:s["work"] for k,s in p["stages"].items()}]
    require(trial.digest([counts(r["profile"]) for r in rows[::4]])==TRACES,"changed counters or work")


def costs(rows,summary,seconds):
    elapsed = 0
    values = {}
    for (_,spec),row in zip(trial.schedule(),rows,strict=True):
        name = spec["name"]
        ref = summary[name]
        bind(row,spec,ref,{"stages","peak","live"})
        require(type(row["live"]) is type(row["peak"]) is int and
                0<row["live"]*8<=row["peak"]*1024<=768*1024**2,"memory")
        expected = {"ask","verify","check","export","replay"} if "work" in ref else {"ask"}
        require(set(row["stages"])==expected,"missing stage")
        report.check_stages(row["stages"],name,spec["batch"],row["process_ms"])
        records.check_duration(row)
        elapsed += row["process_ms"]
        sample = dict(peak=row["peak"],live=row["live"],process_ms=row["process_ms"])
        for stage,x in row["stages"].items():
            for k in ("cpu_ms","wall_ms","allocated"):
                require(report.number(x[k],True),"invalid cost")
                sample[stage+"."+k] = x[k]
        values[name,spec["order"],spec["i"],spec["build"]] = sample
    require(elapsed<=seconds*1000,"impossible cost duration")
    for name,ref in summary.items():
        def compare(metric):
            pairs = [[[values[name,o,i,b][metric] for b in BUILDS[:2]] for i in range(9)] for o in range(2)]
            return dict(control=study.calibration(pairs),series=[report.paired(p,False) for p in pairs])
        ref["costs"] = {k:compare(k) for k in values[name,0,0,BUILDS[0]]}


def overhead(rows,meta):
    first = rows[0]
    report.check_load(first)
    require(first["compiler"]==STAMPS["timed"] and report.hex_id(first["client"]) and
            first["affinity"]==meta["affinity"] and
            first["sources"]=={name:run.digest((HERE/name).read_bytes()) for name in clock.SOURCES},
            "clock client")
    owners = roles.known().copy()
    roles.collect(owners,"regions",meta)
    roles.register(owners,{roles.CLOCK:first["client"]},first["compiler"])
    samples = rows[1:-1]
    for i,row in zip(range(9),samples,strict=True):
        require(row["first"]==("wrapped" if i%2 else "plain") and row["plain"]["inside_us"]==0,
                "clock order")
        for method in ("plain","wrapped"):
            x = row[method]
            require(all(report.number(x[k]) for k in ("us","bytes","inside_us")) and
                    x["inside_us"]<=x["us"]<=1200,"empty stage")
    return {k:span([s["wrapped"][k]-s["plain"][k] for s in samples])
            for k in ("us","inside_us","bytes")}


def validate(directory):
    data = {m:read(directory,m) for m in ("check","profile","cost")}
    meta = [header(rows[0],m) for m,rows in data.items()]
    require(all(same(m,meta[0]) for m in meta),"different experiments")
    summary = answers(data["check"][1:-1])
    for fn,k in ((profiles,"profile"),(costs,"cost")):
        rows = data[k]
        fn(rows[1:-1],summary,rows[-1]["seconds"])
    result = dict(cases=summary,seconds={m:v[-1]["seconds"] for m,v in data.items()})
    if directory.resolve()==HERE/"regions" or (directory/"clock.jsonl").exists():
        result["overhead"] = overhead(read(directory,"clock"),meta[0])
    return result


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
