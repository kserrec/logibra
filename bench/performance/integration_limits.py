"""Repeat the historical drivers which do not cap all measured processes."""
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from integration_builds import roots, run, command, encode, HERE, require
from integration_live import ORIGINAL, EXTENDED


def collect(group, py, work, out):
    pair = roots(work,out)
    original = group != "extended"
    root = pair[0] if group == "original" else pair[1]
    require(group in ("original","reviewed","extended"),group)
    directory = out/("limited-"+group)
    directory.mkdir()
    run.limits()
    with (directory/"runs.jsonl").open("x") as log:
        for task in ORIGINAL if original else EXTENDED[:-1]:
            print(group,task,flush=True)
            args = ([py,"-ESB","bench/trials/run.py","--measure",task] if original else
                    [py,"-EB","bench/compare/"+task+".py",str(directory)])
            start = monotonic()
            try:
                stdout,stderr = command(root,args,timeout=900)
                if original:
                    with (directory/(task+".json")).open("xb") as stream:
                        stream.write(stdout)
                row = dict(side=root.name,study=task,seconds=monotonic()-start,
                           protocol=run.digest((HERE/"integration-limits.md").read_bytes()),
                           stdout=run.digest(stdout),stderr=run.digest(stderr))
                log.write(encode(row)+"\n")
                log.flush()
            except Exception as exc:
                log.write(encode(dict(error=str(exc)))+"\n")
                raise
    roots(work,out)


if __name__ == "__main__":
    collect(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]).resolve())
