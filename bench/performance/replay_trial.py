"""Term Logibra Step 41.4. See replay-protocol.md before measuring."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import run
import signed_scan as scan
from bindings import replace
from common import encode, require

PARENT = "73b6fcbd594b5250a8f4a2aae27e23c5a9589e50"
CLIENT = "_build/default/replay/client.exe"
ORDINARY = ("original","reviewed")
BUILDS = (*ORDINARY,"stagecpu","counting")
GRID = {f"{k}-{n}":(k,n) for k,n in [*run.GRID, *(("conflict",n) for n in (64,128,256))]}
FROZEN = ("evidence-v1.record","evidence-v1.records")
EDITS = ("evidence_fixtures.ml","test_evidence.ml")
SOURCES = ("replay-protocol.md","replay_trial.py","replay_meter.ml","replay_probe.ml",
           "probe.ml","run.py","report.py","identity.py","bindings.py","capacity.py","signed_scan.py",
           "baseline.jsonl","signed.jsonl","../compare/common.py","../compare/scale.py",
           "../../release/build.py", *("../../test/"+f for f in (*FROZEN,*EDITS)))


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in SOURCES}


def instrument(root, counting):
    lib = root/"lib/tfl"
    shutil.copyfile(HERE/"replay_meter.ml",lib/"replay_meter.ml")

    def edit(file, *changes):
        path = lib/file
        text = path.read_text()
        for original, replacement in changes:
            text = replace(text,original,replacement)
        path.write_text(text)

    edit("dune",("(:inputs","(:inputs replay_meter.ml"))
    stages = {
        "verify":"Evidence_check.check ~max_work request evidence",
        "read_request":"C.read_Evidence_data_request s",
        "read_proof":"C.read_Evidence_data_evidence s",
        "expected_write":"C.write_Evidence_data_request (J.output J.maximum ignore) q",
        "expected_equal":"q<>request",
        "hash":"finish_id (H.feed_string (start_id ()) ~off ~len:(s.pos-off) text)",
        "copy":"Buffer.contents b"}
    writers = [("write_request","C.write_Evidence_data_request s "+v) for v in ("request","t.request")]
    writers.extend(("write_proof","C.write_Evidence_data_evidence "+v)
                   for v in ("measured evidence","s t.evidence"))
    edit("evidence.ml",*((code,f'(Replay_meter.time "{key}" (fun () -> {code}))')
                         for key,code in [*stages.items(),*writers]))
    edit("evidence_check.ml",("((=) proposed)","(Replay_meter.equal proposed)"),
         ("r={v with argument=r.argument}","Replay_meter.equal r {v with argument=r.argument}"))
    for file,expr in (("support","checked"),("support_query","r"),("integrity","r"),
                      ("relevance","search b a ctx report.max_proofs"),("synthetic","search b a")):
        edit(file+".ml",(expr+"=report",f"Replay_meter.equal ({expr}) report"))
    if counting:
        for file,signature,key in (
                ("signed_terms","let consistency budget program =","consistency"),
                ("signed_replay","premises assumption evidence =","signed_replay"),
                ("support","let saturate budget db plan evaluate =","saturate")):
            edit(file+".ml",(signature,signature+f'\n  Replay_meter.add "{key}" 1;'))
        edit("evidence_json.ml",
             ("let count l =", 'let count l =\n  Replay_meter.add "nodes" 1;'),
             ("s.budget.depth + 1","s.budget.depth + 1; Replay_meter.visit s.budget.depth"),
             ("s.remaining.depth + 1","s.remaining.depth + 1; Replay_meter.visit s.remaining.depth"),
             ("s.sink text",'Replay_meter.add "puts" 1; Replay_meter.add "bytes" n; s.sink text'),
             ("loop (x::acc)",'Replay_meter.add "reversed" 1; loop (x::acc)'),
             *((f"match {fn} token with",f'Replay_meter.add "substrings" 1; '
                f'Replay_meter.add "substring_bytes" (String.length token);\n  match {fn} token with')
               for fn in ("int_of_string_opt","Yojson.Basic.from_string")))


def link(root, name):
    source = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    source += "\nmodule Edits = struct\n"
    for file,start,end in zip(EDITS,("let case =","let replace text"),("(* A JSON escape","let corrupt")):
        code = run.committed(PARENT,"test/"+file).decode()
        require(code==(run.ROOT/"test"/file).read_text(),"changed edit controls")
        source += code[code.index(start):code.index(end)]
    source += "end\n"+(HERE/"replay_probe.ml").read_text()
    hooks = "let reset () = ()\nlet read_metrics _ = []"
    if name not in ORDINARY:
        instrument(root,name=="counting")
        hooks = "open Replay_meter"
    folder = root/"replay"
    folder.mkdir(exist_ok=True)
    (folder/"client.ml").write_text(replace(source,"(* HOOK *)",hooks))
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix digestif))\n")
    subprocess.run(["dune","build",*run.FLAGS,"replay/client.exe","probe/probe.exe",
                    "bin/tfl_command.exe","bin/tfl_cli.exe"],cwd=root,timeout=600,check=True)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {}
    for name in BUILDS:
        root = work/name
        builds[name] = run.prepare(root,run.BASE if name=="original" else PARENT)
        link(root,name)
    return metadata(work,builds)


def metadata(work, builds):
    private, artifacts = {}, {}
    strict,_ = run.check_processes([work/n for n in ORDINARY])
    for name,item in builds.items():
        root = work/name
        item["instrumented"] = name not in ORDINARY
        for exe,old in item["executables"].items():
            digest = run.digest((root/exe).read_bytes())
            require(name not in ORDINARY or digest==old,"changed ordinary executable")
            item["executables"][exe] = digest
        for file in FROZEN:
            require((root/"test"/file).read_bytes()==(run.ROOT/"test"/file).read_bytes(),file)
        if name not in ORDINARY:
            controls,private[name] = run.check_processes([work/"original",root],True)
            require(controls==strict,"different process or project result")
        lib = root/"_build/default/lib/tfl"
        artifacts[name] = {f:run.digest((lib/f).read_bytes()) for f in
                           ("evidence.mli","evidence_codec.ml","evidence_schema.txt",
                            ".tfl.objs/byte/tfl__Evidence.cmi")}
        for f,digest in artifacts[name].items():
            if name in ORDINARY or not f.endswith(".cmi"):
                require(digest==artifacts["original"][f],"changed "+f)
    return dict(builds=builds,clients={n:run.digest((work/n/CLIENT).read_bytes()) for n in BUILDS},
                strict=strict,private=private,artifacts=artifacts,flags=run.FLAGS,
                cpu=next(s.split(":",1)[1].strip() for s in
                         Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
                platform=platform.platform(),python=platform.python_version(),
                affinity=sorted(os.sched_getaffinity(0)))


def frozen():
    lines = [s for file in FROZEN for s in (run.ROOT/"test"/file).read_text().splitlines()]
    tags = [json.loads(s)["request"][0] for s in lines[1:]]
    require(len(lines[0].encode())==1573 and len(tags)==52 and tags==sorted(set(tags)),"fixtures")
    return dict(zip(["v1",*tags],lines,strict=True))


def anchors():
    series = {r["case"]:r for r in report.baseline() if "wire_sha256" in r}
    signed = HERE/"signed.jsonl"
    require(run.digest(signed.read_bytes())==
            "ed3ed5b13c8a6cd20160aa619ce44bea38e581ddb5d44dc42872bdacb38da8aa","41.1")
    for row in report.read(signed):
        if "boundaries" in row and row["case"] in GRID:
            case = row["case"]
            if case in series:
                require(series[case]["wire_sha256"]==row["wire_sha256"],"signed control")
            result = row["result"]
            series[case] = dict(wire_sha256=row["wire_sha256"],bytes=row["proof_bytes"],
                                work=result["work"],status=result["status"],rows=len(result["rows"]))
    return series


def describe(wire):
    record = json.loads(wire,object_pairs_hook=report.unique)
    require(list(record)==["schema","source_id","request","evidence"] and
            record["schema"]=="logibra-evidence-1" and encode(record)==wire,"envelope")
    q = encode(record["request"]).encode()
    source_id = "sha256:"+run.digest(b"logibra-evidence-1\0"+q)
    require(record["source_id"]==source_id,"request identity")
    return dict(operation=record["request"][0],source_id=source_id,request_bytes=len(q),
                evidence_bytes=len(encode(record["evidence"]).encode()),
                bytes=len(wire.encode()),wire_sha256=run.digest(wire.encode()))


def payload(case):
    return (encode(dict(run.fixture(*GRID[case]),batch=1))+"\n").encode() if case in GRID else b""


def generate(root, case, expected):
    kind,n = GRID[case]
    mode = "sample" if case=="path-16" else "profile"
    raw,_ = run.invoke(root,[run.PROBE,mode],payload(case))
    response = json.loads(raw,object_pairs_hook=report.unique)
    result,wire = response["result"],response["wire"]
    if wire is None:
        require(case=="path-16" and result["status"]=="resource_limit" and
                run.digest(encode([result,response["below"]]).encode())==expected["result_sha256"],
                "changed refusal")
    else:
        rows,rest = scan.prediction(case) if kind=="conflict" else run.expected(kind,n)
        require(result["rows"]==rows and result.get("unchecked",[])==rest and
                result["status"]==expected["status"] and result["work"]==expected["work"] and
                len(wire.encode())==expected["bytes"] and run.digest(wire.encode())==expected["wire_sha256"],
                "generated drift "+case)
    return wire,result


def companion(case):
    if case not in GRID:
        return "Signed_ask" if case=="v1" else "v1"
    pair = ("people-32","people-64") if GRID[case][0] in ("people","conflict") else ("path-2","path-4")
    return pair[1] if case==pair[0] else pair[0]


def edits(wire, other):
    fresh = json.loads(other)
    changed = json.loads(wire)
    fresh["evidence"] = changed["evidence"]
    stale = encode(fresh)
    body = changed["evidence"][1]
    if body.get("coverage",["Complete"])!=["Complete"]:
        body["coverage"] = ["Complete"]
    else:
        rows = body["rows"]
        rows[0],rows[1] = rows[1],rows[0]
    forged = encode(changed)
    require(describe(stale)["source_id"]!=describe(forged)["source_id"] and
            forged!=wire and stale!=other,"ineffective edits")
    return stale,forged


def client(root, mode, index=-1, data=b"", saved=0):
    raw,_ = run.invoke(root,[CLIENT,mode,str(index),str(saved)],data)
    return json.loads(raw,object_pairs_hook=report.unique)


def schedule():
    for repeat in range(3):
        for name in (BUILDS[:3] if repeat%2==0 else reversed(BUILDS[:3])):
            yield repeat,name
    yield 0,"counting"


def collect(work, emit):
    emit(dict(limits={n:client(work/n,"limits") for n in ORDINARY}))
    archived = frozen()
    refs = anchors()
    records = {case:dict.fromkeys(ORDINARY,wire) for case,wire in archived.items()}
    for case in GRID:
        wires,results = {},{}
        for name in ORDINARY:
            wires[name],results[name] = generate(work/name,case,refs[case])
        require(wires["original"]==wires["reviewed"] and results["original"]==results["reviewed"],case)
        emit(dict(generated=case,input_sha256=run.digest(payload(case)),result=results["original"]))
        if wires["original"] is not None:
            records[case] = wires
    for i,(case,wires) in enumerate(records.items()):
        index = i if case in archived else -1
        if index>=0:
            for name in ORDINARY:
                wires[name] = client(work/name,"emit",index,(archived[case]+"\n").encode())
                require(wires[name]==archived[case],"frozen export")
        wire = wires["original"]
        other = records[companion(case)]["original"]
        changed = [other,*edits(wire,other)] if index<0 else [other]
        suffix = ("\n".join(changed)+"\n").encode()
        saved = 0 if index>=0 else (refs[case]["work"] if GRID[case][0] in ("path","cycle","dense")
                                    else scan.CAP)
        controls = {}
        for name,peer in zip(ORDINARY,reversed(ORDINARY)):
            data = payload(case)+(wires[peer]+"\n").encode()
            controls[name] = {mode:client(work/name,mode,index,data+(suffix if mode=="audit" else b""),saved)
                              for mode in ("audit","bytes","work")}
        details = describe(wire)
        emit(dict(case=case,other=companion(case),controls=controls,**details))
        for repeat,name in schedule():
            data = payload(case)+(wires["reviewed" if name=="original" else "original"]+"\n").encode()
            emit(dict(case=case,repeat=repeat,build=name,client=run.digest((work/name/CLIENT).read_bytes()),
                      wire_sha256=details["wire_sha256"],**client(work/name,"sample",index,data)))


def measure(work, path, meta):
    from capacity import record
    def series(emit):
        emit(dict(meta,sources=sources(),load=os.getloadavg()))
        collect(work,emit)
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    path = parser.parse_args().path.resolve()
    os.chdir(run.ROOT)
    require(not path.exists() and not path.with_suffix(".sha256").exists(),"use a fresh path")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        measure(work,path,prepare(work))
    import replay_report
    print(json.dumps(replay_report.validate(path),indent=2))


if __name__ == "__main__":
    main()
