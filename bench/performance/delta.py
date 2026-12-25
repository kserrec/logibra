"""Step 40.6 private incremental support comparison. See delta-protocol.md."""
import argparse
from itertools import batched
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
import joins
import report
import rule_model as model
import rule_oracle as oracle
import run
from bindings import replace
from common import encode, require

PARENT = "d11eeb601a8db1df87f84e53c7f7d9c7207ac453"
NAMES = ("reference", "indexed", "delta")


def prototype():
    # Share 40.5 admission, pricing, bit order and exact proof construction.
    source = joins.prototype().decode()
    fragment = (HERE/"delta_index.ml").read_text()
    start = source.index("(* A signed row")
    edge = source.index("let edge p =", start)
    indexed = source.index("let indexed budget", edge)
    batch = source.index("  let batch = ref []", indexed)
    loop = source.index("  for i=0 to width-1 do", batch)
    pay = source.index("  pay budget t.due;", loop)
    dispatch = source.index("let dispatch budget db plan =", pay)
    end = source.index("  end in\n  let run budget db plan evaluate =", dispatch)
    split = fragment.index("(* The original loop")
    source = (source[:start] + source[edge:indexed] + fragment[:split] +
              "let indexed budget db d rows fired round (r:rule) t =\n" + source[batch:loop] +
              "  matches (Array.length d.roots) rows round t visit;\n" +
              source[pay:dispatch] + fragment[split:] + source[end:])
    source = replace(source, "let run budget db plan evaluate =",
                     "let run budget db plan (evaluate,notify) =")
    source = replace(source, "if lookup budget db key=[] then changed := true;",
                     "if lookup budget db key=[] then (changed := true; notify round key);")
    return replace(source, "(fun _ _ -> evaluate)),",
                   "((fun _ _ -> evaluate),(fun _ _ -> ()))),").encode()


def commit(root, step, source):
    git = ["git", "-C", str(root)]
    require(Path(os.environ["GIT_DIR"]).resolve() == root/".git", "private export only")
    (root/ground.SUPPORT).write_bytes(source)
    subprocess.run([*git, "add", "--", ground.SUPPORT], check=True)
    tree = run.build.output(*git, "write-tree")
    date = "1798171695 +0000"
    return subprocess.check_output(
        [*git, "-c", "user.name=Benchmark", "-c", "user.email=benchmark@example.invalid",
         "commit-tree", tree, "-m", "Step "+step+" private build inputs"],
        env=dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date), text=True).strip()


def prepare(work):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                    *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    root = work/"fixture"
    ground.private_export(root)
    indexed = commit(root, "40.5", joins.prototype())
    require(indexed == "55036b378764627289ddc4d16b5432b8afb6affa", "changed 40.5 build")
    commits = dict(reference=run.BASE, delta=commit(root, "40.6", prototype()),
                   indexed=indexed, control=indexed)
    builds = {}
    for name, revision in commits.items():
        print("building", name, revision, flush=True)
        build, observer = oracle.setup(work/name, revision)
        builds[name] = dict(build=build, observer=observer)
        require(ground.signature(work/name) == ground.signature(work/"reference"), "Support interface")
    return builds


def arrivals():
    # Independently vary the time of arrival of both conditions. Even
    # initially present facts acquire a later alternative in round one.
    x, y, z = model.X, model.Y, model.Z
    a, b, c, other = names = ["a", "b", "c", "longer"]
    for mask in range(64):
        shared, name = (x, a) if mask & 4 else (y, b)
        sign = "-" if mask & 8 else "+"
        relation = sign+"Missing"
        second = (relation, z, shared) if mask & 16 else (relation, shared, z)
        u, v = (c, name) if mask & 16 else (name, c)
        facts = [("+Spare", a, b), ("-Spare", u, v)]
        if mask & 1:
            facts.append(("+Direct", a, b))
        if mask & 2:
            facts.append((relation, u, v))
        if mask & 32:
            facts.append(("+=", name, other))
        rules = [([("+Spare", x, y)], model.DIRECT),
                 ([("-Spare", x, y)], (relation, x, y)),
                 ([model.DIRECT, second], ("+Reach", x, z)),
                 ([model.REACH], model.REACH)]
        yield model.Case("arrivals", f"arrival-{mask}", names, facts, rules)


def compare(work, directory, builds):
    names = ("reference", "delta")
    roots = [work/k for k in names]
    oracle.compare_builds(directory/"rules.jsonl", roots, [builds[k]["build"] for k in names],
                          [builds[k]["observer"] for k in names], True)
    start = monotonic()
    for path, examples in (("extra", joins.extra_cases()), ("arrivals", arrivals())):
        with (directory/(path+".jsonl")).open("x") as f:
            for cases in batched(examples, 16):
                row = oracle.compare_batch(roots, cases[0].family, cases)
                print(encode(row), file=f, flush=True)
                require(monotonic()-start < 900, "supplemental comparison cap")


def controls(work):
    copies = [run.check_processes([work/"reference", work/name], True)
              for name in ("indexed", "control")]
    require(copies[0] == copies[1], "different control")
    try:
        run.check_projects([work/"reference", work/"delta"], False)
    except ValueError as error:
        require("strict comparison requires identical project IDs" in str(error), str(error))
    else:
        raise ValueError("changed build passed strict comparison")
    direct, observed = {}, {}
    for name in NAMES:
        root = work/name
        direct[name] = joins.direct(root)
        bindings.client(root)
        observed[name] = json.loads(run.invoke(root, [bindings.CLIENT, "checks"])[0])
        require(observed[name] == dict(checks=4427, refusals=4388, overflow=2), "observer controls")
    require(direct["reference"] == direct["indexed"] == direct["delta"], "direct controls")
    return dict(indexed=copies[0][1], direct=direct, observed=observed,
                signature=run.digest(ground.signature(work/"delta")))


