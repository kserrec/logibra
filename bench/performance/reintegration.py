"""Step 44.3c. Repeat the frozen integration studies on two clean exports."""
import os
from pathlib import Path
import sys
from time import monotonic
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integration_builds as builds
import integration_limits as limits
import integration_live as live
import integration_native as native
import integration_repeat as repeat
import integration_stress as stress
from integration_builds import run, command, SIDES, encode, require

PARENT = "a35c6dc75c9d10427814276cbef6e91a95848341"
REVS = (run.BASE, PARENT)
PROTOCOL = "reintegration-protocol.md"
SEEDS = {"mixed":44303, "holdout":int(run.digest(("logibra-holdout-44"+PARENT).encode())[:16],16)}
STAGES = ("build","recorded","grids","native","stress","live","histories",
          "limited-original","limited-reviewed","limited-extended","fresh","repeat")
SOURCES = (PROTOCOL,"reintegration.py","integration-protocol.md","integration-limits.md",
           "integration-repeat.md","integration_builds.py","integration_live.py",
           "integration_native.py","integration_cases.py","integration_stress.py",
           "integration_limits.py","integration_repeat.py","integration_database.ml",
           "integration_probe.ml","history_trial.py","history_cases.py","history_probe.ml",
           "history_occurrences.py","rule_model.py","probe.ml","run.py")


def sources():
    return {name:run.digest((HERE/name).read_bytes()) for name in SOURCES}


def comparison(py,work,out,grids):
    # Split the original live schedule so the two SQLite grids can run
    # alone. Keep each scale run and every other study in its own log row.
    pair = builds.roots(work,out)
    os.environ["HYPOTHESIS_STORAGE_DIRECTORY"] = str(work/"hypothesis")
    if grids:
        tools = {name:command(pair[0],args)[0].decode().splitlines()[0]
                 for name,args in (("racket",["racket","--version"]),("lp_solve",["lp_solve","-h"]))}
        builds.save(out/"alternatives.json",tools)
        for root in pair:
            (out/root.name).mkdir()
        jobs = [(r,"scale") for r in pair]
    else:
        jobs = [(r,k) for r in pair for k in live.ORIGINAL]+[(pair[1],k) for k in live.EXTENDED]
    with (out/("grids.jsonl" if grids else "others.jsonl")).open("x") as log:
        for root,name in jobs:
            print(root.name,name,flush=True)
            start = monotonic()
            directory = out/root.name
            if name in live.ORIGINAL:
                stdout,stderr = command(root,[py,"-ESB","bench/trials/run.py","--measure",name],900)
                with (directory/(name+".json")).open("xb") as stream:
                    stream.write(stdout)
            else:
                stdout,stderr = command(root,[py,"-EB",f"bench/compare/{name}.py",str(directory)],
                                        180 if name=="dispute" else 900)
            log.write(encode(dict(side=root.name,study=name,seconds=monotonic()-start,
                                  stdout=run.digest(stdout),stderr=run.digest(stderr)))+"\n")
            log.flush()
    builds.roots(work,out)


def collect(stage,base):
    work,out = base/"work",base/"results"
    py = str(base/"venv/bin/python")
    if stage=="build":
        builds.build(work,out)
    elif stage=="recorded":
        builds.recorded(work,out)
    elif stage in ("grids","live"):
        comparison(py,work,out,stage=="grids")
    elif stage in ("native","histories"):
        native.collect(work,out,stage)
    elif stage=="stress":
        stress.collect(work,out)
    elif stage.startswith("limited-"):
        os.environ["HYPOTHESIS_STORAGE_DIRECTORY"] = str(work/("hypothesis-"+stage))
        limits.collect(stage.removeprefix("limited-"),py,work,out)
    elif stage=="fresh":
        import reintegration_new
        reintegration_new.collect(work,out)
    elif stage=="repeat":
        repeat.repeat(py,work,out)


def main(stage,base):
    require(stage in STAGES,stage)
    if stage=="build":
        (base/"results-meta").mkdir()
    start = monotonic()
    with (base/"results-meta"/(stage+".jsonl")).open("x") as log:
        header = dict(stage=stage,revisions=REVS,seeds=SEEDS,sources=sources(),
                      load=list(os.getloadavg()),start=start)
        log.write(encode(header)+"\n")
        log.flush()
        try:
            with patch.object(builds,"REVS",REVS):
                collect(stage,base)
            end = monotonic()
            log.write(encode(dict(end=end,**run.completion(end-start)))+"\n")
        except Exception as exc:
            log.write(encode(dict(error=str(exc)))+"\n")
            raise


if __name__=="__main__":
    main(sys.argv[1],Path(sys.argv[2]).resolve())
