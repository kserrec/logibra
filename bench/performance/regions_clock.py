"""Empty phase timing in the disposable Step 43.1 timed build."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import regions_builds as builds
from regions_builds import run,require
from capacity import record

SOURCES = ("regions-clock.md","regions_clock.py","regions_clock.ml","regions_meter.ml","regions_builds.py")


def collect(root,directory):
    checks = json.loads((directory/"check.jsonl").read_bytes().splitlines()[0])
    meta = checks["builds"]["timed"]
    compiler = run.identity.compiler(root,meta["locked"])
    require(compiler==checks["private"]["timed"]["compiler"],"different meter")
    folder = root/"empty"
    folder.mkdir()
    (folder/"main.ml").write_bytes((HERE/"regions_clock.ml").read_bytes())
    (folder/"dune").write_text("(executable (name main) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"empty/main.exe"],cwd=root,check=True,timeout=600)
    path = directory/"clock.jsonl"
    image = "_build/default/empty/main.exe"
    def series(emit):
        emit(dict(compiler=compiler,client=run.digest((root/image).read_bytes()),load=os.getloadavg(),
                  affinity=sorted(os.sched_getaffinity(0)),
                  sources={name:run.digest((HERE/name).read_bytes()) for name in SOURCES}))
        for i in range(9):
            first = "wrapped" if i%2 else "plain"
            out,_ = run.invoke(root,[image,first])
            emit(dict(first=first,**json.loads(out)))
    record(path,series)
    with path.with_suffix(".sha256").open("x") as f:
        print(run.digest(path.read_bytes()),file=f)


if __name__=="__main__":
    target = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)/"timed"
        run.prepare(root,builds.PARENT)
        builds.instrument(root,False)
        collect(root,target)