EDITS = [
    ("if use_j then right", "if use_j then 0", 1),
    ("right land (1 lsl i) = 0", "right land (1 lsl i) >= 0", 5),
    ("b.all.(shared)", "fresh b right shared", 2),
    ("id::_ -> k,id", "(_::_ as ids) -> k,List.hd (List.rev ids)", 1),
    ("pay budget t.due;", "pay budget (t.due+1);", "sign work at 8000000"),
    ("t.reserve <= budget.remaining", "true", "sign failure at 2890"),
]


def mutations(work):
    root = work/"negative"
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    path = root/ground.SUPPORT
    source = prototype().decode()
    path.write_text(source)
    expected = joins.direct(root)
    cases = list(arrivals())

    def check(case):
        oracle.link(root)
        oracle.compare(case, oracle.invoke(root, "solve", [case.request()])[0], model.predict(case))

    for before, after, target in EDITS:
        if isinstance(target, int):
            case = cases[target]
            data = (encode(case.request())+"\n").encode()
            check(case)
        try:
            path.write_text(replace(source, before, after))
            if isinstance(target, int):
                oracle.link(root)
                _, err = run.invoke(root, [oracle.PROBE, "solve"], data, code=2, stderr_expected=True)
                message = err.decode().strip()
                require('Failure("observer changed evidence")' in message, message)
            else:
                message = joins.direct(root, True)
                require(target in message, message)
        finally:
            path.write_text(source)
        if isinstance(target, int):
            check(case)
        else:
            require(joins.direct(root) == expected, "failed restoration")
        yield dict(change=after, target=target, mismatch=message, restored=True)


def instrument(source):
    source = joins.instrument(source, False)
    for before, after in [
        ("let visits = ref 0", "let idle = ref 0\nlet visits = ref 0"),
        ('"visits",', '"idle",`Int !idle;"visits",'),
        ("let visit assignment =", "incr joins; let visit assignment = incr visits;"),
        ("match lookup budget db k with\n", "incr reads; match lookup budget db k with\n"),
        ("if bits<>0 then", "incr branches; if bits<>0 then"),
        ("let values = List.map (fun v ->", "incr diagonal; let values = List.map (fun v ->"),
        ("let insert d index round key =", "let insert d index round key = incr keys;"),
        ("let bit = 1 lsl i in", "incr inserts; let bit = 1 lsl i in"),
        ("iter left (fun i -> iter", "if left=0 then incr idle;\n      iter left (fun i -> iter"),
        ("if left lor right <> 0 then",
         "if left lor right = 0 then incr idle;\n      if left lor right <> 0 then"),
        ("else r.added.(i) in\n  let a", "else (incr probes; r.added.(i)) in\n  let a"),
        ("iter a.added.(i)", "iter (incr probes; a.added.(i))"),
        ("(a.all.(i) land relevant)", "((incr probes; a.all.(i)) land relevant)"),
        ("then b.all.(shared)", "then (incr probes; b.all.(shared))"),
        ("d,snapshot db d plan.rules", """let index = snapshot db d plan.rules in
      let words r = Obj.reachable_words (Obj.repr (d,db.by_key,plan.rules,r)) in
      peak := (words index - words ()) * (Sys.word_size/8);
      rows_max := 2 * Array.length d.roots * Hashtbl.length index;
      d,index"""),
    ]:
        source = replace(source, before, after)
    return source


def profiles(work):
    yield from joins.profiles(work, "indexed")
    root = work/"profile-delta"
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    source = instrument((work/"delta"/ground.SUPPORT).read_text())
    (root/ground.SUPPORT).write_text(source)
    probe = root/"probe"
    probe.mkdir()
    (probe/"dune").write_bytes((work/"delta/probe/dune").read_bytes())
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
            yield dict(build="delta", case=f"{kind}-{n}", trial=trial,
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


SOURCES = ("delta-protocol.md", "delta.py", "delta_index.ml", "rule_model.py", "rule_probe.ml",
           "binding_probe.ml", *joins.SOURCES)


def measure(work, directory, builds, checks, negative, counts):
    import delta_report
    header = report.read(directory/"rules.jsonl")[0]
    for name, entry in builds.items():
        for path, digest in entry["build"]["executables"].items():
            require(run.digest((work/name/path).read_bytes()) == digest, "changed executable")
        require(run.digest((work/name/oracle.PROBE).read_bytes()) == entry["observer"],
                "changed observer")
    path = directory/"samples.jsonl"
    with path.open("x") as out:
        start = monotonic()

        def emit(row):
            print(encode(row), file=out, flush=True)
            require(monotonic()-start < 900, "measurement cap")

        try:
            emit(dict(parent=PARENT, builds=builds, flags=run.FLAGS, strict_v1=False,
                      controls=checks, negative=negative, profiles=counts, load=os.getloadavg(),
                      sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES},
                      affinity=sorted(os.sched_getaffinity(0)),
                      **{k: header[k] for k in ("python", "cpu", "platform")}))
            print("rotating grid", flush=True)
            for row in grid(work):
                emit(row)
            print("grouped path", flush=True)
            ground.samples(dict(reference=work/"indexed", control=work/"control",
                                prototype=work/"delta"), emit)
            end = run.completion(monotonic()-start)
            result = delta_report.validate(directory, report.read(path)+[end])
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
            checks = controls(work)
            negative = list(mutations(work))
            counts = list(profiles(work))
            summary = measure(work, directory, builds, checks, negative, counts)
        except Exception as error:
            (directory/"failure.json").write_text(encode(dict(completed=False, error=str(error)[:1000])))
            raise
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
