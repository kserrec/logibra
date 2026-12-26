"""Step 44.3b. Locked exports and unchanged Step 44.2 controls."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import boundary as prior
import boundary_report as old
import boundary_memory
import editor_recheck
from boundary import builds, cases, peers, run, SIDES
from common import encode, require

PARENT = "f957a08e16843241c3df52a3277f6c795170d366"
WRITER = "16ff9bfb9b90e30997e4304e312ca84c9fe989a9a6cde6b29cbfd2d699849845"
SEED = int(run.digest(("logibra-utf8-44.3b-"+PARENT).encode())[:16],16)
EXTRA = {f"{k}/{n}":(k,n) for k,lengths in boundary_memory.GRID.items() for n in lengths
         if n!=prior.BATCHES[k]}
FRESH = ("valid","malformed")
SUPPLEMENT = {**EXTRA,**{n:(n,64) for n in FRESH}}
ENGINE = {k:(k,n) for k,n in prior.PEERS.items() if k.startswith("engine-")}
ENGINE.update({k:v for k,v in SUPPLEMENT.items() if v[0]=="engine-large" or k in FRESH})


def candidate(source):
    require(run.digest(source.encode())==old.ORIGINAL,"different writer input")
    anchor = "let escape_invalid_utf8 text =\n"
    text = builds.replace(source,anchor,anchor+"  if String.is_valid_utf_8 text then text else\n")
    require(run.digest(text.encode())==WRITER,"different experiment")
    return text


def sources():
    # The old writer is not linked. Include the original helpers we use.
    result = prior.sources()
    del result["boundary_writer.ml"]
    for name in ("utf8-protocol.md","utf8_trial.py","boundary_memory.py","editor_recheck.py"):
        result[name] = run.digest((HERE/name).read_bytes())
    return result


def record(raw,mode,collect):
    start = monotonic()
    with (raw/(mode+".jsonl")).open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            require(monotonic()-start<=900,"study deadline")
        try:
            emit(dict(mode=mode,sources=sources(),seed=SEED,platform=platform.platform(),
                      cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                               .splitlines() if s.startswith("model name")),
                      load=list(os.getloadavg()),python=platform.python_version(),
                      affinity=sorted(os.sched_getaffinity(0))))
            collect(emit)
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            stream.write(encode(dict(error=str(exc)))+"\n")
            raise


def prepare(work,emit):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--","lib","bin",
                    *run.build.EXCLUDE],check=True)
    work.mkdir()
    for side in SIDES:
        print("building",side,flush=True)
        root = work/side
        revision = run.BASE if side=="fixed" else PARENT
        setup = run.prepare(root,revision)
        runtime = root/builds.SOURCE
        if side=="trial":
            runtime.write_text(candidate(runtime.read_text()))
        # All three now use the same unmodified client build. Its old
        # direct-writer substitution is explicitly disabled.
        images = builds.build(root,False)
        suites = builds.suites(root,revision)
        cases.files(root)
        require(suites==old.SUITES,"different suite totals")
        row = dict(side=side,rev=revision,runtime=run.digest(runtime.read_bytes()),
                   binaries=images,suites=suites,locked=setup["locked"])
        if side!="fixed":
            controls,diff = run.check_processes([work/"fixed",root])
            require(diff is None,"compiler drift")
            row["controls"] = controls
        emit(row)
    print("process and publication checks",flush=True)
    raw,checks = prior.controls([work/side for side in SIDES])
    require(run.digest(encode(checks).encode())==old.CHECKS,"different 44.2 response")
    paused = {s:{n:peers.peer(work/s,n,raw,1,True) for n in prior.BLOCKED} for s in SIDES}
    cache = encode({k:v.decode() for k,v in raw.items()}).encode()
    (work/"replies.json").write_bytes(cache)
    emit(dict(checks=checks,paused=paused,replies=run.digest(cache)))


def verified(work,raw):
    rows = run.report.read(raw/"builds.jsonl")
    require(len(rows)==6 and rows[-1].get("completed") is True,"unfinished preparation")
    images = {}
    for side,row in zip(SIDES,rows[1:4],strict=True):
        require(row["side"]==side and all(run.digest((work/side/b).read_bytes())==row["binaries"][b]
                for b in builds.BINS),"different executable")
        images[side] = row["binaries"]
    cache = (work/"replies.json").read_bytes()
    require(run.digest(cache)==rows[4]["replies"],"different reference bytes")
    return images,{k:v.encode() for k,v in json.loads(cache).items()}


def schedule(names):
    for name in names:
        for arm,sides in (("control",("fixed","parent")),("trial",("parent","trial"))):
            for order in (0,1):
                for pair in range(9):
                    for side in (sides[::-1] if (order+pair)%2 else sides):
                        yield [name,arm,order,pair,side]


def measure(work,raw,emit):
    images,replies = verified(work,raw)
    expected = prior.expected(replies)
    emit(editor_recheck.bind())
    for key in prior.schedule():
        name,arm,order,pair,side = key
        if key[1:]==["control",0,0,"fixed"]:
            print(name,flush=True)
        n = prior.BATCHES[name]
        result = (prior.native(work/side,name,n,expected[name]) if name in prior.NATIVE
                  else peers.peer(work/side,name,replies,n))
        emit(dict(key=key,batch=n,binary=images[side][prior.binary(name)],**result))
    verified(work,raw)


if __name__=="__main__":
    mode,folder = sys.argv[1:]
    work,raw = Path(folder)/"work",Path(folder)/"raw"
    if mode=="builds":
        raw.mkdir(parents=True)
        record(raw,mode,lambda emit:prepare(work,emit))
    else:
        require(mode=="primary",mode)
        record(raw,mode,lambda emit:measure(work,raw,emit))
