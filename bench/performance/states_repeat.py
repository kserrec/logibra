"""Collect a separate confirmation on the same builds, changing only batch size."""
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import states_trial as trial
from states_trial import builds,run,digest,report,require
from phase41_records import read

BATCH = {"tight-width-4":128,"tight-width-5":64,"tight-width-6":24,"repeat-128":16,"disjoint-3-4":256}


def sources():
    return {p:run.digest((HERE/p).read_bytes()) for p in ("states-repeat.md","states_repeat.py")}


def schedule():
    for j,spec in trial.schedule():
        if spec["name"] in BATCH:
            yield j,dict(spec,batch=BATCH[spec["name"]])


def collect(work,directory,meta):
    checks,_ = read(directory/"check.jsonl")
    header = checks[0]
    require(all(header[k]==v for k,v in meta.items()) and header["sources"]==trial.sources()
            and header["affinity"]==sorted(os.sched_getaffinity(0)),"different experiment")
    results = {r["name"]:r["response"] for r in checks[1:-1] if "name" in r}
    def series(emit):
        emit(dict(header,mode="repeat",supplement=sources(),load=os.getloadavg()))
        for j,spec in schedule():
            raw,elapsed = trial.invoke(work,meta,spec["build"],j,"cost",spec["batch"])
            data = json.loads(raw,object_pairs_hook=report.unique)
            response = digest(data.pop("result"))
            require(response==results[spec["name"]],("changed result",spec))
            emit(dict(spec,input=digest(j),response=response,process_ms=elapsed,**data))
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
        results = trial.collect(work,directory,meta,"check")
        trial.collect(work,directory,meta,"cost",results)
        collect(work,directory,meta)
    import states_report
    print(json.dumps(states_report.validate(directory),indent=2,allow_nan=False))
