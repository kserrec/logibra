"""Check Term Logibra signed scan measurements offline. Python 3.12."""
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import report
import phase41_records as records
import run
import signed_scan as trial
from common import encode, require

INITIAL = ["compile","reserve_sources","reserve_find","base_fee","base","replay_base"]
BEFORE = ["ground","compile","reserve_sources","goal_fee","base"]
SIDES = ["positive","negative"]
REPLAY = ["replay_base","replay_positive","replay_negative"]
EVENTS = set(INITIAL+BEFORE+SIDES+REPLAY)
COPIES = {"vocabulary_cells","owners","joined_cells","fixed_slots","requirement_slots"}
FIELDS = ("cpu_ms","wall_ms","allocated")
GROUPS = {
    "prepare":["compile","reserve_sources","reserve_find"],
    "construction":["ground","base_fee","goal_fee"],
    "base":["base","replay_base"],
    "polarities":[*SIDES,*REPLAY[1:]],
    "search":["base",*SIDES],
    "replay":REPLAY,
    "all_checks":["base",*SIDES,*REPLAY],
}
STAMP = "logibra-sha256:6c46672cba59d307a1281676cb202077a6665718030111b271327791347922eb"


def header(meta):
    report.check_load(meta)
    report.check_environment(meta)
    require(meta["sources"] == trial.sources() and meta["flags"] == run.FLAGS and
            all(type(meta[k]) is str and meta[k] for k in ("cpu","platform","python")),
            "changed experiment or host description")
    baseline = report.baseline()
    expected = dict(baseline[2]["controls"])
    del expected["profile_fingerprint"]
    require(meta["strict"] == expected and meta["private"] == dict(
        compiler=STAMP, fingerprint=run.identity.fingerprint(STAMP), old_pin="different_build"),
        "project or process controls")
    require(set(meta["builds"]) == set(meta["clients"]) == set(trial.BUILDS) and
            all(map(report.hex_id,meta["clients"].values())), "build set")
    report.check_builds([meta["builds"][n] for n in trial.BUILDS],
                        [run.BASE,trial.PARENT,trial.PARENT],baseline[1]["builds"][0])
    records.executables(meta,"signed")


def positive(n):
    return type(n) is int and n > 0


def boundaries(case, item, history):
    rows, unchecked = trial.prediction(case)
    expected = item["result"]
    require(item["case"]==case and item["request"]==run.digest(trial.payload(case)) and
            expected["rows"]==rows and expected["unchecked"]==unchecked and
            report.hex_id(item["wire_sha256"]) and positive(item["proof_bytes"]), "catalog or proof")
    names = [k for k,_ in rows]+unchecked
    size = lambda s: len(s.encode())
    b = item["boundaries"]
    inconsistent = case.startswith("conflict-") or case in ("clash","empty-clash")
    reserve = 1025 + 16*size("±?who+Reader") + sum(512+6*size(k) for k in names)
    require(b["consistent"] is (not inconsistent) and b["reserve"] == reserve and
            positive(b["base"]) and all(map(positive,b["costs"])), "base, reservation or cost")
    thresholds = [b["base"]+reserve]
    for (key,_), cost in zip(rows,b["costs"],strict=True):
        thresholds.append(thresholds[-1]+128+size(key)+size("+Reader")+cost)
    cap = trial.CAP
    require(encode(b["thresholds"])==encode(thresholds) and thresholds[-1]<=cap,
            "changed row threshold")
    if unchecked:
        require(positive(b["blocked"]) and
                thresholds[-1]+128+size(unchecked[0])+size("+Reader")+b["blocked"]>cap,
                "next row fits")
    else:
        require(b["blocked"] is None, "blocked complete scan")
    status,spent = ("partial-work",cap) if unchecked else ("ok",thresholds[-1])
    require(expected == dict(status=status,rows=rows,work=spent,unchecked=unchecked), "work or stop")
    if case in history:
        original = history[case]
        require(original["work"]==spent and original["answer_count"]==len(rows)
                and original["status"]==status and (unchecked or original["bytes"]==item["proof_bytes"]),
                "historical outcome")
    limits = {0,1} | {i+d for i in thresholds+[cap] for d in (-1,0,1)}
    predicted = [[n,bisect_right(thresholds,min(n,cap))-1] for n in sorted(limits)]
    require(b["length"]==len(limits) and encode(b["cuts"])==encode(predicted), "wrong transition")


