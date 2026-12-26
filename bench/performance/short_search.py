"""Step 44.4b. Isolated builds of the four fixed CPU checks."""
from pathlib import Path
import os
import platform
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reliability_clock as clock
from reliability_clock import encode, require, run

REV = "b4eead2583e60c6b6fcccc01ed24eec7ebdfd520"
PROTOCOL = "short-search-protocol.md"
EXE = "_build/default/short/client.exe"


def export(root):
    root.mkdir()
    run.build.unpack_source(root, REV)
    lock = run.build.check_versions(root)
    require(lock == run.report.baseline()[1]["builds"][0]["locked"], "lock")
    return lock


def replace(path, edits):
    text = path.read_text()
    for old, new in edits:
        require(text.count(old) == 1, old)
        text = text.replace(old, new)
    path.write_text(text)


def instrument(root):
    lib = root / "lib/tfl"
    replace(lib / "notation.ml", [
        ("let rec print_term = function", (HERE / "short_counts.ml").read_text()
         + "\nlet rec print_term t = visit t; match t with")])
    replace(lib / "infer.ml", [
        (f"Notation.print_{kind} {arg}", f'Notation.watch "{site}" Notation.print_{kind} {arg}')
        for site, kind, args in [
            ("pair", "signed_term", ["a >", "b\n"]),
            ("wide", "signed_term", ["el,"]),
            ("conversion", "term", ["s_term then", "q_term <"]),
            ("prop_key", "proposition", ["(canon_prop p)"]),
            ("term_key", "term", ["(canon_term t)"])] for arg in args])
    replace(lib / "derive.ml", [
        ("Notation.print_proposition prop in",
         'Notation.watch ("push." ^ rule) Notation.print_proposition prop in')])


def client(root, counting):
    old = run.committed(REV, "bench/performance/phase41/costs.ml").decode()
    source = run.committed(REV, "test/test_safe.ml").decode()
    require(old[old.index('        [ ("−'):].split(" ]")[0] in source, "four inputs")
    folder = root / "short"
    folder.mkdir()
    (folder / "client.ml").write_text(old)
    replace(folder / "client.ml", [
        ("to 12 do", "to 1 do"),
        ("let start =", "let alloc = Gc.allocated_bytes () in let start ="),
        (r'Printf.printf "%d %d %.6f %b\n%!" i (j+1) cpu ok',
         ('Tfl.Notation.report (); ' if counting else '')
         + r'Printf.printf "result %d %d %.12f %b %.0f\n%!" i (j+1) cpu ok (Gc.allocated_bytes () -. alloc)')])
    (folder / "dune").write_text("(executable (name client) (libraries tfl unix))\n")


def build(root, *targets):
    subprocess.run(["dune", "build", "--root", ".", "--profile", "dev", "-j", "3", *targets], cwd=root,
                   timeout=600, check=True)


def paired_cpu(text, cpu, allowed):
    # Linux CPU lists can use ranges even for two adjacent siblings.
    siblings = set()
    for item in text.strip().split(","):
        lo, _, hi = item.partition("-")
        first, last = int(lo), int(hi or lo)
        require(0 <= first <= last, "CPU list")
        siblings.update(n for n in allowed if first <= n <= last)
    require(cpu in siblings and len(siblings) == 2,
            "selected CPU needs exactly one available sibling")
    return (siblings - {cpu}).pop()


def placement():
    info = clock.editor_recheck.bind()
    cpu = info["selected"]
    path = clock.CPU / f"cpu{cpu}/topology/thread_siblings_list"
    sibling = paired_cpu(path.read_text(), cpu, info["allowed"])
    return dict(placement=info, cpu=cpu, sibling=sibling)


