"""Step 40.5 private signed join trial on the locked Linux switch."""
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
import bindings
import ground
import report
import rule_model as model
import rule_oracle as oracle
import run
from bindings import replace
from common import encode, require

PARENT = "73beb22289f36854866a6fccb6612348a9017caf"
NAMES = ("reference", "combined", "indexed")


def prototype():
    source = bindings.prototype(True).decode()
    source = replace(source, "let saturate =", "let saturate,close =")
    source = replace(source, "  fun budget db plan evaluate ->",
                     "  let module Join = struct\n" + (HERE/"join_index.ml").read_text() +
                     "  end in\n  let run budget db plan evaluate =")
    source = replace(source, "evaluate rule (visit round rule)",
                     "evaluate round fired rule (visit round rule)")
    start = source.index("let close budget db rules =")
    end = source.index("let evidence db rules =", start)
    return (source[:start] + """  in
  (fun budget db plan evaluate ->
     run budget db plan (fun _ _ -> evaluate)),
  (fun budget db rules ->
     let plan = prepare budget db.ctx rules in
     run budget db plan (Join.dispatch budget db plan))

""" + source[end:]).encode()


def prepare(work):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                    *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    root = work/"fixture"
    ground.private_export(root)
    combined = bindings.fixture_commit(root, True)
    require(combined == "7b716f1c566c5c78cf99b8095e7e06ddd7a26255", "changed Step 40.4")
    git = ["git", "-C", str(root)]
    require(Path(os.environ["GIT_DIR"]).resolve() == root/".git", "private export only")
    (root/ground.SUPPORT).write_bytes(prototype())
    subprocess.run([*git, "add", "--", ground.SUPPORT], check=True)
    tree = run.build.output(*git, "write-tree")
    date = "1798171695 +0000"
    indexed = subprocess.check_output(
        [*git, "-c", "user.name=Benchmark", "-c", "user.email=benchmark@example.invalid",
         "commit-tree", tree, "-m", "Step 40.5 private build inputs"],
        env=dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date), text=True).strip()
    commits = dict(indexed=indexed, reference=run.BASE, combined=combined, control=combined)
    builds = {}
    for name, commit in commits.items():
        print("building", name, commit, flush=True)
        build, observer = oracle.setup(work/name, commit)
        builds[name] = dict(build=build, observer=observer)
        require(ground.signature(work/name) == ground.signature(work/"indexed"), "Support interface")
    return builds


def compare(work, directory, builds):
    names = ("reference", "indexed")
    roots = [work/k for k in names]
    oracle.compare_builds(directory/"rules.jsonl", roots, [builds[k]["build"] for k in names],
                          [builds[k]["observer"] for k in names], True)

CLIENT = "_build/default/joins/join_probe.exe"


def direct(root, negative=False):
    parent = run.committed(PARENT, ground.SUPPORT).decode()
    loop = parent[parent.index("let saturate "):parent.index("let close budget")]
    code = ("open Tfl\nopen Rule_syntax\nopen Support\n" +
            replace(loop, "let saturate ", "let legacy ") + (HERE/"join_probe.ml").read_text())
    folder = root/"joins"
    folder.mkdir(exist_ok=True)
    (folder/"join_probe.ml").write_text(code)
    (folder/"dune").write_text("(executable (name join_probe) (libraries tfl yojson))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "joins/join_probe.exe"],
                   cwd=root, check=True, timeout=600)
    out, error = run.invoke(root, [CLIENT], code=2 if negative else 0, stderr_expected=negative)
    return error.decode().strip() if negative else json.loads(out)

def extra_cases():
    # The signed masks from 40.3 use two names, below the dispatch cutoff.
    a, b, c, d = names = ["z", "longName", "u2", "last"]
    bits = [(s+"Direct", x, y) for s in ("+", "-") for x in (a,b) for y in (a,b)]
    paths = model.paths() + model.paths("-")
    for mask in range(256):
        facts = [edge for i, edge in enumerate(bits) if (mask >> i) & 1]
        yield model.Case("four", f"four-{mask}", names, facts, paths)
    x, y, z = model.X, model.Y, model.Z
    for mask in range(16):
        facts = [("+=", a, b), ("-=", a, b), ("+Direct", a, c), ("+Direct", a, c),
                 ("-Direct", b, d), ("-Direct", d, c)]
        facts.extend(edge for i, edge in enumerate(bits[:4]) if (mask >> i) & 1)
        rules = [([model.DIRECT, ("-Direct", x, z)], ("+Reach", y, z)),
                 ([model.DIRECT, ("-Direct", z, y)], ("-Reach", z, x)),
                 ([model.DIRECT, ("+Direct", z, x)], ("+Reach", z, y))]
        yield model.Case("alias", f"alias4-{mask}", names, facts, paths+rules)


