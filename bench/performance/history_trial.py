"""Term Logibra Step 42.1. Run under the release switch in a checkout with history."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
import report
import history_cases as cases
from bindings import replace
from common import encode,require

PARENT = "6a69eaa8d5aa5c0b9e3dc0c2c10ce0610febe963"
BUILDS = ("original","reviewed","observed")
CLIENT = "_build/default/history/client.exe"
FILES = ("history-protocol.md","history_probe.ml","history_cases.py","history_trial.py",
         "probe.ml","rule_probe.ml","rule_model.py","run.py","identity.py","bindings.py",
         "capacity.py","../compare/payment.py","../compare/payment_check.py",
         "../compare/dispute.py","../compare/common.py","../../release/build.py")


def sources():
    return {name:run.digest((HERE/name).read_bytes()) for name in FILES}


def instrument(root):
    # In this private copy only, log actual branches between the client's
    # markers. No new public interface or changes to prices.
    lib = root/"lib/tfl"
    def edit(name,changes):
        path = lib/name
        source = path.read_text()
        for old,new in changes:
            source = replace(source,old,new)
        path.write_text(source)
    edit("session.ml",[
        ("restore (runtime s) base","prerr_char '+'; restore (runtime s) base"),
        ("let db = Support.index","prerr_char '-'; let db = Support.index")])
    edit("session_rules.ml",[
        ("  let evaluate (rule:rule)", "  let discarded = Array.make (Array.length history) false in\n  let evaluate (rule:rule)"),
        ("pending.(i) <- rest;", "prerr_char 'H'; pending.(i) <- rest;"),
        ("pending.(i) <- [];", """let why = match previous with
            | None -> 'C'
            | Some t when t.domain<>domain -> 'D'
            | Some _ when i>=Array.length old || fst old.(i)<>fst history.(i) -> 'Q'
            | Some _ when discarded.(i) -> 'S'
            | Some _ when pending.(i)=[] -> 'N'
            | Some _ -> discarded.(i)<-true; 'R' in
          prerr_char why;
          pending.(i) <- [];""")])


def link(root):
    folder = root/"history"
    folder.mkdir(exist_ok=True)
    prefix = (HERE/"rule_probe.ml").read_text().split("let row (")[0]
    prefix = replace(prefix,'Class _ -> failwith "class"','Class s -> s')
    probe = (HERE/"probe.ml").read_text()
    def part(first,last):
        return probe[probe.index(first):probe.index(last)]
    source = prefix+part("let bench n","let record req")+part("let peak ()","let sample j")
    (folder/"client.ml").write_text(source+(HERE/"history_probe.ml").read_text())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"history/client.exe","probe/probe.exe",
                    "bin/tfl_command.exe","bin/tfl_cli.exe"],cwd=root,check=True,timeout=600)


def finish(work,builds):
    for name in BUILDS:
        root = work/name
        link(root)
        info = builds[name]
        info["instrumented"] = name=="observed"
        for path,old in info["executables"].items():
            image = run.digest((root/path).read_bytes())
            require(name=="observed" or image==old,"changed release executable")
            info["executables"][path] = image
    strict,diff = run.check_processes([work/"original",work/"reviewed"])
    controls,private = run.check_processes([work/"original",work/"observed"],True)
    require(strict==controls and diff is None,"compatibility controls")
    return dict(builds=list(builds.values()),strict=strict,private=private,
                clients={n:run.digest((work/n/CLIENT).read_bytes()) for n in BUILDS})


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    instrument(work/"observed")
    return finish(work,builds)


def messages(data):
    return (encode(data)+"\n").encode()


def decode(raw):
    return json.loads(raw,object_pairs_hook=report.unique)

def validate_event(event,case,row):
    state = cases.inspect(event,case,row)
    wire = row["wire"]
    saved = decode(wire)
    def point(pos):
        return [pos["codepoint_offset"],pos["line"],pos["column"]]
    declarations = saved["evidence"][1]["evidence"]["declarations"]
    spans = [[i,d["text"],point(d["span"]["start_pos"]),point(d["span"]["end_pos"])]
             for i,d in enumerate(declarations,1)]
    require(encode(spans)==encode(cases.locations(event["source"],True)),"declaration locations")
    req = ["Support",dict(source=event["source"],rules=event["rules"],goal=event["goals"][0])]
    require(saved["request"]==req and encode(saved)==wire and saved["source_id"]==
            "sha256:"+run.digest(b"logibra-evidence-1\0"+encode(req).encode()),"request or evidence bytes")
    return [state,row["work"],row["ask"],row["opposite"],len(wire.encode())]


def observe(work,name,events,case):
    data = messages(events)
    reference,_ = run.invoke(work/"original",[CLIENT,"check"],data)
    other,_ = run.invoke(work/"reviewed",[CLIENT,"check"],data)
    trace,log = run.invoke(work/"observed",[CLIENT,"trace"],data,stderr_expected=True)
    require(reference==other==trace,("cross-build bytes",name))
    marks = re.findall(rb"\[([+-][HCDQSRN]+)\|(\+H+)\]",log)
    require(len(marks)==len(events)==log.count(b"["),"missing cache observations")
    require(all(len(a)==len(b) for a,b in marks),"non-repeating closure")
    rows = [decode(line) for line in reference.splitlines()]
    observations = []
    for i,(event,row) in enumerate(zip(events,rows,strict=True)):
        try:
            observations.append(validate_event(event,case,row))
        except Exception as e:
            raise ValueError((name,i,event["kind"],str(e))) from e
    # Send original bytes and independent request to a new parent process.
    payload = b"".join(messages(dict(e,wire=r["wire"],snapshot=r["snapshot"]))
                       for e,r in zip(events,rows,strict=True))
    require(run.invoke(work/"reviewed",[CLIENT,"cross"],payload)[0]==b"ok\n","cross replay")
    return dict(name=name,requests=run.digest(data),answers=run.digest(reference),
                traces=[a.decode() for a,b in marks],observations=observations)


def correctness(work,emit):
    for build in BUILDS[:2]:
        raw,_ = run.invoke(work/build,[CLIENT,"cancel"],messages(cases.target("dispute")[0]))
        require(raw==b"cancelled and recovered\n","cancellation")
    emit(dict(cancelled=list(BUILDS[:2]),recovered=True))
    for name,events,case in cases.histories():
        try:
            emit(observe(work,name,events,case))
        except Exception as e:
            emit(dict(failed=name,input=run.digest(messages(events)),reason=str(e)[:500]))
            raise
        if name in ("pay-0","pay-63","pay-127","pay-191","pay-255","irrelevant-40038"):
            print(name,flush=True)


def schedule():
    for name in cases.TARGETS:
        for i in range(9):
            for build in BUILDS[:2][::1 if i%2==0 else -1]:
                yield dict(target=name,build=build,repeat=i,batch=16 if name=="dispute" else 4)


def costs(work,emit):
    for spec in schedule():
        events = cases.target(spec["target"])
        raw,_ = run.invoke(work/spec["build"],[CLIENT,"cost",str(spec["batch"])],messages(events))
        emit(dict(spec,requests=run.digest(messages(events)),**decode(raw)))
    data = b"".join(map(messages,cases.long_run()))
    for i in range(3):
        for build in BUILDS[:2][::1 if i%2==0 else -1]:
            output,_ = run.invoke(work/build,[CLIENT,"heap"],data)
            emit(dict(build=build,repeat=i,requests=run.digest(data),
                      heap=[decode(line) for line in output.splitlines()]))


def collect(work,directory,meta,mode):
    from capacity import record
    def series(emit):
        emit(dict(meta,mode=mode,sources=sources(),flags=run.FLAGS,load=os.getloadavg(),
                  affinity=sorted(os.sched_getaffinity(0)),platform=platform.platform(),
                  python=sys.version,cpu=next(line.split(":",1)[1].strip() for line in
                    Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))))
        (costs if mode=="costs" else correctness)(work,emit)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


def measure(work,directory,meta):
    for mode in ("first","second","costs"):
        collect(work,directory,meta,mode)
        if mode=="second":
            require(report.read(directory/"first.jsonl")[1:-1]==report.read(directory/"second.jsonl")[1:-1],
                    "non-repeatable results")


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        measure(root,directory,prepare(root))
    import history_report
    print(json.dumps(history_report.validate(directory),indent=2))
