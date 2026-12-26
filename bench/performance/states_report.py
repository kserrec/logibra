"""Read, check and summarize the Step 43.3 recordings offline."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import states_trial as trial
import states_repeat as repeat
from states_trial import BUILDS,builds,digest,report,require,run
from lazy_report import earlier,records,oracle,same,sample,ground_report

STAMPS = {
    "memo":"logibra-sha256:f600c7a73f132967822f1dc04eadf0ca8f109914b5cb5ff37ba6138139fa21a9",
    "collide":"logibra-sha256:9f3a130aaf408f3b523ccd13e61dec6fbe5ea56ea581e780ce59d0410bac73da",
    "seen":"logibra-sha256:62ad3eaca1fd73e464e20bf965aaf7e729c99e28f093e15dc373e934bbefac35",
}
ARCHIVES = {
    "check":("9e97a4ff031f70f68d30698606b56d6451059d1da76951cba85ba0b1aeb0e93e",
             "deb6fa73be0b719be2b521eef9b55e572dd79e5505708031e4d315cb66ae8c9c"),
    "cost":("4dcd2ecfb417c98cf0b0ad6f894fc8abdcef0e9a7dcea83215bfdf04bd360f0d",
            "641cf124f32b172fef560dc32945101916b89b20fa9192d1073eca114bfb0211"),
    "repeat":("ea3d1a26cabdb65b479deb6e8e2313302d62497ed2a92696c613dccc06f7e05c",
              "01dca2d708dd939d062e09415645d0d89ce7070181daed5d53bff26bc3bfb77b"),
}
CHECKS = "4ff91878daebbdc2620912f579a7342a806a7c16035e163cdd9f02d93296e573"
# Slot array, two refs, scratch and at most 256 three-field entries
# each retaining one 16-coordinate vector on the 64-bit trial host.
MAX_BYTES = 8*(257+4+17+256*(4+17))


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    header,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"states"/path.name or earlier.key(rows[0])==header:
        require(checksum==archive,"changed archived recording")
    seconds = rows[-1]["seconds"]
    require(report.number(seconds,True) and seconds<900,"duration")
    return rows


def header(meta,mode):
    if mode=="repeat":
        meta = meta.copy()
        require(meta.pop("supplement")==repeat.sources(),"repeat sources")
    report.check_environment(meta)
    report.check_load(meta)
    frozen = report.baseline()
    strict = dict(frozen[2]["controls"])
    del strict["profile_fingerprint"]
    private = {n:dict(compiler=c,fingerprint=run.identity.fingerprint(c),old_pin="different_build")
               for n,c in STAMPS.items()}
    require(meta["mode"]==mode and meta["flags"]==run.FLAGS and roles.sources(meta["sources"],trial.sources())
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and same(meta["strict"],strict) and same(meta["private"],private),"metadata")
    binaries = meta["builds"]
    require(set(binaries)==set(meta["clients"])==set(BUILDS),"missing client")
    order = ("original","reviewed","seen","memo","collide")
    report.check_builds([binaries[n] for n in order],[run.BASE]+[builds.PARENT]*4,frozen[1]["builds"][0])
    owners = roles.known().copy()
    for n in BUILDS:
        images = dict(binaries[n]["executables"])
        images[trial.CLIENT] = meta["clients"][n]
        for path,h in images.items():
            role = path,STAMPS.get(n,records.ORIGINAL)
            require(report.hex_id(h) and owners.setdefault(h,role)==role,"image role")
    return {k:v for k,v in meta.items() if k not in ("load","mode")}


def disjoint(j,result):
    n = len(j["premises"])
    cap = j["premises"][0][1]
    require(result["status"]=="open" and 1<result["verify_work"]<result["work"]<=trial.LIMIT,
            "missing reconstructed model")
    proof = oracle.certificate(j,"open",result["wire"])
    # Saturating the union bound requires full, disjoint exceptions.
    # Reconstruct returns increasing masks. Counting_decision.solve_branch
    # reverses them on export, so the lowest missing bit comes first.
    names = ["C"+str(k) for k in range(n)]
    people = [dict(classes=["Applicant"]+[x for x in names if x!=c],size=cap) for c in names]
    expected = ["Compared",dict(base=[],positive=["Model",people],negative=["Model",[]])]
    answer = json.loads(result["wire"])["evidence"][1]["answer"]
    require(same(answer,expected),"exception sizes, order or polarity")
    return dict(input=digest(j),response=digest(trial.prior.plain(result)),status="open",work=result["work"],
                verify_work=result["verify_work"],**proof)


def trace(row,events=None):
    modes = row["modes"]
    require(report.hex_id(row["stream"]) and set(modes)==set(trial.MODES),"observer modes")
    for key,prefix in (("search",""),("verify","check_")):
        plain = modes["bypass"][key]
        for mode,phases in modes.items():
            require(set(phases)=={"search","verify"},"observer paths")
            stats = phases[key]
            require(all(type(x) is int and x>=0 for x in stats.values()),"operation count")
            def count(k):
                return stats.get(k,0)
            for k in ("branches","states","index_bytes","frontier","expanded","lookups","new",
                      "present","bits","unfinished"):
                require(count(k)==plain.get(k,0),"changed state stream")
            require(count("tree_lookups")+count("hits")==count("lookups")
                    ==count("new")+count("present")+count("unfinished")
                    and count("hits")<=count("present")+count("unfinished")
                    and count("repriced")<=count("stale")<=count("tree_lookups")
                    and count("collisions")<=count("tree_lookups")
                    and count("invalidations")<=count("new")
                    and count("expanded")<=count("states")
                    and count("frontier")<=count("states")
                    and count("cache_bytes")<=MAX_BYTES,"inconsistent state counts")
            if mode=="bypass" or not count("cache_bytes"):
                require(not any(count(k) for k in ("cache_bytes","hits","invalidations","collisions","stale")),
                        "unexpected memoization")
            if key=="verify":
                require(not any(count(k) for k in ("expanded","frontier","new","stale","bits")),
                        "checker reused search")
        if events is not None:
            for field,original in (("states","states"),("lookups","transitions"),("frontier","frontier"),
                                   ("expanded","expanded"),("bits","bits"),("present","duplicates")):
                if field!="present" or key=="search":
                    require(plain.get(field,0)==events.get(prefix+original,0),("43.1 counts",key,field))


def checks(rows):
    _,history = trial.prior.history()
    questions = dict(trial.questions())
    for row,(name,j) in zip(rows[:len(questions)],questions.items(),strict=True):
        if name not in history:
            history[name] = disjoint(j,row["result"])
            require(row["modes"]["memo"]["search"]["bits"]==2,"reconstructed path")
        ref = history[name]
        require(row["name"]==name and row["input"]==ref["input"]==digest(j)
                and row["response"]==ref["response"],"question or answer")
        trace(row,ref.get("events"))
        ref.update(modes=row["modes"],stream=row["stream"])
        if name.startswith(("disjoint-","tight-width-")):
            # One search. The queue can grow after its last removal.
            # The accepting state goes into the index but never the queue.
            search = row["modes"]["bypass"]["search"]
            require(search["branches"]==1,"expected one search")
            final = search["states"]-search["expanded"]-int(ref["status"]=="open")
            ref["peak_pending"] = max(search["frontier"],final)
        if name=="tight-width-6":
            targets = row["targets"]
            require(all(0<a<b<ref["work"] for a,b in targets.values()),"lookup boundaries")
    limits = rows[len(questions):]
    for row,amount in zip(limits,trial.boundaries(targets),strict=True):
        j = dict(questions["tight-width-6"],budget=amount)
        failure = dict(status="resource_limit",message=f"Inference search exceeded the {amount}-term-node work limit",
                       where="numerical",line=None,span=None,pos=None,end_pos=None)
        require(row["budget"]==amount and row["input"]==digest(j) and same(row["result"],failure)
                and row["response"]==digest(failure),"short budget")
        trace(row)
        for name,(start,stop) in targets.items():
            if start<=amount<=stop:
                counts = row["modes"]["memo"][name.split("-")[0]]
                require(counts.get("unfinished",0)==int(amount<stop),"wrong debit boundary")
    require(digest(rows)==CHECKS,"changed evidence, charges or counters")
    return dict(cases=history,targets=targets,limits=len(limits))


def costs(rows,seconds,summary,series=trial):
    values = {}
    for (j,spec),row in zip(series.schedule(),rows,strict=True):
        name = spec["name"]
        ref = summary["cases"][name]
        require(ref["input"]==digest(j),"timing input")
        key = name,spec["group"],spec["order"],spec["i"],spec["build"]
        values[key] = sample(row,spec,ref)
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"impossible series duration")
    for name in series.BATCH:
        def compare(metric):
            def pairs(group):
                return [[[values[name,group,o,i,b][metric] for b in trial.GROUPS[group]]
                         for i in range(9)] for o in range(2)]
            return ground_report.decision(pairs("control"),pairs("trial"))
        metrics = values[name,"trial",0,0,"reviewed"]
        key = "costs" if series is trial else "repeat"
        summary["cases"][name][key] = {k:compare(k) for k in metrics}


def validate(directory):
    data = {m:read(directory,m) for m in ("check","cost")}
    if directory.resolve()==HERE/"states" or (directory/"repeat.jsonl").exists():
        data["repeat"] = read(directory,"repeat")
    metadata = [header(rows[0],m) for m,rows in data.items()]
    require(all(same(meta,metadata[0]) for meta in metadata),"different builds")
    result = checks(data["check"][1:-1])
    result["seconds"] = {m:rows[-1]["seconds"] for m,rows in data.items()}
    costs(data["cost"][1:-1],result["seconds"]["cost"],result)
    if "repeat" in data:
        costs(data["repeat"][1:-1],result["seconds"]["repeat"],result,repeat)
    return result


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
