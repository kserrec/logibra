"""Private Step 40.7 trials. Run under the locked switch, in a checkout with history."""
import argparse
from hashlib import sha256
from itertools import batched
import json
import os
from pathlib import Path
from random import Random
import sqlite3
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import delta
import delta_report
import ground
import joins
import joins_report
import report
import rule_model as model
import rule_oracle as oracle
import run
import scale
import capacity_model as cm
from bindings import replace
from common import encode, require

PARENT = "996326df67ce412d0362929448f5bc041df0a68e"
SEED = int.from_bytes(sha256(("logibra-holdout-40"+PARENT).encode()).digest()[:8], "big")
CLIENT = "_build/default/capacity/client.exe"
STRICT = ("reference", "delta")
EXTENDED = ("original", "funded")
SERIES = ("capacity", "grid", "paired", "rules", "extra", "arrivals", "holdout")
SOURCES = ("capacity-protocol.md", "capacity.py", "capacity_model.py", "capacity_probe.ml",
           "identity.py", "../compare/scale.py", "../compare/common.py", "../../release/build.py",
           *delta.SOURCES)


def link(root, counters=False):
    folder = root/"capacity"
    folder.mkdir(exist_ok=True)
    prefix = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    source = (HERE/"capacity_probe.ml").read_text()
    if counters:
        # Inspect just the ordered answers even if the proof cannot be
        # checked. Keep this projection out of the measured builds.
        source = replace(source, "let status,wire = match answer with",
                         """Support.counts ();
  let matrix = List.map (fun (r:Support_query.row) ->
      let values = List.map (fun (_, (name,_)) -> `String name) r.binding in
      `List [`Int r.index; `List values; `String (Support.name r.state)])
      (Result.get_ok answer).rows in
  prerr_endline (J.to_string (`List matrix));
  let status,wire = match answer with""")
    (folder/"client.ml").write_text(prefix+"\n"+source)
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "capacity/client.exe"],
                   cwd=root, check=True, timeout=600)
    return run.digest((root/CLIENT).read_bytes())


def profile_client(root):
    # Count the shared request/proof node budget even if inspection
    # refuses. Preserve the original limits and propagate every error.
    path = root/"lib/tfl/evidence.ml"
    writer = "C.write_Evidence_data_evidence measured evidence"
    path.write_text(replace(path.read_text(), writer, """Fun.protect
    ~finally:(fun () -> prerr_endline (string_of_int (J.max_nodes-measured.budget.nodes)))
    (fun () -> C.write_Evidence_data_evidence measured evidence)"""))
    return link(root, True)


def prepare(work):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                    *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    root = work/"fixture"
    ground.private_export(root)
    require(Path(os.environ["GIT_DIR"]).resolve() == root/".git", "scratch builds only")
    indexed = delta.commit(root, "40.5", joins.prototype())
    current = delta.commit(root, "40.6", delta.prototype())
    require((indexed, current) == (joins_report.INDEXED, delta_report.DELTA), "prototype revisions")

    # Change only the two clamps on explicitly supplied work. Neither
    # default is raised. The release package never uses these objects.
    for filename in ("rule_syntax.ml", "evidence.ml"):
        path = root/"lib/tfl"/filename
        path.write_text(replace(path.read_text(), "min max_work Derive.default_max_work",
                                "min max_work "+str(cm.PRIVATE)))
        subprocess.run(["git", "-C", str(root), "add", "--", str(path)], check=True)
    commits = dict(reference=run.BASE, control=run.BASE, indexed=indexed, delta=current,
                   original=delta.commit(root, "40.7", run.committed(run.BASE, ground.SUPPORT)),
                   funded=delta.commit(root, "40.7", delta.prototype()))
    builds = {}
    for name, commit in commits.items():
        print("building", name, commit, flush=True)
        folder = work/name
        build, observer = oracle.setup(folder, commit)
        client = link(folder)
        stamp = run.identity.compiler(folder, build["locked"])
        signature = run.digest(ground.signature(folder))
        require(signature == "77ce8b52ab6b60c6ccb8a47ac13c3bdcbe0c70b51c834872b5ffb10928044647",
                "Support interface")
        builds[name] = dict(build=build, observer=observer, client=client, signature=signature,
                            compiler=stamp, fingerprint=run.identity.fingerprint(stamp))
    counters = work/"profile-funded"
    counters.mkdir()
    run.build.unpack_source(counters, commits["funded"])
    path = counters/ground.SUPPORT
    path.write_text(delta.instrument(path.read_text()))
    return dict(builds=builds, profile=profile_client(counters))


