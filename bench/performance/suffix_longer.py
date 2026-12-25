"""Registered Step 42.2 higher-batch comparison on the same native images."""
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import suffix_trial as trial
from suffix_trial import run, h
from common import require


def extra():
    return {k:run.digest((HERE/k).read_bytes()) for k in ("suffix-longer.md","suffix_longer.py")}


def schedule():
    for spec in trial.schedule():
        yield dict(spec,batch=12 if spec["case"]=="withdraw" else 4)


def measure(work,directory,meta):
    from capacity import record
    header = trial.prior.records.read(directory/"costs.jsonl")[0][0]
    require(all(header[k]==v for k,v in meta.items()) and header["sources"]==trial.sources()
            and header["affinity"]==sorted(os.sched_getaffinity(0)),"different primary experiment")
    for name in trial.BUILDS[:3]:
        require(run.digest((work/name/trial.TIMER).read_bytes())==meta["clients"][name][trial.TIMER],
                "different timed image")
    def series(emit):
        emit(dict(header,mode="longer",extra=extra(),load=os.getloadavg(),
                  affinity=sorted(os.sched_getaffinity(0))))
        data = {case:trial.inputs(batch) for case,batch in trial.batches().items()}
        for spec in schedule():
            message = data[spec["case"]]
            raw,_ = run.invoke(work/spec["build"],[trial.TIMER,str(spec["batch"])],message)
            emit(dict(spec,requests=run.digest(message),**h.decode(raw)))
    path = directory/"longer.jsonl"
    previous = os.sched_getaffinity(0)
    try:
        os.sched_setaffinity(0,{max(previous)})
        record(path,series)
    finally:
        os.sched_setaffinity(0,previous)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        meta = trial.prepare(root)
        for mode in ("checks","costs"):
            trial.collect(root,directory,meta,mode)
        measure(root,directory,meta)
    import suffix_report
    print(json.dumps(suffix_report.validate(directory),indent=2,allow_nan=False))
