"""Private Term Logibra Step 41.1 attribution. See signed-protocol.md."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import run
from bindings import replace
from common import encode, require

PARENT = "7f69ab06f429f9921f5b28d0856c226e15fb25c9"
CLIENT = "_build/default/catalog/client.exe"
BUILDS = ("original", "reviewed", "observed")
SOURCES = ("signed-protocol.md", "signed_scan.py", "signed_probe.ml", "signed_profile.ml",
           "signed_meter.ml", "probe.ml", "run.py", "identity.py", "bindings.py",
           "../compare/scale.py", "../compare/common.py", "../../release/build.py")


def instrument(root):
    lib = root/"lib/tfl"
    shutil.copyfile(HERE/"signed_meter.ml", lib/"signed_meter.ml")

    def edit(name, changes):
        path = lib/name
        source = path.read_text()
        for old, new in changes:
            source = replace(source, old, new)
        path.write_text(source)

    edit("dune", [("(:inputs", "(:inputs signed_meter.ml")])
    edit("signed_terms.ml", [
        ("let indices =", "Signed_meter.add Signed_meter.vocabulary_cells (List.length atoms); let indices ="),
        ("let owners =\n    Ids.elements", "Signed_meter.add Signed_meter.owners (Ids.cardinal program.names);\n  let owners =\n    Ids.elements"),
        ("let rows = List.map", "Signed_meter.add Signed_meter.joined_cells (List.length others); let rows = List.map"),
        ("let compile budget props =", "let compile budget props = Signed_meter.meter \"compile\" budget (fun () ->"),
        ("add (empty vocabulary) 1 props", "add (empty vocabulary) 1 props)"),
        ("Ok (consistency budget (check side))",
         """let key = match side with Base -> "base" | With_denial -> "positive" | With_query -> "negative" in
    Ok (Signed_meter.meter key budget (fun () -> consistency budget (check side)))""")])
    edit("signed_replay.ml", [
        ("let fixed = Array.make", "Signed_meter.add Signed_meter.fixed_slots (width+1); let fixed = Array.make"),
        ("let requirements = Array.make", "Signed_meter.add Signed_meter.requirement_slots (premise_count+1); let requirements = Array.make"),
        ("premises assumption evidence =",
         """premises assumption evidence =
  let key = match assumption with None -> "replay_base" | Some (_,false) -> "replay_positive"
            | Some (_,true) -> "replay_negative" in
  Signed_meter.meter key budget (fun () ->"""),
        ("refutation budget vocabulary fixed requirements proof\n",
         "refutation budget vocabulary fixed requirements proof)\n")])
    path = lib/"runtime.ml"
    source = path.read_text()
    left = source.index("module Signed = struct")
    right = source.index("  let parse_derivation", left)
    section = source[left:right]
    for tag, expression in (
        ("reserve_sources","reserve_sources b program.origins v"),
        ("reserve_find","reserve_find b template program.named_objects"),
        ("ground","ground_claim b predicate candidate.key"),
        ("base_fee","Derive.consume_work b 2048"),
        ("goal_fee","Derive.consume_work b (2048 + (64 * String.length source) + Derive.prop_work query)"),
        ("base","Signed_terms.consistency b k")):
        section = replace(section, expression, f'Signed_meter.meter "{tag}" b (fun () -> {expression})')
    path.write_text(source[:left]+section+source[right:])


def link(root, observed=False):
    source = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    source += "\n"+(HERE/"signed_probe.ml").read_text()
    if observed:
        instrument(root)
        source = replace(source, "(* PROFILE *)", (HERE/"signed_profile.ml").read_text())
        source = replace(source, "(* TRACE *)", '| "trace" -> profile program (request data)')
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
    for name in BUILDS:
        root = work/name
        rev = run.BASE if name == "original" else PARENT
        builds[name] = run.prepare(root, rev)
        link(root, name=="observed")
    return metadata(work, builds)


def metadata(work, builds):
    for name, item in builds.items():
        root = work/name
        item["instrumented"] = name=="observed"
        for exe, old in item["executables"].items():
            digest = run.digest((root/exe).read_bytes())
            require(name=="observed" or digest == old, "changed native executable")
            item["executables"][exe] = digest
    strict, _ = run.check_processes([work/"original", work/"reviewed"])
    control, private = run.check_processes([work/"original", work/"observed"], True)
    require(strict == control, "changed project or process checks")
    return dict(builds=builds, clients={n:run.digest((work/n/CLIENT).read_bytes()) for n in BUILDS},
                strict=strict, private=private, flags=run.FLAGS, load=os.getloadavg(),
                cpu=next(line.split(":",1)[1].strip() for line in
                         Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
                platform=platform.platform(), python=platform.python_version(),
                affinity=sorted(os.sched_getaffinity(0)))

CAP = 8_000_000
LIBRARY = "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff"
CONTROLS = {
    "aliases": ('±Alias*+Ada*\n±Ada*+Reader\n±"Ada"*+Reader', [("Alias","yes"),("Ada","yes")]),
    "polarity": (LIBRARY, [("Ada","yes"),("Ben","no"),("Cal","open")]),
    "clash": (LIBRARY+"\n±Ada*−Reader", [(n,"conflict") for n in ("Ada","Ben","Cal")]),
    "unnamed": ("+Reader+Reader", []),
    "empty-clash": ("+Reader+Reader\n−Reader−Reader", []),
    "absent": ("@term Reader\n@object Ada*", [("Ada","open")]),
}
GRID = {f"{kind}-{2**i}": (kind,2**i) for kind,k in (("people",8),("conflict",9)) for i in range(k)}
CASES = [*CONTROLS, *GRID]
PARTIAL = {"people-64":22, "people-128":6, "conflict-128":99, "conflict-256":50}


def fixture(case):
    if case in GRID:
        return dict(run.fixture(*GRID[case]), batch=1)
    return dict(task="classes", source=CONTROLS[case][0], query="±?who+Reader", batch=1)


def payload(case):
    return (encode(fixture(case))+"\n").encode()


def history():
    rows = json.loads((HERE/"../compare/results/scale.json").read_bytes())["series"]
    return {f"{s['series']}-{s['n']}":s["samples"][0] for s in rows
            if s["tool"] == "Logibra" and s["series"] in ("people","conflict")}


def prediction(case):
    if case in GRID:
        kind, n = GRID[case]
        rows = [(f"u{i}", "conflict" if kind=="conflict" else "yes" if i%2 else "open")
                for i in range(n)]
    else:
        rows = CONTROLS[case][1]
    size = PARTIAL.get(case,len(rows))
    return [list(r) for r in rows[:size]], [k for k,_ in rows[size:]]


def check_result(case, result, wire, records):
    rows, rest = prediction(case)
    require(result["rows"] == rows and result["unchecked"] == rest and
            result["status"] == ("partial-work" if rest else "ok"), "wrong catalog or status")
    raw = wire.encode()
    if case in GRID:
        old = records[case]
        require((len(rows),result["status"],result["work"]) ==
                (old["answer_count"],old["status"],old["work"]), "different Phase 37 answer")
        if not rest:
            require(len(raw) == old["bytes"], "evidence length")
    if case in ("people-32","people-64"):
        ref = next(r for r in report.baseline() if r.get("case")==case and "wire_sha256" in r)
        require(run.digest(raw)==ref["wire_sha256"] and
                run.digest(encode([result,None]).encode())==ref["result_sha256"], "40.1 drift")
    return dict(case=case, request=run.digest(payload(case)), result=result,
                wire_sha256=run.digest(raw), proof_bytes=len(raw))


def cuts(root, case):
    # A work-limited scan can finish only a small prefix of people 64/128.
    # Partition the neighboring limits before execution, never on timeout.
    chunk = 9 if case in ("people-64","people-128") else 24
    start, info = 0, None
    checked = []
    while True:
        raw, _ = run.invoke(root, [CLIENT,"bounds",str(start),str(chunk)],payload(case))
        row = json.loads(raw, object_pairs_hook=report.unique)
        batch = row.pop("cuts")
        if info is None:
            info = row
        require(row==info and batch, "different ground controls")
        checked.extend(batch)
        start += len(batch)
        if start >= row["length"]:
            require(start==row["length"], "extra cut")
            return dict(info,cuts=checked)


def schedule(case):
    # Reverse the length schedule and each length's launch order.
    lengths = (24,33,128,256,256,128,33,24) if case=="people-64" else (None,)*4
    for pair, length in enumerate(lengths):
        for side in (pair%2, 1-pair%2):
            yield dict(pair=pair, build=BUILDS[side], length=length)


def sample(root, item, data, digest):
    def invoke(folder):
        start = monotonic()
        raw, _ = run.invoke(folder, [run.PROBE,"sample"], data)
        return json.loads(raw,object_pairs_hook=report.unique), (monotonic()-start)*1000
    if item["length"] is None:
        return invoke(root)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        location = Path(tmp)/("x"*(item["length"]-len(tmp)-1))
        require(len(bytes(location)) == item["length"], "location length")
        path = location/run.PROBE
        path.parent.mkdir(parents=True)
        shutil.copy(root/run.PROBE,path)
        require(run.digest(path.read_bytes()) == digest, "different probe at location")
        return invoke(location)


def collect(work, emit, builds):
    unknown = (encode(dict(task="classes",source="@term Reader",query="±?who+Absent"))+"\n").encode()
    failures = [run.invoke(work/name,[CLIENT,"unknown"],unknown)[0] for name in BUILDS]
    require(len(set(failures))==1, "different name error")
    emit(dict(unknown=json.loads(failures[0])))
    records = history()
    for case in CASES:
        print(case,flush=True)
        data = payload(case)
        before, after = [cuts(work/name,case) for name in BUILDS[:2]]
        require(before == after, "different boundary comparison")
        originals = [run.invoke(work/name,[run.PROBE,"profile"],data)[0] for name in BUILDS[:2]]
        require(originals[0]==originals[1], "different original scan or evidence")
        answer = json.loads(originals[0],object_pairs_hook=report.unique)
        expected = check_result(case, answer["result"], answer["wire"], records)
        for name in BUILDS:
            run.invoke(work/name,[run.PROBE,"cross"],data+answer["wire"].encode()+b"\n")
        emit(dict(**expected, boundaries=before))
        for index in range(3):
            raw,_ = run.invoke(work/"observed",[CLIENT,"trace"],data)
            trace = json.loads(raw,object_pairs_hook=report.unique)
            require(trace.pop("result") == answer["result"] and trace.pop("wire") == answer["wire"],
                    "instrumented drift")
            emit(dict(case=case, profile=index, wire_sha256=expected["wire_sha256"], **trace))
        for item in schedule(case):
            name = item["build"]
            digest = builds[name]["executables"][run.PROBE]
            row, elapsed = sample(work/name,item,data,digest)
            require(row["wire"] == answer["wire"] and row["result"] == answer["result"]
                    and row["below"] is None, "changed timed answer")
            emit(dict(case=case,**item,process_ms=elapsed,probe=digest,
                      wire_sha256=expected["wire_sha256"],
                      **{k:row[k] for k in ("peak_kib","live_words","stages")}))


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in (*SOURCES,"../compare/results/scale.json")}


def measure(work, path, meta):
    from capacity import record
    def series(emit):
        emit(dict(meta, sources=sources(), load=os.getloadavg()))
        collect(work,emit,meta["builds"])
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    path = parser.parse_args().path.resolve()
    os.chdir(run.ROOT)
    require(not path.with_suffix(".sha256").exists(), "use a fresh location")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        measure(work,path,prepare(work))
    import signed_report
    print(json.dumps(signed_report.validate(path),indent=2))


if __name__ == "__main__":
    main()
