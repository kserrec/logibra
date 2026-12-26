"""Step 44.4. Measure four independently built probes through one launch path."""
from pathlib import Path
import os
import platform
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import editor_recheck
from confirmation_gates import PARENT, require, run
from common import encode

REVISIONS = {"A":run.BASE,"B":run.BASE,"C":PARENT,"D":PARENT}
ORDERS = ("forward","reverse")


def sources():
    return {name:run.digest((HERE/name).read_bytes()) for name in
            ("confirmation-protocol.md","confirmation_profile.py","run.py","report.py","probe.ml",
             "identity.py","editor_recheck.py","../compare/scale.py","../compare/common.py")}


def prepare(base):
    work = base/"profile"
    work.mkdir()
    builds = {}
    images = {}
    for side,rev in REVISIONS.items():
        root = work/side
        builds[side] = run.prepare(root,rev)
        target = root/"sample"
        subprocess.run(["strip","--strip-debug","--remove-section=.note.gnu.build-id",
                        "-o",target,root/run.PROBE],check=True,timeout=600)
        images[side] = run.digest(target.read_bytes())
    require(len(set(images.values()))==1,"different stripped probes")
    controls = {}
    for side in ("B","C","D"):
        controls[side],diff = run.check_processes([work/"A",work/side])
        require(diff is None,"compiler drift")
    entry = dict(sources=sources(),builds=builds,images=images,controls=controls,flags=run.FLAGS,
                 platform=platform.platform(),affinity=sorted(os.sched_getaffinity(0)),
                 cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                          .splitlines() if s.startswith("model name")),python=platform.python_version())
    (work/"slot"/run.PROBE).parent.mkdir(parents=True)
    with (base/"profile.json").open("x") as out:
        print(encode(entry),file=out)


def launches(order):
    for i in range(9):
        offset = i%4
        names = "ABCD"[offset:]+"ABCD"[:offset]
        for side in names if order=="forward" else reversed(names):
            yield i,side


def payload(kind,n):
    batch = {2:32,4:4}.get(n,1)
    return batch,(encode(dict(run.fixture(kind,n),batch=batch))+"\n").encode()


def collect(base,order):
    work = base/"profile"
    root = work/"slot"
    require(order in ORDERS,order)
    metadata = (base/"profile.json").read_bytes()
    info = run.json.loads(metadata)
    require(info["sources"]==sources(),"different measurement inputs")
    scale = run.json.loads(run.committed(run.BASE,"bench/compare/results/scale.json"))
    recorded = {(v["series"],v["n"]):v["samples"][0] for v in scale["series"] if v["tool"]=="Logibra"}
    expected = {r["case"]:r for r in run.report.baseline() if "wire_sha256" in r}
    with (base/(order+".jsonl")).open("x") as out:
        start = monotonic()
        def emit(row):
            print(encode(row),file=out,flush=True)
            require(monotonic()-start<900,"measurement order deadline")
        try:
            emit(dict(order=order,builds=run.digest(metadata),load=os.getloadavg(),**editor_recheck.bind()))
            for kind,n in run.GRID:
                case = f"{kind}-{n}"
                batch,data = payload(kind,n)
                print(order,case,flush=True)
                previous = None
                for pair,side in launches(order):
                    image = (work/side/"sample").read_bytes()
                    binary = run.digest(image)
                    require(binary==info["images"][side],"changed stripped image")
                    exe = root/run.PROBE
                    exe.write_bytes(image)
                    exe.chmod(0o755)
                    sample,elapsed,invariant,previous = run.observation(
                        root,data,kind,n,recorded[kind,n],previous)
                    answer = dict(case=case,batch=batch,input_sha256=run.digest(data),**invariant)
                    require(answer==expected[case],"different baseline outcome")
                    other = "A" if side=="D" else "D"
                    if sample["wire"]:
                        original = info["builds"][other]["executables"][run.PROBE]
                        require(run.digest((work/other/run.PROBE).read_bytes())==original,"replay image")
                        run.invoke(work/other,[run.PROBE,"cross"],data+sample["wire"].encode()+b"\n")
                    emit(dict(case=case,pair=pair,side=side,binary=binary,process_ms=elapsed,
                              answer=answer,cross=other if sample["wire"] else None,
                              **{k:sample[k] for k in ("stages","peak_kib","live_words")}))
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            emit_error = dict(completed=False,error=str(exc)[:500])
            print(encode(emit_error),file=out)
            raise


if __name__=="__main__":
    mode,folder = sys.argv[1:]
    if mode=="prepare":
        prepare(Path(folder).resolve())
    else:
        collect(Path(folder).resolve(),mode)
