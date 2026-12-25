"""Private Term Logibra Step 41.2 experiment. See shared-protocol.md."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import run
import signed_scan as scan
from bindings import replace
from common import encode, require

PARENT = "8d9ea7b44b3ebb70b8f2125fd8a6f559cc086733"
BUILDS = ("original", "reviewed", "reusable", "observed")
TARGET = "conflict-64"
SOURCES = ("shared-protocol.md", "shared.py", "shared_probe.ml", "signed.jsonl",
           "signed_report.py", "capacity.py", "report.py", *scan.sources())


def prototype(source):
    # Edit only the private Signed module. Keep all public types, literal
    # source reservations and every verification call of this revision.
    left = source.index("module Signed = struct")
    right = source.index("  let parse_derivation", left)
    section = source[left:right]
    for old, new in (
        ("let prepare b program =", """let prepare ?reuse (b : Derive.work_budget) program =
    let start = b.remaining in"""),
        ("Signed_terms.compile b program.compiled_props", """match reuse with
          | Some (k, cost) when cost <= b.remaining ->
              if cost > 0 then Derive.consume_work b cost;
              Ok k
          | _ -> Signed_terms.compile b program.compiled_props"""),
        ("let v = Signed_terms.vocabulary k in", """let cost = start - b.remaining in
        let v = Signed_terms.vocabulary k in"""),
        ("(k, v))", "(k, v, cost))"),
        ("k, vocabulary = prepare b", "k, vocabulary, cost = prepare b"),
        ("Ok (template, k, vocabulary)", "Ok (template, k, vocabulary, cost)"),
        ("template, _, _ = prepare_find", "template, _, _, _ = prepare_find"),
        ("let question max_work", "let question ?reuse max_work"),
        ("k, v = prepare b program in\n    let protect", "k, v, _ = prepare ?reuse b program in\n    let protect"),
        ("k, v = prepare b program in\n    check_prepared", "k, v, _ = prepare b program in\n    check_prepared"),
        ("let check_candidate b program", "let check_candidate reuse b program"),
        ("ask ~max_work:b.remaining program text", "question ~reuse b.remaining program text (fun _ -> issue)"),
        ("template, k, v = prepare_find", "template, k, v, cost = prepare_find"),
        ("match check_candidate b program", "match check_candidate (k, cost) b program"),
    ):
        section = replace(section, old, new)
    return source[:left] + section + source[right:]


def link(root, name):
    lib = root/"lib/tfl"
    runtime = lib/"runtime.ml"
    if name not in BUILDS[:2]:
        code = prototype(runtime.read_text())
        if name == "discount":
            code = replace(code, "Derive.consume_work b cost;", "Derive.consume_work b (cost - 1);")
        runtime.write_text(code)
    source = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0] + "\n"
    source += (HERE/"signed_probe.ml").read_text()
    if name == "observed":
        scan.instrument(root)
        meter = lib/"signed_meter.ml"
        meter.write_text(replace(meter.read_text(), '["compile";', '["reuse"; "compile";'))
        runtime.write_text(replace(runtime.read_text(), "Derive.consume_work b cost;",
            'Signed_meter.meter "reuse" b (fun () -> Derive.consume_work b cost);'))
        source = replace(source, "(* PROFILE *)", (HERE/"signed_profile.ml").read_text())
        source = replace(source, "(* TRACE *)", '| "trace" -> profile program (request data)')
    else:
        source = replace(source, "(* PROFILE *)", (HERE/"shared_probe.ml").read_text())
        source = replace(source, "(* TRACE *)", """| "heap" -> heap program (request data)
    | "alternate" -> alternate data""")
    folder = root/"catalog"
    folder.mkdir()
    (folder/"client.ml").write_text(source)
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "catalog/client.exe", "probe/probe.exe",
                    "bin/tfl_command.exe", "bin/tfl_cli.exe"], cwd=root, timeout=600, check=True)


def prepare(work):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--", *run.build.INPUTS,
                    "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    builds = {}
    for name in (*BUILDS, "discount"):
        rev = run.BASE if name == "original" else PARENT
        builds[name] = run.prepare(work/name, rev)
        link(work/name, name)
    return metadata(work, builds)


def metadata(work, builds):
    raw, error = run.invoke(work/"discount", [scan.CLIENT,"bounds","0","100"],
                        scan.payload("polarity"), code=2, stderr_expected=True)
    require(not raw and b'Failure("prefix, work, proof or suffix at 18672")' in error,
            "missed one-unit discount")
    builds = {k:dict(builds[k]) for k in BUILDS}
    for name, item in builds.items():
        root = work/name
        images = {exe:run.digest((root/exe).read_bytes()) for exe in (*item["executables"],scan.CLIENT)}
        if name in BUILDS[:2]:
            require(all(images[k]==v for k,v in item["executables"].items()), "changed native executable")
        item.update(executables=images, instrumented=name=="observed",
                    runtime=run.digest((root/"lib/tfl/runtime.ml").read_bytes()))
    strict,_ = run.check_processes([work/"original", work/"reviewed"])
    private = {}
    for name in BUILDS[2:]:
        same,private[name] = run.check_processes([work/"original", work/name], True)
        require(strict==same, "process drift")
    return dict(builds=builds, strict=strict, private=private, flags=run.FLAGS, discount=18672,
                cpu=next(line.split(":",1)[1].strip() for line in
                         Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
                platform=platform.platform(), python=platform.python_version(),
                affinity=sorted(os.sched_getaffinity(0)))


INTERLEAVE = [
    ("±Ada*+Reader\n±Ben*−Reader", [["Ada","yes"],["Ben","no"]]),
    ("±Ada*−Reader\n±Ben*+Reader", [["Ada","no"],["Ben","yes"]]),
    ('±Renamed*+Reader\n±"Renamed"*+Reader\n±Other*−Reader', [["Renamed","yes"],["Other","no"]]),
    ("@term Reader\n@object Ada*", [["Ada","open"]]),
]


def alternate(work):
    programs = [dict(source=src,query="±?person+Reader") for src,_ in INTERLEAVE]
    raw = (encode(dict(programs[0],programs=programs))+"\n").encode()
    answers = [run.invoke(work/name, [scan.CLIENT,"alternate"],raw)[0] for name in BUILDS[:3]]
    require(len(set(answers))==1, "different interleaved answers, diagnostics or wires")
    cases = json.loads(answers[0],object_pairs_hook=report.unique)
    require(len(cases)==2*len(INTERLEAVE) and cases==cases[::-1], "cross-request state")
    checks = []
    for (_,expected),group in zip(INTERLEAVE,cases):
        require(group[-1][1]["rows"]==expected, "wrong renamed or alternating answer")
        for _,result,wire in group:
            if wire is not None:
                n = len(result["rows"])
                require(result["rows"]==expected[:n] and result["unchecked"]==[k for k,_ in expected[n:]],
                        "different interleaved prefix")
        checks.append(dict(rows=expected,cuts=len(group),proofs=sum(v[2] is not None for v in group)))
    return dict(programs=checks, request=run.digest(raw), responses=run.digest(answers[0]))


def schedule(case):
    for pair in range(4):
        for side in (pair%2,1-pair%2):
            yield dict(mode="heap", pair=pair, build=("original","reusable")[side], length=None)
    if case == "people-64":
        for item in scan.schedule(case):
            yield dict(item, mode="locations", build="original" if item["build"]=="original" else "reusable")
    if case == TARGET:
        for reverse in range(2):
            for mode,other in [("control","reviewed"),("trial","reusable")]:
                for pair in range(9):
                    first = (pair+reverse)%2
                    for side in (first,1-first):
                        yield dict(mode=mode, reverse=reverse, pair=pair, build=("original",other)[side],
                                   length=None)


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in SOURCES}


def compare(work, emit, meta):
    import signed_report
    signed_report.validate(HERE/"signed.jsonl")
    previous = report.read(HERE/"signed.jsonl")
    expected = {r["case"]:r for r in previous if "boundaries" in r}
    emit(dict(meta, sources=sources(), load=os.getloadavg()))
    unknown = (encode(dict(task="classes",source="@term Reader",query="±?who+Absent"))+"\n").encode()
    errors = [run.invoke(work/name,[scan.CLIENT,"unknown"],unknown)[0] for name in BUILDS]
    require(len(set(errors))==1 and dict(unknown=json.loads(errors[0]))==previous[1], "name resolution")
    emit(dict(previous[1], alternate=alternate(work)))
    records = scan.history()
    for case in scan.CASES:
        print(case, flush=True)
        data = scan.payload(case)
        raw = [run.invoke(work/name,[run.PROBE,"profile"],data)[0] for name in BUILDS[:3]]
        require(len(set(raw))==1, "changed result or proof")
        answer = json.loads(raw[0],object_pairs_hook=report.unique)
        item = scan.check_result(case, answer["result"], answer["wire"], records)
        for name in ("original","reusable"):
            item["boundaries"] = scan.cuts(work/name,case)
            require(encode(item)==encode(expected[case]), "different outcome or budget boundary")
        emit(item)
        for name in BUILDS:
            run.invoke(work/name,[run.PROBE,"cross"],data+answer["wire"].encode()+b"\n")
        raw,_ = run.invoke(work/"observed",[scan.CLIENT,"trace"],data)
        trace = json.loads(raw,object_pairs_hook=report.unique)
        require(trace["result"]==answer["result"] and trace["wire"]==answer["wire"],"changed trace")
        emit(dict(case=case,wire_sha256=item["wire_sha256"],
                  **{k:trace[k] for k in ("scan","export_scan","shared_inputs","fresh_vocabulary")}))
        for spec in schedule(case):
            root = work/spec["build"]
            images = meta["builds"][spec["build"]]["executables"]
            if spec["mode"]=="heap":
                digest = images[scan.CLIENT]
                start = monotonic()
                raw,_ = run.invoke(root,[scan.CLIENT,"heap"],data)
                elapsed = (monotonic()-start)*1000
                row = json.loads(raw,object_pairs_hook=report.unique)
            else:
                digest = images[run.PROBE]
                row,elapsed = scan.sample(root,spec,data,digest)
                require(row.pop("below") is None, "unexpected failure")
            require(row.pop("wire")==answer["wire"] and row.pop("result")==answer["result"],
                    "different timed proof or answer")
            emit(dict(case=case, **spec, process_ms=elapsed, probe=digest,
                      wire_sha256=item["wire_sha256"], **row))


def measure(work, path, meta):
    from capacity import record
    record(path,lambda emit: compare(work,emit,meta))
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    path = parser.parse_args().path.resolve()
    require(not path.exists() and not path.with_suffix(".sha256").exists(),"use a fresh path")
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        measure(work,path,prepare(work))
    import shared_report
    print(json.dumps(shared_report.validate(path),indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
