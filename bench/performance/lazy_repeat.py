"""Optional larger-batch confirmation. Preserve the original recordings."""
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lazy_trial as trial
from lazy_trial import builds,run,require,report,digest,encode

BATCH = {"width-12":24,"width-13":12,"width-14":8,"tight-width-6":6,"tight-width-8":8}


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in ("lazy-repeat.md","lazy_repeat.py")}


def schedule():
    for j,spec in trial.schedule():
        if spec["name"] in BATCH:
            yield j,dict(spec,batch=BATCH[spec["name"]])


def collect(work,directory,meta):
    checks,_ = trial.earlier.records.read(directory/"check.jsonl")
    header = checks[0]
    require(all(header[k]==v for k,v in meta.items()) and header["sources"]==trial.sources()
            and header["affinity"]==sorted(os.sched_getaffinity(0)),"different experiment")
    results,_ = trial.history()
    def series(emit):
        emit(dict(header,mode="repeat",supplement=sources(),load=os.getloadavg()))
        for j,spec in schedule():
            raw,elapsed = trial.prior.invoke(work,meta,spec["build"],j,"cost",spec["batch"])
            data = json.loads(raw,object_pairs_hook=report.unique)
            value = data.pop("result")
            require(encode(value)==encode(trial.plain(results[spec["name"]])),("changed result",spec))
            emit(dict(spec,input=digest(j),response=digest(value),process_ms=elapsed,**data))
    path = directory/"repeat.jsonl"
    trial.record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = builds.prepare(work)
        trial.extras(work,meta)
        results = trial.collect(work,directory,meta,"check")
        trial.collect(work,directory,meta,"cost",results)
        collect(work,directory,meta)
    import lazy_report
    print(json.dumps(lazy_report.validate(directory),indent=2,allow_nan=False))
