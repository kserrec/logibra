"""Offline checks for the Step 43.2 trial and private capacity comparison."""
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_roles as roles
import lazy_trial as trial
import lazy_repeat as repeat
from lazy_trial import BUILDS,builds,earlier,digest,encode,report,run,require
from regions_report import records,same,oracle
import ground_report

STAMPS = {
    "lazy":"logibra-sha256:e3a013755cf4b34d5136bc760f730cb92af358eced882779ddee739a4815a21e",
    "seen":"logibra-sha256:84741cc30ba3fa2829cc127376a0e837ef561aedfd681b0e0a922587ffdb1297",
    "wide":"logibra-sha256:f2c7eed2cbc289afb932c9f90aaa937a616a7af5568f90bc9f7fef12fb518551",
    "wide_lazy":"logibra-sha256:e8d87ba343a3c677b15bcdd856d9ba887bf12e1b99b93f32254c9019e5dbb8a4",
}
ARCHIVES = {
    "check":("7367842451ac596708955c68e98863d87abbeb02d2836cf009c9f2241c899dce",
             "51b0246ba507e677bef0dd399bec816eb8206da744bb456f827671e18db6216c"),
    "cost":("3f3296e5b57027f4fd6945c5888a880bf5040a87d53aa09975914532f48578e0",
            "03c820420450358bf0380c51dd20deb404152a0f87b8d5b1db3a54a0d93db97b"),
    "repeat":("d5303e4974b91732d0821ed8213b7a40adb2a1a0836e8ea29311904d08b705f3",
              "4bbeee5f73ba070a8202b0cc22e3dfda423af456d7225c0f707dcee2a4edb8e8"),
}
CHECKS = "7d8e62b39e135b48865cdd18726a0a4fb309c8a2c2c8b26a0e8a7bed1fb61213"


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,checksum = records.read(path)
    header,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"lazy"/path.name or earlier.key(rows[0])==header:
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
    private = {name:dict(compiler=c,fingerprint=run.identity.fingerprint(c),old_pin="different_build")
               for name,c in STAMPS.items()}
    require(meta["mode"]==mode and meta["flags"]==run.FLAGS and roles.sources(meta["sources"],trial.sources())
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and same(meta["strict"],strict) and same(meta["private"],private),"metadata")
    binaries = meta["builds"]
    require(set(binaries)==set(meta["clients"])==set(BUILDS)
            and set(meta["extra"])==set(trial.NORMAL),"missing client")
    order = ("original","reviewed","seen","lazy","wide","wide_lazy")
    report.check_builds([binaries[n] for n in order],[run.BASE]+[builds.PARENT]*5,frozen[1]["builds"][0])
    owners = roles.known().copy()
    for n in BUILDS:
        images = dict(binaries[n]["executables"])
        images[trial.CLIENT] = meta["clients"][n]
        if n in trial.NORMAL:
            images[trial.EXTRA] = meta["extra"][n]
        for path,h in images.items():
            role = path,STAMPS.get(n,records.ORIGINAL)
            require(report.hex_id(h) and owners.setdefault(h,role)==role,"image role")
    return {k:v for k,v in meta.items() if k not in ("load","mode")}


def dense(events,prefix=""):
    return {key:events[prefix+k] for key,k in zip("MVC",("matrices","visited","completed"))
            if events.get(prefix+k)}


def original(row,name,expected,ref):
    search = dense(ref["events"])
    verify = dense(ref["events"],"check_") if "work" in ref else None
    if name in ("width-8","width-10","width-12","width-13"):
        search = dict(P=2,S=2,H=1,L=4*int(name.split("-")[1])+2)
    elif name in ("width-14","width-15"):
        search.update(P=2,S=2,D=1,L=33 if name=="width-14" else 9)
    elif name=="tight-width-8":
        search.update(P=16,S=16,D=1)
    require(same(row,dict(name=name,input=ref["input"],response=digest(expected),search=search,
                          verify=verify)),"historical result or column counts")
    ref.update(search=search,verify=verify)


