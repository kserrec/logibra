"""Offline validation for the Step 43.8 counted expansion study."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import transitions_trial as trial
from transitions_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
from ranks_report import sample
import phase41_records as records
import ground_report

ARCHIVE = HERE/"transitions"
ARCHIVES = {
    "repeat":("431337485d5fbba2b973b48e562b488a4f33d8fbf800b4c5c2a88252011bfd91",
              "4239c96c71ccfb0e58d2b8585ac2bacc843f77e6fa8b4ddf506e5a3ad7f5ea0f"),
    "cost":("ac50b15a05bbf4d6caeb72fbbe61f7695fab56048173679659683fe953b97618",
              "2221967126dc27fb8cd4a53b3e6366b1f365f338e84398e26440d54c6ac0bd72"),
    "split":("0b42b4e86dc47dcb390dfa94256b4c3bede4cb7c74aa39bc8288f82bf2d6e428",
              "3799176216cce90ca5c2fd875b6e0a16b1d1f30849082e203840d179056b4d5d"),
    "live":("46913adc6b9307acaa2802e43ebf44fd4f48fde8e2755d1e77b8473c98def1d5",
              "bf45ff19acee4a5dbfd40040017e09f4c20e18ecf41e7bd8ed8ffacb533453c5"),
    "check":("fa25f984cc798da683d68f5f4328784674b2621ec439183c68094f6f766d05b0",
              "d7854e7fe366005c5104dc481e518c2f741298afdc35232c191ab0b5218c245d"),
}
CHECKS = "d7ee1f175b472c0bd3b866671da6853def7725212ac70e7adc22b1854863b3fd"
SIGNATURE = "9b3c98aa76d5dc0e23c245f3e0251dfc89c210efa49b2ad2da0dbd6bdd391d19"
STAMPS = {
    "memo":"logibra-sha256:c4040f5221c986c7b40313fe4218e961ae085f5e20f13a0fbee5d0c4a0dc908e",
    "before":"logibra-sha256:a6559c02ae3cad205a6e27ec0d2e1d5742a5709dc33d961e6b1fa48df3015a08",
    "after":"logibra-sha256:4a3881b7a634b2d09c25356ffd44a2ff473a93b7e2962065491a969a5ffb5b00",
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
    require(same(rows[0]["native"],dict(counted=6,counted_general=9,counted_rules=8,
                                        counted_finite=8,evidence=79)),"native coverage")
    cases = {}
    it = iter(rows[1:])
    for spec in trial.cases.questions():
        row = next(it,None)
        require(row is not None and row["input"]==digest(spec[0]),"matrix question")
        trial.cases.check_small(spec,row["result"],row["trees"])
    for row,(name,j,want,_) in zip(it,trial.cases.jobs(),strict=True):
        require(row["name"]==name and row["input"]==digest(j),"request order or input")
        result = row["result"]
        case = oracle.answer(name,j,want,result,row["trace"])
        case.update(input=digest(j),response=digest(result),status=want)
        if "wire" in result:
            data = oracle.controls(j,result["wire"],case)
            oracle.budgets(row["controls"],data)
            case.update(damaged=len(oracle.damage(result["wire"])))
        else:
            require("controls" not in row,"spurious evidence")
        cases[name] = case
    require(digest(rows)==CHECKS,"changed deterministic checks")
    return cases


def split(rows,seconds,cases):
    for (_,spec),row in zip(trial.schedule("split"),rows,strict=True):
        case = cases[spec["name"]]
        bind(row,spec,case,{"work","passes"})
        ps,n = row["passes"],spec["batch"]
        require(row["work"]==case["work"] and
                [p["phase"] for p in ps]==["search","check"]*(n+1)+["check"],"split order or work")
        for p in ps:
            require(set(p)=={"phase","cpu_ms","allocated"} and report.number(p["cpu_ms"])
                    and report.number(p["allocated"],True),"clock or bytes")
        require(sum(p["cpu_ms"] for p in ps)<=row["process_ms"],"impossible duration")
        # Drop the warm-up ask and the final external evidence check.
        sample = {}
        for i,k in enumerate(("search","check")):
            sample[k] = {m:sum(p[m] for p in ps[2+i:-1:2])/n for m in ("cpu_ms","allocated")}
        case.setdefault("split",{}).setdefault(spec["build"],[]).append(sample)
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"profile duration")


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
                questions=len(trial.cases.questions()),
                matrices=sum(len(ts) for *_,ts in trial.cases.matrices()),
                native=controls["native"],cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
