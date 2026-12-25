"""Private Term Logibra Step 41.5 experiment. Read checker-protocol.md first."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import base_trial as base
import replay_trial as replay
import report
import run
import signed_scan as scan
from bindings import replace
from common import encode, require

PARENT = "8ca542ff87133405d1c3c0e67a4a1bbce905a9d0"
NORMAL = ("original","reviewed","memoized")
DIAG = ("baseline","observed")
BUILDS = (*NORMAL,*DIAG)
CLIENT = "_build/default/checker/client.exe"
TARGET = base.TARGET


def fragment(source, first, stop):
    left = source.index(first)
    return source[left:source.index(stop,left)]


def source_check(text, diagnostic=False):
    # Copy the existing source interpreter verbatim apart from its pay function.
    text = text[:text.index("(* A rule round")] + text[text.index("type point ="):]
    before,answer = text.split("let answer budget vocabulary premises query =")
    before = replace(before,"let pay = Derive.consume_work","let pay = record")
    answer = replace(answer,"let verify = check budget","let verify = verify entry budget")
    code = replace((HERE/"checker_base.ml").read_text(),"(* SOURCE CHECK *)",before)
    code = replace(code,"(* ANSWER CHECK *)",
                   "let answer entry budget vocabulary premises query ="+answer)
    if diagnostic:
        code = replace(code,"(* HIT *)","Checker_meter.tick 7;")
        code = replace(code,"Derive.consume_work b e.payments","Checker_meter.tick 8; Derive.consume_work b e.payments")
        code = replace(code,"Checker_meter.enter budget.Derive.remaining",
                       "Checker_meter.enter (snd budget).Derive.remaining")
    return code


def prototype(runtime, source, diagnostic):
    # Instantiate only the signed scanner in Evidence_check. Adapt the
    # abstract program through its public accessors. Keep Runtime itself
    # and the entire production path out of the experiment.
    signed = runtime[runtime.index("module Signed = struct"):]
    code = """module Checked_scan = struct
  open Runtime
  open Runtime.Signed
  type context = {
    compiled_props:Ast.prop list; origins:occurrence list;
    compiled_statements:statement list; named_objects:Object_catalog.entry list
  }
  module Base = struct