def holdout():
    require(SEED == 9242377688007509663, "holdout seed")
    yield from model.seeded(SEED)
    rng = Random(SEED)
    x, y, z = model.X, model.Y, model.Z
    for trial in range(16):
        names = ["source", "u2", "middle", "v"]
        rng.shuffle(names)
        facts = [(rng.choice(["+Direct", "-Direct"]), rng.choice(names), rng.choice(names))
                 for _ in range(5)]
        facts.extend([("+Direct", names[0], names[1]), ("-Direct", names[1], names[2])])
        facts.append(rng.choice(facts))
        if trial % 2:
            facts.append(("+=", names[0], names[-1]))
        rng.shuffle(facts)
        rules = model.paths()+model.paths("-")+[
            ([model.REACH, ("-Reach", y, z)], ("+Spare", x, z)),
            ([model.REACH, ("+Reach", y, z)], ("-Spare", x, z))]
        rng.shuffle(rules)
        yield model.Case("mixed", f"mixed-{trial}", names, facts, rules)


def compare(work, directory, meta):
    builds = meta["builds"]
    for name in ("control", "indexed", *EXTENDED):
        _, change = run.check_processes([work/"reference", work/name], name != "control")
        if name != "control":
            require(change["old_pin"] == "different_build" and
                    change["compiler"] == builds[name]["compiler"], "different project")
    start = monotonic()
    delta.compare(work, directory, builds)
    require(monotonic()-start < 900, "rule comparison cap")
    with (directory/"holdout.jsonl").open("x") as out:
        for cases in batched(holdout(), 8):
            row = oracle.compare_batch([work/n for n in STRICT], "holdout", cases)
            print(encode(row), file=out, flush=True)
            require(monotonic()-start < 900, "rule comparison cap")
    meta["rule_seconds"] = monotonic()-start
    return list(delta.profiles(work))


def request(kind, n):
    return (encode(cm.fixture(kind, n))+"\n").encode()


def sample(root, data, limit, profile=False):
    start = monotonic()
    out, err = run.invoke(root, [CLIENT, "sample", str(limit)], data, stderr_expected=profile)
    process_ms = 1000*(monotonic()-start)
    info, wire = out.split(b"\n", 1)
    row = json.loads(info, object_pairs_hook=report.unique)
    require(len(wire) == row["bytes"] <= cm.BYTES, "record length")
    row.update(wire_sha256=run.digest(wire) if wire else None, process_ms=process_ms)
    if profile:
        traversal, matrix, nodes = err.splitlines()
        row["profile"] = dict(json.loads(traversal, object_pairs_hook=report.unique),
                              evidence_nodes=int(nodes), matrix_sha256=run.digest(matrix))
    return row, wire


def verify_wire(wire, expected):
    if wire != expected:
        pos = next((i for i, (a, b) in enumerate(zip(wire, expected)) if a != b),
                   min(len(wire), len(expected)))
        raise ValueError(f"independent evidence mismatch at byte {pos}")


