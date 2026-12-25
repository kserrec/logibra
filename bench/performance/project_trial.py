"""Step 42.3. See project-protocol.md. Use a checkout with full history."""
import json
import os
from pathlib import Path
import platform
from random import Random
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project_builds as builds
from project_builds import BUILDS,CLIENT,PARENT,run
import project_cases as cases
import history_cases as histories
import history_trial as h
import history_report
import history_occurrences
import suffix_report
import replay_trial as replay
import signed_scan
import phase41_records as records
from common import encode,require


def sources():
    files = ("project-gates.md","project-protocol.md","project_cases.py","project_trial.py",
             "project_builds.py","project_probe.ml","history_occurrences.py","suffix_report.py",
             "suffix_longer.py","replay_trial.py","ground_report.py","study.py","phase41_records.py",
             "../../examples/import_roster.py","../../examples/roster.tfl",
             "../../examples/roster.csv","../../examples/roster.json")
    return {**replay.sources(),**suffix_report.trial.sources(),
            **{name:run.digest((HERE/name).read_bytes()) for name in files}}


def dig(value):
    return run.digest(encode(value).encode())


def write_files(root,j,files):
    for name,text in files.items():
        file = (root/j["path"]).parent/name
        file.parent.mkdir(exist_ok=True,parents=True)
        file.write_bytes(text.encode())


def roster_text():
    lines = []
    for label in ("roster.csv","roster.json"):
        for goal,state in (("Ada*+Member","supported-only"),("Ben*+Member","neither"),
                           ("Ben*+Reader","opposed-only"),("Ada*+(Knows±Ben*)","supported-only")):
            lines.append(label+" ±"+goal+" "+state)
        lines.append("Rule 1 used "+label+" record 1 field reads")
    return ("\n".join(lines)+"\n").encode()


def roster(work):
    # Invoke the actual example with a single selected executable on PATH.
    # The active switch is a separate observation, never assumed to be v1.
    engines = {"installed":work/"installed/bin/logibra-engine"}
    for name in BUILDS[:3]:
        engines[name] = work/name/run.ENGINE
    active = shutil.which("logibra-engine")
    if active:
        engines["active"] = Path(active)
    result = {}
    for name,engine in engines.items():
        folder = work/("bin-"+name)
        folder.mkdir()
        (folder/"logibra-engine").symlink_to(engine.resolve())
        example = work/"tag/examples/import_roster.py"
        for filename in ("import_roster.py","roster.csv","roster.json","roster.tfl"):
            require((example.parent/filename).read_bytes()==(run.ROOT/"examples"/filename).read_bytes(),
                    "different roster client inputs")
        p = subprocess.run([sys.executable,"-IB",example],cwd=work,capture_output=True,timeout=12,
                           env=dict(os.environ,PATH=str(folder)),preexec_fn=run.limits)
        match = p.stdout==roster_text() and not p.stderr and p.returncode==0
        reason = "ok" if match else "unsupported" if b'unknown cmd "embed"' in p.stderr else "failed"
        result[name] = dict(engine=run.digest(engine.read_bytes()),status=reason,
                            exit=p.returncode,output=run.digest(p.stdout))
        if not match:
            result[name]["error"] = p.stderr.decode().splitlines()[-1][:150] if p.stderr else "no diagnostic"
        require(match or name=="active",("roster",name,result[name]))
    return result


def validate_wire(j,f,want,out):
    wire = out["wire"]
    record = h.decode(wire)
    sizes = replay.describe(wire)
    require(record["request"]==cases.expected_request(j,f,want),"external request")
    if f:
        require(out["linked"]==cases.linked(f),"linked text")
        p = record["evidence"][1]["provenance"]
        actual = [p["sources"],p["premises"],[[d["site"],d["name"]] for d in p["declarations"]],
                  p["rules"],p["question"]]
        require(actual==cases.provenance(j,f),"wrong provenance")
        require([r["kind"] for r in out["refusals"]]==["resource_limit"]*4,"work cutoffs")
    else:
        require((out["source"],out["origins"])==cases.expansion(j,want)
                and out["work"][0]==abs(want) and out["snapshot"]==cases.snapshot(j),
                "batch expansion, provenance or snapshot")
    return sizes