def profile(base):
    root = base / "counts"
    lock = export(root)
    instrument(root)
    client(root, True)
    build(root, "short/client.exe")
    info = placement()
    attempts = []
    for other in [None, info["sibling"]]:
        with clock.worker(other):
            result = subprocess.check_output(["taskset", "-c", str(info["cpu"]), EXE],
                                             cwd=root, timeout=60, text=True, preexec_fn=run.limits)
        inputs, sites = [], {}
        for line in result.splitlines():
            name, *fields = line.split()
            if name == "result":
                require(fields[0:2] == ["1", str(len(inputs)+1)] and fields[3] == "true", "refusal")
                inputs.append(sites)
                sites = {}
            else:
                require(name not in sites and len(fields) == 6, "counts")
                sites[name] = dict(zip(("calls", "distinct", "bytes", "visits", "atoms", "reuse"),
                                       map(int, fields), strict=True))
        require(len(inputs) == 4 and not sites, "inputs")
        attempts.append(inputs)
    require(attempts[0] == attempts[1], "unstable counters")
    with (base / "counts.json").open("x") as out:
        print(encode(dict(revision=REV, locked=lock, platform=platform.platform(), **info,
                          executable=run.digest((root / EXE).read_bytes()), launches=2,
                          inputs=attempts[0])), file=out)


def candidate(root, writer=False):
    # Specialize only the binary rules at this call site. Reuse the
    # committed function bodies so the prototype cannot drift by hand.
    lib = root / "lib/tfl"
    def section(name, first, end=None):
        text = (lib / name).read_text()
        start = text.index(first)
        return text[start:text.index(end, start) if end else None]

    canon = section("infer.ml", "let rec canon_term", "let prop_key")
    require(canon.count("Notation.print_signed_term") == 3, "sort sites")
    canon = canon.replace("Notation.print_signed_term", "Printed.signed")
    binary = (section("rules.ml", "let replace_at", "(* ── DON")
              + section("rules.ml", "let donate ", "let direct =")
              + section("rules.ml", "let add ", "let apply_add"))
    code = (HERE / ("short_writer.ml" if writer else "short_keys.ml")).read_text() + """
  let module Binary = struct
    open Rules
    module Infer = struct
      include Infer
""" + canon + "\n    end\n" + binary + "\n  end in\n"
    insert = "  let count = ref 0 in\n"
    replace(lib / "derive.ml", [
        (insert, insert + code),
        ("Notation.print_proposition prop in", "Printed.proposition prop in"),
        ("Rules.add left right", "Binary.add left right"),
        ("Rules.donate left right", "Binary.donate left right"),
        ("Rules.donate right left", "Binary.donate right left")])


def check_replays(launches):
    require(len(launches) == 3, "replay launches")
    expected = {}
    for lines in launches:
        require(len(lines) == 8, "replay quartet")
        for i in range(4):
            label, *fields = lines[2*i].split()
            counts = tuple(map(int, fields[:7]))
            blocks, omitted, hits, collisions, large, visits, names = counts
            require(label == "replay" and len(fields) == 10 and blocks > 0
                    and 0 <= omitted < 4096 and min(hits, collisions) >= 0
                    and hits + collisions <= blocks*4096 and large == 0 and 0 < names <= visits
                    and all(run.report.number(float(s),True) for s in fields[7:]), "replay counters")
            require(expected.setdefault(i, counts) == counts, "unstable replay")
            tag, run_id, arg, cpu, refusal, allocated = lines[2*i+1].split()
            require((tag, run_id, arg, refusal) == ("result", "1", str(i+1), "true")
                    and run.report.number(float(cpu),True) and int(allocated) > 0, "replay result")


def replay(base):
    root = base / "replay"
    export(root)
    candidate(root)
    replace(root / "lib/tfl/derive.ml", [
        ("let saturate ?", (HERE / "short_replay.ml").read_text() + "\nlet saturate ?"),
        ("let table = Lazy.force entries in", "let () = Key_costs.record plain st in let table = Lazy.force entries in")])
    client(root, False)
    replace(root / "short/client.ml", [('Printf.printf "result', 'Tfl.Derive.Key_costs.report (); Printf.printf "result')])
    build(root, "short/client.exe")
    info = placement()
    launches = []
    with (base / "replay.jsonl").open("x") as out:
        print(encode(info), file=out)
        for _ in range(3):
            raw = subprocess.check_output(["taskset", "-c", str(info["cpu"]), EXE], cwd=root,
                                          timeout=60, text=True, preexec_fn=run.limits)
            lines = raw.splitlines()
            launches.append(lines)
            print(encode(lines), file=out, flush=True)
    check_replays(launches)


