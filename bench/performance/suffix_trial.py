"""Step 42.2. Private session cache trial, built only in release exports."""
import json
import os
from pathlib import Path
import platform
from random import Random
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
import history_cases as cases
import history_trial as h
import history_report as prior
from bindings import replace
from common import require

PARENT = "2201bc0acb6feb04df990a67fdd97d3fdd0cb031"
BUILDS = ("original","reviewed","selective","collide")
TIMER = "_build/default/sweeps/client.exe"
SUITES = ("test_session_history","test_session_integrity")
CASES = {"withdraw":2,"remove":1,"duplicate":1}


def sources():
    names = ("suffix-protocol.md","suffix_trial.py","suffix_probe.ml","history_report.py",
             "history_reverse.py","phase41_records.py","report.py","history/first.jsonl")
    return dict(h.sources(),**{n:run.digest((HERE/n).read_bytes()) for n in names})


def prototype(source,weak=False,trace=False):
    start = source.index("          (* A mismatch")
    end = source.index("          let before",start)
    source = source[:start]+source[end:]
    guard = """List.equal (fun (_, (a:Support.application)) (_, (b:Support.application)) ->
                    a.assignment = b.assignment) saved.outputs outputs"""
    if weak:
        guard = "List.length saved.outputs = List.length outputs"
    finish = "          {reads = !reads; outputs; cost=before-budget.remaining}"
    source = replace(source,finish,"""          (* The next pass skips precisely the assignments fired so far.
             Reuse only after restoring that invariant, then check its reads. *)
          pending.(i) <- (match pending.(i) with
            | saved :: rest when saved.cost <= before &&
                """+guard+""" -> rest
            | _ -> []);
"""+finish)
    if trace:
        source = replace(source,"pending.(i) <- rest;","prerr_char 'H'; pending.(i) <- rest;")
        source = replace(source,"let outputs = run","prerr_char 'M'; let outputs = run")
    return source


def collide(source):
    marker = "let fire budget"
    source = replace(source,marker,"""module Fired = Hashtbl.Make(struct
  type t = int * int
  let equal (a:t) b = a = b
  let hash _ = 0
end)

"""+marker)
    for op in ("mem fired","create 32","add fired"):
        source = replace(source,"Hashtbl."+op,"Fired."+op)
    return source


def swap():
    # Both first rounds fire once per rule and then derive Reader(b).
    # The old second pass read Reader(b), the new one must read Reader(a).
    rules = [dict(body=["±?x+Reader"],head="±?x+Release"),
             dict(body=["±?x+Maker"],head="±?x+Reader")]
    def event(x):
        fact = "±"+x+"*+Reader"
        source = "\n".join(["@object a*","@object b*","@term Reader","@term Maker",
                            "@term Release",fact,"±b*+Maker"])
        return dict(client=0,source=source,goals=["±a*+Release","±a*−Release"],
                    rules=rules,kind="open" if x=="a" else "swap",mask=0,
                    edit=None if x=="a" else cases.change(6,fact))
    return [event("a"),event("b")]


def link(root,timing):
    h.link(root)
    targets = []
    if timing:
        folder = root/"sweeps"
        folder.mkdir(exist_ok=True)
        client = (root/"history/client.ml").read_text()
        prefix = client[:client.index("let () =\n  let input")]
        (folder/"client.ml").write_text(prefix+(HERE/"suffix_probe.ml").read_text())
        (folder/"dune").write_bytes((root/"history/dune").read_bytes())
        targets.append("sweeps/client.exe")
    if root.name in BUILDS[2:]:
        for suite in SUITES:
            folder = root/suite
            folder.mkdir(exist_ok=True)
            for name in ("harness.ml",suite+".ml"):
                (folder/name).write_bytes(run.committed(PARENT,"test/"+name))
            (folder/"dune").write_text(f"(executable (name {suite}) (libraries tfl qcheck-core))\n")
            targets.append(f"{suite}/{suite}.exe")
    subprocess.run(["dune","build",*run.FLAGS,*targets],cwd=root,check=True,timeout=600)
    return {path:run.digest((root/path).read_bytes())
            for path in [h.CLIENT,*("_build/default/"+t for t in targets)]}


def finish(work,builds):
    # Negative control in the temporary selective tree, before rebuilding
    # from the exact parent source with the real guard.
    path = work/"selective/lib/tfl/session_rules.ml"
    source = run.committed(PARENT,"lib/tfl/session_rules.ml").decode()
    path.write_text(prototype(source,weak=True))
    h.link(work/"selective")
    out,err = run.invoke(work/"selective",[h.CLIENT,"check"],h.messages(swap()),code=2,
                         stderr_expected=True)
    require(len(out.splitlines())==1 and b'Failure("fresh or compiled drift")' in err,
            ("count-only guard must disagree on second event",err[:300]))
    path.write_text(prototype(source))
    lib = work/"collide/lib/tfl"
    (lib/path.name).write_text(prototype(source,trace=True))
    support = "lib/tfl/support.ml"
    (work/"collide"/support).write_text(collide(run.committed(PARENT,support).decode()))
    clients = {}
    for name in BUILDS:
        root = work/name
        clients[name] = link(root,name!="collide")
        build = builds[name]
        build["instrumented"] = name=="collide"
        for filename,old in build["executables"].items():
            digest = run.digest((root/filename).read_bytes())
            require(name in BUILDS[2:] or old==digest,"changed reference executable")
            build["executables"][filename] = digest
    strict,diff = run.check_processes([work/"original",work/"reviewed"])
    private = {}
    for name in BUILDS[2:]:
        controls,private[name] = run.check_processes([work/"original",work/name],True)
        require(controls==strict and diff is None,"reference controls")
    return dict(clients=clients,builds=builds,strict=strict,private=private,
                weak="fresh or compiled drift")


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    return finish(work,builds)


