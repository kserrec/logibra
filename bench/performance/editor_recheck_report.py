"""Offline checks and unchanged Step 44.1 acceptance gates for Step 44.3a."""
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import editor_recheck as study
import editor_sessions as sessions
from editor_recheck import builds, cases, old, original, run, HERE, SIDES, encode, require
from run import report

MODES = ("builds","calls","sessions")
ARCHIVE = "1e8dc078ad3eb75288d7080a5bed43a3da8f12b1317e070585d5e25d34f01ab8"
WIRE = "962b5527ef7feecde41c0e79a5b87d88d08c59ccf4b609309a477da395a72408"


def same(a,b):
    return encode(a)==encode(b)


def envelope(rows,mode):
    require(len(rows)>=3 and rows[-1].get("completed") is True,"missing completion")
    header,end = rows[0],rows[-1]
    report.check_observations(rows[:-1])
    report.check_environment(header)
    report.check_load(header)
    report.check_load(end)
    require(header["protocol"]==run.digest((HERE/"editor-recheck-protocol.md").read_bytes())
            and header["sources"]==original.sources() and header["mode"]==mode
            and header["seed"]==study.SEED and report.number(end["seconds"],True)
            and end["seconds"]<=900,"study identity or time")
    if mode!="builds":
        cpu = rows[1] if mode=="calls" else rows[2]
        allowed = cpu["allowed"]
        require(allowed==header["affinity"] and len(cpu["ticks"])==2 and
                all(set(s)==set(map(str,allowed)) and all(len(t)==8 and
                    all(type(x) is int and x>=0 for x in t) for t in s.values())
                    for s in cpu["ticks"]) and
                cpu["selected"]==study.select_cpu(cpu["ticks"],allowed), "processor selection")
    return end["seconds"]


def controls(rows):
    ref = report.baseline()
    baseline = dict(ref[2]["controls"])
    baseline.pop("profile_fingerprint")
    images = {}
    for r,side in zip(rows[1:-2],SIDES,strict=True):
        require(r["side"]==side and r["counted"] is False and
                r["revision"]==(run.BASE if side=="fixed" else study.PARENT) and
                r["editor"]==old.EDITORS[side] and r["locked"]==ref[1]["builds"][0]["locked"]
                and set(r["binaries"])==set(original.BINS)
                and all(map(report.hex_id,r["binaries"].values())),"export or editor drift")
        require((side=="fixed" or same(r["controls"],baseline)) and
                type(r["suites"]["notation_seed"]) is int and
                all(r["suites"][k].endswith(f": {n} passed, 0 failed")
                    for k,n in zip(builds.SUITES,(12,26,71,6,30),strict=True)), "suite or controls")
        images[side] = r["binaries"]
    frozen = HERE/"traversal/samples.jsonl"
    require(run.digest(frozen.read_bytes())==old.ARCHIVE,"different 44.1 archive")
    historical = report.read(frozen)[1]
    results = rows[-2]
    require(same(results["transport"],historical["transport"]) and
            same(results["maps"],[study.map_record(d,p) for d,p in study.maps()]),"positions")
    for (name,case),(k,record) in zip(study.fixtures().items(),results["checks"].items(),strict=True):
        require(name==k and record["request"]==run.digest(encode(case).encode()),"case or batch")
        cases.validate("astral" if name=="fresh-long" else name,case,record["answer"])
        if name in historical["checks"]:
            require(same(record["answer"],historical["checks"][name]["answer"]),name)
    return images


def native(rows,images):
    samples = rows[2:-1]
    inputs = study.fixtures()
    elapsed = 0
    for row,key in zip(samples,original.schedule(inputs,0),strict=True):
        name,side = key[0],key[-1]
        require(same(row["key"],key) and row["binary"]==images[side][builds.CLIENT]
                and set(row)=={"key","batch","binary","stage","process_ms","peak_kib","live_words"}
                and type(row["batch"]) is int and row["batch"]==inputs[name]["batch"] and
                report.number(row["process_ms"],True) and row["process_ms"]<=12000 and
                all(type(row[k]) is int for k in ("peak_kib","live_words")) and
                0<row["live_words"]<=128*row["peak_kib"]<=128*768*1024,"bad observation")
        report.check_stages({"call":row["stage"]},name,row["batch"],row["process_ms"])
        elapsed += row["process_ms"]
    require(elapsed<=rows[-1]["seconds"]*1000,"impossible duration")
    return old.decisions(samples,inputs,0)


