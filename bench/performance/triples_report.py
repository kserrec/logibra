"""Offline validation for the Step 43.10 synthetic study."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import triples_trial as trial
from triples_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
from ranks_report import sample
import phase41_records as records
import ground_report

ARCHIVE = HERE/"triples"
ARCHIVES = {
    "repeat":("b6ce8a3b3b3ecb598cf80d3bcf886533ef850a5ee9f97497e1d8427784d1dbbc",
              "20c37d04acfdba17d31463475d4664ce885a19017833f4d626cd28cda0bd26da"),
    "cost":("6c8422fc6b2f9aaa5626545726dfb7a9d46a814fd24768b3e7fc2ac7128ffb41",
              "2b4fed2a5bd15d5125a99d030d9554ef8168ab44941203e86059697b173298c6"),
    "live":("e19ca78f79aed9089cbdcd5e75d69c3745b3606123fa284cb9e46343c1b1b8e0",
              "5a107ce2980927d15c5a580d46fb0284c39f63eed993b1dd6af71344bf375af6"),
    "check":("20cab2dedbbc9e81a3f8ed2359cdd6b74520ce3e3b0a75d938f44e21436bd1fa",
              "c1a9329e237666bb8ff152a16351972a22a0d2f15f579d4a358a58e81fc566be"),
}
CHECKS = "048d5a50689e1d4e76df1cfcce46ec62d68d021d8596d1daf8dff836c97441d7"
SIGNATURE = "0b9ec1bacce8bea1ec634f04dea87dd4bf8fc16e00bc4760885291a26fb3a0e9"
STAMPS = {
    "guard":"logibra-sha256:66204bfe946a185e0de77747fc594c4d769ef143535f52b5ba9dbfab5c069c35",
    "before":"logibra-sha256:dd4bf45e345cf3a5af9b58de499f3eb1d23913b87743710a63386154fd4a91b0",
    "after":"logibra-sha256:1bad4887c78e94ad7cc6cb5141e3012e3674db4a735ac3aea1fce249b9e119cd",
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
    require(same(rows[0]["native"],dict(synthetic=19,evidence=79)),"native coverage")
    cases = {}
    for row,(name,j,want,_) in zip(rows[1:],trial.cases.jobs(),strict=True):
        require(row["name"]==name and row["input"]==digest(j),"request order or input")
        result = row["result"]
        case = oracle.answer(name,j,want,result,row["trace"])
        if name in trial.cases.EDGES:
            oracle.observer.boundaries(j,row["stops"])
        else:
            require("stops" not in row,"unregistered cutoffs")
        case.update(input=digest(j),response=digest(result),status=want)
        if "wire" in result:
            data = oracle.controls(j,result["wire"])
            oracle.budgets(row["controls"],data,case,row["trace"])
            case.update(damaged=len(oracle.damage(result["wire"])),rejected=row["controls"]["rejected"],
                        proof_work=row["controls"]["proof_work"])
        else:
            require("controls" not in row,"spurious evidence")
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
                native=controls["native"],cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
