"""Final Term Logibra correctness comparison in disposable Git exports."""
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirmation_cases as cases
import phase43_review as review
import integration_native as native
import test_ground
from confirmation_cases import PARENT, run, require, SEEDS, digest, encode, history, recent
from phase43_review import STRICT, builds

HISTORY = ("8840a32b0d9b90b804232886551670e9ebd253c9","f4440d1d3630c2c2af3e0230031517ab301f14d2",
           "4a5256b7135c4fbb9adbb989eb472be272f27402","f957a08e16843241c3df52a3277f6c795170d366",
           "a35c6dc75c9d10427814276cbef6e91a95848341",PARENT)
INPUTS = dict(questions="fedaa78ca888a53a9f6e731b4be8aa92fc719000f3b0d79411b57adf9fa956dc",
              cells="e67100c3bf12405e29f9e75b3345600527dc2d777b09ce8c2357fbff5537852c",
              histories="bbec602c0922ee408da95602efda88b0e3bde8dabf46b0dbe5af32a460a8be2e",
              clients="6a4ba4dea5aee0bde1ea79538a193276b96d719890734237d31c9f7ad931d885")
EXTRA = (native.CELLS,native.builds.NATIVE,recent.editor.builds.LSP)


def sources():
    files = (cases.PROTOCOL,"confirmation_review.py","confirmation_cases.py","confirmation_gates.py",
             "phase43_review.py","phase43_builds.py","phase43_cases.py","phase43_audit.py",
             "integration_native.py","integration_probe.ml","integration_cases.py","test_ground.py")
    return dict(builds.hashes(HERE,files),**recent.sources())


def prepare(base):
    commits = subprocess.check_output(["git","rev-list","--reverse","7fae2a5.."+PARENT],
                                      text=True).splitlines()
    require(commits==list(HISTORY),"phase revisions")
    for revision in commits:
        subprocess.run(["git","diff","--exit-code",run.BASE,revision,"--",*run.build.INPUTS,
                        "test/evidence-v1.record","test/installed","engine","bench/database.ml",
                        "test/test_oracle.ml","test/test_differential.ml",*run.build.EXCLUDE],check=True)
    require(cases.predictions()==INPUTS,"changed seed inputs")
    work = base/"review"
    work.mkdir()
    info = {s:run.prepare(work/s,rev) for s,rev in zip(STRICT,(run.BASE,PARENT),strict=True)}
    meta = builds.finish(work,info)
    roots = [work/s for s in STRICT]
    for root in roots:
        # The release manifest omits the Phase 32 timer. The integration
        # client builds a metrics companion from that revision's source.
        name = "bench/database.ml"
        (root/name).write_bytes(run.committed(info[root.name]["commit"],name))
        native.link(root)
        builds_command = ["dune","build",*run.FLAGS,"bench/compare/native.exe","bin/tfl_lsp.exe"]
        native.builds.command(root,builds_command)
    test_ground.Selections.roots = roots
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(
        test_ground.Selections))
    require(result.testsRun==2 and not result.skipped and result.wasSuccessful(),"selection cases")
    images = {s:builds.hashes(work/s,EXTRA) for s in STRICT}
    value = dict(meta,revisions=commits,sources=sources(),extra=images,selections=result.testsRun,
                 seeds=SEEDS,predictions=INPUTS)
    verify(work,value)
    native.builds.save(base/"builds.json",value)


def verify(work,meta):
    builds.verify(work,meta)
    require(meta["sources"]==sources() and meta["extra"]==
            {s:builds.hashes(work/s,EXTRA) for s in STRICT},"changed clients")


def questions(work,meta,emit):
    # Each earlier result is checked in full before reducing it to a digest.
    def answer(spec):
        family,i,j,want = spec
        if family=="credentials":
            result = review.lazy.equal(work,review.linked(meta,builds.states.CLIENT),j,STRICT)
        else:
            result = review.compare(work,j)
        review.fresh.verify(spec,result)
        return dict(family=family,i=i,request=j,want=want,result=result)
    for spec,prior in cases.earlier():
        row = answer(spec)
        require(encode(row)==encode(prior),"changed previous question")
        emit(dict(previous=digest(row)))
    for group,spec in cases.questions():
        emit(dict(group=group,**answer(spec)))


def applications(work,meta,emit):
    pair = [work/s for s in STRICT]
    cells,histories,clients = cases.previous()
    for i,spec in enumerate(cases.clients()):
        row = recent.exercise(pair,spec)
        if i<len(clients):
            require(row["output"]==clients[i]["output"] and row["input"]==clients[i]["input"],
                    "earlier client")
        emit(row)
    def fixed(r):
        return {k:v for k,v in r.items() if k!="costs"}
    old = [*native.cases.cells(),*recent.cells()]
    for spec,saved in zip(old,cells,strict=True):
        row = native.cell(pair,*spec)
        require(encode(fixed(row))==encode(fixed(saved)),"earlier cell")
        emit(row)
    for spec in cases.cells():
        emit(native.cell(pair,*spec))
    old = [*native.cases.histories(),*recent.histories()]
    for spec,saved in zip(old,histories,strict=True):
        row = native.trace(pair,spec)
        require(encode(row)==encode(saved),"earlier history")
        emit(dict(previous=digest(row)))
    for spec in cases.histories():
        emit(native.trace(pair,spec))


MODES = dict(cumulative=review.workload,questions=questions,applications=applications)


def collect(base,mode):
    work = base/"review"
    meta = history.decode((base/"builds.json").read_bytes())
    verify(work,meta)
    start = monotonic()
    with (base/(mode+".jsonl")).open("x") as stream:
        def emit(value):
            print(encode(value),file=stream,flush=True)
            require(monotonic()-start<1800,"correctness deadline")
        try:
            emit(dict(mode=mode,builds=digest(meta),load=os.getloadavg()))
            MODES[mode](work,meta,emit)
            verify(work,meta)
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            print(encode(dict(error=str(exc)[:500],completed=False)),file=stream)
            raise


if __name__=="__main__":
    mode,folder = sys.argv[1:]
    if mode=="prepare":
        prepare(Path(folder).resolve())
    else:
        collect(Path(folder).resolve(),mode)