def pattern(row,i,body):
    j = trial.question(body)
    value = row["result"]
    oracle.replay_trial.describe(value["wire"])
    record = json.loads(value["wire"])
    require(record["request"]==["Numerical_exact",dict(premises=[],goal=oracle.statement(j["goal"]))],
            "signed request")
    # Direct truth table over independent Boolean assignments, with no
    # traversal of the OCaml syntax tree or calls to its coefficient functions.
    def match(bits):
        if i==256:
            return not bits[7] and not any(bits[k] and bits[k+1] for k in range(0,8,2))
        return all(bit==bool(i & 2**k) for k,bit in enumerate(bits))
    valid = [[a for a,bit in zip("ABCDEFGH",bits) if bit]
             for bits in product((False,True),repeat=8) if match(bits)]
    require(len(valid)==(54 if i==256 else 1),"direct population")
    answer = ["Compared",dict(base=[],positive=["Model",[]],
                              negative=["Model",[dict(classes=valid[0],size=1)]])]
    cert = dict(procedure="exact-monadic-0.1",profile="numerical-terms-0.1",domain=["Unrestricted"],
                many=[],premises=[],goal=oracle.located(0,j["goal"]),answer=answer)
    require(same(record["evidence"],["Numerical_decision",cert]) and value["status"]=="open"
            and 1<value["verify_work"]<value["work"]<=builds.PUBLIC,"wrong singleton or polarity")
    if i<16:
        search = dict(P=i+1,S=i+1,H=1,L=9)
    elif i<256:
        search = dict(P=16,S=16,D=1,M=1,V=256,C=256)
    else:
        search = dict(P=1,S=1,F=1,D=1,M=1,V=256,C=256,L=5)
    require(same(row,dict(pattern=i,input=digest(j),response=digest(value),result=value,
                          search=search,verify={})),"cutoff or fallback")
    return len(valid)


def limit_message(n):
    return f"Inference search exceeded the {n}-term-node work limit"


def boundary(row,name,j,expected):
    n = int(name.split("-")[1])
    m = n+1
    amount = min(builds.PUBLIC,j["budget"])
    # 43.1 pre-matrix work increases by 393 per extra two-digit credential.
    reservation = 4835+393*(n-12)+(1<<m)*(12+4*m)
    if amount==1:
        result = dict(status="resource_limit",message=limit_message(1),where="premise 1",
                      line="−Applicant+C0",span=[[0,1,1],[13,1,14]],pos=None,end_pos=None)
    elif amount<reservation:
        result = dict(expected["width-16"])
        require(row["search"]=={"M":1},"reservation")
    elif n<14 and amount>=expected[name]["work"]:
        result = trial.plain(expected[name])
    else:
        result = dict(expected["width-14"],message=limit_message(amount))
    require(row["name"]==name and row["budget"]==j["budget"] and row["input"]==digest(j)
            and row["response"]==digest(result),"changed budget response")
    if n<14:
        # The 43.1 model stage covers the denial's sparse model.
        # The last 16+n+4*m units set up the empty With_query branch.
        witness = expected[name]["work"]-(60+4*(n-12))-(854+60*(n-12))-(16+n+4*m)
        require(bool(row["search"].get("H"))==(amount>=witness),"changed first witness boundary")
    return result["status"]


def profiles(rows):
    unit = dict(classes=["A"],size=1)
    absent = dict(classes=[],size=1)
    other = dict(classes=["A","B"],size=1)
    models = [([],[],[unit]),([],[],[absent]),([],[other],[]),([unit],[other,absent],[unit])]
    summary = []
    for r,(base,deny,ask) in zip(rows,models,strict=True):
        sizes = oracle.replay_trial.describe(r["wire"])
        tag,c = json.loads(r["wire"])["evidence"]
        answer = ["Compared",dict(base=base,positive=["Model",deny],negative=["Model",ask])]
        require(tag in ("Szabolcsi_decision","Proportion_decision") and c["domain"]==["Finite"]
                and r["status"]=="open" and same(c["answer"],answer)
                and r["short"]==limit_message(r["work"]-1)
                and r["outside"].endswith("require finite models"),"finite control")
        summary.append(dict(profile=c["profile"],work=r["work"],bytes=sizes["bytes"]))
    return summary