def mutations(wire):
    """Dense graph, with several previously proved reasons for each diagonal."""
    for edit in ("older", "missing", "binding", "round", "alternative", "order", "work"):
        record = json.loads(wire)
        selection = record["evidence"][1]
        steps = selection["evidence"]["steps"]
        rows = selection["rows"]
        last = steps[-1]["reason"][1]
        if edit == "older":
            key, current = last["parents"][0]
            earlier = [s["id"] for s in steps if s["conclusion"] == key and
                       s["reason"][1]["round"] < last["round"]]
            require(earlier[-1] == current and len(earlier) >= 2, "no older witness")
            last["parents"][0][1] = earlier[-2]
        elif edit == "missing":
            last["parents"].pop()
        elif edit == "binding":
            last["binding"][1][1] = last["binding"][2][1]
        elif edit == "round":
            last["round"] -= 1
        elif edit == "alternative":
            rows[-1]["checks"][0]["support"].pop(0)
        elif edit == "order":
            rows[0], rows[1] = rows[1], rows[0]
        elif edit == "work":
            selection["work"] += 1
        changed = encode(record).encode()
        try:
            verify_wire(changed, wire)
        except ValueError:
            yield edit, changed
        else:
            raise ValueError("missed mutation "+edit)


def anchors(work):
    wires = {}
    for kind in cm.STARTS:
        data = request(kind, 4)
        previous = None
        for name in (*STRICT, *EXTENDED):
            row, wire = sample(work/name, data, cm.STRICT)
            require(row["status"] == "complete", "small control")
            modelled, expected = cm.predict(kind, 4, row["index"])
            verify_wire(wire, expected)
            if previous is not None:
                verify_wire(wire, previous)
            previous = wire
        item = dict(kind=kind, input_sha256=run.digest(data), model=modelled)
        wires[kind] = wire
        if kind == "dense":
            edits = dict(mutations(wire))
            stale = wires["cycle"]
            payload = data+b"\n".join((wire, *edits.values(), stale))+b"\n"
            for name in (*STRICT, *EXTENDED):
                out, _ = run.invoke(work/name, [CLIENT, "negative", str(len(edits))], payload)
                require(not out, "negative output")
            item["rejected"] = {k: run.digest(v) for k, v in edits.items()}
            item["stale"] = run.digest(stale)
        yield item


def schedule(kind, n):
    builds = (*STRICT, *EXTENDED) if n == cm.STARTS[kind] else (*STRICT, "funded")
    for trial in range(3):
        for build in builds[trial:]+builds[:trial]:
            limit = cm.STRICT if build in STRICT else cm.PRIVATE
            yield dict(kind=kind, n=n, build=build, trial=trial, limit=limit)


def outcome(row):
    return {k: v for k, v in row.items() if k not in
            ("process_ms", "stages", "wall_ms", "cpu_ms", "allocated", "peak_kib",
             "live_words", "profile")}


def case(work, kind, n, emit):
    data = request(kind, n)
    results = {}
    predicted = None
    for item in schedule(kind, n):
        name, limit = item["build"], item["limit"]
        row, wire = sample(work/name, data, limit)
        emit(dict(**item, sample=row))
        if predicted is None:
            predicted, expected = cm.predict(kind, n, row["index"])
        require(row["index"] == predicted["work"]["index"], "initial index changed")
        actual = encode(outcome(row))
        require(results.setdefault(limit, actual) == actual, "outcome drift")
        if limit == cm.STRICT:
            require(row["status"] == "refused" and row["diagnostic"]["status"] == "resource_limit"
                    and not wire and predicted["total"] > limit, "unexpected strict result")
        else:
            require(row["work"] == predicted["total"] <= cm.PRIVATE and
                    row["rows"] == predicted["shape"]["rows"] and row["steps"] == predicted["steps"],
                    "independent accounting")
            if row["status"] == "complete":
                verify_wire(wire, expected)
            else:
                require(row["status"] in ("Evidence byte limit exceeded", "Evidence node limit exceeded")
                        and not wire, "unexpected private result")
    profile, wire = sample(work/"profile-funded", data, cm.PRIVATE, True)
    require(encode(outcome(profile)) == results[cm.PRIVATE], "instrumented outcome drift")
    require(profile["profile"]["evidence_nodes"] == min(cm.NODES, predicted["nodes"]),
            "evidence traversal")
    matrix = profile["profile"].pop("matrix_sha256")
    require(matrix == predicted["matrix_sha256"], "ordered answer matrix")
    verified = profile["status"] == "complete"
    audits = {}
    if verified:
        verify_wire(wire, expected)
        message = data+wire+b"\n"
        for name in ("funded", *STRICT):
            mode, limit = ("audit", predicted["total"]) if name == "funded" else ("strict", cm.PRIVATE)
            out, _ = run.invoke(work/name, [CLIENT, mode, str(limit)], message)
            require(not out, "audit output")
            audits[name] = mode
    sqlite = [scale.run_other(kind, n) for _ in range(3)] if kind in cm.GRAPHS else []
    emit(dict(kind=kind, n=n, input_sha256=run.digest(data), model=predicted,
              profile=profile["profile"], matrix_sha256=matrix, verified=verified, audits=audits, sqlite=sqlite))
    return verified


