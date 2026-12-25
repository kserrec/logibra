"""Step 41.3 Term Logibra signed search experiment. Disposable builds only."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import report
import run
import shared
import signed_scan as scan
from bindings import replace
from common import encode, require

PARENT = "3934e33a1fe90320ce055a426d482860d2f81970"
NORMAL = ("original","reviewed","reusable","repeated","fragment")
EXTENDED = ("extended","longbase","longmemo")
BUILDS = (*NORMAL,*EXTENDED)
CLIENT = "_build/default/obligations/client.exe"
CAP = 64_000_000
TARGET = "people-32"
LARGE = ("people-64","conflict-128")


def prototype(code, wrong=False):
    code = replace(code,"type program = {","type premises = {")
    code = replace(code,"let vocabulary program = program.vocabulary",
        """type program = { facts: premises; saved: (check * int) option Stdlib.Atomic.t }

let vocabulary program = program.facts.vocabulary""")
    code = replace(code,"key program.vocabulary.indices then None",
                   "key program.facts.vocabulary.indices then None")
    code = replace(code,"| [] -> Ok program","| [] -> Ok { facts=program; saved=Stdlib.Atomic.make None }")
    code = replace(code,"let consistency budget program =","let search_premises budget program =")
    code = replace(code,"consistency budget (require ~denied:true budget program 0 b)",
                   "search_premises budget (require ~denied:true budget program 0 b)")
    body = (HERE/"base_search.ml").read_text()
    if wrong:
        body = replace(body,"| With_denial ->", """| With_denial when Stdlib.Atomic.get compiled.saved <> None -> base ()
    | With_denial ->""")
    return code[:code.index("let ask budget program query =")]+body+"\n"+code[code.index("let prepare_disagreement"):]


def extend(lib):
    # Only the explicit scan and external Signed_find verification can
    # exceed the original cap in the separate capacity experiment.
    runtime = lib/"runtime.ml"
    code = runtime.read_text()
    key = 'let* b = budget "query" max_work in\n    let* template, k, v = prepare_find'
    runtime.write_text(replace(code,key,f'''let* b =
      if max_work <= ceiling then budget "query" max_work
      else Ok (Derive.create_work_budget ~limit:(min max_work {CAP}) ())
    in
    let* template, k, v = prepare_find'''))
    evidence = lib/"evidence.ml"
    evidence.write_text(replace(evidence.read_text(),"let max_work=min max_work Derive.default_max_work in",
        f"""let max_work=min max_work (match request with
    | Evidence_data.Signed_find _ -> {CAP}
    | _ -> Derive.default_max_work) in"""))


def link(root, name):
    lib = root/"lib/tfl"
    if name in ("fragment","longmemo","badquery"):
        path = lib/"signed_terms.ml"
        path.write_text(prototype(path.read_text(),name=="badquery"))
    if name in EXTENDED:
        extend(lib)
    shared.link(root,"original" if name in ("original","reviewed","extended") else "reusable")
    folder = root/"obligations"
    folder.mkdir()
    prefix = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    clock = (HERE/"capacity_probe.ml").read_text().split("\nlet select ")[0]
    (folder/"client.ml").write_text(prefix+"\n"+clock+"\n"+(HERE/"base_probe.ml").read_text())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"obligations/client.exe"],cwd=root,timeout=600,check=True)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {}
    for name in (*BUILDS,"badquery"):
        root = work/name
        builds[name] = run.prepare(root,run.BASE if name in ("original","extended") else PARENT)
        link(root,name)
    return metadata(work,builds)


def metadata(work, builds):
    records = {}
    strict,_ = run.check_processes([work/"original",work/"reviewed"])
    for name in BUILDS:
        root = work/name
        info = builds[name]
        compiler = run.identity.compiler(root,info["locked"])
        images = {path:run.digest((root/path).read_bytes())
                  for path in (*info["executables"],scan.CLIENT,CLIENT)}
        interfaces = {m:run.digest((root/f"_build/default/lib/tfl/.tfl.objs/byte/tfl__{m}.cmi").read_bytes())
                      for m in ("Runtime","Signed_terms")}
        if name in NORMAL[:2]:
            require(all(images[k]==v for k,v in info["executables"].items()),"changed ordinary program")
            difference = None
        else:
            same,difference = run.check_processes([work/"original",root],True)
            require(same==strict and difference["compiler"]==compiler,"process mismatch")
        if records:
            require(interfaces==records["original"]["interfaces"],"interface changed")
        records[name] = dict(info, executables=images, interfaces=interfaces,
                             compiler=compiler,difference=difference)
    require(records["reusable"]["compiler"]==records["repeated"]["compiler"]==
            report.read(HERE/"shared.jsonl")[0]["private"]["reusable"]["compiler"],"41.2 calibration")
    require(len(set(r["compiler"] for r in records.values()))==6,"unexpected build identity")
    stdout,stderr = run.invoke(work/"badquery",[CLIENT,"low"],code=2,stderr_expected=True)
    require(not stdout and b'Failure("contaminated recovery")' in stderr,"undetected assumed reuse")
    return dict(builds=records,strict=strict,flags=run.FLAGS,negative=stderr.decode().strip(),
                platform=platform.platform(),python=platform.python_version(),
                affinity=sorted(os.sched_getaffinity(0)),cpu=next(s.split(":",1)[1].strip()
                    for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")))


def verdict(values):
    return {(False,False):"conflict",(True,False):"yes",(False,True):"no",
            (True,True):"open"}[True in values,False in values]


def tiny():
    # Interpret denotations independently. Equal positions remain possible
    # even without an explicit alias. Predicate extensions are bit masks.
    names = ("Ada","Ben")
    for predicate in ("Reader","Visitor"):
        for alias in (False,True):
            for mask in range(16):
                facts = [(i//2,i%2==0) for i in range(4) if mask & (1<<i)]
                lines = ["@term "+predicate,"@object Ada*","@object Ben*"]
                if alias:
                    lines.append("±Ada*+Ben*")
                for i,truth in facts:
                    lines.append(f"±{names[i]}*"+("+" if truth else "−")+predicate)
                models = []
                for n in (1,2):
                    for a in range(n):
                        for b in range(n):
                            if alias and a!=b:
                                continue
                            for subset in range(1<<n):
                                pair = [bool(subset & (1<<x)) for x in (a,b)]
                                if all(pair[i]==v for i,v in facts):
                                    models.append(pair)
                expected = [[[name,verdict({m[i]==sign for m in models})]
                             for i,name in enumerate(names)] for sign in (True,False)]
                yield dict(source="\n".join(lines),predicate=predicate),expected


def controls(work):
    programs,expected = zip(*tiny())
    data = (encode(dict(programs=programs))+"\n").encode()
    result = {}
    for mode,payload in (("low",b""),("mix",data)):
        first = None
        for name in NORMAL:
            raw,_ = run.invoke(work/name,[CLIENT,mode],payload)
            if first is None:
                first = raw
            require(raw==first,"different "+mode+" results")
        answers = json.loads(first,object_pairs_hook=report.unique)
        if mode=="low":
            result["costs"] = answers
        else:
            require(answers==answers[::-1] and len(answers)==2*len(programs),"changed reverse queries")
            for pair,want in zip(answers[:len(expected)],expected,strict=True):
                require([r["rows"] for r,_ in pair]==want,"small model verdicts")
            result.update(programs=len(programs),requests=run.digest(data),responses=run.digest(first))
    return result


def schedule(case):
    if case==TARGET:
        for series in (0,1):
            for pair in range(9):
                swap = (series+pair)%2
                kinds = (("control","repeated"),("prototype","fragment"))
                for kind,other in kinds[::1-2*swap]:
                    for index,side in enumerate((0,1,1,0)):
                        side ^= swap
                        yield dict(mode="blocks",comparison=kind,series=series,pair=pair,side=side,
                                   subpair=index//2,build=("reusable",other)[side],length=None)
    else:
        lengths = (24,33,128,256,256,128,33,24) if case=="people-64" else (None,None)
        for pair,length in enumerate(lengths):
            for side in (pair%2,1-pair%2):
                yield dict(mode="grid",pair=pair,length=length,build=("reusable","fragment")[side])


def client(root, mode, data, private=False):
    cmd = [CLIENT,mode]+([str(CAP)] if private else [])
    raw,_ = run.invoke(root,cmd,data)
    return json.loads(raw,object_pairs_hook=report.unique)


def strict(work, emit, meta, outcomes, cases):
    for case in cases:
        print(case,flush=True)
        item = outcomes[case]
        data = scan.payload(case)
        raw = [run.invoke(work/name,[run.PROBE,"profile"],data)[0] for name in NORMAL]
        require(len(set(raw))==1,"different canonical answers")
        answer = json.loads(raw[0],object_pairs_hook=report.unique)
        wire = answer["wire"].encode()
        require(answer["result"]==item["result"] and run.digest(wire)==item["wire_sha256"] and
                run.digest(data)==item["request"],"different from 41.1")
        for name in NORMAL:
            run.invoke(work/name,[run.PROBE,"cross"],data+wire+b"\n")
        shared_counts = {}
        for name in ("reusable","fragment"):
            root = work/name
            require(scan.cuts(root,case)==item["boundaries"],"changed transition")
            count = client(root,"identity",data)
            require(count==(0 if name=="reusable" else len(item["result"]["rows"])),"base identity")
            shared_counts[name] = count
        emit(dict(item,shared=shared_counts))
        for step in schedule(case):
            name = step["build"]
            digest = meta["builds"][name]["executables"][run.PROBE]
            row,ms = scan.sample(work/name,step,data,digest)
            require(row.pop("result")==answer["result"] and row.pop("wire")==answer["wire"] and
                    row.pop("below") is None,"changed sample")
            emit(dict(step,case=case,probe=digest,process_ms=ms,wire_sha256=item["wire_sha256"],**row))


def sources():
    return {f:run.digest((HERE/f).read_bytes()) for f in
            ("base_trial.py","base-protocol.md","base_probe.ml","base_search.ml",
             "capacity_probe.ml","shared.jsonl","ground_report.py","study.py",*shared.sources())}


def measure(work, directory, meta, mode):
    from capacity import record
    import shared_report
    shared_report.validate(HERE/"shared.jsonl")
    outcomes = {r["case"]:r for r in report.read(HERE/"signed.jsonl") if "boundaries" in r}
    def series(emit):
        info = dict(meta,mode=mode,load=os.getloadavg(),sources=sources())
        if mode=="capacity":
            import base_capacity
            info["sources"]["base_capacity.py"] = run.digest((HERE/"base_capacity.py").read_bytes())
            emit(info)
            base_capacity.collect(work,emit,meta,outcomes)
        else:
            require(mode in ("grid","blocks"),"unknown series")
            emit(info)
            if mode=="grid":
                emit(controls(work))
            strict(work,emit,meta,outcomes,[c for c in scan.CASES if (mode=="blocks")==(c==TARGET)])
    path = directory/(mode+".jsonl")
    require(not path.with_suffix(".sha256").exists(),"fresh series only")
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        meta = prepare(work)
        for mode in ("blocks","grid","capacity"):
            measure(work,directory,meta,mode)
    import base_report
    print(json.dumps(base_report.validate(directory),indent=2,allow_nan=False))