def edit_heaps(rows):
    result = {}
    for side in SIDES:
        observations = [r for r in rows[2:-1] if r["key"][0]=="edits" and r["key"][-1]==side]
        result[side] = {}
        for count in sorted({r["stage"]["major_gc"] for r in observations}):
            peaks = [r["peak_kib"] for r in observations if r["stage"]["major_gc"]==count]
            result[side][str(count)] = dict(n=len(peaks),peak_kib=[min(peaks),median(peaks),max(peaks)])
    return result


def server(rows,images):
    inputs,replies,marks = sessions.transcript()
    data = rows[1]
    wire = data["responses"].encode()
    require(data["request"]==run.digest(inputs) and data["wire"]==WIRE==run.digest(wire) and
            data["bytes"]==len(wire) and data["outputs"]==len(replies) and
            set(data["observers"])==set(SIDES) and all(map(report.hex_id,data["observers"].values())),
            "protocol recording")
    sessions.validate(wire,replies)
    pairs = {}
    ratio = []
    elapsed = 0
    for row,key in zip(rows[3:-1],original.schedule(["server"],0),strict=True):
        _,_,arm,order,pair,side = key
        require(same(row["key"],key) and row["server"]==images[side][builds.LSP]
                and row["observer"]==data["observers"][side] and
                row["wire"]==row["observed"]==WIRE,"server or observer")
        require(type(row["peak_kib"]) is int and 0<row["peak_kib"]<=768*1024 and
                len(row["live"])==len(marks) and all(type(w) is int and 0<w<=768*1024*128
                    for w in row["live"]),"checkpoint or peak")
        require(report.number(row["wall_ms"],True) and row["wall_ms"]<=12000 and
                all(report.number(row[k]) for k in ("user_s","system_s")),"server metric")
        cpu = 1000*(row["user_s"]+row["system_s"])
        # GNU time reports hundredths. The outer wall includes the driver.
        require(0<cpu<=row["wall_ms"]+20,"server CPU")
        elapsed += row["wall_ms"]
        values = dict(wall_ms=row["wall_ms"],cpu_ms=cpu,peak_kib=row["peak_kib"])
        for i,name in enumerate(sessions.POINTS):
            values[name] = max(row["live"][i::len(sessions.POINTS)])
        ratio.append(row["live"][-1]/row["live"][sessions.POINTS.index("closed")])
        pairs[arm,order,pair,side] = values
    require(elapsed<=rows[-1]["seconds"]*1000,"session duration")
    def series(key,arm,a,b):
        return [[(pairs[arm,o,i,a][key],pairs[arm,o,i,b][key]) for i in range(9)] for o in (0,1)]
    results = {k:old.ground_report.decision(series(k,"control","fixed","parent"),
                                           series(k,"trial","parent","trial"))
               for k in ("wall_ms","cpu_ms","peak_kib",*sessions.POINTS)}
    return results,[min(ratio),median(ratio),max(ratio)]


def verdict(calls,protocol,closed):
    scored = old.verdict({**calls,"server":protocol},{})
    blockers = scored["blockers"]
    margin = protocol["closed_again"]["control"]["margin"]
    if margin is not None and closed[2]>1+margin:
        blockers.append(["server","last close","adverse"])
    return dict(decision="private" if blockers else "reprofile",blockers=blockers,
                outcomes=Counter(d["decision"] for m in scored["initial"].values()
                                 for d in m.values()))


def summary(data):
    seconds = {m:envelope(data[m],m) for m in MODES}
    header = data["builds"][0]
    require(all(r[0][k]==header[k] for r in data.values()
                for k in ("platform","cpu","python","seed","protocol","sources")), "mixed studies")
    images = controls(data["builds"])
    calls = native(data["calls"],images)
    protocol,closed = server(data["sessions"],images)
    return dict(**verdict(calls,protocol,closed),seconds=seconds,edits_by_major_gc=edit_heaps(data["calls"]),
                closed_ratios=closed,calls=calls,server=protocol)


def signature(directory):
    return run.digest(encode({m:run.digest((directory/(m+".jsonl")).read_bytes()) for m in MODES}).encode())


def read(directory):
    files = {m:report.read(directory/(m+".jsonl")) for m in MODES}
    if directory.resolve()==HERE/"editor-recheck" or files["builds"][0]==report.read(
            HERE/"editor-recheck/builds.jsonl")[0]:
        require(signature(directory)==ARCHIVE,"changed Step 44.3a archive")
    return summary(files)


if __name__=="__main__":
    print(encode(read(Path(sys.argv[1]))))
