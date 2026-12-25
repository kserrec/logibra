"""Offline reader for Term Logibra Step 41.2. No native solver required."""
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ground_report
import report
import run
import shared
import shared_blocks
import signed_report as prior
import signed_scan as scan
from common import encode, require

RUNTIMES = (
    "25c92b0cefd6391ea9eb463afa45d36db69d8a0148501317270c4cbc62e4ea2d",
    "c6b90776aa05b8c762e4d82dd8b0e9a7744083a6e0f2ac3d534e759200064051",
    "11b65e1175c9eb7237d8367d35a68e9105535d847445366ea24661eb28d3cb7d",
)
STAMPS = {
    "reusable":"logibra-sha256:4d13e007a17614792c243a227ae8038e72936004d54160b081a5ffdc38313a18",
    "observed":"logibra-sha256:2811d56f28f439a560e6a1a8b5df92651d4bec023687e5fdf9a368ca2f1c8beb",
}
SIDES = ("original","reusable")


def exact(a,b):
    # JSON distinguishes Boolean values from counts. Object key order
    # in a counter map carries no information.
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def header(meta, checks, archive):
    report.check_load(meta)
    report.check_environment(meta)
    private = {k:dict(compiler=v, fingerprint=run.identity.fingerprint(v), old_pin="different_build")
               for k,v in STAMPS.items()}
    require(meta["sources"]==shared.sources() and meta["flags"]==run.FLAGS and
            meta["private"]==private and exact(meta["strict"],archive[0]["strict"]) and
            meta["discount"]==18672 and set(meta["builds"])==set(shared.BUILDS) and
            all(type(meta[k]) is str and meta[k] for k in ("cpu","python")), "build or process controls")
    for i,name in enumerate(shared.BUILDS):
        m = meta["builds"][name]
        images = m["executables"]
        require(m["commit"]==(run.BASE if not i else shared.PARENT) and
                m["instrumented"] is (name=="observed") and
                m["runtime"]==RUNTIMES[max(i-1,0)] and
                m["locked"]==archive[0]["builds"]["original"]["locked"] and
                set(images)=={run.PROBE,run.CLI,run.ENGINE,scan.CLIENT} and
                all(map(report.hex_id,images.values())), "build identity")
    alternate = dict(programs=[dict(rows=rows,cuts=8+3*len(rows),proofs=5+3*len(rows))
                               for _,rows in shared.INTERLEAVE],
        request="0d41416c2dc812380efbb901cb31449644ea75c65d58f0cc2ec0e31c8c3c0da1",
        responses="5f92f4a6b870f9a0d82224399be18c41800b0637219fbdd99808b9515f4c23b4")
    require(exact(checks,dict(archive[1],alternate=alternate)), "interleaved or missing names")


def predict_trace(item, old):
    # Predict all changes from the pre-existing, independently collected
    # 41.1 counters. An interrupted compiler uses the original path.
    expected = deepcopy({k:old[k] for k in
                         ("case","wire_sha256","scan","export_scan","shared_inputs")})
    expected["fresh_vocabulary"] = 0
    expected["export_scan"]["calls_work"]["reuse"] = [0,0]
    counts = expected["scan"]
    work = counts["calls_work"]
    order = counts["order"]
    stopped = item["case"]=="conflict-256"
    require(stopped==(order[-1]=="compile"),"unexpected original interruption")
    calls,total = work["compile"]
    completed = calls-int(stopped)
    failed = 0
    if stopped:
        key = item["result"]["unchecked"][0]
        failed = scan.CAP-item["boundaries"]["thresholds"][-1]-128-len(key.encode())-len(b"+Reader")
    cost,rem = divmod(total-failed,completed)
    cells,extra = divmod(counts["copies"]["vocabulary_cells"],completed)
    require(rem==extra==0 and cost>failed>=0, "original compile totals")
    counts["copies"]["vocabulary_cells"] = cells
    work["compile"] = [1+int(stopped),cost+failed]
    work["reuse"] = [completed-1,(completed-1)*cost]
    for i in range(1,len(order)-int(stopped)):
        if order[i]=="compile":
            order[i] = "reuse"
    return expected


def sample(meta, item, row, spec):
    heap = spec["mode"]=="heap"
    images = meta["builds"][spec["build"]]["executables"]
    fixed = dict(spec,case=item["case"],wire_sha256=item["wire_sha256"],
                 probe=images[scan.CLIENT if heap else run.PROBE])
    keys = set(fixed)|{"process_ms","live_words","peak_kib","stages"}
    if heap:
        keys.add("before")
    require(set(row)==keys and all(exact(row[k],v) for k,v in fixed.items()),
            "wrong order, build, proof or probe")
    report.check_sample(row,spec.get("batch",1),item["case"])
    stages = {"solve"} if heap else {"compile","solve","check","export","replay","full"}
    require(set(row["stages"])==stages and row["peak_kib"]<=768*1024 and
            row["process_ms"]<=12000 and
            (not heap or (prior.positive(row["before"]) and row["live_words"]>row["before"]))
            and 8*row["live_words"]<=1024*row["peak_kib"], "heap or time bounds")
    values = dict(report.measures(row))
    if heap:
        values["retained"] = row["live_words"]-row["before"]
        n = len(item["result"]["rows"])
        if n:
            for k in ("solve.cpu_ms","solve.allocated","retained"):
                values[k+"/row"] = values[k]/n
    return values


