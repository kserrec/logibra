"""Validate the direct rank study without the native compiler or git history."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import ranks_trial as trial
import ranks_repeat as repeat
from ranks_trial import BUILDS,builds,digest,encode,oracle,run,report,require
from regions_report import key,same,bind
import ground_report
import phase41_records as records

STAMPS = {
    "rank":"logibra-sha256:6c7ba87f59606baf0799133cc94e033d5a1b04d765fc770bfd98767b51e9f8bf",
    "before":"logibra-sha256:1d53790ac7b7190ed627d827fac3b45d62a6f0732f439d5f77ca4063373cd9c9",
    "after":"logibra-sha256:4b3198058512aa615bbc6e011251e5cae54c857101407c9258d19b29d6707061",
}
ARCHIVES = {
    "repeat":("40243a542ee68e6cfd652dbceb03a08f023b5629a499ddbc0ebca9c97cb4f7a6",
              "f3a6220a428dd688a5b522f405577c941a8741401b0b09420d4ee2481eaba7b0"),
    "cost":("df9d4df37561224dbde2b03c11ea519630047b6b06f983bbb321108f72066468",
            "6a4a12a2374f8b24720458dbc6bc27e4dfa68ff5a4f76029549e84d30eed4087"),
    "check":("84aaa6fcedc048b5c812937260c90e2d27bd22818498455d2e3830c46f476de8",
             "ff22b22d08c0e6d49fed445768654181b0eee93b242506f5568ef38a55ac5f06"),
    "live":("6e33cdb34d87352101ba90a9c30065be5e12d3a356e84f08b3146ad6a11b8110",
            "913cb81bb1f44f99fa78a510d7d426fc343bc89d1f828b608e78447765565d02"),
}
CHECKS = "39eac3574614982f00a45e8a37e0de4d0bd10bf840ad41028a03632c59a85aff"


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    header,expected = ARCHIVES[mode]
    if path.resolve()==HERE/"ranks"/path.name or key(rows[0])==header:
        require(checksum==expected,"changed archived recording")
    require(report.number(rows[-1]["seconds"],True) and rows[-1]["seconds"]<900,"recording time")
    return rows


def header(meta,mode):
    sources = trial.sources()
    # Only the four pinned recordings predate the type guard on malformed
    # budget replies. read() verifies their entire contents first.
    if key(meta)==ARCHIVES[mode][0]:
        require(sources["ranks_oracle.py"]==
                "6fa83275ebad908778ac6f5ecda8867ba3a3064f77f54f1d580bb847d546e3bf",
                "changed oracle reader")
        sources["ranks_oracle.py"] = "ae629643088265e227c3d8dc8de83d9724e7c7c4dd77597363ba7311138dc182"
    if mode=="repeat":
        meta = meta.copy()
        require(meta.pop("supplement")==repeat.sources(),"repeat protocol")
    report.check_environment(meta)
    report.check_load(meta)
    frozen = report.baseline()
    strict = dict(frozen[2]["controls"])
    del strict["profile_fingerprint"]
    private = {n:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for n,s in STAMPS.items()}
    require(meta["mode"]==mode and roles.sources(meta["sources"],sources) and meta["flags"]==run.FLAGS
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and same(meta["strict"],strict) and same(meta["private"],private),"metadata")
    images = meta["builds"]
    require(set(images)==set(meta["clients"])==set(BUILDS) and set(meta["extra"])==set(BUILDS[:3]),
            "missing build")
    for n in BUILDS[2:]:
        report.check_builds([images[b] for b in (*BUILDS[:2],n)],
                            [run.BASE,builds.PARENT,builds.PARENT],frozen[1]["builds"][0])
    owners = roles.known().copy()
    for n in BUILDS:
        tools = dict(images[n]["executables"])
        tools[trial.CLIENT] = meta["clients"][n]
        if n in BUILDS[:3]:
            require(set(meta["extra"][n])=={trial.LIVE,trial.CHECKS},"control clients")
            tools.update(meta["extra"][n])
        for path,image in tools.items():
            role = path,STAMPS.get(n,records.ORIGINAL)
            require(report.hex_id(image) and owners.setdefault(image,role)==role,"image role")
    return {k:v for k,v in meta.items() if k not in ("mode","load")}


def checks(rows):
    require(set(rows[0]["native"])==set(builds.SUITES),"native coverage")
    historical,_ = oracle.history()
    for row,section in zip(rows[1:4],trial.SECTIONS,strict=True):
        require(row==dict(section=section,response=digest(historical["tour-"+section])),"tour answer")
    cases = {}
    for row,(name,j,want,_) in zip(rows[4:],oracle.jobs(),strict=True):
        result = historical[name]
        ranks = oracle.check_answer(name,j,want,result)
        require(name==row["name"] and digest(j)==row["input"] and digest(result)==row["response"]
                and same(row["first"],ranks),"input, answer or first ranks")
        oracle.inspect(name,j,ranks,row["trace"])
        case = dict(input=row["input"],response=row["response"],status=want,space=oracle.size(j),
                    first=ranks,segments=row["trace"]["segments"])
        if j["n"]<=2:
            oracle.inspect(name,j,ranks,row["census"],True)
            expected = b"".join((encode(oracle.decode(j,i))+"\n").encode() for i in range(case["space"]))
            require(row["enumeration"]==run.digest(expected),"census coordinates or truths")
            case["enumerated"] = case["space"]
        if ranks is not None:
            wire = result["wire"]
            case["bytes"] = len(wire.encode())
            bad = oracle.damage(j,wire)
            bounds = dict(j,**oracle.limits(row["trace"]),damaged=len(bad))
            data = ("\n".join([encode(bounds),wire,*bad.values()])+"\n").encode()
            require(row["boundaries"]["input"]==run.digest(data),"boundary requests")
            oracle.controls(row["trace"],bounds,row["boundaries"]["result"])
        else:
            require("boundaries" not in row,"capacity refusal")
        cases[name] = case
    require(digest(rows)==CHECKS,"changed deterministic recording")
    return cases


def live(rows,seconds,cases):
    for (_,spec),row in zip(trial.schedule("live"),rows,strict=True):
        case = cases[spec["name"]]
        bind(row,spec,case,{"words"})
        before,held,after = row["words"]
        require(all(type(x) is int and 0<x<768*1024**2//8 for x in row["words"]),"live words")
        sample = dict(held_delta=held-before,released_delta=after-before)
        case.setdefault("live",{}).setdefault(spec["build"],[]).append(sample)
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"retention duration")


def sample(row,spec,ref):
    bind(row,spec,ref,{"stages","peak_kib","live_words"})
    oracle.profiles_report.memory(row)
    stages = {"ask","check","export","replay"} if "bytes" in ref else {"ask"}
    require(set(row["stages"])==stages,"missing or spurious stage")
    report.check_stages(row["stages"],spec["name"],spec["batch"],row["process_ms"])
    records.check_duration(row)
    values = dict(report.measures(row))
    # This field was taken before a final full collection. Only the
    # dedicated retention client supports post-collection comparisons.
    del values["live_words"]
    return values


def costs(rows,seconds,cases,mode="cost"):
    values = {}
    schedule = repeat.schedule() if mode=="repeat" else trial.schedule("cost")
    for (_,spec),row in zip(schedule,rows,strict=True):
        name = spec["name"]
        k = name,spec["group"],spec["order"],spec["i"],spec["build"]
        values[k] = sample(row,spec,cases[name])
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"impossible cost duration")
    for name,case in cases.items():
        def compare(metric):
            def pairs(group):
                return [[[values[name,group,o,i,b][metric] for b in trial.PAIRS[group]]
                         for i in range(9)] for o in range(2)]
            control,target = pairs("control"),pairs("trial")
            if not all(x for series in control for x,_ in series):
                return dict(decision="inconclusive",control=None,series=[report.paired(p,False) for p in target])
            return ground_report.decision(control,target)
        case[mode] = {k:compare(k) for k in values[name,"trial",0,0,"reviewed"]}


def validate(directory):
    modes = ["cost"]
    if directory.resolve()==HERE/"ranks" or (directory/"repeat.jsonl").is_file():
        modes.append("repeat")
    data = {mode:read(directory,mode) for mode in ["check","live",*modes]}
    headers = [header(rows[0],mode) for mode,rows in data.items()]
    require(all(same(m,headers[0]) for m in headers),"mixed builds")
    cases = checks(data["check"][1:-1])
    seconds = {k:r[-1]["seconds"] for k,r in data.items()}
    live(data["live"][1:-1],seconds["live"],cases)
    alerts,targets = {},{}
    for mode in modes:
        costs(data[mode][1:-1],seconds[mode],cases,mode)
        alerts[mode] = [[name,k] for name,c in cases.items() for k,m in c[mode].items()
                        if m["decision"]=="investigate"]
        targets[mode] = {n:{k:cases[n][mode]["ask."+k]["decision"] for k in ("wall_ms","allocated")}
                         for n in ("finite-3","carrier-3")}
    return dict(strict_v1=False,targets=targets,alerts=alerts,seconds=seconds,cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