def prepare(base, writer=False):
    images = {}
    for side in "ABC":
        root = base / side
        lock = export(root)
        if side == "C":
            candidate(root, writer)
        client(root, False)
        build(root, "short/client.exe")
        images[side] = {path: run.digest((root / path).read_bytes())
                        for path in ["lib/tfl/derive.ml", EXE]}
    require(images["A"] == images["B"] and images["A"][EXE] != images["C"][EXE], "controls")
    protocol = "short-writer-protocol.md" if writer else PROTOCOL
    return dict(revision=REV, locked=lock, platform=platform.platform(), images=images,
                protocol=run.digest((HERE / protocol).read_bytes()))


def preflight(base, writer=False):
    roots = [base / "RA", base / "RC"]
    interfaces = []
    for root in roots:
        export(root)
        if root == roots[1]:
            candidate(root, writer)
        (root / "test/evidence-v1.record").write_bytes(run.committed(REV, "test/evidence-v1.record"))
        probe = root / "probe"
        probe.mkdir()
        (probe / "probe.ml").write_bytes((HERE / "probe.ml").read_bytes())
        (probe / "dune").write_text("(executable (name probe) (libraries tfl yojson unix))\n")
        subprocess.run(["dune", "build", *run.FLAGS, "probe/probe.exe", "bin/tfl_command.exe",
                        "bin/tfl_cli.exe"], cwd=root, check=True, timeout=600)
        interfaces.append(signature(root))
    require(interfaces[0] == interfaces[1], "Derive signature")
    return run.check_processes(roots, True)


def signature(root):
    return subprocess.check_output(["ocamlc", "-I", "_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open", "Tfl", "-i", "lib/tfl/derive.ml"], cwd=root)


def boards(root):
    path = root / "boards"
    path.mkdir()
    (path / "boards.ml").write_bytes((HERE / "short_boards.ml").read_bytes())
    (path / "dune").write_text("(executable (name boards) (libraries tfl))\n")
    build(root, "boards/boards.exe")
    return run.invoke(root, ["_build/default/boards/boards.exe"])[0]


def direct(base):
    root = base / "A"
    path = root / "direct"
    path.mkdir()
    (path / "dune").write_text("(executable (name direct) (libraries tfl))\n")
    template = (HERE / "short_direct.ml").read_text()
    def check(text, broken):
        (path / "direct.ml").write_text(template.replace("(* INSERT *)", text))
        build(root, "direct/direct.exe")
        out, err = run.invoke(root, ["_build/default/direct/direct.exe"],
                              code=2 if broken else 0, stderr_expected=broken)
        if broken:
            require(b"spelling mismatch" in err, "mutation absence")
            return err.decode().strip()
        return out.decode().strip()
    results = {}
    for name, mutations in [
        ("short_keys.ml", [("st = other", "other = other")]),
        ("short_writer.ml", [("old == t", "old == old"), ("Minus -> 1", "Minus -> 0"),
                             ('put b "(−"', 'put b "("'), ("Exit | Notation.Parse_error _", "Exit")])]:
        source = (HERE / name).read_text()
        results[name] = check(source, False)
        for old, new in mutations:
            require(old in source, "mutation target")
            results[old] = check(source.replace(old, new), True)
        require(results[name] == check(source, False), "restored direct")
    require(results["short_keys.ml"] == results["short_writer.ml"], "same direct tests")
    with (base / "direct.json").open("x") as stream:
        print(encode(results), file=stream)


TESTS = ["test_notation", "test_infer", "test_conformance", "test_resource_limits", "test_safe"]


def check_exits(runs):
    for row, name in zip(runs, TESTS + ["test_safe"] * 2, strict=True):
        require(row["test"] == name and type(row["exit"]) is int and row["exit"] == 0
                and 0 < row["seconds"] <= 180 and row["output"]
                and not any("✗" in s or "Failure(" in s for s in row["output"]), "failed " + name)


def verify(base):
    a, c = base / "A", base / "C"
    original = boards(a)
    require(original == boards(c), "board trace")
    raw = subprocess.check_output(["git", "archive", REV, "--", "test", *run.build.EXCLUDE])
    subprocess.run(["tar", "-xf", "-", "--exclude=.env", "--exclude=*.env", "--exclude=.env.*",
                    "--exclude=*.env.*", "--exclude=tfl-proof-survey.html"], input=raw, cwd=c, check=True)
    build(c, *["test/" + t + ".exe" for t in TESTS])
    runs = []
    with (base / "checks.jsonl").open("x") as out:
        print(encode(dict(board_bytes=len(original), board_digest=run.digest(original),
                          signature=run.digest(signature(c)))), file=out, flush=True)
        for name in TESTS + ["test_safe"] * 2:
            runs.append(clock.check(c, name))
            print(encode(runs[-1]), file=out, flush=True)
    check_exits(runs)


