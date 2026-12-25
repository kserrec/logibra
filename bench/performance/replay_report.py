"""Validate a Term Logibra Step 41.4 recording and summarize time and space."""
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay_trial as trial
import report
import phase41_records as records
import run
from common import encode, require

HEADER = "3df9c97f9b13717b562fc1f10a1037d691381f24e975e507da38b76001d0d985"
ARCHIVE = "8b0a621635fba679e2e015310904a7e1ab4b5e19d87abb2ec7227ad1318bc826"
# Freeze the audited non-timing results separately for future independent runs.
FACTS = "bc0da8e3bbde51e7aa04b3ccd77b50675a093d5d77b182a58b1244f8b79d8f92"
PRIVATE = {
    "stagecpu":"22e98b720c927fd75d0ddccfc4d8b436a03ea9f1b445caccac23eb3ca20ceb08",
    "counting":"bfbde96df00d46539c1fc1af04140297dea5f3a8348b0f7286ddc744a6de5252",
}
REBUILT = set("""
Signed_find Ground_find Ground_join Ground_select Binary_find Scoped_projection Polyadic_find
Finite_find Finite_evaluate Existence_evaluate Numerical_evaluate Szabolcsi_evaluate
Proportions_evaluate Counted_evaluate Modal_evaluate Legacy_argument Legacy_query
Legacy_describe Legacy_consistency Legacy_equivalence Support Selection Integrity Relevance Synthetic
""".split())
FIELDS = ("wall_ms","cpu_ms","allocated")
GC = ("minor_gc","major_gc")
STAGES = {
    "check":{"write_request","write_proof","verify"},
    "export":{"write_request","write_proof","copy"},
    "replay":{"read_request","read_proof","expected_write","expected_equal","hash","verify"},
}
TRIPLE = ["limit","accepted","accepted"]
AUDIT = dict(replacement="accepted",bound_replacement="different",stale="invalid",
             bound_stale="different",forged="invalid")


def integer(n, lower=0):
    return type(n) is int and n>=lower


def fingerprint(obj):
    return run.digest(json.dumps(obj,sort_keys=True,separators=(",",":")).encode())


def header(meta):
    report.check_environment(meta)
    report.check_load(meta)
    baseline = report.baseline()
    expected = dict(baseline[2]["controls"])
    del expected["profile_fingerprint"]
    require(meta["strict"]==expected and meta["flags"]==run.FLAGS and
            meta["sources"]==trial.sources() and all(type(meta[k]) is str and meta[k]
            for k in ("cpu","python")),"sources, process or platform")
    require(all(set(meta[k])==set(trial.BUILDS) for k in ("artifacts","clients","builds")) and
            all(map(report.hex_id,meta["clients"].values())) and
            set(meta["private"])==set(PRIVATE),"build set")
    for name,stamp in PRIVATE.items():
        compiler = "logibra-sha256:"+stamp
        require(meta["private"][name]==dict(compiler=compiler,old_pin="different_build",
                fingerprint=run.identity.fingerprint(compiler)),"foreign approval")
        report.check_builds([meta["builds"][n] for n in (*trial.ORDINARY,name)],
                            [run.BASE,trial.PARENT,trial.PARENT],baseline[1]["builds"][0])
    records.executables(meta,"replay")
    files = meta["artifacts"]["original"]
    require(set(files)=={"evidence.mli","evidence_codec.ml","evidence_schema.txt",
                        ".tfl.objs/byte/tfl__Evidence.cmi"} and all(map(report.hex_id,files.values())),
            "interface or codec")
    for name,artifacts in meta["artifacts"].items():
        require(artifacts.keys()==files.keys() and all(
            (name in PRIVATE and f.endswith(".cmi") and report.hex_id(value)) or value==files[f]
            for f,value in artifacts.items()),"changed codec or interface")


def limits(row):
    expected = dict(zero="No verification work available",id="invalid",external="different")
    for key,limit in (("nodes","node"),("depth","nesting"),("bytes","byte")):
        expected[key] = ["invalid","invalid",f"Evidence {limit} limit exceeded"]
        if key!="bytes":
            expected["typed_"+key] = expected[key]
    require(row==dict(limits=dict.fromkeys(trial.ORDINARY,expected)),"absolute limits or precedence")


def generated(row, case, ref):
    require(row["generated"]==case and row["input_sha256"]==run.digest(trial.payload(case)),
            "input or order")
    result = row["result"]
    if case=="path-16":
        require(run.digest(encode([result,None]).encode())==ref["result_sha256"],"lost refusal")
        return
    kind,n = trial.GRID[case]
    rows,rest = trial.scan.prediction(case) if kind=="conflict" else run.expected(kind,n)
    require(result["status"]==ref["status"] and result["work"]==ref["work"] and
            result["rows"]==rows and result.get("unchecked",[])==rest,"generated result")


