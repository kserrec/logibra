"""Term Logibra Step 41.3 offline reader for strict and internal trials."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import base_trial as trial
import base_capacity as capacity
import ground_report
import report
import phase41_records as records
import run
import shared_report
import signed_scan as scan
from shared_report import exact
from signed_report import distribution, positive
from common import require

# Pin compiler inputs, not path-dependent native executable bytes.
ORIGINAL = "3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec"
PREPARED = shared_report.STAMPS["reusable"].split(":")[1]
COMPILERS = dict(original=ORIGINAL,reviewed=ORIGINAL,reusable=PREPARED,repeated=PREPARED,
    fragment="dcd7b83e8e70390adc020c5157e7372d64d6c732f301849f7a7a7db2ae766bd9",
    extended="8d29ede6b608000c259b1ca8cbe0096a98474288de12852d49e0c6d611f44ec6",
    longbase="18401f81c420fb9b320991e07cd468f3a44922f0eb0e75504084255db1ae057f",
    longmemo="7409a3096b5ae29b3cad8a3559a9874c5946d5af92a85ab1bc40c838ae97d753")
INTERFACES = dict(Runtime="bdf120f63cd21b3bdde41ff36cb7563c4192d05fd6edd21bec8da4a826f84003",
    Signed_terms="144d95fb85491d666a40d3eb132bbf49727bcdbcc592bed6b11ab3cf3d2b968b")
CONTROLS = dict(costs=[[498,1558,1564],[582,2060,2070],[772,2140,2152],[292,292,292],[784,2300,2308]],
    programs=64,requests="019c3ea30faec650a04c2cb83166eb35fbf73f35a13eb2ec58200fb7e64b33a8",
    responses="6243b9467423ce87bd6a15a813b3b92168e395b0c5344141f50427caa866e28e")


def check_series(rows,mode,archive):
    require(len(rows)>2 and all(type(r) is dict for r in rows),"missing observations")
    report.check_observations(rows[:-1])
    meta,tail = rows[0],rows[-1]
    require(tail.get("completed") is True and report.number(tail.get("seconds"),True)
            and tail["seconds"]<=900,"incomplete series")
    report.check_load(tail)
    report.check_load(meta)
    report.check_environment(meta)
    sources = trial.sources()
    if mode=="capacity":
        sources["base_capacity.py"] = run.digest((HERE/"base_capacity.py").read_bytes())
    require(records.same_sources(meta["sources"],sources) and meta["mode"]==mode and meta["flags"]==run.FLAGS and
            exact(meta["strict"],archive["strict"]) and
            meta["negative"]=='Fatal error: exception Failure("contaminated recovery")' and
            set(meta["builds"])==set(trial.BUILDS) and
            all(type(meta[k]) is str and meta[k] for k in ("cpu","python")), "series inputs")
    for name,item in meta["builds"].items():
        compiler = "logibra-sha256:"+COMPILERS[name]
        diff = None if name in trial.NORMAL[:2] else dict(compiler=compiler,
            fingerprint=run.identity.fingerprint(compiler),old_pin="different_build")
        rev = run.BASE if name in ("original","extended") else trial.PARENT
        require(item["commit"]==rev and item["compiler"]==compiler and item["interfaces"]==INTERFACES and
                item["difference"]==diff and item["instrumented"] is False and
                item["locked"]==archive["builds"]["original"]["locked"] and
                set(item["executables"])=={run.PROBE,run.CLI,run.ENGINE,scan.CLIENT,trial.CLIENT} and
                all(map(report.hex_id,item["executables"].values())), "compiler or executable identity")
    records.executables(meta,"base")
    common = {k:meta[k] for k in ("builds","cpu","platform","affinity","python")}
    common["sources"] = {k:v for k,v in meta["sources"].items() if k!="base_capacity.py"}
    return common


METRICS = (*ground_report.METRICS,"peak_kib","live_words")


def summary(values):
    return {side:{k:distribution(row[k] for row in group) for k in group[0]} for side,group in values.items()}


def strict(rows, mode, outcomes):
    pos,elapsed = 1,0
    if mode=="grid":
        require(exact(rows[1],CONTROLS),"different small probes")
        pos += 1
    results = {}
    for case in scan.CASES:
        if (mode=="blocks")!=(case==trial.TARGET):
            continue
        schedule = list(trial.schedule(case))
        stop = pos+1+len(schedule)
        require(stop<len(rows),"missing strict block")
        item = outcomes[case]
        r = item["result"]
        count = len(r["rows"])
        require(exact(rows[pos],dict(item,shared=dict(reusable=0,fragment=count))),
                "changed answer, identity or limits")
        samples = rows[pos+1:stop]
        group = dict(reusable=[],fragment=[])
        locations = {}
        for row,spec in zip(samples,schedule,strict=True):
            values = shared_report.sample(rows[0],item,row,spec)
            elapsed += row["process_ms"]
            if mode=="grid":
                group[row["build"]].append(values)
                if row["length"] is not None:
                    full = row["stages"]["full"]
                    locations.setdefault(row["length"],{}).setdefault(row["build"],[]).append(
                        [row["peak_kib"],row["live_words"],full["major_gc"],full["minor_gc"]])
        result = dict(status=r["status"],work=r["work"],rows=count,unchecked=len(r["unchecked"]),
                      proof_bytes=item["proof_bytes"],limits=item["boundaries"]["length"])
        if mode=="blocks":
            result["metrics"] = {k:ground_report.decision(ground_report.pairs(samples,"control",k),
                                    ground_report.pairs(samples,"prototype",k)) for k in METRICS}
        else:
            ranges = summary(group)
            alerts = [k for k in METRICS if ranges["fragment"][k][1]>1.05*ranges["reusable"][k][1]]
            result.update(ranges=ranges,alerts=alerts,locations=locations)
        results[case] = result
        pos = stop
    require(pos==len(rows)-1 and elapsed<=1000*rows[-1]["seconds"],"extra observation or duration")
    return results


def large_sample(meta,row,step,item):
    digest = meta["builds"][step["build"]]["executables"][trial.CLIENT]
    fixed = dict(step,case=item["case"],probe=digest,wire_sha256=item["wire_sha256"])
    totals = ("wall_ms","cpu_ms","allocated")
    require(set(row)==set(fixed)|set(totals)|{"process_ms","live_words","peak_kib","stages"} and
            all(exact(row[k],v) for k,v in fixed.items()),"capacity order, executable or record")
    stages = row["stages"]
    require(set(stages)=={"compile","solve","check","export","replay"} and
            all(report.number(row[k],True) for k in (*totals,"process_ms")) and
            max(row["wall_ms"],row["cpu_ms"])<=row["process_ms"]<=12000 and
            positive(row["peak_kib"]) and positive(row["live_words"]) and
            row["live_words"]<=128*row["peak_kib"]<=128*768*1024,"capacity measurement")
    report.check_stages(stages,item["case"],1,row["process_ms"])
    records.check_duration(row)
    for field in totals:
        require(sum(stage[field] for stage in stages.values())<=row[field]+1e-6,"capacity stage totals")
    return dict(report.measures(row))|{f"full.{k}":row[k] for k in totals}


def funded(rows,outcomes):
    pos,elapsed = 1,0
    result = {}
    for case in trial.LARGE:
        schedule = list(capacity.schedule())
        end = pos+1+len(schedule)
        require(end<len(rows)-1,"missing capacity case")
        item = rows[pos]
        old = outcomes[case]
        count = scan.GRID[case][1]
        shared = dict(extended=0,longbase=0,longmemo=count)
        cuts = item["thresholds"]
        before = old["boundaries"]["thresholds"]
        require(item["case"]==case and item["rows"]==capacity.predict(case) and
                item["models"]==(97 if case=="people-64" else 0) and
                positive(item["proof_bytes"]) and item["proof_bytes"]<=16*1024*1024 and
                len(cuts)==count+1 and all(positive(k) for k in cuts) and
                cuts[:len(before)]==before and all(b>a for a,b in zip(cuts,cuts[1:])) and
                cuts[len(before)]>scan.CAP and cuts[-1]==item["work"]<trial.CAP and
                exact(rows[end],dict(case=case,shared=shared,strict=old["result"],work=item["work"])),
                "capacity models, thresholds or default")
        require(run.digest(json.dumps(item,sort_keys=True).encode())==FUNDED[case],
                "different completed private record")
        groups = {k:[] for k in trial.EXTENDED}
        for row,step in zip(rows[pos+1:end],schedule,strict=True):
            groups[step["build"]].append(large_sample(rows[0],row,step,item))
            elapsed += row["process_ms"]
        result[case] = dict(work=item["work"],models=item["models"],rows=count,proof_bytes=item["proof_bytes"],
                            ranges=summary(groups))
        pos = end+1
    require(pos==len(rows)-1 and elapsed<=1000*rows[-1]["seconds"],"extra capacity sample or duration")
    return result


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,digest = records.read(path)
    header = run.digest(json.dumps(rows[0],sort_keys=True).encode())
    if path.resolve()==HERE/"base"/path.name or header==ARCHIVES[mode][0]:
        require(digest==ARCHIVES[mode][1],"changed archived series")
    return rows


def validate(directory):
    shared_report.validate(HERE/"shared.jsonl")
    original = report.read(HERE/"signed.jsonl")
    outcomes = {r["case"]:r for r in original if "boundaries" in r}
    results = {}
    common = None
    for mode in ("blocks","grid","capacity"):
        rows = read(directory,mode)
        info = check_series(rows,mode,original[0])
        if common is None:
            common = info
        require(info==common,"different builds or host")
        results[mode] = funded(rows,outcomes) if mode=="capacity" else strict(rows,mode,outcomes)
    return results

# Fixed only after cross-build byte agreement. A fresh collection has
# its own timings and digests but the same deterministic outcomes.
FUNDED = {
    "people-64":"e683780e50193f1b931a96f4c231cb927f111ac6cf3ef830795c850ab41600f0",
    "conflict-128":"7fd71a575173940380e4e2c554b0ad1084ecb96a4c7af1c36e0747beee57d8b6",
}
ARCHIVES = {
    "blocks":("b2de1a267397f579ba63955f2a12f150f4b026c932f31cbeabd1957ae9e901b0",
              "75980cdc4fb6b840e2bd3b44b0eb7cab586643d9cae9bf4071670cc58fc53076"),
    "grid":("373448e555defb9f3ec94620e3836cee0e2f5112940137433150eefedf8518c1",
            "7d49a8a6bf0e314dcc15cf13db77a8f1b22e6c4d18024506c23ee20a33cc8365"),
    "capacity":("db656dc175f1e84df351bbda247cdc8fddee8bc278c035f09fa053db4fe3ca9b",
                "d97619d522a411c80a84b8a53b6783f73eed59da09405395531c44605a656aa4"),
}


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