def schedule(reverse):
    for i in range(9):
        members = "ABC"[i%3:] + "ABC"[:i%3]
        for sibling in (bool(i%2), not i%2):
            for side in members[::-1] if reverse else members:
                yield i, sibling, side


def timed(root, cpu, command, timeout):
    # GNU time forks. Stopping the immediate process alone leaves the
    # measured search running, so give each launch its own process group.
    args = ["taskset", "-c", str(cpu), "/usr/bin/time", "-f", "%M", *command]
    with subprocess.Popen(args, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True, preexec_fn=run.limits) as proc:
        try:
            out, err = proc.communicate(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, args, out, err)
        return out, int(err)


def quartet(root, cpu, other):
    with clock.worker(other):
        before = clock.sensors(cpu)
        start = time.monotonic()
        output, peak = timed(root, cpu, [EXE], 30)
        wall = time.monotonic() - start
        after = clock.sensors(cpu)
    args = []
    for line in output.splitlines():
        tag, launch, number, seconds, refused, allocated = line.split()
        require((tag, launch, int(number)) == ("result", "1", len(args)+1), "input order")
        args.append(dict(cpu=float(seconds), refusal=refused == "true", allocated=int(allocated)))
    return dict(args=args, wall=wall, peak_kib=peak, before=before, after=after)


def measure(base, meta, controls):
    info = placement()
    with (base / "cpu.jsonl").open("x") as out:
        def emit(row):
            print(encode(row), file=out, flush=True)
        emit(dict(**meta, **info, controls=controls))
        try:
            for reverse in (False, True):
                start = time.monotonic()
                for group, sibling, side in schedule(reverse):
                    other = info["sibling"] if sibling else None
                    row = quartet(base / side, info["cpu"], other)
                    emit(dict(reverse=reverse, group=group, worker=other, side=side, **row))
                    require(len(row["args"]) == 4 and all(a["refusal"] for a in row["args"]), "refusal")
                    require(time.monotonic()-start <= 900, "series time")
                emit(dict(finished=reverse, seconds=time.monotonic()-start))
        except Exception as exc:
            emit(dict(failed=str(exc)))
            raise


def ground_controls(base):
    import ground
    import reliability_joins as joins
    original = joins.source("release")
    require(original == run.committed(REV, ground.SUPPORT), "different release")
    joins.collect(base, {"release": original, "bound": ground.prototype()}, "bound.jsonl")
    rows = run.report.read(base / "bound.jsonl")
    require(len(rows) == 146, "join count")
    for row, other in zip(rows[:72], rows[73:145], strict=True):
        require("proof" in row and encode(dict(row, side="bound")) == encode(other), "join discrepancy")
    roots = [base / side for side in ("release", "bound")]
    direct = []
    for root in roots:
        direct.append(ground.direct(root))
        subprocess.run(["dune", "build", *run.FLAGS, "bin/tfl_command.exe"], cwd=root,
                       check=True, timeout=600)
    require(direct[0] == direct[1] and ground.signature(roots[0]) == ground.signature(roots[1]),
            "different grounding controls")
    with (base / "ground.json").open("x") as out:
        print(encode(dict(revision=joins.REV, direct=direct, projects=run.check_projects(roots, True))),
              file=out)


if __name__ == "__main__":
    mode, folder = sys.argv[1:]
    base = Path(folder).resolve()
    if mode == "profile":
        profile(base)
    elif mode == "replay":
        replay(base)
    elif mode == "measure":
        measure(base, prepare(base), preflight(base))
    elif mode == "writer":
        measure(base, prepare(base, True), preflight(base, True))
    elif mode == "verify":
        verify(base)
    elif mode == "direct":
        direct(base)
    elif mode == "ground":
        ground_controls(base)
    else:
        raise ValueError(mode)
