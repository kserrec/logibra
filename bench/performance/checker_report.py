"""Validate paired Term Logibra Step 41.5 trials before comparing costs."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checker_trial as trial
import ground_report
import replay_report as replay
import report
import run
from shared_report import exact, sample
from signed_report import distribution
import signed_scan as scan
from common import encode, require

ORIGINAL = "3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec"
STAMPS = dict(original=ORIGINAL, reviewed=ORIGINAL,
              memoized="6f97f57e9d165e1269a06750daa04161f4b23a5ea3d180739a7bbe4baa02fabc",
              baseline="9e9bcd7dedb5f4f4662fe894cc23743788c7513fc043e4b2b263333a00c40c22",
              observed="8ef3574b84264187b766bf3433a6541c11d75240a0cd5af9e0c8e3b1f1ad087e")
EDITED = dict(polarity={"swap","repeat","assumption","base","claim","spent"},clash={"branch"},
              **{"dense-8":{"older","missing","binding","round","alternative","order","work"}})
METRICS = [f"{stage}.{k}" for stage in ("check","replay","full")
           for k in ("wall_ms","cpu_ms","allocated")]+["live_words","peak_kib"]
COUNTS = ("debits","search","base","assumed","members","points","proof","wire","hits","paid")
FACTS = "4effd8ecf267334369606594af40f823af606f20190c952207c8029031039114"
ARCHIVES = {
    "controls":("c66e446a5e2b55fde48239a891fc1848372875e175c7c5698a70c2ffcd886b9d",
                "696b195c5ef9e50011e33f0f39bc94f603018edd4cea0bbae19501efab4a894b"),
    "blocks":("3f4666659f6036644ae7c286b5db0d437a93ae99cb28142787c93e01a7ba6a9a",
              "d98288874df2e55563bb05475a0d239880b1d515ea40dfa2306277a500c9c27f"),
    "grid":("ff4562c3b92e0db341bc62fa215b745b687c938a37845fec71d5b1a8c0d09621",
            "9d8f7322c03e07cd90242c10dccff2bfd21b3b57e8a71c50eb2609cac36f9c79"),
}


def completion(rows):
    # An interrupted collection has no checksum. Diagnose the recording
    # before checking for the sidecar written on successful completion.
    require(len(rows)>2 and type(rows[-1]) is dict and rows[-1].get("completed") is True and
            report.number(rows[-1].get("seconds"),True) and rows[-1]["seconds"]<900,
            "incomplete recording")
    report.check_load(rows[-1])


def read(directory, mode):
    path = directory/(mode+".jsonl")
    require(path.is_file(),"missing recording "+mode)
    try:
        rows = report.read(path)
    except (AttributeError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("incomplete or malformed recording "+mode) from error
    completion(rows)
    digest = run.digest(path.read_bytes())
    checksum = path.with_suffix(".sha256")
    require(checksum.is_file() and checksum.read_text()==digest+"\n","recording checksum")
    header,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"checker"/path.name or (rows and replay.fingerprint(rows[0])==header):
        require(digest==archive,"changed archived series")
    return rows


def series(rows, mode, reference):
    completion(rows)
    report.check_observations(rows[:-1])
    meta = rows[0]
    report.check_environment(meta)
    report.check_load(meta)
    require(meta["mode"]==mode and meta["sources"]==trial.sources() and meta["flags"]==run.FLAGS and
            exact(meta["strict"],reference["strict"]) and set(meta["builds"])==set(trial.BUILDS)
            and all(type(meta[k]) is str and meta[k] for k in ("cpu","python")),"experiment identity")
    for name,item in meta["builds"].items():
        stamp = "logibra-sha256:"+STAMPS[name]
        private = None if name in trial.NORMAL[:2] else dict(
            compiler=stamp,fingerprint=run.identity.fingerprint(stamp),old_pin="different_build")
        diagnostic = name in trial.DIAG
        require(item["commit"]==(run.BASE if name=="original" else trial.PARENT) and
                item["locked"]==reference["builds"]["original"]["locked"] and item["compiler"]==stamp
                and item["instrumented"] is diagnostic and item["difference"]==private and
                set(item["executables"])=={run.PROBE,run.CLI,run.ENGINE,trial.CLIENT} and
                all(map(report.hex_id,item["executables"].values())),"build, lock, process or approval")
        require(item["codec"]=={k:reference["artifacts"]["original"][k] for k in
                               ("evidence_codec.ml","evidence_schema.txt")} and
                set(item["interfaces"])=={"Runtime","Signed_replay","Signed_terms","Evidence"} and
                all(map(report.hex_id,item["interfaces"].values())) and
                item["interfaces"]==meta["builds"]["baseline" if diagnostic else "original"]["interfaces"],
                "compiled interface or codec")
    # Recognize archived images even after a coordinated exchange of
    # hashes and sample labels. New paths can yield new image hashes.
    trusted = (HERE/"checker/controls.jsonl").read_bytes()
    require(run.digest(trusted)==ARCHIVES["controls"][1],"changed executable reference")
    known = json.loads(trusted.split(b"\n",1)[0])["builds"]
    owners = {}
    for builds in (known,meta["builds"]):
        for item in builds.values():
            for digest in item["executables"].values():
                require(owners.setdefault(digest,item["compiler"])==item["compiler"],
                        "executable shared across different compilers")
    return {k:v for k,v in meta.items() if k not in ("load","mode")}


def trace(data):
    require(set(data)==set(trial.DIAG),"paired trace")
    for row in data.values():
        require(set(row)=={*COUNTS,"remaining","retained","digest"} and
                all(replay.integer(row[k]) for k in COUNTS) and row["wire"]>0 and
                row["debits"]>0 and replay.integer(row["remaining"],-1) and
                row["retained"] is False and report.hex_id(row["digest"]),"trace bounds or retention")
    a,b = (data[k] for k in trial.DIAG)
    require(all(a[k]==b[k] for k in ("debits","digest","search","assumed","wire")),
            "changed charges, searches, assumptions or wire traversal")
    require(a["hits"]==a["paid"]==0 and a["base"]==b["base"]+b["hits"] and
            b["hits"]<=b["paid"]<=16384*b["hits"] and
            all(a[k]>=b[k] for k in ("members","points","proof")),"base reuse")
    return a,b


def controls(rows, archive, signed, facts):
    require(len(rows)==len(scan.CASES)+4,"control length")
    frozen = [r["controls"]["original"] for r in archive if "controls" in r][:53]
    expected = dict(keys=dict(mutants=5,limits=23,capacity=16384),programs=64,
                    mixed="6243b9467423ce87bd6a15a813b3b92168e395b0c5344141f50427caa866e28e",
                    frozen=run.digest(encode(frozen).encode()))
    require(exact(rows[1],dict(checks=dict.fromkeys(trial.NORMAL,expected))),"frozen or key controls")
    profiles = {s["case"]:s["scan"]["calls_work"] for s in signed if s.get("profile")==0}
    cases = {}
    for case,row in zip((*scan.CASES,"dense-8"),rows[2:-1],strict=True):
        require(row["case"]==case,"control order")
        a,b = trace(row["traces"])
        require(set(row.get("edits",{}))==EDITED.get(case,set()),"missing negative controls")
        for bad in row.get("edits",{}).values():
            require(bad["debits"]==a["digest"] and report.hex_id(bad["wire_sha256"]) and
                    bad["wire_sha256"]!=row["wire_sha256"],"altered verification work or ineffective edit")
        if case=="dense-8":
            require(row["wire_sha256"]==trial.replay.anchors()[case]["wire_sha256"] and
                    a["hits"]==b["hits"]==0,"selection control")
            continue
        fact = facts[case]
        require(all(exact(row[k],fact[k]) for k in ("case","wire_sha256","result","proof_bytes")),
                "different 41.1 result or proof")
        cross = dict(audit=replay.AUDIT,bytes=dict(at=fact["proof_bytes"],replay=replay.TRIPLE,
                                                 export=replay.TRIPLE),
                     work=dict(at=scan.CAP,check=replay.TRIPLE,replay=replay.TRIPLE))
        require(exact(row["cross"],dict.fromkeys(trial.NORMAL,cross)),"external request or limit")
        calls = profiles[case]
        require(a["search"]==sum(calls[k][0] for k in ("base","positive","negative")) and
                a["base"]==calls["replay_base"][0] and
                a["assumed"]==calls["replay_positive"][0]+calls["replay_negative"][0],
                "changed search or source check counts")
        require(b["hits"]==(0 if case=="people-128" else a["base"]-1),"fallback or lost reuse")
        if case in ("polarity","clash"):
            start = scan.CAP-a["remaining"]
            end = fact["boundaries"]["thresholds"][1]
            require(0<start<end and len(row["cuts"])==6,"first row boundaries")
            for n,cut in zip([k+d for k in (start,end) for d in (-1,0,1)],row["cuts"],strict=True):
                _,observed = trace(cut["traces"])
                require(cut["limit"]==n and cut["rows"]==int(n>=end) and
                        observed["hits"]==int(n>=start) and report.hex_id(cut["wire_sha256"]),
                        "interrupted first row")
        r = row["result"]
        cases[case] = dict(work=r["work"],status=r["status"],rows=len(r["rows"]),
                           unchecked=len(r["unchecked"]),bytes=row["proof_bytes"],traces=row["traces"])
    require(replay.fingerprint(rows[1:-1])==FACTS,"deterministic controls")
    return cases


def timing(rows, mode, facts):
    primary = mode=="blocks"
    elapsed = 0
    cases = {}
    i = 1
    for case in scan.CASES:
        if primary!=(case==trial.TARGET):
            continue
        schedule = list(trial.schedule(case))
        samples = rows[i:i+len(schedule)]
        require(i+len(schedule)<len(rows),"incomplete timing block")
        groups = {"original":[],"memoized":[]}
        locations = {}
        for row,spec in zip(samples,schedule,strict=True):
            values = sample(rows[0],facts[case],row,spec)
            elapsed += row["process_ms"]
            if not primary or spec["comparison"]=="prototype":
                for stage in ("check","replay","full"):
                    for key in ("minor_gc","major_gc"):
                        values[stage+"."+key] = row["stages"][stage][key]
                groups[row["build"]].append(values)
            if row["length"] is not None:
                locations.setdefault(row["length"],{}).setdefault(row["build"],[]).append(
                    [row["peak_kib"],row["live_words"],values["full.minor_gc"],values["full.major_gc"]])
        ranges = {build:{k:distribution(s[k] for s in group) for k in group[0]}
                  for build,group in groups.items()}
        if primary:
            decisions = {k:ground_report.decision(ground_report.pairs(samples,"control",k),
                         ground_report.pairs(samples,"prototype",k)) for k in METRICS}
            cases[case] = dict(ranges=ranges,decisions=decisions)
        else:
            alerts = [k for k in METRICS if ranges["memoized"][k][1]>1.05*ranges["original"][k][1]]
            cases[case] = dict(ranges=ranges,alerts=alerts,locations=locations)
        i += len(schedule)
    require(i==len(rows)-1 and elapsed<=1000*rows[-1]["seconds"],"extra sample or duration")
    return cases


def validate(directory):
    archive = report.read(HERE/"replay.jsonl")
    require(run.digest((HERE/"replay.jsonl").read_bytes())==replay.ARCHIVE,"41.4 reference")
    signed = report.read(HERE/"signed.jsonl")
    trial.replay.anchors()  # pins both the 40.1 and 41.1 records
    facts = {r["case"]:r for r in signed if "boundaries" in r}
    recordings = {mode:read(directory,mode) for mode in ("controls","blocks","grid")}
    headers = [series(rows,mode,archive[0]) for mode,rows in recordings.items()]
    require(exact(headers[0],headers[1]) and exact(headers[0],headers[2]),"mixed experiments")
    cases = controls(recordings["controls"],archive,signed,facts)
    for mode in ("blocks","grid"):
        for case,data in timing(recordings[mode],mode,facts).items():
            cases[case].update(data)
    decisions = cases[trial.TARGET]["decisions"]
    return dict(strict_v1=False,compiler=headers[0]["builds"]["memoized"]["compiler"],
                seconds={mode:rows[-1]["seconds"] for mode,rows in recordings.items()},
                primary={k:v["decision"] for k,v in decisions.items()},
                alerts={k:v["alerts"] for k,v in cases.items() if v.get("alerts")},cases=cases)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