def check_counts(item, profile):
    scan = profile["scan"]
    b = item["boundaries"]
    result = item["result"]
    n = len(result["rows"])
    order = scan["order"]
    per_row = BEFORE+(SIDES+REPLAY if b["consistent"] else ["replay_base"])
    prefix = INITIAL + per_row*n
    extra = order[len(prefix):]
    require(order[:len(prefix)]==prefix, "changed check order")
    if result["unchecked"]:
        require(0<len(extra)<=len(per_row) and extra==per_row[:len(extra)], "wrong interrupted prefix")
    else:
        require(not extra,"spurious candidate")
    require(profile["shared_inputs"]==profile["fresh_vocabulary"]==n, "input or vocabulary sharing")
    for stats in (scan,profile["export_scan"]):
        require(set(stats)=={"order","calls_work","copies"} and set(stats["calls_work"])==EVENTS
                and set(stats["copies"])==COPIES and
                all(type(v) is int and v>=0 for v in stats["copies"].values()), "counters")
        freq = Counter(stats["order"])
        for key,(calls,cost) in stats["calls_work"].items():
            require(type(calls) is int and calls==freq[key] and type(cost) is int and
                    cost>=0 and (calls or cost==0), "entry count or charge")
    export = profile["export_scan"]
    require(not export["order"] and not any(export["copies"].values()), "export re-solved")
    work = scan["calls_work"]
    require(work["reserve_find"][1]==b["reserve"] and work["base_fee"][1]==2048 and
            sum(v[1] for v in work.values())==result["work"], "unaccounted work")
    # Only these grids have exactly two class atoms and all catalog
    # members are explicitly named. Declarations are premise entries.
    if item["case"] in trial.GRID and not extra:
        kind,count = trial.GRID[item["case"]]
        checks = 1 + n*(1 if kind=="conflict" else 3)
        premises = n+1+(2 if kind=="conflict" else 0)
        require(count==n and scan["copies"]==dict(
            vocabulary_cells=(n+1)*(n+2), owners=checks*n, joined_cells=0,
            fixed_slots=checks*(n+3), requirement_slots=checks*(premises+1)), "materialized structures")


def check_costs(profile):
    for key in ("solve","check","export","replay"):
        costs = profile[key]
        counts = profile["export_scan" if key=="export" else "scan"]["calls_work"]
        require(set(costs)==EVENTS|{"total"}, "missing stage")
        for name,values in costs.items():
            require(set(values)==set(FIELDS) and all(map(report.number,values.values())), "stage metrics")
            if name!="total" and not counts[name][0]:
                require(not any(values.values()), "cost without invocation")
        total = costs["total"]
        for field in FIELDS:
            require(total[field]>0 and sum(costs[k][field] for k in EVENTS)<=total[field]+1e-6,
                    "overlapping stage totals")
    elapsed = records.duration([profile[k]["total"] for k in ("solve","check","export","replay")])
    require(elapsed<=12000,"profile duration")
    return elapsed


def distribution(values):
    data = list(values)
    return [min(data),median(data),max(data)]


def attribution(profiles):
    costs = [p["solve"] for p in profiles]
    def share(part, metric):
        return median(sum(c[k][metric] for k in part)/c["total"][metric] for c in costs)
    return {field: {k:share(part,field) for k,part in GROUPS.items()} |
            {"residual":1-share(EVENTS,field)} for field in FIELDS}