def controls(row, case, frozen, refs):
    require(row["case"]==case and row["other"]==trial.companion(case) and
            set(row["controls"])==set(trial.ORDINARY),"cross direction")
    work = row["controls"]["original"]["work"]["at"]
    require(integer(work,1) and work<=trial.scan.CAP,"work interval")
    if case in frozen:
        expected = trial.describe(frozen[case])
        require(all(row[k]==v for k,v in expected.items()),"frozen proof")
        if case.startswith("Legacy_") or case in ("Integrity","Ground_find","Ground_join","Ground_select"):
            require(work==trial.scan.CAP,"saved ceiling")
        if case=="Signed_find":
            require(work==18144,"saved scan allowance")
    else:
        ref = refs[case]
        signed = trial.GRID[case][0] in ("conflict","people")
        require(row["operation"]==("Signed_find" if signed else "Selection") and
                row["bytes"]==ref["bytes"] and row["wire_sha256"]==ref["wire_sha256"] and
                work==(trial.scan.CAP if signed else ref["work"]),"generated proof or charge")
    require(row["bytes"]==row["request_bytes"]+row["evidence_bytes"]+140,"byte accounting")
    for result in row["controls"].values():
        require(result["audit"]==AUDIT,"substitution, stale proof or forgery")
        require(result["work"]==dict(at=work,check=TRIPLE,replay=TRIPLE) and
                result["bytes"]==dict(at=row["bytes"],export=TRIPLE,replay=TRIPLE),"limit transition")


def residual(cost, key):
    return cost[key]-sum(s[key] for name,s in cost["stages"].items() if name!="result_equal")


def sample(row, repeat, name, meta, ref, batch):
    require(row["case"]==ref["case"] and row["wire_sha256"]==ref["wire_sha256"] and
            row["build"]==name and row["client"]==meta["clients"][name] and
            integer(row["repeat"]) and row["repeat"]==repeat and integer(row["batch"],1) and
            row["batch"]==batch and all(integer(row[k],1) for k in ("peak_kib","live_words")) and
            row["live_words"]<=128*row["peak_kib"]<=128*768*1024,"sample provenance")
    for op,names in STAGES.items():
        cost = row[op]
        fields = {*FIELDS,*GC}
        require(all(report.number(cost[k],True) for k in FIELDS) and
                all(integer(cost[k]) for k in GC),"cost")
        if name in trial.ORDINARY:
            require(set(cost)==fields,"ordinary sample with hooks")
            continue
        require(set(cost)==fields|{"events","stages"} and
                (name=="counting" or cost["events"]=={}),"unexpected events")
        if op!="export" and ref["operation"] in REBUILT:
            names = names|{"result_equal"}
        require(set(cost["stages"])==names,"comparison path")
        for key,value in cost["stages"].items():
            require(set(value)=={*FIELDS,"calls","nodes"} and integer(value["calls"]) and
                    value["calls"]==1 and integer(value["nodes"]) and
                    (name=="counting" or value["nodes"]==0) and
                    all(report.number(value[f]) for f in FIELDS),"invalid stage")
            parent = cost["stages"]["verify"] if key=="result_equal" else cost
            require(all(value[f]<=parent[f]+1e-7 for f in FIELDS),"stage outside parent")
        require(all(residual(cost,f)>=-1e-7 for f in FIELDS),"overlapping stages")
    # Per-call fields cover three sequential batches in a single child.
    elapsed = records.duration([row[op] for op in STAGES],batch)
    require(elapsed<=12000,"replay child duration")
    return elapsed