def extra(work):
    from itertools import batched
    roots = [work/"reference", work/"indexed"]
    for cases in batched(extra_cases(), 16):
        yield oracle.compare_batch(roots, cases[0].family, cases)


def mutations(work):
    root = work/"negative"
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    path = root/ground.SUPPORT
    source = prototype().decode()
    path.write_text(source)
    expected = direct(root)
    edits = [
        ("p.symbol,p.positive,reverse,x", "p.symbol,true,reverse,x", "sign proof"),
        ("walk (bits land ((1 lsl half)-1)) start half;\n        walk (bits lsr half) (start+half) half",
         "walk (bits lsr half) (start+half) half; walk (bits land ((1 lsl half)-1)) start half",
         "order proof"),
        ("old lor (1 lsl i)", "(ignore old; 1 lsl i)", "alias proof"),
        ("pay budget t.due;", "pay budget (t.due+1);", "sign work"),
        ("t.reserve <= budget.remaining", "true", "sign failure"),
    ]
    for before, after, case in edits:
        try:
            path.write_text(replace(source, before, after))
            error = direct(root, True)
            require(case+" at " in error, error)
        finally:
            path.write_text(source)
        require(direct(root) == expected, "failed restoration")
        yield dict(change=after, mismatch=error, restored=True)

def controls(work):
    checks = [run.check_processes([work/"reference", work/name], True)
              for name in ("combined", "control")]
    require(checks[0] == checks[1], "different control")
    try:
        run.check_projects([work/"reference", work/"indexed"], False)
    except ValueError as error:
        require("strict comparison requires identical project IDs" in str(error), str(error))
    else:
        raise ValueError("changed build passed strict comparison")
    cases = {}
    for name in NAMES:
        root = work/name
        cases[name] = direct(root)
        bindings.client(root)
        observed = json.loads(run.invoke(root, [bindings.CLIENT, "checks"])[0])
        require(observed == dict(checks=4427, refusals=4388, overflow=2), "observer controls")
    require(cases["reference"] == cases["combined"] == cases["indexed"], "direct controls")
    return dict(combined=checks[0][1], direct=cases, observed=observed,
                signature=run.digest(ground.signature(work/"indexed")))


def instrument(source, indexed):
    # Each counter has a unique insertion point. Never time these copies.
    edits = [
        ("assignment values =", "assignment values = incr visits;"),
        ("pay budget price;", "pay budget price; incr visits;"),
        ("let parent = match lookup budget db key", "incr reads; let parent = match lookup budget db key"),
        ("let parent = match lookup budget db k with", "incr reads; let parent = match lookup budget db k with"),
        ("let visit (rule:rule) assignment", "incr scans; let visit (rule:rule) assignment"),
        ("let width = Array.length t.catalog", "incr scans; let width = Array.length t.catalog"),
    ]
    if indexed:
        edits.extend([
            ("let visit assignment =", "incr joins; let visit assignment = incr visits;"),
            ("match lookup budget db k with\n", "incr reads; match lookup budget db k with\n"),
            ("let probe (symbol,sign,reverse) i =", "let probe (symbol,sign,reverse) i = incr probes;"),
            ("incr seen;", "incr seen; incr keys;"),
            ("let prior = Option.value", "incr inserts; let prior = Option.value"),
            ("if bits<>0 then", "incr branches; if bits<>0 then"),
            ("let values = List.map (fun v ->", "incr diagonal; let values = List.map (fun v ->"),
            ("let index = snapshot db d in", """let index = snapshot db d in
          let words r = Obj.reachable_words (Obj.repr (d,db.by_key,r)) in
          let bytes = (words index - words ()) * (Sys.word_size/8) in
          peak := max !peak bytes; rows_max := max !rows_max (Hashtbl.length index);"""),
        ])
    for before, after in edits:
        source = replace(source, before, after)
    fields = "visits reads scans joins probes keys inserts branches diagonal peak rows_max".split()
    prefix = "".join("let "+f+" = ref 0\n" for f in fields)
    values = ";".join('"'+f+'",`Int !'+f for f in fields)
    return prefix+"let counts () = prerr_endline (Yojson.Basic.to_string (`Assoc ["+values+"]))\n"+source


