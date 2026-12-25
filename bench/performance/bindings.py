"""Private Step 40.4 experiment. Run under the locked switch on Linux."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ground
import report
import rule_oracle as oracle
import run
from common import encode, require

PARENT = "68dcb6f02933a32456e5515bf5dd905e8d00d9f5"
VARIANTS = ("reference", "slots", "bound", "combined")
CLIENT = "_build/default/bindings/binding_probe.exe"


def replace(source, before, after):
    require(source.count(before) == 1, before)
    return source.replace(before, after)


def module(source):
    # Reuse the exact validation path of the corresponding build.
    body = source[source.index("let instantiate "):source.index("(* An instance reads")]
    body = replace(body, "let instantiate budget p assignment", "let instantiate_key budget p make")
    body = replace(body, "ground p assignment", "make ()")
    return body + (HERE/"binding_slots.ml").read_text()


def prototype(bound):
    source = (ground.prototype() if bound else run.committed(PARENT, ground.SUPPORT)).decode()
    source = replace(source, "let saturate budget db plan evaluate =",
                     "let saturate =\n  let module Slots = struct\n" + module(source) +
                     "  end in\n  fun budget db plan evaluate ->")
    source = replace(source, "  let rec loop round =", """
  let visit = if plan.instances < 16 then fire budget db plan fired
              else Slots.dispatch budget db plan fired in
  let rec loop round =""")
    return replace(source, "evaluate rule (fire budget db plan fired round rule)",
                   "evaluate rule (visit round rule)").encode()


def fixture_commit(root, bound):
    # ground.private_export already selected the disposable object store.
    git = ["git", "-C", str(root)]
    require(Path(os.environ["GIT_DIR"]).resolve() == root/".git", "private export only")
    (root/ground.SUPPORT).write_bytes(prototype(bound))
    subprocess.run([*git, "add", "--", ground.SUPPORT], check=True)
    tree = run.build.output(*git, "write-tree")
    date = "1798171695 +0000"
    return subprocess.check_output(
        [*git, "-c", "user.name=Benchmark", "-c", "user.email=benchmark@example.invalid",
         "commit-tree", tree, "-m", "Step 40.4 private build inputs"],
        env=dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date), text=True).strip()


def prepare(work):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                    *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    root = work/"fixture"
    bound = ground.private_export(root)
    commits = dict(reference=run.BASE, slots=fixture_commit(root, False), bound=bound,
                   combined=fixture_commit(root, True), control=bound)
    builds = {}
    for name, commit in commits.items():
        print("building", name, commit, flush=True)
        build, observer = oracle.setup(work/name, commit)
        builds[name] = dict(build=build, observer=observer)
        require(ground.signature(work/name) == ground.signature(work/"reference"), "public signature")
    return builds

def comparisons(work, directory, builds):
    for name in ("slots", "combined"):
        names = ["reference", name]
        print("checking", name, flush=True)
        roots = [work/n for n in names]
        oracle.compare_builds(directory/(name+".jsonl"), roots, [builds[n]["build"] for n in names],
                              [builds[n]["observer"] for n in names], True)


def client(root):
    # Embed the public saturate loop from the parent as a local reference.
    parent = run.committed(PARENT, ground.SUPPORT).decode()
    legacy = parent[parent.index("let saturate "):parent.index("let close budget")]
    source = (root/ground.SUPPORT).read_text()
    code = ("open Tfl\nopen Rule_syntax\nopen Support\n" +
            replace(legacy, "let saturate ", "let legacy ") +
            "module Raw = struct\n" + module(source) + "\nend\n" +
            (HERE/"binding_probe.ml").read_text())
    folder = root/"bindings"
    folder.mkdir(exist_ok=True)
    (folder/"binding_probe.ml").write_text(code)
    (folder/"dune").write_text("(executable (name binding_probe) (libraries tfl yojson unix))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "bindings/binding_probe.exe"],
                   cwd=root, check=True, timeout=600)
    return run.digest((root/CLIENT).read_bytes())

def check_clients(work):
    outcomes = {}
    for name in ("reference", "slots", "combined"):
        root = work/name
        image = client(root)
        output = run.invoke(root, [CLIENT, "checks"])[0]
        outcomes[name] = dict(executable=image, tests=json.loads(output))
    require(all(x["tests"] == outcomes["reference"]["tests"] for x in outcomes.values()),
            "different direct controls")
    return outcomes


def negative(work):
    root = work/"negative"
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    path = root/ground.SUPPORT
    original = prototype(True).decode()
    path.write_text(original)

    def invoke(failure=False):
        client(root)
        return run.invoke(root, [CLIENT, "checks"], code=2 if failure else 0, stderr_expected=failure)

    baseline = invoke()
    changes = [("if p.reverse then b,a else a,b", "a,b", "reverse"),
               ("pay budget price;", "pay budget (price+1);", "catalog"),
               ("Constant a -> a", "Constant _ -> values.(0).key", "fixed")]
    records = []
    for before, after, case in changes:
        try:
            path.write_text(replace(original, before, after))
            _, error = invoke(True)
            require(("different "+case+" at ").encode() in error, error)
        finally:
            path.write_text(original)
        require(invoke() == baseline, "mutation not restored")
        records.append(dict(change=after, mismatch=error.decode().strip(), restored=True))
    return records


def profiles(work, name):
    # Profile a separate client. Count only rule fields, excluding the final query.
    root = work/("profile-"+name)
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    source = (work/name/ground.SUPPORT).read_text()
    prefix = """let calls = ref 0 and visits = ref 0 and lists = ref 0 and plans = ref 0
