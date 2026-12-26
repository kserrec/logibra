"""Offline validation for the Step 43.6 cancellation study."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import cancel_trial as trial
from cancel_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
from ranks_report import sample
import phase41_records as records
import ground_report

ARCHIVE = HERE/"cancel"
ARCHIVES = {
    "repeat":("660a4c7306ec308c6e7e0ce09b0b81690128202242b59b13b0dfe0c0c49716d7",
              "f77613fb2c8c25431c3a2e675055fd056aa8dbb6cac813ea6532ed5431c65202"),
    "cost":("261870940bee26d6d3a3e9ce6e8d7d4c0645aa1a11c3c356a5a00a08e97b8be2",
              "fb27cb0f7f15a4bd3364b152b3ecddc3fb0704a46a89edc676e47b49bf320995"),
    "check":("51041049b180df8e10e6f2ef8ecea772658f1df94d5e39c11921ce69bf8d15f3",
             "e26e1019fb3b638017eeaed4d83e37f678275f8d0b9a85d9017753ba83dd1437"),
    "live":("f76c19c0611627b9bbb9982d085101b24a00916dc977de556eca27093b7c9efd",
            "d10bec1d3d6bb395e0abc18803646cf336dae24ad233630365c83211ce325039"),
}
CHECKS = "b2e3b5f669275ff3761faa848c28afdd2e322367f31a43ddfba0de89e2adfccb"
SIGNATURE = "7b99dde8b47df4554d97676ca7551eca585bb8ce18eb13fd4808aa6fe0641e4c"
STAMPS = {
    "pruned":"logibra-sha256:a70fbb736c84c4a134601b88309d15fe4ac289193fef24f70ab2c3be7afafc04",
    "before":"logibra-sha256:784f9ce74ebdd34629915b6cb300d409f0686514df5b0b562fa90596c989ee4f",
    "after":"logibra-sha256:01c7522e3820432f994e8340a7c0c0331f9f15b08da687cf20db703dde4735bc",
}
PRIMARY = tuple(op+"."+k for op in ("ask","check","replay") for k in ("wall_ms","allocated"))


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


def census(row):
    expected = dict(cases=0,hits=0,stops=0,absent=0,nodes=0)
    inputs = []
    for j,(display,stats) in oracle.census():
        inputs.append(encode(j)+"\n")
        expected["cases"] += 1
        expected["hits" if display is not None else "stops" if stats["stopped"] else "absent"] += 1
        expected["nodes"] += stats["nodes"]
    executed = row["totals"]["executed"]
    require(row["input"]==run.digest("".join(inputs).encode())
            and type(executed) is int and 0<executed<=expected["nodes"]
            and same(row["totals"],dict(expected,executed=executed))
            and len(row["outputs"])==2 and all(map(report.hex_id,row["outputs"])),"direct census")


def evidence(name,j,result):
    stats = oracle.answer(name,j,result)
    if name=="invalid":
        return stats
    # Explicit literal-order regression expectations from the parent.
    cert, = json.loads(result["wire"])["evidence"][1]["certificate"]
    clash = []
    if name.startswith("chain-") or name=="several":
        point = ["+P0","-"+j["goal"].split("+")[1]]
    elif name.startswith("wild-") or name in oracle.EDGES:
        point = ["+Ada*","+T","+S","-T"]
        clash = [["+T","-T"]]
    elif name=="disconnected":
        point = ["+A","+B"]
    elif name=="double":
        point = ["+S"]
    else:
        point = ["+S","-T"]
    require(cert["point"]==point and cert["clash"]==clash and cert["branches"]==[],"point order")
    return stats


def checks(rows):
    require(same(rows[0]["native"],dict(decide=27,safe=16,runtime=29,evidence=79)),"native coverage")
    census(rows[0]["census"])
    cases = {}
    for row,(name,j,batch) in zip(rows[1:],oracle.jobs(),strict=True):
        require(row["name"]==name and row["input"]==digest(j),"case order or input")
        stats = evidence(name,j,row["result"])
        wire = row["result"]["wire"]
        damage = oracle.damage(name,j,wire)
        data = ("\n".join([encode(dict(j,damaged=len(damage))),wire,*damage])+"\n").encode()
        require(row["controls"]==run.digest(data),"altered mutation set")
        # The collector compared all debits directly. The offline report
        # retains the digest, totals and counts, not the raw debit stream.
        oracle.compare(dict(row["before"],charges=[]),dict(row["after"],charges=[]),stats)
        require(report.hex_id(row["charges"]) and type(row["work"]) is type(row["debits"]) is int
                and 0<row["debits"]<=row["work"]<=8000000,"work")
        if name.startswith("chain-"):
            old = oracle.history()[1][name]
            events = old["display"]["events"]
            require(stats["nodes"]==events["nodes"] and stats["stopped"]==bool(events.get("cap"))
                    and row["work"]==sum(stage["events"].get("work",0) for stage in old.values()),
                    "previous work or display")
        cert = json.loads(wire)["evidence"][1]["certificate"]
        cases[name] = dict(stats,input=digest(j),response=digest(row["result"]),
                           status=row["result"]["status"],bytes=len(wire.encode()),work=row["work"],
                           executed=row["after"]["physical"],damaged=len(damage),
                           displayed=bool(cert and cert[0]["cancellation"]))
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
    for name,_,batch in oracle.jobs():
        if not batch or (mode=="repeat" and name not in oracle.TARGETS):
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
               for n in oracle.TARGETS for k in PRIMARY)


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
        targets[mode] = {n:{k:cases[n][mode][k]["decision"] for k in PRIMARY} for n in oracle.TARGETS}
    return dict(strict_v1=False,targets=targets,alerts=alerts,seconds=seconds,
                direct=controls["census"]["totals"],native=controls["native"],cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
