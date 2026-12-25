"""Step 42.1 additional control. See history-reverse.md."""
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import history_trial as trial
import history_cases as cases
import run
from common import encode,require


def reverse(name):
    initial,changed = cases.target(name)
    op,n,_ = changed["edit"]
    require(op=="replace","expected one line change")
    lines = changed["source"].split("\n")
    lines[n-1] = initial["source"].split("\n")[n-1]
    require("\n".join(lines)==initial["source"] and initial["rules"]==changed["rules"],
            "not a reversal")
    return [dict(changed,kind="open",edit=None),
            dict(initial,kind="undo",edit=cases.change(n,lines[n-1]))]


def extra():
    return {k:run.digest((HERE/k).read_bytes()) for k in ("history-reverse.md","history_reverse.py")}


def measure(work,directory,meta):
    from capacity import record
    import platform
    def series(emit):
        emit(dict(meta,mode="reverse",sources=trial.sources(),extra=extra(),flags=run.FLAGS,
                  load=os.getloadavg(),affinity=sorted(os.sched_getaffinity(0)),
                  platform=platform.platform(),python=sys.version,
                  cpu=next(line.split(":",1)[1].strip() for line in
                           Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))))
        for spec in trial.schedule():
            data = trial.messages(reverse(spec["target"]))
            root = work/spec["build"]
            require(run.digest((root/trial.CLIENT).read_bytes())==meta["clients"][spec["build"]],
                    "different native client")
            raw,_ = run.invoke(root,[trial.CLIENT,"cost",str(spec["batch"])],data)
            emit(dict(spec,requests=run.digest(data),**trial.decode(raw)))
    path = directory/"reverse.jsonl"
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        meta = trial.prepare(root)
        trial.measure(root,directory,meta)
        measure(root,directory,meta)
    import history_report
    print(encode(history_report.validate(directory)))
