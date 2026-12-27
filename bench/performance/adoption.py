"""Step 44.4c. Compare the parent, isolated writer and cumulative build."""
from pathlib import Path
import json
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import short_search as short
from short_search import run, require, encode
import ground
import reliability_joins as joins

PARENT = "51e45c25c1274c8443bb2b97e082bcd30cc0ca86"
WRITER = ("canonical.ml", "mediate.ml", "search_keys.ml", "rules.mli",
          "infer.ml", "rules.ml", "derive.ml", "dune")
SIDES = ("base", "writer", "both")


def export(root, side):
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    if side != "base":
        for file in WRITER:
            name = "lib/tfl/" + file
            (root/name).write_bytes((run.ROOT/name).read_bytes())
    if side == "both":
        (root/ground.SUPPORT).write_bytes((run.ROOT/ground.SUPPORT).read_bytes())
    lock = run.build.check_versions(root)
    require(lock == run.report.baseline()[1]["builds"][0]["locked"], "different lock")
    return lock


def direct(root):
    # Compile the private file again under a test name, keeping the
    # installed library interface free of test hooks.
    path = root/"spelling"
    path.mkdir()
    (path/"printer.ml").write_text("open Tfl\n"+(root/"lib/tfl/search_keys.ml").read_text())
    driver = (HERE/"short_direct.ml").read_text()
    (path/"direct.ml").write_text(driver.replace("(* INSERT *)",
        "let module Printed = struct let signed, proposition = Printer.create count end in"))
    (path/"dune").write_text("(executable (name direct) (libraries tfl))\n")
    short.build(root, "spelling/direct.exe")
    result = run.invoke(root, ["_build/default/spelling/direct.exe"])[0].decode().strip()
    require(result == "35168 15460", "spelling coverage")
    return result


def interfaces(root):
    signatures = {}
    for module in ("infer", "rules", "derive", "support"):
        source = "lib/tfl/" + module + ".ml"
        if (root/(source+"i")).exists():
            source += "i"
        signatures[module] = subprocess.check_output(["ocamlc", "-I", "_build/default/lib/tfl/.tfl.objs/byte",
                                                      "-open", "Tfl", "-i", source], cwd=root)
    return signatures


def search(base, side):
    root = base/side
    short.client(root, False)
    short.build(root, "short/client.exe")
    trace = short.boards(root)
    signatures = interfaces(root)
    if side == "base":
        (base/"trace").write_bytes(trace)
    else:
        require(trace == (base/"trace").read_bytes(), "ordered trace")
        require(signatures == interfaces(base/"base"), "public interfaces")
    return dict(trace=run.digest(trace), length=len(trace), interfaces={k:run.digest(v) for k,v in signatures.items()},
                spellings=direct(root) if side != "base" else None,
                executable=run.digest((root/short.EXE).read_bytes()))


def release(root, side):
    lock = export(root, side)
    name = "test/evidence-v1.record"
    (root/name).write_bytes(run.committed(PARENT, name))
    folder = root/"probe"
    folder.mkdir()
    (folder/"probe.ml").write_bytes((HERE/"probe.ml").read_bytes())
    (folder/"dune").write_text("(executable (name probe) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"probe/probe.exe",
                    "bin/tfl_command.exe","bin/tfl_cli.exe"],cwd=root,check=True,timeout=600)
    stamp = run.identity.compiler(root,lock)
    require((root/"_build/default/lib/tfl/compiler_id.ml").read_text().strip()
            == f'let identity = "{stamp}"', "compiler stamp")
    direct_result = ground.direct(root)
    require(direct_result == "27660 ground comparisons", "ground coverage")
    return dict(stamp=stamp, pin=run.identity.fingerprint(stamp), grounding=direct_result,
                observer=joins.oracle.link(root), probe=run.digest((root/run.PROBE).read_bytes()))


def build(base):
    builds = {}
    for side in SIDES:
        print("building", side, flush=True)
        export(base/side, side)
        builds[side] = search(base, side)
        builds[side].update(release(base/("release-"+side), side))
    with (base/"builds.json").open("x") as out:
        print(encode(builds), file=out)


def roots(base):
    return [base/("release-"+s) for s in SIDES]


def frozen(base):
    original, writer, both = roots(base)
    return [run.check_processes([original, other], True) for other in (writer, both)]