""" + source_check(source,diagnostic) + "\n  end\n"
    for first,stop in (
        ("let proposition_of_ast","let term_of_ast"),
        ("let guard_input","let with_located_input"),
        ("let outside_premise","let prepare_ask")):
        code += fragment(runtime,first,stop)
    for first,stop in (
        ("  let ( let* )","  let replay report"),
        ("  let prepare b","  let parse_find"),
        ("  let parse where","  let check_program"),
        ("  let reserve_find","  let parse_derivation")):
        code += fragment(signed,first,stop)
    track = "Weak.set Checker_meter.ledger 0 (Some payments.Base.amounts);" if diagnostic else ""
    for old,new in (
        ("let question max_work","let question entry max_work"),
        ("Signed_replay.answer b","Base.answer entry b"),
        ("let check_prepared b","let check_prepared payments b"),
        ("Signed_replay.check b v program.compiled_props None",
         "Base.Logged.check (payments,b) v program.compiled_props None"),
        ("let check_candidate b","let check_candidate entry b"),
        ("ask ~max_work:b.remaining program text","question entry b.remaining program text (fun _ -> issue)"),
        ("let find ?(max_work = ceiling) program source =","""let find ~max_work p source =
    let origins,compiled_props = List.split (Runtime.premises p) in
    let program = {origins;compiled_props;compiled_statements=Runtime.statements p;
                   named_objects=Runtime.named_objects p} in"""),
        ("let* base = check_prepared b program k v issue in",f"""let payments = Base.create () in
    let* base = check_prepared payments b program k v issue in
    {track}
    let entry = Base.{{payments; premises=program.compiled_props; vocabulary=v; result=base.result}} in"""),
        ("match check_candidate b","match check_candidate entry b")):
        code = replace(code,old,new)
    return code+"end\n"


def instrument(lib):
    shutil.copyfile(HERE/"checker_meter.ml",lib/"checker_meter.ml")

    def edit(file,*changes):
        path = lib/file
        text = path.read_text()
        for old,new in changes:
            text = replace(text,old,new)
        path.write_text(text)

    edit("dune",("(:inputs","(:inputs checker_meter.ml"))
    edit("derive.ml",("let amount = max 1 amount in","""let amount = max 1 amount in
  Checker_meter.debit budget.limit budget.remaining amount;"""))
    edit("signed_terms.ml",("let consistency budget program =",
                           "let consistency budget program = Checker_meter.tick 0;"))
    edit("evidence_json.ml",("let count l =","let count l = Checker_meter.tick 6;"))
    edit("signed_replay.ml",
         ("premises assumption evidence =",
          "premises assumption evidence =\n  Checker_meter.enter budget.Derive.remaining (assumption<>None);"),
         ("value = function\n  | Atom","value term = Checker_meter.tick 3; match term with\n  | Atom"),
         ("| ids :: rest ->\n        pay","| ids :: rest ->\n        Checker_meter.tick 4; pay"),
         ("let rec prove yes no reason =","let rec prove yes no reason = Checker_meter.tick 5;"),
         ("let rec follow rows proof =","let rec follow rows proof = Checker_meter.tick 5;"))


def patch(root, name):
    lib = root/"lib/tfl"
    if name in DIAG:
        instrument(lib)
    if name in ("memoized","observed"):
        module = prototype((lib/"runtime.ml").read_text(),(lib/"signed_replay.ml").read_text(),
                           name in DIAG)
        path = lib/"evidence_check.ml"
        code = replace(path.read_text(),"(S.find ~max_work p text)","(Checked_scan.find ~max_work p text)")
        path.write_text(module+"\n"+code)


def build(root):
    subprocess.run(["dune","build",*run.FLAGS,"probe/probe.exe","bin/tfl_command.exe",
                    "bin/tfl_cli.exe","checker/client.exe"],cwd=root,timeout=600,check=True)


def link(root, name):
    # Compose the 41.3 interleaving and 41.4 negative controls without
    # changing their sources or the saved recording checks.
    source = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    source += "\nmodule Edits = struct\n"
    for file,start,end in zip(replay.EDITS,("let case =","let replace text"),("(* A JSON escape","let corrupt")):
        code = run.committed(PARENT,"test/"+file).decode()
        source += fragment(code,start,end)
    source += "end\n"+(HERE/"replay_probe.ml").read_text().split("\nlet () =\n")[0]
    source = replace(source,"(* HOOK *)","let reset () = ()\nlet read_metrics _ = []")
    source += "\n"+(HERE/"base_probe.ml").read_text().split("let measure source")[0]
    source += "\n"+(HERE/"checker_probe.ml").read_text()
    hooks = "open Checker_meter" if name in DIAG else "let start () : unit = failwith \"no meter\"\nlet finish () = \x60Null"
    source = replace(source,"(* DIAGNOSTICS *)",hooks)
    code = source_check(run.committed(PARENT,"lib/tfl/signed_replay.ml").decode())
    original = fragment(code,"let matches","let verify e")
    mutants = []
    for condition in ("assumption=None","e.premises==premises","e.vocabulary=v",
                      "e.result=proof","e.payments.size<=capacity"):
        mutants.append("("+replace(original,condition,"true")+" in matches)")
    source = replace(source,"(* CANDIDATE *)",code)
    source = replace(source,"(* MUTANTS *)",";\n".join(mutants))
    folder = root/"checker"
    folder.mkdir(exist_ok=True)
    (folder/"client.ml").write_text(source)
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix digestif))\n")
    build(root)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {}
    for name in BUILDS:
        root = work/name
        builds[name] = run.prepare(root,run.BASE if name=="original" else PARENT)
        patch(root,name)
        link(root,name)
    return metadata(work,builds)


def metadata(work, builds):
    strict,_ = run.check_processes([work/n for n in NORMAL[:2]])
    for name,item in builds.items():
        root = work/name
        lib = root/"_build/default/lib/tfl"
        interfaces = {k:run.digest((lib/".tfl.objs/byte"/f"tfl__{k}.cmi").read_bytes())
                      for k in ("Runtime","Signed_terms","Signed_replay","Evidence")}
        codec = {k:run.digest((lib/k).read_bytes()) for k in ("evidence_codec.ml","evidence_schema.txt")}
        images = {k:run.digest((root/k).read_bytes()) for k in (*item["executables"],CLIENT)}
        require(name not in NORMAL[:2] or all(images[k]==v for k,v in item["executables"].items()),
                "changed original executables")
        diff = None
        if name not in NORMAL[:2]:
            control,diff = run.check_processes([work/"original",root],True)
            require(control==strict,"process checks")
        item.update(compiler=run.identity.compiler(root,item["locked"]),interfaces=interfaces,
                    difference=diff,codec=codec,executables=images,instrumented=name in DIAG)
        require(codec==builds["original"]["codec"] and
                (name in DIAG or interfaces==builds["original"]["interfaces"]),"interface or codec")
    return dict(builds=builds,strict=strict,flags=run.FLAGS,platform=platform.platform(),
                cpu=next(s.split(":",1)[1].strip() for s in
                         Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
                python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)))


def call(root,mode,data=b""):
    raw,_ = run.invoke(root,[CLIENT,mode],data)
    return json.loads(raw,object_pairs_hook=report.unique)


def native(root):
    # 41.4 binds its archive to the original test sources. Execute the
    # extensions on a fresh copy of that suite, never on the source tree.
    archive = subprocess.check_output(["git","archive",PARENT,"--","test",*run.build.EXCLUDE])
    subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                    "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],input=archive,cwd=root,check=True)
    test = root/"test/test_evidence.ml"
    point = "  Evidence_fixtures.run ~replace ~checked;"
    test.write_text(replace(test.read_text(),point,(HERE/"checker_cases.ml").read_text()+point))
    targets = ("evidence","signed_terms","signed_runtime","signed_derivation","bindings","model_index",
               "support_facts","support_rules","support_query","support_integrity","support_policy")
    subprocess.run(["dune","runtest",*run.FLAGS,"--force",*(f"test/test_{n}.exe" for n in targets)],
                   cwd=root,check=True,timeout=600)


def preflight(work):
    import replay_report
    archive = report.read(HERE/"replay.jsonl")
    replay_report.validate(HERE/"replay.jsonl")
    expected = [s["controls"]["original"] for s in archive if "controls" in s][:53]
    frozen = replay.frozen()
    data = "".join(wire+"\n"+frozen[replay.companion(case)]+"\n" for case,wire in frozen.items()).encode()
    programs,want = zip(*base.tiny())
    tiny = (encode(dict(programs=programs))+"\n").encode()
    checks = {}
    for name in NORMAL:
        root = work/name
        require(call(root,"limits")==archive[1]["limits"]["original"],"absolute limits")
        actual = call(root,"frozen",data)
        require(actual==expected,"changed frozen acceptance or charge")
        mixed = call(root,"mix",tiny)
        require(len(mixed)==2*len(want) and mixed==mixed[::-1] and
                all([s["rows"] for s,_ in pair]==truth
                    for pair,truth in zip(mixed[:len(want)],want,strict=True)),"small models or recovery")
        checks[name] = dict(keys=call(root,"keys"),mixed=run.digest((encode(mixed)+"\n").encode()),
                            frozen=run.digest(encode(actual).encode()),programs=len(want))
    require(checks["original"]==checks["reviewed"]==checks["memoized"],"changed controls")
    return checks


def traces(work, data, wire, outcome="accepted"):
    result = {}
    for name in DIAG:
        got = call(work/name,"trace",data+wire+b"\n")
        require(got["outcome"]==outcome and not got["trace"]["retained"],"trace outcome or retention")
        result[name] = got["trace"]
    a,b = result.values()
    require(all(a[k]==b[k] for k in ("debits","digest","wire","assumed","search")) and
            a["base"]==b["base"]+b["hits"],"charge order, search or source checks")
    return result


def edits(case, wire):
    if case=="dense-8":
        from capacity import mutations
        yield from mutations(wire)
        return
    kinds = ["swap","repeat","assumption","base","claim","spent"] if case=="polarity" else ["branch"]
    for kind in kinds:
        obj = json.loads(wire)
        body = obj["evidence"][1]
        first,second = body["rows"][:2]
        answer = first["evidence"]["result"]["answer"][1]
        if kind=="swap":
            first["candidate"],second["candidate"] = second["candidate"],first["candidate"]
        elif kind=="repeat":
            second["evidence"]["result"]["answer"] = first["evidence"]["result"]["answer"]
        elif kind=="assumption":
            answer["positive"],answer["negative"] = answer["negative"],answer["positive"]
        elif kind=="base":
            answer["base"].reverse()
        elif kind=="claim":
            first["evidence"]["work"] = 1
        elif kind=="spent":
            body["spent"] -= 1
        else:
            second["evidence"]["result"]["answer"][1] = ["Impossible",1,["Fails",0]]
        changed = encode(obj).encode()
        require(changed!=wire,"ineffective mutation")
        yield kind,changed


def adversarial(work, case, data, wire, trace):
    changed = {}
    for kind,bad in edits(case,wire):
        for name in NORMAL:
            require(call(work/name,"alter",data+wire+b"\n"+(bad+b"\n")*2) is True,"accepted "+kind)
        rejected = traces(work,data,bad,"invalid")
        for side in DIAG:
            require(all(rejected[side][k]==trace[side][k] for k in ("digest","debits","hits","search")),
                    "proof changed independent work")
        changed[kind] = dict(wire_sha256=run.digest(bad),debits=rejected["observed"]["digest"])
    return changed


def cutoff(work, case, trace, item):
    start = scan.CAP-trace["baseline"]["remaining"]
    end = item["boundaries"]["thresholds"][1]
    require(0<start<end,"first repeated check")
    cases = []
    for limit in sorted({n+d for n in (start,end) for d in (-1,0,1)}):
        data = (encode(dict(scan.fixture(case),limit=limit))+"\n").encode()
        values = [call(work/name,"cut",data+b"\n") for name in NORMAL]
        require(values[0]==values[1]==values[2],"interrupted work")
        answer = values[0]
        result = answer["result"]
        require(result["status"]=="partial-work" and result["work"]==limit and
                result["rows"]==item["result"]["rows"][:int(limit>=end)],"partial first row")
        wire = answer["wire"].encode()
        cases.append(dict(limit=limit,rows=len(result["rows"]),wire_sha256=run.digest(wire),
                          traces=traces(work,data,wire)))
    return cases


def controls(work, emit, facts):
    emit(dict(checks=preflight(work)))
    for case in (*scan.CASES,"dense-8"):
        print(case,flush=True)
        data = replay.payload(case) if case=="dense-8" else scan.payload(case)
        raw = [run.invoke(work/n,[run.PROBE,"profile"],data)[0] for n in NORMAL]
        require(len(set(raw))==1,"producer drift")
        answer = json.loads(raw[0],object_pairs_hook=report.unique)
        wire = answer["wire"].encode()
        digest = run.digest(wire)
        trace = traces(work,data,wire)
        row = dict(case=case,wire_sha256=digest,traces=trace)
        if case=="dense-8":
            require(digest==replay.anchors()[case]["wire_sha256"],"40.1 dense proof")
        else:
            fact = facts[case]
            require(answer["result"]==fact["result"] and digest==fact["wire_sha256"] and
                    len(wire)==fact["proof_bytes"] and run.digest(data)==fact["request"],"41.1 drift")
            other = "clash" if case=="polarity" else "polarity"
            peer = json.loads(run.invoke(work/"original",[run.PROBE,"profile"],scan.payload(other))[0])["wire"]
            stale = json.loads(peer)
            stale["evidence"] = json.loads(wire)["evidence"]
            forged = json.loads(wire)
            forged["evidence"][1]["spent"] -= 1
            inputs = (peer+"\n"+encode(stale)+"\n"+encode(forged)+"\n").encode()
            row["cross"] = {name:call(work/name,"cross",data+json.loads(other_raw)["wire"].encode()+b"\n"+inputs)
                            for name,other_raw in zip(NORMAL,(raw[2],raw[0],raw[1]),strict=True)}
            row.update(result=answer["result"],proof_bytes=len(wire))
        if case in ("clash","polarity","dense-8"):
            row["edits"] = adversarial(work,case,data,wire,trace)
            if case!="dense-8":
                row["cuts"] = cutoff(work,case,trace,facts[case])
        emit(row)


def schedule(case):
    for step in base.schedule(case):
        yield dict(step,build={"reusable":"original","repeated":"reviewed",
                               "fragment":"memoized"}[step["build"]])


def timed(work,emit,meta,facts,mode):
    for case in scan.CASES:
        if (case==TARGET)!=(mode=="blocks"):
            continue
        print(case,flush=True)
        data = scan.payload(case)
        fact = facts[case]
        expected = json.loads(run.invoke(work/"reviewed",[run.PROBE,"profile"],data)[0])
        require(expected["result"]==fact["result"] and
                run.digest(expected["wire"].encode())==fact["wire_sha256"],"changed proof")
        for step in schedule(case):
            name = step["build"]
            digest = meta["builds"][name]["executables"][run.PROBE]
            row,ms = scan.sample(work/name,step,data,digest)
            require(row.pop("wire")==expected["wire"] and row.pop("result")==expected["result"] and
                    row.pop("below") is None,"timed proof changed")
            emit(dict(step,case=case,wire_sha256=fact["wire_sha256"],probe=digest,process_ms=ms,**row))


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in
            ("checker-protocol.md","checker_trial.py","checker_meter.ml","checker_base.ml",
             "checker_probe.ml","checker_cases.ml","base_trial.py","base_probe.ml","replay.jsonl",
             "replay_trial.py","replay_probe.ml","replay_report.py","capacity.py","ground_report.py",
             "study.py","signed.jsonl","report.py",*scan.SOURCES)}


def measure(work, directory, meta, mode):
    from capacity import record
    facts = {r["case"]:r for r in report.read(HERE/"signed.jsonl") if "boundaries" in r}
    for name,build_info in meta["builds"].items():
        for file,digest in build_info["executables"].items():
            require(run.digest((work/name/file).read_bytes())==digest,"executable drift")
    path = directory/(mode+".jsonl")
    def series(emit):
        emit(dict(meta,mode=mode,load=os.getloadavg(),sources=sources()))
        if mode=="controls":
            controls(work,emit,facts)
        else:
            timed(work,emit,meta,facts,mode)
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
        for name in NORMAL:
            native(work/name)
        for mode in ("controls","blocks","grid"):
            measure(work,directory,meta,mode)
    import checker_report
    print(json.dumps(checker_report.validate(directory),indent=2))