def checks(rows):
    expected,history = trial.history()
    for row,(name,ref) in zip(rows[:50],history.items(),strict=True):
        original(row,name,expected[name],ref)
    signed = [pattern(r,i,body) for r,(i,body) in zip(rows[50:307],trial.signed(),strict=True)]
    outcomes = [boundary(r,n,j,expected) for r,(n,j) in zip(rows[307:-2],trial.limits(history),strict=True)]
    finite = profiles(rows[-2]["profiles"])
    last = rows[-1]
    j,value = trial.capacity(),last["result"]
    require(last["name"]=="capacity" and last["input"]==digest(j) and value["status"]=="open"
            and 1<value["verify_work"]<=builds.PUBLIC<value["work"]<=builds.PRIVATE,"capacity")
    proof = oracle.certificate(j,"open",value["wire"])
    require(digest(rows)==CHECKS,"changed work, evidence or trace")
    ref = dict(input=last["input"],response=digest(trial.plain(value)),status=value["status"],
               work=value["work"],verify_work=value["verify_work"],**proof)
    return dict(cases=history,finite=finite,singletons=len(signed)-1,complement_matches=signed[-1],
                budgets=dict(trial.Counter(outcomes)),capacity=ref)


def sample(row,spec,ref):
    earlier.bind(row,spec,ref,{"stages","peak","live"})
    require(type(row["live"]) is type(row["peak"]) is int and
            0<row["live"]*8<=row["peak"]*1024<=768*1024**2,"memory")
    expected = {"ask","verify","check","export","replay"} if "work" in ref else {"ask"}
    require(set(row["stages"])==expected,"missing stage or timing a refusal as a decision")
    report.check_stages(row["stages"],spec["name"],spec["batch"],row["process_ms"])
    records.check_duration(row)
    costs = dict(peak_kib=row["peak"],live_words=row["live"],process_ms=row["process_ms"])
    for stage,x in row["stages"].items():
        for k in ("cpu_ms","wall_ms","allocated"):
            require(report.number(x[k],True),"invalid cost")
            costs[stage+"."+k] = x[k]
    return costs


def costs(rows,seconds,summary,followup=False):
    values = {}
    series = repeat if followup else trial
    targets = {n:summary["cases"][n] for n in series.BATCH}
    if not followup:
        targets["capacity"] = summary["capacity"]
    for (j,spec),row in zip(series.schedule(),rows,strict=True):
        name = spec["name"]
        ref = targets[name]
        require(ref["input"]==digest(j),"wrong timing input")
        key = name,spec["group"],spec["order"],spec["i"],spec["build"]
        values[key] = sample(row,spec,ref)
    require(sum(r["process_ms"] for r in rows)<=seconds*1000,"impossible series duration")
    for name,ref in targets.items():
        def compare(metric):
            def pairs(group):
                return [[[values[name,group,o,i,b][metric] for b in trial.GROUPS[group]]
                         for i in range(9)] for o in range(2)]
            if name=="capacity":
                return dict(series=[report.paired(p,False) for p in pairs("capacity")])
            return ground_report.decision(pairs("control"),pairs("trial"))
        group = "capacity" if name=="capacity" else "trial"
        ref["repeat" if followup else "costs"] = {
            k:compare(k) for k in values[name,group,0,0,trial.GROUPS[group][0]]}


def validate(directory):
    rows = {m:read(directory,m) for m in ("check","cost")}
    if directory.resolve()==HERE/"lazy" or (directory/"repeat.jsonl").exists():
        rows["repeat"] = read(directory,"repeat")
    meta = [header(data[0],m) for m,data in rows.items()]
    require(all(same(x,meta[0]) for x in meta),"different builds")
    summary = checks(rows["check"][1:-1])
    summary["seconds"] = {m:data[-1]["seconds"] for m,data in rows.items()}
    costs(rows["cost"][1:-1],summary["seconds"]["cost"],summary)
    if "repeat" in rows:
        costs(rows["repeat"][1:-1],summary["seconds"]["repeat"],summary,True)
    return summary


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