def compilers(meta):
    return {b:meta["private"][b]["compiler"] if b in BUILDS[2:] else records.ORIGINAL for b in BUILDS}


def compare(work,meta,name,j,f,want):
    inputs = h.messages(j)
    data,traces = {},{}
    for n in BUILDS:
        root = work/n
        if f:
            write_files(root,j,f)
        observe = n.startswith("seen")
        data[n],log = run.invoke(root,[CLIENT,"observe" if observe else "check"],inputs,
                                 stderr_expected=observe)
        if observe:
            traces[n] = log.decode().split("@end\n")[0].splitlines()
    row = dict(name=name,input=dig([j,f]),raw=run.digest(data["original"]),traces=traces)
    success = type(want) is int or want in ("yes","open","no","conflict")
    pins = {}
    if f and success:
        pins = {n:cases.fingerprint(c,f) for n,c in compilers(meta).items()}
    for n in BUILDS:
        expected = data["original"]
        if pins:
            pin = pins["original"].encode()
            require(expected.count(pin)==1,"missing strict pin")
            expected = expected.replace(pin,pins[n].encode())
        require(data[n]==expected,("different client output",name,n))
    out = h.decode(data["original"])
    if not success:
        require(out["kind"]==want,("diagnostic",name,out))
        return dict(row,error_detail=out)
    require(out["state"]==cases.outcome(want),("answer",name,out["state"]))
    for n,trace in traces.items():
        require(trace==cases.trace(j,f,want,n=="seen_reuse"),("unexpected trace",name,n))
    return dict(row,pins=pins,state=out["state"],work=out["work"],snapshot=out.get("snapshot"),
                **validate_wire(j,f,want,out))


def cli(work,rows):
    # Fresh processes at the same relative paths. Reject a stale pin even
    # when the current logical request still matches the supplied record.
    def invoke(build,args,data=b"",code=0):
        return run.invoke(work/build,[run.CLI,*args],data,code=code,stderr_expected=bool(code))[0]
    outputs = []
    for name in ("shared","relocated","data","edited","moved","reordered","json"):
        j = cases.job(name)
        row = rows[name]
        for build in BUILDS[:3]:
            args = ["--expect-fingerprint",row["pins"][build],j["path"],j["goal"]]
            wire = invoke(build,["evidence","project-ask",*args])
            require(run.digest(wire)==row["wire_sha256"],"command evidence")
            checked = h.decode(invoke(build,["replay","--json","project-ask",*args],wire))
            require(checked["outcome"]==row["state"] and checked["source_id"]==row["source_id"]
                    and checked["inputs"]=="supplied" and checked["fingerprint"]==args[1],"command replay")
            if name=="shared" and build=="original":
                original = wire
            if name in ("data","edited","moved","reordered","json"):
                old = [args[0],rows["shared"]["pins"][build],*args[2:]]
                failed = invoke(build,["replay","--json","project-ask",*old],original,2)
                require(b"different_build" in failed,"stale approval")
            outputs.append([name,build,run.digest(wire)])
    return outputs


def check(work,meta,emit):
    emit(dict(roster=roster(work)))
    rows = {}
    for name,j,f,want in cases.jobs():
        try:
            row = compare(work,meta,name,j,f,want)
        except Exception as exc:
            emit(dict(failed=name,input=dig([j,f]),reason=str(exc)[:500]))
            raise
        emit(row)
        rows[name] = row
    emit(dict(cli=cli(work,rows)))


