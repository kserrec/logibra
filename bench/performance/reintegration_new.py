"""Fresh Step 44.3c requests and real client transcripts, without product substitutions."""
from random import Random
from time import monotonic
from unittest.mock import patch

from reintegration import HERE, SEEDS, builds, native, run, require, encode
from integration_builds import history
from integration_cases import scale
import editor_sessions as editor
import utf8_cases as utf8

FILES = ("reintegration_new.py","editor_sessions.py","editor_recheck.py","traversal_cases.py",
         "utf8_cases.py","utf8_trial.py","boundary_cases.py","../compare/scale.py")


def sources():
    return {name:run.digest((HERE/name).read_bytes()) for name in FILES}


def cells():
    for group,seed in SEEDS.items():
        rng = Random(seed)
        for i in range(3):
            for kind in rng.sample(scale.SERIES,len(scale.SERIES)):
                size = rng.randrange(3,7)
                if kind=="bound":
                    size = (33 if group=="mixed" else 43)+i
                data = scale.fixture(kind,size)
                if "source" in data:
                    data["source"] = f"-- 44.3c {group} {i} {kind} 🦉\n"+data["source"]
                elif kind=="width":
                    data = history.decode(encode(data).replace("+C",f"+New{group}{i}C"))
                yield group,kind,size,data


def histories():
    for group,seed in SEEDS.items():
        for index in Random(seed).sample(range(3000000,4000000),8):
            for case in history.cases.model.seeded(index):
                yield group,case.name,history.cases.graph(case),case


def clients():
    # Replay the previous inputs, then vary the generated text only.
    for name,seed in (("previous",None),*SEEDS.items()):
        with patch.object(editor.study,"SEED",seed if seed is not None else editor.study.SEED):
            frames,replies,_ = editor.transcript()
        yield name,"server",frames,replies
        with patch.object(utf8.trial,"SEED",seed if seed is not None else utf8.trial.SEED):
            valid,bad = utf8.fresh().values()
            follow = tuple(x+b"\n" for x in (utf8.cases.wire(utf8.cases.TINY),utf8.cases.TINY_WIRE))
            request,answer = (b"".join(parts) for parts in zip(valid,bad,follow,strict=True))
        yield name,"engine",request,answer


def validate(group,tool,request,expected,output):
    if tool=="server":
        editor.validate(output,expected)
        if group=="previous":
            previous = run.report.read(HERE/"editor-recheck/sessions.jsonl")[1]
            require(request and run.digest(request)==previous["request"] and
                    output==previous["responses"].encode(),"different editor transcript")
    else:
        require(tool=="engine" and output==expected,"engine bytes")


def exercise(pair,spec):
    group,tool,request,expected = spec
    program = editor.builds.LSP if tool=="server" else run.ENGINE
    outputs = []
    costs = {}
    for root in pair:
        start = monotonic()
        output,usage = run.invoke(root,["/usr/bin/time","-f","%M %U %S",program],
                                  request,stderr_expected=True)
        wall = (monotonic()-start)*1000
        peak,user,system = usage.split()
        validate(group,tool,request,expected,output)
        outputs.append(output)
        costs[root.name] = dict(wall_ms=wall,user_s=float(user),system_s=float(system),
                                peak_kib=int(peak),wire=run.digest(output))
    require(outputs[0]==outputs[1],"different client output")
    return dict(group=group,tool=tool,input=run.digest(request),output=outputs[0].decode(),costs=costs)


def images(pair):
    return {root.name:{b:run.digest((root/b).read_bytes())
                       for b in (editor.builds.LSP,run.ENGINE,native.CELLS,history.CLIENT)}
            for root in pair}


def collect(work,out):
    start = monotonic()
    pair = builds.roots(work,out)
    for root in pair:
        builds.command(root,["dune","build",*run.FLAGS,"bin/tfl_lsp.exe"])
    prior = run.report.read(out/"native.jsonl")[0]["clients"]
    programs = images(pair)
    for side,v in programs.items():
        require(v[native.CELLS]==prior[side][native.CELLS],"different native client")
    with (out/"fresh.jsonl").open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            require(monotonic()-start<900,"fresh deadline")
        try:
            emit(dict(seeds=SEEDS,programs=programs,sources=sources()))
            print("server and engine",flush=True)
            for spec in clients():
                emit(exercise(pair,spec))
            print("fresh cells",flush=True)
            for spec in cells():
                emit(native.cell(pair,*spec))
            print("fresh histories",flush=True)
            for spec in histories():
                emit(native.trace(pair,spec))
            builds.roots(work,out)
            require(programs==images(pair),"changed clients")
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            stream.write(encode(dict(error=str(exc)))+"\n")
            raise