def events(ref, row, calls):
    check,export,replay = [row[op]["events"] for op in STAGES]
    internal = {"consistency","signed_replay","saturate"}
    common = {"nodes","depth","bytes","puts"}
    require(all(integer(n,1) for op in STAGES for n in row[op]["events"].values()) and
            set(export)==common and set(check)-internal==common and
            set(replay)-internal-{"reversed"}==common|{"substrings","substring_bytes"} and
            replay["substrings"]<=replay["substring_bytes"]<=ref["bytes"],"copy counts")
    require(check["bytes"]==ref["bytes"]-140 and export["bytes"]==ref["bytes"] and
            replay["bytes"]==ref["request_bytes"] and export["puts"]==check["puts"]+5 and
            check["depth"]==export["depth"]==replay["depth"]<=4096,"bytes or depth")
    def nodes(op,key):
        return row[op]["stages"][key]["nodes"]
    request,proof = (nodes("replay","read_"+part) for part in ("request","proof"))
    require(request==nodes("replay","expected_write") and
            check["nodes"]==export["nodes"]==request+proof<=1_000_000 and
            replay["nodes"]==request*2+proof and request>0 and proof>0 and
            all(request==nodes(op,"write_request") and proof==nodes(op,"write_proof")
                for op in ("check","export")) and
            all(sum(s["nodes"] for s in row[op]["stages"].values())==row[op]["events"]["nodes"]
                for op in STAGES),"typed visits")
    require(all(check.get(k)==replay.get(k) for k in internal),"solver count drift")
    if ref["operation"] in ("Support","Selection","Integrity"):
        require(check.get("saturate")==1,"support reconstruction")
    if ref["case"] in calls:
        require(check.get("consistency")==check.get("signed_replay")==calls[ref["case"]],
                "signed search or source replay count")
    return dict(request_nodes=request,proof_nodes=proof,export_copy_bytes=ref["bytes"],
                replay=replay,check=check,export=export)


def distribution(values):
    return [min(values),median(values),max(values)]


def ordinary(rows):
    return {**{k:distribution([r[k] for r in rows]) for k in ("peak_kib","live_words")},
            **{op:{k:distribution([r[op][k] for r in rows]) for k in (*FIELDS,*GC)}
               for op in STAGES}}


def profile(rows, op):
    costs = [r[op] for r in rows]
    keys = sorted(costs[0]["stages"])
    result = {}
    for field in FIELDS:
        parts = {key:[cost["stages"][key][field] for cost in costs] for key in keys}
        parts["residual"] = [residual(cost,field) for cost in costs]
        result[field] = {key:dict(median=median(values),
                                  percent=median(100*v/cost[field] for v,cost in zip(values,costs)))
                         for key,values in parts.items()}
    return result


def summarize(ref, samples, counts):
    raw = {name:ordinary([s for s in samples if s["build"]==name]) for name in trial.ORDINARY}
    profiles = [r for r in samples if r["build"]=="stagecpu"]
    stages = {op:profile(profiles,op) for op in STAGES}
    flags = []
    for op in (*STAGES,"peak_kib"):
        a,b = (raw[n][op] for n in trial.ORDINARY)
        if op!="peak_kib":
            a,b = a["allocated"],b["allocated"]
        if b[1]>1.05*a[1]:
            flags.append(op)
    return dict(bytes=ref["bytes"],work_at=ref["controls"]["original"]["work"]["at"],
                rebuilt=ref["operation"] in REBUILT,counts=counts,flags=flags,stages=stages,**raw)


def analyze(rows):
    frozen = trial.frozen()
    refs = trial.anchors()
    cases = [*frozen,*(k for k in trial.GRID if k!="path-16")]
    require(len(rows)==3+len(trial.GRID)+len(cases)*11,"incomplete series")
    report.check_observations(rows[:-1])
    report.check_load(rows[-1])
    require(rows[-1].get("completed") is True and report.number(rows[-1]["seconds"],True) and
            rows[-1]["seconds"]<900,"incomplete or expired")
    meta = rows[0]
    header(meta)
    limits(rows[1])
    start = len(trial.GRID)+2
    for case,row in zip(trial.GRID,rows[2:start],strict=True):
        generated(row,case,refs[case])
    calls = {r["case"]:sum(r["scan"]["calls_work"][k][0] for k in ("base","positive","negative"))
             for r in report.read(HERE/"signed.jsonl")
             if r.get("profile")==0 and r["case"] in trial.GRID}
    facts = rows[1:start]
    results = {}
    elapsed = 0
    for case in cases:
        ref = rows[start]
        controls(ref,case,frozen,refs)
        samples = rows[start+1:start+11]
        for (repeat,name),row in zip(trial.schedule(),samples,strict=True):
            elapsed += sample(row,repeat,name,meta,ref,16 if case in frozen else 1)
        counts = events(ref,samples[-1],calls)
        results[case] = summarize(ref,samples,counts)
        facts.append([ref,counts])
        start += 11
    require(fingerprint(facts)==FACTS,"changed deterministic controls")
    require(elapsed<=1000*rows[-1]["seconds"],"replay series duration")
    return dict(records=len(results),reconstructed=sum(r["rebuilt"] for r in results.values()),
                flags={k:r["flags"] for k,r in results.items() if r["flags"]},
                refused="path-16",seconds=rows[-1]["seconds"],cases=results)


def validate(path):
    data,digest = records.read(path)
    if path.resolve()==HERE/"replay.jsonl" or (data and fingerprint(data[0])==HEADER):
        require(digest==ARCHIVE,"changed archive")
    return analyze(data)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2))
