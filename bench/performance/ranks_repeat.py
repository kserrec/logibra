"""Larger batches on the same release images. See ranks-repeat.md."""
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ranks_trial as trial
from ranks_trial import require,run,digest,encode,report,record
import phase41_records as records

BATCH = {1:1024,2:128,4:1024}


def sources():
    return {k:run.digest((HERE/k).read_bytes()) for k in ("ranks-repeat.md","ranks_repeat.py")}


def schedule():
    for j,spec in trial.schedule("cost"):
        batch = BATCH.get(j["n"],32 if j["op"]=="finite" else 8)
        yield j,dict(spec,batch=batch)


def collect(work,directory):
    header = records.read(directory/"cost.jsonl")[0][0]
    require(header["sources"]==trial.sources(),"changed comparison")
    path = directory/"repeat.jsonl"
    def series(emit):
        require(header["affinity"]==sorted(os.sched_getaffinity(0)),"changed affinity")
        emit(dict(header,mode="repeat",supplement=sources(),load=os.getloadavg()))
        for j,spec in schedule():
            raw,ms = trial.prior.invoke(work,header,spec["build"],j,"cost",spec["batch"])
            fields = json.loads(raw,object_pairs_hook=report.unique)
            result = fields.pop("result")
            require(encode(result)==encode(trial.oracle.history()[0][spec["name"]]),"repeat answer")
            emit(dict(spec,input=digest(j),response=digest(result),process_ms=ms,**fields))
    record(path,series)
    with path.with_suffix(".sha256").open("x") as f:
        print(run.digest(path.read_bytes()),file=f)


if __name__=="__main__":
    import tempfile
    target = Path(sys.argv[1]).resolve()
    target.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        meta = trial.builds.prepare(work)
        trial.collect(work,target,meta,"check",trial.builds.native(work))
        for mode in ("live","cost"):
            trial.collect(work,target,meta,mode)
        collect(work,target)
    import ranks_report
    print(json.dumps(ranks_report.validate(target),indent=2,allow_nan=False))
