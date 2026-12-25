"""Phase 41 cumulative correctness gate, separate from the timed experiment.

Reuse the exact Phase 40 rule families, seeds and independent model. Compare
39.1 to the parent and then to the private reader. Require ordered reports,
charges and records to agree including bidirectional replay. No timing
decision. Preserve the observer's incidental metrics with each batch.
Cap the run at 900 s, with the same 12 s and 768 MiB per child.
"""
from itertools import batched
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capacity
import codec_trial as trial
import delta
import joins
import phase40_review as review
import rule_oracle as oracle
import run
from common import require


def batches():
    yield from oracle.batches()
    for group in (joins.extra_cases(),delta.arrivals()):
        for cases in batched(group,16):
            yield cases[0].family,cases
    for name,group in (("holdout",capacity.holdout()),("review",review.generated()),
                       ("review",review.workloads())):
        for cases in batched(group,8):
            yield name,cases


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in
            ("codec_rules.py","rule_oracle.py","rule_model.py","rule_probe.ml","joins.py",
             "delta.py","capacity.py","phase40_review.py")}


def measure(work,directory,meta):
    images = {n:oracle.link(work/n) for n in trial.BUILDS}
    def series(emit):
        emit(dict(meta,mode="rules",sources=trial.sources() | sources(),
                  observers=images,load=os.getloadavg()))
        for family,cases in batches():
            rows = [oracle.compare_batch([work/"original",work/n],family,cases)
                    for n in trial.BUILDS[1:]]
            metrics = [r.pop("metrics") for r in rows]
            require(rows[0]==rows[1],"different model comparison")
            emit(dict(rows[0],observations=metrics))
    path = directory/"rules.jsonl"
    capacity.record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        meta = trial.prepare(work)
        for n in trial.BUILDS:
            trial.prior.native(work/n)
        measure(work,directory,meta)
        for mode in ("controls","blocks","grid"):
            trial.measure(work,directory,meta,mode)
    import codec_report
    print(json.dumps(codec_report.validate(directory),indent=2,allow_nan=False))