FILES = [("PathsV1","stdlib/v1/paths.tfl"), ("Family","family.tfl")]
EXTRA = "review.csv"
DATA = b"one,two\n"


def fresh_project(base):
    from confirmation_install import PROJECT
    for root in roots(base):
        folder = root/"fresh"
        (folder/"stdlib/v1").mkdir(parents=True)
        for _,name in FILES:
            (folder/name).write_bytes((root/"examples"/name).read_bytes())
        manifest = json.loads((root/PROJECT).read_text())
        (folder/EXTRA).write_bytes(DATA)
        (folder/"logibra.json").write_text(encode(dict(manifest, data=[EXTRA])))


def approvals(base):
    from confirmation_install import GOAL, PROJECT
    builds = json.loads((base/"builds.json").read_text())
    stamp = [builds[s]["stamp"] for s in SIDES]
    require(len(set(stamp)) == 3, "stamps")
    def fresh_pin(identity):
        parts = ["logibra-project-0.1", identity, "core-0.1", "positive-rules-0.1",
                 "family.tfl", "max_work", "8000000", "2"]
        for owner,name in FILES:
            parts.extend([owner, name, (run.ROOT/"examples"/name).read_bytes()])
        return "sha256:" + run.identity.framed(parts+["1",EXTRA,DATA])
    family = list(map(run.identity.fingerprint, stamp))
    fresh = list(map(fresh_pin, stamp))
    wire = None
    checks = []
    for project,pins,foreign in [(PROJECT,family,fresh), ("fresh/logibra.json",fresh,family)]:
        reference = None
        accepted = refused = other = 0
        for i,root in enumerate(roots(base)):
            raw = run.invoke(root,[run.CLI,"check","--json",project])[0]
            check = json.loads(raw)
            require(check["fingerprint"] == pins[i] and check["project"]["compiler"] == stamp[i],
                    "predicted project")
            normalized = raw.replace(stamp[i].encode(),stamp[0].encode()).replace(pins[i].encode(),pins[0].encode())
            if reference is None:
                reference = raw
            require(normalized == reference, "check metadata")
            for j,pin in enumerate([*pins, foreign[i]]):
                # Export first so all replays use a known proof.
                for command in (["evidence","project-ask"],["project-ask"],["replay","project-ask"]):
                    args = [run.CLI,*command,"--expect-fingerprint",pin,project,GOAL]
                    payload = wire if command[0] == "replay" else b""
                    output,error = run.invoke(root,args,payload,0 if i == j else 2,i != j)
                    if i != j:
                        reason = "The current project does not match the expected build fingerprint"
                        require(not output and error == f"{command[0]}: different_build: {reason}\n".encode(),
                                "foreign approval")
                        if j == len(pins):
                            other += 1
                        else:
                            refused += 1
                        continue
                    elif command[0] == "evidence":
                        if wire is None:
                            wire = output
                        require(output == wire, "project proof")
                    elif command[0] == "replay":
                        expected_reply = (f"Verified modules against supplied inputs. Result yes. "
                                          f"Record size {len(wire)} bytes. Current build matched {pin}.\n")
                        require(output == expected_reply.encode(), "approved replay")
                    else:
                        require(output == b"yes\n", "approved verdict")
                    accepted += 1
        require((accepted,refused,other) == (9,18,9), "approval matrix")
        checks.append(dict(project=project, pins=pins, accepted=accepted, refused=refused, other_project=other,
                           proof=run.digest(wire), bytes=len(wire), check=run.digest(reference)))
    return checks


def sample(root, kind, n, previous=None, batch=1):
    old = json.loads(run.committed(run.BASE,"bench/compare/results/scale.json"))
    target = next(row["samples"][0] for row in old["series"] if row["tool"] == "Logibra"
                  and (row["series"], row["n"]) == (kind,n))
    data = (encode(dict(run.fixture(kind,n), batch=batch))+"\n").encode()
    sample, ms, outcome, current = run.observation(root,data,kind,n,target,previous)
    ref = next(r for r in run.report.baseline() if r.get("case") == f"{kind}-{n}" and "work" in r)
    require(all(outcome[k] == ref[k] for k in outcome), "historical answer")
    return data, sample, ms, outcome, current


