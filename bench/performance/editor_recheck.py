"""Step 44.3a. Fresh locked builds and larger batches of the original editor calls."""
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
from time import monotonic, sleep
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import traversal as original
import traversal_report as old
from traversal import builds, cases, run
from common import encode, require

PARENT = "4a5256b7135c4fbb9adbb989eb472be272f27402"
SIDES = ("fixed","parent","trial")
SEED = int(run.digest(("logibra-editor-recheck-"+PARENT).encode())[:16],16)
FACTORS = {"tiny":8,"unicode":8,"1023":2,"1024":2,"1025":2,"edits":4,"errors":4,
           "invalid":8,"format":8,"over":4,"complete":4,"stable":64}


def mixed(rng,n):
    return "".join(rng.choice("abCé\u0301😀") for _ in range(n))


def fixtures():
    data = {k:dict(v,batch=v["batch"]*FACTORS.get(k,1)) for k,v in cases.fixtures().items()}
    rng = random.Random(SEED)
    small = "--"+mixed(rng,256)+"\n+A+B"
    large = "@term A\r\n--"+mixed(rng,4096)+'\r\n+"😀"+A'
    require(len(small.encode()) < 1024 <= len(large.encode()), "fresh lengths")
    data["fresh-small"] = dict(texts=[small],action="hover",line=1,character=1,batch=4096)
    data["fresh-long"] = dict(texts=[large],action="definition",line=2,character=6,batch=512)
    return data


def maps():
    # Build the reference through Python's UTF-16 codec. Index the start
    # and interior of every scalar, including each side of a CRLF pair.
    for seed in ("44301a",SEED):
        rng = random.Random(seed)
        for n in (127,128,129,1023):
            text = mixed(rng,n)+"\r\n"+mixed(rng,129)+"\r😀\n"
            positions, queries, cursors = [], [], []
            offset = 0
            for row,line in enumerate(text.splitlines(keepends=True)+[""]):
                content = line.rstrip("\r\n")
                def units(s):
                    return len(s.encode("utf-16-le"))//2
                indices = {units(content[:j]):offset+j for j in range(len(content)+1)}
                positions.extend(cases.point(row,c) for c in indices)
                if line.endswith("\r\n"):
                    positions.append(positions[-1])
                for col in range(-1,units(content)+3):
                    queries.append(cases.point(row,col))
                    cursors.append(indices.get(min(col,units(content))))
                offset += len(line)
            yield dict(text=text,cursors=queries), [positions+[positions[-1]],cursors]


def checks(work):
    previous = run.report.read(HERE/"traversal/samples.jsonl")[1]
    require(run.digest(encode(previous["checks"]).encode()) == old.CHECKS,"44.1 checks")
    transport = original.compare(work,SIDES,*cases.transcript())
    require(transport == previous["transport"], "historical transcript")
    predictions = []
    for data,want in maps():
        raws = [original.call(work/s,"map",data) for s in SIDES]
        require(all(x==raws[0] for x in raws) and json.loads(raws[0])==want, "fresh map")
        predictions.append(map_record(data,want))
    answers = {}
    for name,case in fixtures().items():
        outputs = [original.call(work/s,"check",case) for s in SIDES]
        require(all(x==outputs[0] for x in outputs),"different checked answer")
        answer = json.loads(outputs[0])["answer"]
        cases.validate("astral" if name=="fresh-long" else name,case,answer)
        if name in previous["checks"]:
            require(encode(answer)==encode(previous["checks"][name]["answer"]),name)
        answers[name] = dict(request=run.digest(encode(case).encode()),answer=answer)
    return dict(transport=transport,maps=predictions,checks=answers)


def map_record(data,want):
    return dict(request=run.digest(encode(data).encode()),answer=run.digest(encode(want).encode()),
                positions=len(want[0]),cursors=len(want[1]))