def cumulative(work):
    # Include all 8 baseline cases (two also occur in the signed grid).
    anchors = replay.anchors()
    signed = {r["case"]:r for r in run.report.read(HERE/"signed.jsonl") if "boundaries" in r}
    results = {}
    for name in signed_scan.CASES:
        data = signed_scan.payload(name)
        values = [run.invoke(work/b,[run.PROBE,"profile"],data)[0] for b in BUILDS[:2]]
        require(values[0]==values[1],"different signed reply")
        answer = h.decode(values[0])
        wire = answer["wire"]
        require(answer["result"]==signed[name]["result"] and
                run.digest(wire.encode())==signed[name]["wire_sha256"],"signed reference")
        results[name] = signed[name]["wire_sha256"]
    for kind,n in run.GRID:
        name = f"{kind}-{n}"
        values = [replay.generate(work/b,name,anchors[name]) for b in BUILDS[:2]]
        require(values[0]==values[1],"different grid result")
        results[name] = anchors[name]["wire_sha256"]
    return results


def holdout():
    rng = Random(cases.SEED)
    for seed in rng.sample(range(1000000,2000000),8):
        for case in histories.model.seeded(seed):
            yield case.name,histories.graph(case),case


def review(work,meta,emit):
    earlier = suffix_report.validate(HERE/"suffix")
    emit(dict(grid=cumulative(work),suffix=earlier["total"]))
    def compare_history(name,events,case):
        data = h.messages(events)
        a,b = (run.invoke(work/n,[h.CLIENT,"check"],data)[0] for n in BUILDS[:2])
        require(a==b,("different session output",name))
        observations = []
        for e,line in zip(events,a.splitlines(),strict=True):
            row = h.decode(line)
            observations.append(h.validate_event(e,case,row))
            steps = h.decode(row["wire"])["evidence"][1]["evidence"]["steps"]
            history_occurrences.written(e["source"],steps)
        return dict(name=name,requests=run.digest(data),answers=run.digest(a),observations=observations)
    frozen = history_report.read(HERE/"history","first")[2:-1]
    for spec,old in zip(histories.histories(),frozen,strict=True):
        row = compare_history(*spec)
        require(all(v==old[k] for k,v in row.items()),("old history",row["name"]))
        emit(row)
    for spec in holdout():
        emit(compare_history(*spec))


def schedule():
    for case,batch in cases.TIMED.items():
        for series in range(2):
            for repeat in range(9):
                for group,pair in (("control",BUILDS[:2]),("trial",BUILDS[1:3])):
                    for build in pair[::1 if (series+repeat)%2==0 else -1]:
                        yield dict(case=case,batch=batch,series=series,repeat=repeat,group=group,build=build)


def costs(work,meta,emit):
    data = {name:(h.messages(j),f,j) for name,j,f,_ in cases.jobs() if name in cases.TIMED}
    for spec in schedule():
        inputs,files,j = data[spec["case"]]
        build = spec["build"]
        root = work/build
        if files:
            for path,text in files.items():
                require(((root/j["path"]).parent/path).read_bytes()==text.encode(),"changed input")
        require(run.digest((root/CLIENT).read_bytes())==meta["clients"][build],"different client")
        output,_ = run.invoke(root,[CLIENT,"cost",str(spec["batch"])],inputs)
        emit(dict(spec,input=dig([j,files]),**h.decode(output)))


def collect(work,directory,meta,mode):
    from capacity import record
    def series(emit):
        emit(dict(meta,mode=mode,sources=sources(),seed=cases.SEED,flags=run.FLAGS,load=os.getloadavg(),
                  affinity=sorted(os.sched_getaffinity(0)),platform=platform.platform(),
                  python=sys.version,cpu=next(line.split(":",1)[1].strip() for line in
                    Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))))
        {"checks":check,"review":review,"costs":costs}[mode](work,meta,emit)
    path = directory/(mode+".jsonl")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        meta = builds.prepare(root)
        for mode in ("checks","review","costs"):
            print(mode,flush=True)
            collect(root,directory,meta,mode)
    import project_report
    print(json.dumps(project_report.validate(directory),indent=2,allow_nan=False))