def capacity(work, emit):
    for kind, n in cm.STARTS.items():
        while True:
            shape = cm.bounds(kind, n)
            if shape["stops"]:
                emit(dict(kind=kind, n=n, preflight=shape))
                break
            print("capacity", kind, n, flush=True)
            if not case(work, kind, n, emit):
                break
            n *= 2


def header(work, directory, meta, profiles):
    for name, entry in meta["builds"].items():
        for path, digest in {**entry["build"]["executables"], CLIENT: entry["client"],
                             oracle.PROBE: entry["observer"]}.items():
            require(run.digest((work/name/path).read_bytes()) == digest, "changed executable")
    require(run.digest((work/"profile-funded"/CLIENT).read_bytes()) == meta["profile"], "profile client")
    host = report.read(directory/"rules.jsonl")[0]
    return dict(parent=PARENT, seed=SEED, strict_v1=False, flags=run.FLAGS, **meta,
                profiles=profiles, anchors=list(anchors(work)), sqlite=sqlite3.sqlite_version,
                sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES},
                affinity=sorted(os.sched_getaffinity(0)), load=os.getloadavg(),
                **{k: host[k] for k in ("python", "cpu", "platform")})


def record(path, experiment):
    with path.open("x") as out:
        start = monotonic()

        def emit(row):
            print(encode(row), file=out, flush=True)
            require(monotonic()-start < 900, "comparison cap")

        try:
            experiment(emit)
            emit(run.completion(monotonic()-start))
        except Exception as error:
            print(encode(dict(completed=False, error=str(error)[:1000],
                              timeout=isinstance(error, subprocess.TimeoutExpired))), file=out)
            raise


def measure(work, directory, meta, profiles):
    import capacity_report
    info = header(work, directory, meta, profiles)

    def series(emit):
        emit(info)
        capacity(work, emit)

    def grid(emit):
        for row in delta.grid(work):
            emit(row)

    roots = dict(reference=work/"reference", control=work/"control", prototype=work/"delta")
    record(directory/"capacity.jsonl", series)
    record(directory/"grid.jsonl", grid)
    record(directory/"paired.jsonl", lambda emit: ground.samples(roots, emit))
    seal(directory)
    return capacity_report.validate(directory)


def seal(directory):
    # Bind the separate sample files to the build header at collection
    # time. Never create or replace this manifest during offline replay.
    digests = {k: run.digest((directory/(k+".jsonl")).read_bytes()) for k in SERIES}
    with (directory/"recording.json").open("x") as f:
        print(encode(digests), file=f)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="fresh output directory")
    directory = parser.parse_args().directory.resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            meta = prepare(work)
            profiles = compare(work, directory, meta)
            result = measure(work, directory, meta, profiles)
        except Exception as error:
            (directory/"failure.json").write_text(encode(dict(completed=False, error=str(error)[:1000])))
            raise
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