def check(work,name,events):
    data = h.messages(events)
    outputs = [run.invoke(work/b,[h.CLIENT,"check"],data)[0] for b in BUILDS[:3]]
    trace,log = run.invoke(work/"collide",[h.CLIENT,"trace"],data,stderr_expected=True)
    require(all(o==trace for o in outputs),("different answers",name))
    marks = re.findall(rb"\[([HM]+)\|(H+)\]",log)
    require(len(marks)==len(events)==log.count(b"[") and
            all(len(a)==len(b) for a,b in marks),"missing trace or failed repeat")
    payload = bytearray()
    for event,line in zip(events,outputs[0].splitlines(),strict=True):
        answer = h.decode(line)
        payload.extend(h.messages(dict(event,wire=answer["wire"],snapshot=answer["snapshot"])))
    require(run.invoke(work/"selective",[h.CLIENT,"cross"],bytes(payload))[0]==b"ok\n","replay")
    return dict(name=name,requests=run.digest(data),answers=run.digest(trace),
                hits=[a.decode() for a,b in marks])


def reference():
    return prior.read(HERE/"history","first")[2:-1]


def correctness(work,emit):
    for name in BUILDS:
        data = h.messages(cases.target("dispute")[0])
        out,_ = run.invoke(work/name,[h.CLIENT,"cancel"],data,stderr_expected=name=="collide")
        require(out==b"cancelled and recovered\n","cancellation")
    checks = {}
    for name in BUILDS[2:]:
        checks[name] = {}
        for suite in SUITES:
            command = [f"_build/default/{suite}/{suite}.exe"]
            out,_ = run.invoke(work/name,command,stderr_expected=name=="collide")
            checks[name][suite] = out.decode().splitlines()
    emit(dict(cancelled=list(BUILDS),recovered=True,suites=checks))
    emit(check(work,"swap",swap()))
    for (name,events,_),expected in zip(cases.histories(),reference(),strict=True):
        try:
            row = check(work,name,events)
            require(all(row[k]==expected[k] for k in ("name","requests","answers")),"42.1 drift")
            emit(row)
        except Exception as exc:
            emit(dict(failed=name,input=run.digest(h.messages(events)),reason=str(exc)[:500]))
            raise
        if name in ("pay-0","pay-63","pay-127","pay-191","pay-255","irrelevant-40038"):
            print(name,flush=True)


def batches():
    # Retain the two exact history coordinates so the reader can recover
    # the original paid work and evidence size for each individual edit.
    result = {case:[] for case in CASES}
    rng = Random(42002)
    masks = rng.sample(range(1,256),16)
    for mask in masks:
        target = mask ^ rng.choice([1<<i for i in range(8) if mask & (1<<i)])
        events = cases.payments(mask)
        for client in (0,1):
            indices = [i for i,e in enumerate(events) if e["client"]==client]
            j = next(k for k,i in enumerate(indices) if events[i]["kind"]=="withdraw"
                     and events[i]["mask"]==target)
            for k in (j,j+1):
                a,b = indices[k-1:k+1]
                result["withdraw"].append((f"pay-{mask}",a,b,events[a],events[b]))
    for seed in range(40031,40039,2):
        for case in cases.model.seeded(seed):
            events = cases.graph(case)
            for key,i in (("remove",2),("duplicate",4)):
                for j in (i,i+1):
                    result[key].append((case.name,j-1,j,events[j-1],events[j]))
    return result


def inputs(batch):
    require(all(a["rules"]==b["rules"] and a["source"]!=b["source"] and b["edit"]
                for _,_,_,a,b in batch),"not a single edit")
    return h.messages([[a,b] for _,_,_,a,b in batch])


def schedule():
    for case,batch in CASES.items():
        for series in range(2):
            for repeat in range(9):
                for group,pair in (("control",BUILDS[:2]),("trial",BUILDS[1:3])):
                    for build in pair[::1 if (series+repeat)%2==0 else -1]:
                        yield dict(case=case,batch=batch,series=series,repeat=repeat,group=group,build=build)


def costs(work,emit):
    data = {case:inputs(batch) for case,batch in batches().items()}
    for spec in schedule():
        message = data[spec["case"]]
        raw,_ = run.invoke(work/spec["build"],[TIMER,str(spec["batch"])],message)
        emit(dict(spec,requests=run.digest(message),**h.decode(raw)))
    data = b"".join(map(h.messages,cases.long_run()))
    for i in range(3):
        for build in BUILDS[1:3][::1 if i%2==0 else -1]:
            output,_ = run.invoke(work/build,[h.CLIENT,"heap"],data)
            emit(dict(build=build,repeat=i,requests=run.digest(data),
                      heap=[h.decode(line) for line in output.splitlines()]))


def collect(work,directory,meta,mode):
    from capacity import record
    def series(emit):
        emit(dict(meta,mode=mode,sources=sources(),flags=run.FLAGS,load=os.getloadavg(),
                  affinity=sorted(os.sched_getaffinity(0)),platform=platform.platform(),
                  python=sys.version,cpu=next(line.split(":",1)[1].strip() for line in
                    Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))))
        {"checks":correctness,"costs":costs}[mode](work,emit)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        meta = prepare(work)
        for mode in ("checks","costs"):
            collect(work,directory,meta,mode)
    import suffix_report
    print(json.dumps(suffix_report.validate(directory),indent=2,allow_nan=False))
