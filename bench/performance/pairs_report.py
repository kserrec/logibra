"""Offline validation for the Step 43.7 saturation study."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import pairs_trial as trial
from pairs_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
from ranks_report import sample
import phase41_records as records
import ground_report

ARCHIVE = HERE/"pairs"
ARCHIVES = {
    "repeat":("1a0cc167d5dc39f89ca530a22832a3d07d0176955081760c15c4239387fb8e56",
              "7052725066bb328f8fdc20dfbf4d1753113069db9f26950f176dc149fab216a6"),
    "cost":("25cca5fb61585196512eb4d1cfef49a2c6590180f7522845cc96175e6bc0ab8d",
              "b5cc3a58dfd1c2945d27f374de5c23914537fe691cd232f94d99df40d1eca260"),
    "live":("cb6d12fa4e02e068cf56f021f9a44018a0b4e38aaa24797f31a4573402b6e042",
              "58d676530e1e598d87b8fbc305a23504e2412b6a856089ec1359bc8821c87c9f"),
    "check":("15d3519f22d6755b0541951b41d6cc5475d2e2758d9e0db7bc3815f39a329bd2",
              "24b8ed55fc421bfc53f9f30ceef3829609208c5663660d4953948d6ce4713291"),
}
CHECKS = "9567f6ef3d9e750cbfbd4503e294f1a10c396b9886d3062889f88843d1d7f0f8"
SIGNATURE = "ca2a342f24780b794009a1b0f1951933806f6cdce43e567f7ad63de803b1d063"
STAMPS = {
    "pruned":"logibra-sha256:7ac0584172f242e14b92afda15c24f7adffcc569b5ca01199aa1bd1520e287c7",
    "before":"logibra-sha256:7bb0bd68ef501e32a0d1d5699e0303ad7b6bddde4334bc6d2381b47405eaaebc",
    "after":"logibra-sha256:b19771e6c11e846b35a9597a7d07d77a24710fa8621a655e783a4a3371518d5a",
}
PRIMARY = {n:tuple(op+"."+k for op in (("ask",) if n==trial.cases.GROUND else ("ask","check","replay"))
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
    require(same(rows[0]["native"],dict(infer=25,decide=27,relational=32,conformance=26,evidence=79)),
            "native coverage")
    cases = {}
    it = iter(rows[1:])
    for name,j,want in trial.cases.boards():
        row = next(it,None)
        require(row is not None and row["name"]==name and row["input"]==digest(j),"board order or input")
        oracle.board(name,j,want,row["result"],row["trace"])
    for row,(name,j,want,_) in zip(it,trial.cases.jobs(),strict=True):
        require(row["name"]==name and row["input"]==digest(j),"request order or input")
        result = row["result"]
        case = oracle.answer(name,j,want,result,row["trace"])
        case.update(input=digest(j),response=digest(result),status=want)
        if "wire" in result:
            wire = result["wire"]
            data = trial.evidence(j,wire,case["work"])
            require(row["controls"]==run.digest(data),"negative checks")
            case.update(bytes=len(wire.encode()),damaged=len(oracle.damage(wire)))
        else:
            require("controls" not in row,"spurious proof controls")
        cases[name] = case
    require(digest(rows)==CHECKS,"changed deterministic checks")
    return cases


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
    data = {mode:read(directory,mode) for mode in ("check","live","cost")}
    headers = [header(rows[0],mode) for mode,rows in data.items()]
    require(all(same(m,headers[0]) for m in headers),"mixed builds")
    cases = checks(data["check"][1:-1])
    seconds = {k:r[-1]["seconds"] for k,r in data.items()}
    live(data["live"][1:-1],seconds["live"],cases)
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
                boards=len(list(trial.cases.boards())),native=controls["native"],cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