def samples(meta, item, rows):
    groups = {name:[] for name in trial.BUILDS[:2]}
    locations = {}
    case = item["case"]
    for row,spec in zip(rows,trial.schedule(case),strict=True):
        build = spec["build"]
        identity = dict(spec,case=case,wire_sha256=item["wire_sha256"],
                        probe=meta["builds"][build]["executables"][run.PROBE])
        require(set(row)==set(identity)|{"process_ms","live_words","peak_kib","stages"} and
                all(encode(row[k])==encode(v) for k,v in identity.items()), "wrong probe, order or proof")
        report.check_sample(row,1,case)
        records.check_duration(row)
        require(set(row["stages"])=={"compile","solve","check","export","replay","full"} and
                row["live_words"]<=128*row["peak_kib"]<=128*768*1024 and
                row["process_ms"]<=12000,"sample bounds")
        values = dict(report.measures(row))
        full = row["stages"]["full"]
        values.update(major=full["major_gc"],minor=full["minor_gc"])
        groups[build].append(values)
        if row["length"] is not None:
            locations.setdefault(row["length"],{}).setdefault(build,[]).append(
                [values[k] for k in ("peak_kib","live_words","major","minor")])
    summary = {n:{k:distribution(r[k] for r in group) for k in group[0]} for n,group in groups.items()}
    alerts = [k for k,v in summary["original"].items() if (k=="peak_kib" or k.endswith(".allocated"))
              and abs(summary["reviewed"][k][1]-v[1])>.05*v[1]]
    return dict(measurements=summary, locations=locations, alerts=alerts)

# Pin outcome evidence after agreement. Fresh timings have separate hashes.
ARCHIVE = "ed3ed5b13c8a6cd20160aa619ce44bea38e581ddb5d44dc42872bdacb38da8aa"
HEADER = "db889b4ecf9de7cad71bdaed8940f188d0d9d4c6f58a0757fdd51c7f7e431778"
OBSERVATIONS = "8bbb3c5b3deb17e2f33d33c806de8e16f5c598d53ad9f52ff0ea60107fd97607"


def summarize(rows):
    require(len(rows)>2 and all(type(r) is dict for r in rows), "missing observations")
    meta,unknown,tail = rows[0],rows[1],rows[-1]
    report.check_observations(rows[:-1])
    require(set(tail)=={"completed","seconds","load"} and tail["completed"] is True
            and report.number(tail["seconds"],True)
            and tail["seconds"]<=900,"incomplete series")
    report.check_load(tail)
    header(meta)
    require(unknown=={"unknown":dict(status="name_resolution",where="query",line="±?who+Absent",
             message="Predicate name is absent from the compiled program",pos=6,end_pos=12,
             span=[[6,1,7],[12,1,13]])}, "unknown predicate")
    position = 2
    history = trial.history()
    require(history.keys()==trial.GRID.keys(),"scale grid")
    frozen = [encode(unknown)]
    results = {}
    elapsed = 0
    for case in trial.CASES:
        size = sum(1 for _ in trial.schedule(case))
        require(position+4+size<len(rows), "missing experiment")
        item = rows[position]
        boundaries(case,item,history)
        frozen.append(encode(item))
        profiles = rows[position+1:position+4]
        for i,p in enumerate(profiles):
            require(p["case"]==case and type(p["profile"]) is int and p["profile"]==i and
                    p["wire_sha256"]==item["wire_sha256"] and p["scan"]==profiles[0]["scan"],
                    "different instrumentation or record")
            check_counts(item,p)
            elapsed += check_costs(p)
        scan = profiles[0]["scan"]
        frozen.append(encode(scan))
        raw = rows[position+4:position+4+size]
        summary = samples(meta,item,raw)
        elapsed += sum(r["process_ms"] for r in raw)
        b = item["boundaries"]
        results[case] = dict(status=item["result"]["status"],rows=len(b["costs"]),
            work=item["result"]["work"], proof_bytes=item["proof_bytes"],
            unchecked=len(item["result"]["unchecked"]), transitions=len(b["thresholds"]),
            limits=len(b["cuts"]), reserve=b["reserve"], base=b["base"],
            last_threshold=b["thresholds"][-1],
            interrupted_at=scan["order"][-1] if b["blocked"] is not None else None,
            calls_work=scan["calls_work"], copies=scan["copies"],
            shares=attribution(profiles), **summary)
        position += 4+size
    require(position==len(rows)-1 and elapsed<=1000*tail["seconds"], "trailing or impossible series")
    require(run.identity.framed(frozen)==OBSERVATIONS,"different signed observations")
    return results


def validate(path):
    rows,digest = records.read(path)
    canonical = json.dumps(rows[0],sort_keys=True,separators=(",",":"))
    if path.resolve()==HERE/"signed.jsonl" or run.digest(canonical.encode())==HEADER:
        require(digest==ARCHIVE, "changed archived series")
    return summarize(rows)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
