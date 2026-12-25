"""Reapply the Step 40.2 blocked comparison to Term Logibra signed catalogs."""
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ground
import report
import run
import shared
import signed_scan as scan
from common import encode, require


def schedule():
    for step in ground.schedule():
        other = "reviewed" if step["comparison"]=="control" else "reusable"
        yield dict(step, case=shared.TARGET, build=("original",other)[step["side"]], length=None)


def data():
    return (encode(dict(scan.fixture(shared.TARGET),batch=6))+"\n").encode()


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in
            ("shared_blocks.py","shared-blocks.md","ground.py","study.py","ground_report.py")}


def measure(work, path, meta):
    from capacity import record
    def collect(emit):
        import signed_report
        signed_report.validate(HERE/"signed.jsonl")
        original = next(r for r in report.read(HERE/"signed.jsonl")
                        if r.get("case")==shared.TARGET and "boundaries" in r)
        for name in shared.BUILDS[:3]:
            require(run.digest((work/name/run.PROBE).read_bytes())==
                    meta["builds"][name]["executables"][run.PROBE], "different probe")
        payload = data()
        emit(dict(meta, sources=shared.sources(), load=os.getloadavg(),
                  followup=sources(), input_sha256=run.digest(payload)))
        unknown = (encode(dict(task="classes",source="@term Reader",query="±?who+Absent"))+"\n").encode()
        errors = [run.invoke(work/name,[scan.CLIENT,"unknown"],unknown)[0] for name in shared.BUILDS]
        require(len(set(errors))==1,"different name resolution")
        emit(dict(unknown=json.loads(errors[0]),alternate=shared.alternate(work)))
        raw,_ = run.invoke(work/"original",[run.PROBE,"profile"],payload)
        answer = json.loads(raw,object_pairs_hook=report.unique)
        wire = answer["wire"].encode()
        require(answer["result"]==original["result"] and run.digest(wire)==original["wire_sha256"],
                "historical outcome")
        emit(original)
        for item in schedule():
            name = item["build"]
            if item["subpair"]==0 and item["side"]==(item["series"]+item["pair"])%2:
                print(item["series"],item["pair"],item["comparison"],flush=True)
            probe = meta["builds"][name]["executables"][run.PROBE]
            row,elapsed = scan.sample(work/name,item,payload,probe)
            require(row.pop("wire")==answer["wire"] and row.pop("result")==answer["result"] and
                    row.pop("below") is None,"changed timed result or proof")
            other = "reviewed" if item["comparison"]=="control" else "reusable"
            peer = "original" if item["side"] else other
            run.invoke(work/peer,[run.PROBE,"cross"],payload+wire+b"\n")
            emit(dict(item, mode="block", process_ms=elapsed, probe=probe,
                      wire_sha256=original["wire_sha256"],**row))
    record(path,collect)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    path = Path(sys.argv[1]).resolve()
    require(not path.exists() and not path.with_suffix(".sha256").exists(),"use a fresh path")
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        measure(work,path,shared.prepare(work))
    import shared_report
    print(json.dumps(shared_report.validate(path,blocks=True),indent=2,allow_nan=False))