def controls(base):
    from test_ground import Selections
    import unittest
    reports = frozen(base)
    fresh_project(base)
    checks = approvals(base)
    paths = roots(base)
    grid = {}
    for kind,n in run.GRID:
        answer = None
        for root in paths:
            data, _, _, outcome, answer = sample(root,kind,n,answer)
            if answer[1]:
                for other in paths:
                    if other != root:
                        run.invoke(other,[run.PROBE,"cross"],data + answer[1].encode() + b"\n")
        grid[f"{kind}-{n}"] = outcome
    for root in paths[:-1]:
        Selections.roots = [root, paths[-1]]
        result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Selections))
        require(result.wasSuccessful() and result.testsRun == 2 and not result.skipped, "selections")
    with (base/"controls.json").open("x") as out:
        print(encode(dict(processes=reports, projects=checks, grid=grid)), file=out)


def cases(base):
    from itertools import batched, chain
    paths = roots(base)
    changed = (("repeated-first", cases) for cases in batched(joins.cases(), 16))
    with (base/"rules.jsonl").open("x") as stream:
        for family, group in chain(joins.oracle.batches(), changed):
            reference = None
            for other in paths[:-1]:
                row = joins.oracle.compare_batch([other,paths[-1]], family, group)
                row.pop("metrics")
                require(reference is None or row == reference, "different rule traces")
                reference = row
            print(encode(row), file=stream, flush=True)


def installed(base):
    import confirmation_install as install
    root = base/"parent-src"
    export(root, "both")
    # Use the same external consumer and independent temporary prefix as 44.4.
    result = install.consumer(base, "parent")
    result["side"] = "both"
    command = str(base/"parent-install/bin/tfl")
    project = install.PROJECT
    current = json.loads((base/"builds.json").read_text())["both"]["pin"]
    result["pin"] = json.loads(run.invoke(root,[command,"check","--json",project])[0])["fingerprint"]
    require(result["pin"] == current, "installed compiler")
    with (base/"installed.json").open("x") as out:
        print(encode(result),file=out)


ORDER = ("base", "repeat", "writer", "both")
BATCH = 6
PROTOCOL = "adoption-protocol.md"


def schedule(reverse):
    for group in range(9):
        start = group % len(ORDER)
        group_order = ORDER[start:] + ORDER[:start]
        for role in group_order[::-1] if reverse else group_order:
            yield group, role


def measure(base):
    metadata = json.loads((base/"builds.json").read_text())
    for side in SIDES:
        for path,key in [(base/side/short.EXE,"executable"),
                         (base/("release-"+side)/run.PROBE,"probe")]:
            require(run.digest(path.read_bytes()) == metadata[side][key], "changed binary")
    placement = short.clock.editor_recheck.bind()
    cpu = placement["selected"]
    expected = None
    with (base/"samples.jsonl").open("x") as out:
        def emit(row):
            print(encode(row),file=out,flush=True)
        model = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                     if s.startswith("model name"))
        emit(dict(parent=PARENT, protocol=run.digest((HERE/PROTOCOL).read_bytes()),
                  platform=platform.platform(), cpu=model, python=platform.python_version(),
                  locked=run.build.check_versions(base/"both"),
                  builds=metadata, placement=placement, batch=BATCH))
        try:
            for reverse in (False, True):
                start = time.monotonic()
                for group, role in schedule(reverse):
                    side = "base" if role == "repeat" else role
                    quartet = short.quartet(base/side, cpu, None)
                    path = base/("release-"+side)
                    _, row, ms, proof, expected = sample(path, "path", 8, expected, BATCH)
                    emit(dict(reverse=reverse, group=group, role=role, search=quartet,
                              path=dict(process_ms=ms, answer=proof, stages=row["stages"],
                                        peak_kib=row["peak_kib"], live_words=row["live_words"])))
                    require(len(quartet["args"]) == 4 and all(x["refusal"] for x in quartet["args"]),
                            "work refusal")
                    require(time.monotonic() - start <= 900, "series time")
                emit(dict(finished=reverse, seconds=time.monotonic()-start))
        except Exception as exc:
            emit(dict(failed=str(exc)))
            raise


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir()
    build(folder)
    controls(folder)
    cases(folder)
    installed(folder)
    measure(folder)