def secondary(pairs):
    sides = {name:{k:prior.distribution(p[name][k] for p in pairs) for k in pairs[0][name]}
             for name in SIDES}
    original,shared_values = (sides[k] for k in SIDES)
    alerts = [k for k,v in original.items() if shared_values[k][1]>v[1]*1.05 and not k.endswith("/row")]
    return dict(ranges=sides,alerts=alerts)


def decisions(series):
    def values(mode,key):
        other = "reviewed" if mode=="control" else "reusable"
        return [[(p["original"][key],p[other][key]) for p in series[mode,i]] for i in range(2)]
    return {k:ground_report.decision(values("control",k),values("trial",k))
            for k in series["control",0][0]["original"]}


def blocks_summary(rows, item, meta):
    require(exact(rows[2],item) and meta["followup"]==shared_blocks.sources() and
            meta["input_sha256"]==run.digest(shared_blocks.data()), "wrong grouped fixture")
    observations = rows[3:-1]
    for row,spec in zip(observations,shared_blocks.schedule(),strict=True):
        sample(meta,item,row,dict(spec,mode="block"))
    require(sum(r["process_ms"] for r in observations)<=1000*rows[-1]["seconds"],
            "impossible grouped duration")
    def pairs(kind,k):
        return ground_report.pairs(observations,kind,k)
    return {k:ground_report.decision(pairs("control",k),pairs("prototype",k))
            for k in (*ground_report.METRICS,"peak_kib","live_words")}


def summarize(rows, blocks=False):
    require(len(rows)>3 and all(type(r) is dict for r in rows), "missing observations")
    meta, checks, tail = rows[0],rows[1],rows[-1]
    report.check_observations(rows[:-1])
    require(tail.get("completed") is True and report.number(tail.get("seconds"),True)
            and tail["seconds"]<=900,"incomplete series")
    report.check_load(tail)
    prior.validate(HERE/"signed.jsonl")
    archive = report.read(HERE/"signed.jsonl")
    header(meta,checks,archive)
    outcomes = {r["case"]:r for r in archive if "boundaries" in r}
    if blocks:
        return blocks_summary(rows,outcomes[shared.TARGET],meta)
    traces = {r["case"]:r for r in archive if r.get("profile")==0}
    position,elapsed = 2,0
    results = {}
    for case in scan.CASES:
        schedule = list(shared.schedule(case))
        stop = position+2+len(schedule)
        require(stop<len(rows),"missing measurement")
        item,trace = rows[position:position+2]
        require(exact(item,outcomes[case]), "changed budget, evidence or answer")
        require(exact(trace,predict_trace(item,traces[case])), "wrong reuse, copy, charge or interruption")
        series = {}
        locations = {}
        for row,spec in zip(rows[position+2:stop],schedule,strict=True):
            measurements = sample(meta,item,row,spec)
            elapsed += row["process_ms"]
            pairs = series.setdefault((spec["mode"],spec.get("reverse")),[])
            if len(pairs)==spec["pair"]:
                pairs.append({})
            pairs[-1][spec["build"]] = measurements
            if spec["length"] is not None:
                full = row["stages"]["full"]
                locations.setdefault(spec["length"],{}).setdefault(spec["build"],[]).append(
                    [row["peak_kib"],row["live_words"],full["major_gc"],full["minor_gc"]])
        result = item["result"]
        copies = [t["scan"]["copies"]["vocabulary_cells"] for t in (traces[case],trace)]
        n = len(result["rows"])
        stats = dict(status=result["status"],rows=n,unchecked=len(result["unchecked"]),
                     work=result["work"],proof_bytes=item["proof_bytes"],
                     thresholds=len(item["boundaries"]["thresholds"]),limits=item["boundaries"]["length"],
                     cells=copies,cells_per_row=[k/n for k in copies] if n else None,
                     compile=trace["scan"]["calls_work"]["compile"],
                     reuse=trace["scan"]["calls_work"]["reuse"],heap=secondary(series["heap",None]))
        if locations:
            stats.update(locations=locations,full=secondary(series["locations",None]))
        if case==shared.TARGET:
            stats["primary"] = decisions(series)
        results[case] = stats
        position = stop
    require(position==len(rows)-1 and elapsed<=1000*tail["seconds"],"extra sample or duration")
    return results


ARCHIVE = "0e9bc46f2958640bc73ae3532902c2df99d9d0bb7529fdec091839b021be60b5"
HEADER = "01e00f6bb99231ac850c02784414a4d72d89408a7475ca50a1765b747f5919d0"
BLOCK_ARCHIVE = "ae6605a8e7f953d4bece497efb86ba1ee32ae417fe935967d39437c231db6b32"
BLOCK_HEADER = "33f6d0016986edc0d79a68479cb38d31c94c9f00648e4fd351f5c98a594f05af"


def validate(path, blocks=False):
    raw = path.read_bytes()
    digest = run.digest(raw)
    require(path.with_suffix(".sha256").read_text()==digest+"\n","changed recording")
    rows = [json.loads(line, object_pairs_hook=report.unique) for line in raw.splitlines()]
    require(rows,"empty recording")
    canonical = json.dumps(rows[0],sort_keys=True,separators=(",",":"))
    name,head,expected = ("shared-blocks.jsonl",BLOCK_HEADER,BLOCK_ARCHIVE) if blocks else (
        "shared.jsonl",HEADER,ARCHIVE)
    if path.resolve()==HERE/name or run.digest(canonical.encode())==head:
        require(digest==expected,"changed archived series")
    return summarize(rows,blocks)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--blocks",action="store_true")
    args = parser.parse_args()
    print(json.dumps(validate(args.path,blocks=args.blocks),indent=2,allow_nan=False))