let counts () =
  prerr_endline (Yojson.Basic.to_string (\x60List
    (List.map (fun x -> \x60Int !x) [visits;calls;lists;plans])))
"""
    source = replace(source, "assignment values =", "assignment values = incr visits; incr lists;")
    source = replace(source, "let key = instantiate budget p values in",
                     "incr calls; let key = instantiate budget p values in")
    source = replace(source, "let conclusion = instantiate budget rule.output values in",
                     "incr calls; let conclusion = instantiate budget rule.output values in")
    if name == "combined":
        source = replace(source, "pay budget price;", "pay budget price; incr visits;")
        source = replace(source, "let k = make () in", "incr calls; let k = make () in")
        source = replace(source, "let materialize () =", "let materialize () = incr lists;")
        source = replace(source, "else Some t", "else (incr plans; Some t)")
    (root/ground.SUPPORT).write_text(prefix+source)
    probe = root/"probe"
    probe.mkdir()
    (probe/"dune").write_bytes((work/name/"probe/dune").read_bytes())
    (probe/"probe.ml").write_text(replace((HERE/"probe.ml").read_text(), "let r = solve req p in",
                                            "let r = solve req p in Support.counts ();"))
    subprocess.run(["dune", "build", *run.FLAGS, "probe/probe.exe"],
                   cwd=root, check=True, timeout=600)
    for kind, n in run.GRID:
        if kind == "people" or n > 8:
            continue
        data = (encode(run.fixture(kind, n))+"\n").encode()
        expected = run.invoke(work/"reference", [run.PROBE, "profile"], data)[0]
        for trial in range(3):
            actual, counts = run.invoke(root, [run.PROBE, "profile"], data, stderr_expected=True)
            require(actual == expected, "counter build changed output")
            visits, calls, lists, plans = json.loads(counts)
            yield dict(build=name, case=f"{kind}-{n}", trial=trial, visits=visits,
                       calls=calls, lists=lists, plans=plans,
                       wire_sha256=run.digest(json.loads(actual)["wire"].encode()))

def grid_order():
    for kind, n in run.GRID:
        for trial in range(3):
            for name in VARIANTS[trial:]+VARIANTS[:trial]:
                yield kind, n, trial, name, {2: 32, 4: 4}.get(n, 1)


def grid(work):
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    targets = {(s["series"], s["n"]): s["samples"][0] for s in history["series"]
               if s["tool"] == "Logibra"}
    original = {}
    for kind, n, trial, name, size in grid_order():
        key = (kind, n)
        data = (encode(dict(run.fixture(kind, n), batch=size))+"\n").encode()
        sample, duration, outcome, current = run.observation(
            work/name, data, kind, n, targets[key], original.get(key))
        original.setdefault(key, current)
        if sample["wire"] is not None:
            peers = VARIANTS[1:] if name == "reference" else ("reference",)
            for peer in peers:
                run.invoke(work/peer, [run.PROBE, "cross"], data+sample["wire"].encode()+b"\n")
        yield dict(case=f"{kind}-{n}", pair=trial, build=name, batch=size,
                   process_ms=duration, outcome=outcome,
                   **{k: sample[k] for k in ("peak_kib", "live_words", "stages")})


def preflight(work):
    bound = [run.check_processes([work/"reference", work/k], True) for k in ("bound", "control")]
    require(bound[0] == bound[1], "bound control drift")
    for name in ("bound", "slots", "combined"):
        try:
            run.check_projects([work/"reference", work/name], False)
        except ValueError as exc:
            require("strict comparison requires identical project IDs" in str(exc), str(exc))
        else:
            raise ValueError("unexpected strict pass")
    print("direct controls", flush=True)
    clients = check_clients(work)
    print("negative controls", flush=True)
    changes = negative(work)
    return dict(bound=bound[0][1], clients=clients, negative=changes,
                signature=run.digest(ground.signature(work/"reference")))


def counters(work):
    return [p for n in ("bound", "combined") for p in profiles(work, n)]


def micro(root):
    for repeat in range(3):
        for direction in ("forward", "reverse"):
            lines = run.invoke(root, [CLIENT, direction])[0].splitlines()
            for line in lines:
                yield dict(repeat=repeat, order=direction, **json.loads(line))
    for line in run.invoke(root, [CLIENT, "scale"])[0].splitlines():
        yield json.loads(line)

SOURCES = ("bindings-protocol.md", "bindings.py", "binding_probe.ml", "binding_slots.ml",
           "bound.ml", "ground.py", "probe.ml", "rule_oracle.py", "run.py")


def measure(work, directory, builds, checks, counts):
    import bindings_report
    header = report.read(directory/"slots.jsonl")[0]
    for name, entry in builds.items():
        root = work/name
        for path, digest in entry["build"]["executables"].items():
            require(run.digest((root/path).read_bytes()) == digest, "changed binary")
        if name in checks["clients"]:
            require(run.digest((root/CLIENT).read_bytes()) == checks["clients"][name]["executable"],
                    "changed test client")
    path = directory/"samples.jsonl"
    with path.open("x") as output:
        start = monotonic()

        def emit(row):
            print(encode(row), file=output, flush=True)
            require(monotonic()-start < 900, "comparison cap")

        try:
            emit(dict(parent=PARENT, builds=builds, controls=checks, flags=run.FLAGS, strict_v1=False,
                      profiles=counts, load=os.getloadavg(), affinity=sorted(os.sched_getaffinity(0)),
                      sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES},
                      **{key: header[key] for key in ("python", "cpu", "platform")}))
            print("preparation sweep", flush=True)
            for row in micro(work/"reference"):
                emit(row)
            print("grid", flush=True)
            for row in grid(work):
                emit(row)
            print("grouped comparison", flush=True)
            ground.samples(dict(reference=work/"bound", control=work/"control",
                                prototype=work/"combined"), emit)
            end = run.completion(monotonic()-start)
            result = bindings_report.validate(directory, report.read(path)+[end])
            emit(end)
            return result
        except Exception as error:
            print(encode(dict(completed=False, error=str(error)[:1000],
                              timeout=isinstance(error, subprocess.TimeoutExpired))),
                  file=output, flush=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output directory")
    args = parser.parse_args()
    directory = args.directory.resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            builds = prepare(work)
            comparisons(work, directory, builds)
            checks = preflight(work)
            counts = counters(work)
            result = measure(work, directory, builds, checks, counts)
        except Exception as error:
            (directory/"failure.json").write_text(encode(dict(completed=False, error=str(error)[:1000])))
            raise
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