def profiles(work, name):
    root = work/("profile-"+name)
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    source = instrument((work/name/ground.SUPPORT).read_text(), name == "indexed")
    (root/ground.SUPPORT).write_text(source)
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
            require(actual == expected, "changed counter output")
            yield dict(build=name, case=f"{kind}-{n}", trial=trial,
                       wire_sha256=run.digest(json.loads(actual)["wire"].encode()), **json.loads(counts))

def schedule():
    for kind, n in run.GRID:
        for trial in range(3):
            for name in NAMES[trial:]+NAMES[:trial]:
                yield kind, n, dict(case=f"{kind}-{n}", pair=trial, build=name,
                                    batch={2: 32, 4: 4}.get(n, 1))


def grid(work):
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    targets = {(s["series"], s["n"]): s["samples"][0] for s in history["series"]
               if s["tool"] == "Logibra"}
    original = {}
    for kind, n, item in schedule():
        name = item["build"]
        data = (encode(dict(run.fixture(kind, n), batch=item["batch"]))+"\n").encode()
        key = kind, n
        sample, elapsed, outcome, current = run.observation(
            work/name, data, kind, n, targets[key], original.get(key))
        original.setdefault(key, current)
        if sample["wire"] is not None:
            for peer in (NAMES[1:] if name == "reference" else ("reference",)):
                run.invoke(work/peer, [run.PROBE, "cross"], data+sample["wire"].encode()+b"\n")
        yield dict(**item, process_ms=elapsed, outcome=outcome,
                   **{k: sample[k] for k in ("peak_kib", "live_words", "stages")})


SOURCES = ("join-protocol.md", "joins.py", "join_probe.ml", "join_index.ml", "bindings.py",
           "binding_slots.ml", "bound.ml", "ground.py", "probe.ml", "rule_oracle.py", "run.py")


def measure(work, directory, builds, checks, negative, profiles):
    import joins_report
    header = report.read(directory/"rules.jsonl")[0]
    for name, entry in builds.items():
        for path, digest in entry["build"]["executables"].items():
            require(run.digest((work/name/path).read_bytes()) == digest, "changed executable")
    path = directory/"samples.jsonl"
    with path.open("x") as out:
        start = monotonic()

        def emit(row):
            print(encode(row), file=out, flush=True)
            require(monotonic()-start < 900, "measurement cap")

        try:
            emit(dict(parent=PARENT, builds=builds, flags=run.FLAGS, strict_v1=False,
                      controls=checks, negative=negative, profiles=profiles, load=os.getloadavg(),
                      sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES},
                      affinity=sorted(os.sched_getaffinity(0)),
                      **{k: header[k] for k in ("python", "cpu", "platform")}))
            print("rotating grid", flush=True)
            for row in grid(work):
                emit(row)
            print("grouped path", flush=True)
            ground.samples(dict(reference=work/"combined", control=work/"control",
                                prototype=work/"indexed"), emit)
            end = run.completion(monotonic()-start)
            result = joins_report.validate(directory, report.read(path)+[end])
            emit(end)
            return result
        except Exception as error:
            print(encode(dict(completed=False, error=str(error)[:1000],
                              timeout=isinstance(error, subprocess.TimeoutExpired))), file=out)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output directory")
    directory = parser.parse_args().directory.resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            builds = prepare(work)
            compare(work, directory, builds)
            with (directory/"extra.jsonl").open("x") as f:
                for row in extra(work):
                    print(encode(row), file=f, flush=True)
            checks = controls(work)
            negative = list(mutations(work))
            counts = [r for name in NAMES[1:] for r in profiles(work, name)]
            summary = measure(work, directory, builds, checks, negative, counts)
        except Exception as error:
            (directory/"failure.json").write_text(encode(dict(completed=False, error=str(error)[:1000])))
            raise
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
