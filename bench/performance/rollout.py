"""Step 44.4d. Check the committed Term Logibra integration in disposable trees."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adoption
import confirmation_install as install
import confirmation_review as review
from adoption import encode, require, run, short

CANDIDATE = "fcdbdfc71dd35d83cab57080c182373105597370"
BASE = adoption.PARENT
PROTOCOL = "rollout-protocol.md"
HISTORICAL = "173e4504afa7e0d48bc49bcd52600f61cae9656f893e81c23d70649179fc4532"
ROLES = dict(candidate=CANDIDATE, second=CANDIDATE)


@contextmanager
def record(folder, name):
    with (folder/(name+".jsonl")).open("x") as stream:
        def emit(row):
            print(encode(row), file=stream, flush=True)
        start = monotonic()
        emit(dict(mode=name, base=BASE, candidate=CANDIDATE, protocol=run.digest((HERE/PROTOCOL).read_bytes()),
                  platform=platform.platform(), python=platform.python_version()))
        try:
            yield emit
        except Exception as exc:
            emit(dict(completed=False, error=str(exc)[:500]))
            raise
        emit(run.completion(monotonic()-start))


def packaged(folder):
    root = folder/"candidate-src"
    cli = str(root/"tfl_command")
    # This is the exact stripped command copied by release/build.py.
    reference = json.loads((HERE/"adoption/builds.json").read_bytes())
    project = install.PROJECT
    check = json.loads(run.invoke(root, [cli, "check", "--json", project])[0])
    pin = check["fingerprint"]
    require(check["project"]["compiler"] == run.identity.compiler(root, run.build.check_versions(root))
            == reference["both"]["stamp"] and pin == reference["both"]["pin"], "packaged identity")
    question = ["--expect-fingerprint", pin, project, install.GOAL]
    export = [cli,"evidence","project-ask"]
    wire = run.invoke(root, [*export,*question])[0]
    require(run.digest(wire) == run.report.baseline()[2]["controls"]["project_wire"], "packaged proof")
    replay = [cli,"replay","--json","project-ask"]
    answer = json.loads(run.invoke(root, [*replay,*question], wire)[0])
    require(answer["outcome"] == "yes" and answer["fingerprint"] == pin, "approved replay")
    errors = []
    for approval, goal, error in [(reference["base"]["pin"], install.GOAL, "different_build"),
                                  (pin, install.OTHER, "different_request")]:
        cmd = [*replay, "--expect-fingerprint", approval, project, goal]
        bad = json.loads(run.invoke(root, cmd, wire, 2)[0])
        require(not bad["ok"] and bad["errors"][0]["class"] == error, "wrong replay diagnostic")
        errors.append(error)
    return dict(pin=pin, bytes=len(wire), proof=run.digest(wire), rejected=errors,
                executable=run.digest(Path(cli).read_bytes()))


def packages(folder):
    system = platform.freedesktop_os_release()
    require((system["ID"],system["VERSION_ID"],platform.machine()) == ("ubuntu","24.04","x86_64"),
            "distribution target")
    with patch.dict(install.ROLES, ROLES), record(folder,"packages") as emit:
        builds = []
        for side in ROLES:
            result = install.build(folder, side)
            builds.append(result)
            emit(result)
        require(builds[0] == dict(builds[1], side="candidate"), "different packages")
        emit(install.consumer(folder, "candidate"))
        guard = packaged(folder)
        require(guard["executable"] == builds[0]["programs"]["bin/tfl"], "packaged command")
        emit(guard)
        emit(install.distribution(folder, "candidate", "comparisons"))


def clean(folder):
    with patch.dict(install.ROLES, ROLES), record(folder,"clean") as emit:
        emit(dict(image=install.IMAGE, **install.distribution(folder, "candidate", "clean")))


def roots(folder):
    return [folder/n for n in review.STRICT]


def images(folder):
    return {name:run.digest((folder/name).read_bytes()) for name in
            [run.PROBE, run.ENGINE, run.CLI, review.native.CELLS, review.native.builds.NATIVE,
             review.history.CLIENT, review.recent.editor.builds.LSP]}


def prepare(folder):
    with record(folder, "builds") as emit:
        for root,rev in zip(roots(folder), (BASE,CANDIDATE), strict=True):
            release = run.prepare(root, rev)
            require(release["locked"] == run.report.baseline()[1]["builds"][0]["locked"], "lock")
            name = "bench/database.ml"
            (root/name).write_bytes(run.committed(rev, name))
            review.native.link(root)
            review.history.link(root)
            review.native.builds.command(root, ["dune","build",*run.FLAGS,
                                                "bench/compare/native.exe","bin/tfl_lsp.exe"])
            # Dune profiles share a default output directory. Build development
            # clients in a separate tree so release clients stay intact.
            dev = folder/(root.name+"-dev")
            dev.mkdir()
            run.build.unpack_source(dev, rev)
            short.client(dev, False)
            targets = ["short/client.exe"]
            if rev == CANDIDATE:
                raw = subprocess.check_output(["git","archive",rev,"--","test",*run.build.EXCLUDE])
                subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                                "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],input=raw,cwd=dev,check=True)
                targets += ["test/"+t+".exe" for t in short.clock.TESTS]
            short.build(dev, *targets)
            emit(dict(revision=rev, locked=release["locked"], binaries=images(root),
                      tests={t:run.digest((dev/"_build/default"/t).read_bytes()) for t in targets}))
        emit(dict(processes=run.check_processes(roots(folder),True)))


def verify(folder):
    header, a, c, _, end = run.report.read(folder/"builds.jsonl")
    require(end["completed"] is True and header["candidate"] == CANDIDATE and header["base"] == BASE,
            "build inputs")
    for root, meta in zip(roots(folder), (a,c), strict=True):
        dev = folder/(root.name+"-dev")/"_build/default"
        require(meta["binaries"] == images(root) and
                meta["tests"] == {t:run.digest((dev/t).read_bytes()) for t in meta["tests"]}, "changed binary")


def reference():
    path = HERE/"confirmation/applications.jsonl"
    require(run.digest(path.read_bytes()) == HISTORICAL, "application reference")
    return run.report.read(path)[1:-1]


def logical(row):
    return {k:v for k,v in row.items() if k != "costs"}


def applications(folder):
    verify(folder)
    expected = reference()
    index = 0
    with record(folder, "applications") as emit:
        start = monotonic()
        def observe(row):
            nonlocal index
            value = encode(logical(row))
            require(value == encode(logical(expected[index])), ("changed application", index))
            emit(dict(index=index, result=run.digest(value.encode())))
            index += 1
            require(monotonic()-start < 1800, "application deadline")
        review.applications(folder, None, observe)
        require(index == len(expected), "missing applications")
        verify(folder)


def schedule(reverse, search):
    for i in range(9):
        sides = "ABC"[i%3:] + "ABC"[:i%3]
        order = short.clock.CONDITIONS if search else ("grid",)
        for condition in order[i%3:]+order[:i%3]:
            for side in sides[::-1] if reverse else sides:
                yield i, condition, side


def measure(folder):
    verify(folder)
    a, c = roots(folder)
    dev = folder/(c.name+"-dev")
    with record(folder, "tests") as emit:
        for _ in range(3):
            for name in short.clock.TESTS:
                emit(short.clock.check(dev, name))
    location = short.placement()
    model = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                 if s.startswith("model name"))
    info = dict(**location, model=model, builds=run.digest((folder/"builds.jsonl").read_bytes()))
    with record(folder, "grid") as emit:
        emit(info)
        for reverse in (False, True):
            start = monotonic()
            for kind,n in run.GRID:
                expected = None
                batch = {2:32, 4:4}.get(n, 1)
                for group, _, side in schedule(reverse, False):
                    root, other = (c,a) if side == "C" else (a,c)
                    data, row, ms, result, expected = adoption.sample(root, kind, n, expected, batch)
                    emit(dict(reverse=reverse, case=f"{kind}-{n}", group=group, side=side,
                              batch=batch, answer=result, stages=row["stages"], process_ms=ms,
                              peak_kib=row["peak_kib"], live_words=row["live_words"]))
                    if expected[1]:
                        run.invoke(other,[run.PROBE,"cross"],data + expected[1].encode() + b"\n")
                    require(monotonic()-start <= 900, "grid duration")
            emit(dict(finished=reverse, seconds=monotonic()-start))
    with record(folder, "search") as emit:
        emit(info)
        for reverse in (False, True):
            start = monotonic()
            for group, condition, side in schedule(reverse, True):
                root = c if side == "C" else a
                worker = {"ambient":None, "logical":location["cpu"], "sibling":location["sibling"]}[condition]
                row = short.quartet(folder/(root.name+"-dev"), location["cpu"], worker)
                emit(dict(reverse=reverse, group=group, condition=condition, side=side, worker=worker, **row))
                require(len(row["args"]) == 4 and all(x["refusal"] for x in row["args"]), "work refusal")
                require(monotonic()-start <= 900, "search duration")
            emit(dict(finished=reverse, seconds=monotonic()-start))
        verify(folder)


if __name__ == "__main__":
    mode, name = sys.argv[1:]
    folder = Path(name).resolve()
    if mode == "check":
        folder.mkdir()
        packages(folder)
        prepare(folder)
        applications(folder)
    elif mode == "clean":
        clean(folder)
    elif mode == "measure":
        measure(folder)
    else:
        raise ValueError("use check, clean or measure")