def prepare(work,emit):
    work.mkdir()
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--","lib","bin",
                    *run.build.EXCLUDE],check=True)
    # Use the archived builder verbatim with only its parent revision changed.
    with patch.object(builds,"PARENT",PARENT):
        for side in SIDES:
            print("building",side,flush=True)
            meta = original.prepare(work,side,False)
            require(meta["editor"]==old.EDITORS[side],"44.1 editor")
            if side!="fixed":
                controls,diff = run.check_processes([work/"fixed",work/side])
                require(diff is None,"compiler identity")
                meta.update(controls=controls)
            emit(dict(side=side,**meta))
    print("correctness",flush=True)
    emit(checks(work))


def ticks():
    return {int(s[0][3:]):[int(v) for v in s[1:9]]
            for row in Path("/proc/stat").read_text().splitlines()
            if (s:=row.split())[0].startswith("cpu") and s[0][3:].isdecimal()}


def select_cpu(samples,cpus):
    def idle(cpu):
        a,b = (sample[str(cpu)] for sample in samples)
        return (b[3]-a[3])/(sum(b)-sum(a))
    return max(sorted(cpus),key=idle)


def bind():
    cpus = sorted(os.sched_getaffinity(0))
    first = ticks()
    sleep(3)
    second = ticks()
    samples = [{str(i):t[i] for i in cpus} for t in (first,second)]
    selected = select_cpu(samples,cpus)
    os.sched_setaffinity(0,{selected})
    return dict(allowed=cpus,ticks=samples,selected=selected)


def record(path,mode,collect):
    with path.open("x") as out:
        start = monotonic()
        def emit(row):
            out.write(encode(row)+"\n")
            out.flush()
            require(monotonic()-start<=900,"study time")
        try:
            emit(dict(mode=mode,protocol=run.digest((HERE/"editor-recheck-protocol.md").read_bytes()),
                      sources=original.sources(),seed=SEED,load=list(os.getloadavg()),
                      cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                               .splitlines() if s.startswith("model name")),
                      platform=platform.platform(),python=platform.python_version(),
                      affinity=sorted(os.sched_getaffinity(0))))
            collect(emit)
            emit(run.completion(monotonic()-start))
        except Exception as error:
            out.write(encode(dict(error=str(error)))+"\n")
            raise


def inspect(work,raw):
    rows = run.report.read(raw/"builds.jsonl")
    require(len(rows)==6 and rows[-1].get("completed") is True, "preparation")
    for side,meta in zip(SIDES,rows[1:4]):
        require(meta["side"]==side and meta["editor"]==old.EDITORS[side] and all(
            run.digest((work/side/b).read_bytes())==meta["binaries"][b] for b in original.BINS),
            "different executable")
    return {row["side"]:row["binaries"] for row in rows[1:4]},rows[4]["checks"]


def measure(work,raw,emit):
    images,answers = inspect(work,raw)
    inputs = fixtures()
    emit(bind())
    for key in original.schedule(inputs,0):
        name,_,arm,order,pair,side = key
        if arm=="control" and order==pair==0 and side=="fixed":
            print(name,flush=True)
        case = inputs[name]
        before = monotonic()
        result = json.loads(original.call(work/side,"cost",case))
        elapsed = 1000*(monotonic()-before)
        require(encode(result.pop("answer"))==encode(answers[name]["answer"]),key)
        emit(dict(key=key,batch=case["batch"],binary=images[side][builds.CLIENT],
                  process_ms=elapsed,**result))
    inspect(work,raw)


if __name__ == "__main__":
    mode,folder = sys.argv[1:]
    work,raw = Path(folder)/"work",Path(folder)/"raw"
    if mode=="builds":
        raw.mkdir(parents=True)
        record(raw/"builds.jsonl",mode,lambda emit:prepare(work,emit))
    else:
        require(mode=="calls","expected builds or calls")
        record(raw/"calls.jsonl",mode,lambda emit:measure(work,raw,emit))
