"""Offline validation for the Step 43.9 relevance study."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import flags_trial as trial
from flags_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
from ranks_report import sample
import phase41_records as records
import ground_report

ARCHIVE = HERE/"flags"
ARCHIVES = {
    "repeat":("b8484b981304734216185b53998050f1dc7dabe570cb14e55b2c8cbf3f889fe4",
              "bb039239f7d0b28d7b2851292294a95c9200121fda8d09c952320eee7464bcbc"),
    "cost":("bbe26573f7245a6286a2f7bbe857871e54b1e7d987d43c0724fb486b346f15ef",
              "c85dbaf096e7afab844d4e718823f0e1a7c24340461c86a69567640fcd49742d"),
    "split":("2129ef7ecdf9e3521a2210c2ffdcf9b4ff300cae795200eb570934ece093343c",
              "bed23e0f3fff336e983be4d8717c127654f744a65c19ea57188b3da253bbe952"),
    "live":("c7c8bc54f62e999834b38fd9a094f760aea655f0de02df100ea99978b581e171",
              "f7ca761f23fd1e8fd05f5eb66f55772a1782f6c124acacfa8107a9c8b2e8ddea"),
    "check":("53d80e755e188cc09206f3663da5efcbb75b0763c4b0799e12208c1835f554ce",
              "2fa19ade45f711483e191b2b1b15933d21ad68ae45dab88b4405196a02b536ed"),
}
CHECKS = "cd2a480c62b96e82a6e3cc2478030bf1fc8b685450a624df8e99144853f3421d"
SIGNATURE = "61d4fca2623e34067d1afb1bc647730d3314e13da41237d3ca4a3f2b7efbd3fa"
STAMPS = {
    "compact":"logibra-sha256:2a8f665565b8e57111238bc1d3e9dbabb05255f0be76d6ca9b0108badd787d2c",
    "before":"logibra-sha256:fd9db5f58336fc09420836b8730785bc525ec8e830e6b1f67be30d21ddbc1abd",
    "after":"logibra-sha256:e3614f55e0e6e4519036873bd693cb3ee13d09c57939cca99bef5806f1373b2e",
}
PRIMARY = {n:tuple(op+"."+k for op in ("ask","check","replay")
                   for k in ("wall_ms","allocated")) for n in trial.cases.TARGETS}


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    if mode in ARCHIVES:
        header,expected = ARCHIVES[mode]
        if path.resolve()==ARCHIVE/path.name or key(rows[0])==header:
            require(checksum==expected,"changed archive")
    require(report.number(rows[-1]["seconds"],True) and rows[-1]["seconds"]<900,"recording duration")
    return rows


def header(meta,mode):
    report.check_environment(meta)
    report.check_load(meta)
    frozen = report.baseline()
    strict = dict(frozen[2]["controls"])
    del strict["profile_fingerprint"]
    private = {n:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for n,s in STAMPS.items()}
    require(meta["mode"]==mode and roles.sources(meta["sources"],trial.sources()) and meta["flags"]==run.FLAGS
            and meta["signature"]==SIGNATURE and same(meta["strict"],strict)
            and same(meta["private"],private)
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python")),"metadata")
    images = meta["builds"]
    require(set(images)==set(meta["clients"])==set(meta["tools"])==set(BUILDS),"missing build")
    for n in BUILDS[2:]:
        report.check_builds([images[b] for b in (*BUILDS[:2],n)],
                            [run.BASE,builds.PARENT,builds.PARENT],frozen[1]["builds"][0])
    owners = roles.known().copy()
    for n in BUILDS:
        tools = dict(images[n]["executables"])
        tools[trial.CLIENT] = meta["clients"][n]
        tools[trial.LIVE if n in BUILDS[:3] else trial.EXTRA] = meta["tools"][n]
        for path,image in tools.items():
            role = path,STAMPS.get(n,records.ORIGINAL)
            require(report.hex_id(image) and owners.setdefault(image,role)==role,"image role")
    return {k:v for k,v in meta.items() if k not in ("mode","load")}


def checks(rows):
    require(same(rows[0]["native"],dict(relevance=18,evidence=79)),"native coverage")
    cases = {}
    for row,(name,j,want,_) in zip(rows[1:],trial.cases.jobs(),strict=True):
        require(row["name"]==name and row["input"]==digest(j),"request order or input")
        result = row["result"]
        case = oracle.answer(name,j,want,result,row["trace"])
        case.update(input=digest(j),response=digest(result),status=want)
        if "wire" in result:
            data = oracle.controls(j,result["wire"])
            oracle.budgets(row["controls"],data,case,row["trace"])
            case.update(damaged=len(oracle.damage(result["wire"])),rejected=row["controls"]["rejected"],
                        proof_work=row["controls"]["proof_work"],omitted=row["controls"]["omitted"])
        else:
            require("controls" not in row,"spurious evidence")
        cases[name] = case
    require(digest(rows)==CHECKS,"changed deterministic checks")
    return cases


def split(rows,seconds,cases):
    for (_,spec),row in zip(trial.schedule("split"),rows,strict=True):
        case = cases[spec["name"]]
        bind(row,spec,case,{"spans"})
        parts = row["spans"]
        n = spec["batch"]
        work = dict(blank=0,path=case["path"],classify=case["classify"],
                    replay=case["path"]+case["classify"])
        require(n*case["proofs"]==16384 and set(parts)==set(work),"split coverage")
        for key,p in parts.items():
            require(set(p)=={"work","cpu_ms","allocated"} and same(p["work"],work[key])
                    and report.number(p["cpu_ms"]) and report.number(p["allocated"],True),
                    "profile stages")
        require(sum(p["cpu_ms"] for p in parts.values())<=row["process_ms"],"profile duration")
        batch = {k:{m:v[m]/n for m in ("cpu_ms","allocated")} for k,v in parts.items()}
        case.setdefault("split",{}).setdefault(spec["build"],[]).append(batch)
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"profile series")


def live(rows,seconds,cases):
    for (_,spec),row in zip(trial.schedule("live"),rows,strict=True):
        case = cases[spec["name"]]
        bind(row,spec,case,{"words"})
        before,held,after = row["words"]
        require(all(type(x) is int and 0<x<768*1024**2//8 for x in row["words"]),"live words")
        case.setdefault("live",{}).setdefault(spec["build"],[]).append(
            dict(held_delta=held-before,released_delta=after-before))
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"retention duration")


def costs(rows,seconds,cases,mode):
    values = {}
    for (_,spec),row in zip(trial.schedule(mode),rows,strict=True):
        name = spec["name"]
        k = name,spec["group"],spec["order"],spec["i"],spec["build"]
        values[k] = sample(row,spec,cases[name])
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"measurement duration")
    for name,_,_,batch in trial.cases.jobs():
        if not batch or (mode=="repeat" and name not in trial.cases.TARGETS):
            continue
        def compare(metric):
            def pairs(group):
                return [[[values[name,group,o,i,b][metric] for b in trial.PAIRS[group]]
                         for i in range(9)] for o in range(2)]
            control,target = pairs("control"),pairs("trial")
            if not all(x for series in control for x,_ in series):
                return dict(decision="inconclusive",control=None,series=[report.paired(p,False) for p in target])
            return ground_report.decision(control,target)
        cases[name][mode] = {k:compare(k) for k in values[name,"trial",0,0,"reviewed"]}


def retry(cases):
    return any(cases[n]["cost"][k]["decision"]=="inconclusive"
               for n in trial.cases.TARGETS for k in PRIMARY[n])


def initial(directory):
    data = {mode:read(directory,mode) for mode in ("check","live","split","cost")}
    headers = [header(rows[0],mode) for mode,rows in data.items()]
    require(all(same(m,headers[0]) for m in headers),"mixed builds")
    cases = checks(data["check"][1:-1])
    seconds = {k:r[-1]["seconds"] for k,r in data.items()}
    live(data["live"][1:-1],seconds["live"],cases)
    split(data["split"][1:-1],seconds["split"],cases)
    costs(data["cost"][1:-1],seconds["cost"],cases,"cost")
    return cases,headers[0],seconds,data["check"][1]


def needs_repeat(directory):
    return retry(initial(directory)[0])


def validate(directory):
    cases,meta,seconds,controls = initial(directory)
    modes = ["cost"]
    if retry(cases):
        rows = read(directory,"repeat")
        require(same(header(rows[0],"repeat"),meta),"different confirmation")
        seconds["repeat"] = rows[-1]["seconds"]
        costs(rows[1:-1],seconds["repeat"],cases,"repeat")
        modes.append("repeat")
    else:
        require(not (directory/"repeat.jsonl").exists(),"unexpected confirmation")
    alerts,targets = {},{}
    for mode in modes:
        alerts[mode] = [[n,k] for n,c in cases.items() for k,m in c.get(mode,{}).items()
                        if m["decision"]=="investigate"]
        targets[mode] = {n:{k:cases[n][mode][k]["decision"] for k in PRIMARY[n]} for n in trial.cases.TARGETS}
    return dict(strict_v1=False,targets=targets,alerts=alerts,seconds=seconds,
                native=controls["native"],cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
