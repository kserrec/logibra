"""Repeat the unchanged Phase 37 experiments in disposable releases."""
import os
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from integration_builds import command, roots, run, save, require, encode

ORIGINAL = ("classes", "routes", "counts")
EXTENDED = ("baselines", "policy", "trust", "holdout", "dispute")


def live(py, work, out):
    os.environ["HYPOTHESIS_STORAGE_DIRECTORY"] = str(work/"hypothesis")
    pair = roots(work, out)
    tools = {name: command(pair[0], args)[0].decode().splitlines()[0]
             for name, args in (("racket", ["racket", "--version"]),
                                ("lp_solve", ["lp_solve", "-h"]))}
    save(out/"alternatives.json", tools)
    with (out/"live.jsonl").open("x") as log:
        def execute(root, name, args, timeout=900):
            print(root.name, name, flush=True)
            start = monotonic()
            try:
                stdout, stderr = command(root, args, timeout)
            except Exception as exc:
                log.write(encode(dict(side=root.name, study=name, error=str(exc)))+"\n")
                raise
            if name in ORIGINAL:
                with (out/root.name/(name+".json")).open("xb") as stream:
                    stream.write(stdout)
            log.write(encode(dict(side=root.name, study=name, seconds=monotonic()-start,
                                  stdout=run.digest(stdout), stderr=run.digest(stderr)))+"\n")
            log.flush()
        for root in pair:
            folder = out/root.name
            folder.mkdir()
            execute(root, "scale", [py, "-EB", "bench/compare/scale.py", str(folder)])
            for task in ORIGINAL:
                execute(root, task, [py, "-ESB", "bench/trials/run.py", "--measure", task])
        for name in EXTENDED:
            execute(pair[1], name, [py, "-EB", "bench/compare/"+name+".py", str(out/"reviewed")],
                    180 if name == "dispute" else 900)
    roots(work, out)


if __name__ == "__main__":
    live(sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
