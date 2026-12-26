"""New native comparison over the original inputs and two seeded sets."""
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integration_builds as builds
import integration_cases as cases
from integration_builds import run, HERE, require, encode, history
import history_report
import history_occurrences
import project_trial

CELLS = "_build/default/integration/cells.exe"
DATABASE = "_build/default/integration/metrics.exe"


def link(root):
    folder = root/"integration"
    folder.mkdir()
    native = (root/"bench/compare/native.ml").read_text().split("let benchmark j =")[0]
    (folder/"cells.ml").write_text(native+'\nexternal now : unit -> float = "logibra_monotonic"\n'
                                  +(HERE/"integration_probe.ml").read_text())
    db = (root/"bench/database.ml").read_text()
    (folder/"metrics.ml").write_text(db[:db.index("let sample label")]+
        (HERE/"integration_database.ml").read_text()+"\n"+db[db.index("let record status"):])
    (folder/"dune").write_text("(executables (names cells metrics) (libraries tfl unix yojson))\n")
    builds.command(root, ["dune","build",*run.FLAGS,"integration/metrics.exe","integration/cells.exe"])
    return {b:run.digest((root/b).read_bytes()) for b in (CELLS, DATABASE)}


def timed(root, cmd, data=b""):
    start = monotonic()
    raw = run.invoke(root, cmd, data)[0]
    return raw, (monotonic()-start)*1000


def database(pair, emit):
    records = None
    for root in pair:
        for direct in (False, True):
            arg = ["--reference"] if direct else []
            cmd = [builds.DATABASE,*arg]
            wire, _ = run.invoke(root, [*cmd,"--records"])
            text, _ = run.invoke(root, [*cmd,"--plan"])
            if records is None:
                records = wire
            require(len(wire) == 354635 and records == wire, "Phase 32 stream")
            require(text == cases.plan(direct).encode(), "Phase 32 plan")
            payload, ms = timed(root,[DATABASE,*arg])
            rows = [history.decode(line) for line in payload.splitlines() if line.startswith(b"{")]
            require([v["name"] for v in rows] == list(cases.DATABASE), "database cases")
            for row, line in zip(rows, wire.splitlines(), strict=True):
                proof = row.pop("wire")
                require(line == "\t".join([row["name"],row["status"],proof]).encode(), "profile")
                row.update(bytes=len(proof.encode()), digest=run.digest(proof.encode()))
                require((row["status"],row["work"],row["bytes"]) ==
                        cases.DATABASE[row["name"]][1:], row)
            emit(dict(stage="database", side=root.name, direct=direct, plan=text.decode(),
                      records=run.digest(wire), rows=rows, process_ms=ms))
    for i in range(7):
        for root in pair[::1 if i%2 == 0 else -1]:
            for direct in ((False,True) if i%2 == 0 else (True,False)):
                data, ms = timed(root,[builds.DATABASE]+(["--reference"] if direct else []))
                times = table(data.decode())
                emit(dict(stage="paired", side=root.name, pair=i, direct=direct, raw=data.decode(),
                          times=times, process_ms=ms))


def table(raw):
    result = {}
    for (name, fields), line in zip(cases.DATABASE.items(), raw.splitlines()[1:], strict=True):
        expected = " ".join([name,*map(str,fields)])
        parts = line.split()
        require(" ".join(parts[:-1]) == expected, (name, line))
        result[name] = float(parts[-1])
    return result


def cell(pair, label, kind, n, request):
    data = history.messages(request)
    costs = {}
    previous = None
    for root, other in (pair, pair[::-1]):
        payload, ms = timed(root, [CELLS],data)
        raw, metric = payload.splitlines()
        if previous is not None:
            require(raw == previous, ("answer bytes",label,kind,n))
        previous = raw
        row = history.decode(raw)
        cases.check(label, kind, n, row)
        wire = row.pop("wire", "")
        if wire:
            check = history.messages(dict(expected=request, wire=wire))
            require(run.invoke(other, [builds.NATIVE],check)[0] == b"verified\n", "external replay")
        costs[root.name] = dict(process_ms=ms, **history.decode(metric))
    return dict(stage="cell", group=label, series=kind, n=n, request=run.digest(data),
                output=row, bytes=len(wire.encode()), proof=run.digest(wire.encode()), costs=costs)


def trace(pair, spec):
    group, name, events, case = spec
    data = history.messages(events)
    a, b = (run.invoke(root, [history.CLIENT,"check"], data)[0] for root in pair)
    require(a == b, ("history",name))
    observations, payload = [], []
    for event, line in zip(events, a.splitlines(), strict=True):
        row = history.decode(line)
        observations.append(history.validate_event(event,case,row))
        steps = history.decode(row["wire"])["evidence"][1]["evidence"]["steps"]
        history_occurrences.written(event["source"], steps)
        payload.append(history.messages(dict(event,wire=row["wire"],snapshot=row["snapshot"])))
    require(run.invoke(pair[1],[history.CLIENT,"cross"],b"".join(payload))[0] == b"ok\n",name)
    return dict(stage="history", group=group, name=name, requests=run.digest(data),
                answers=run.digest(a), observations=observations)


def histories(pair, emit):
    frozen = {r["name"]:r for r in history_report.read(HERE/"history","first")[2:-1]}
    seen = set()
    for spec in cases.histories():
        row = trace(pair,spec)
        if row["group"] == "original":
            expected = frozen.pop(row["name"])
            require(all(row[k] == expected[k] for k in ("requests","answers","observations")),
                    ("old history", row["name"]))
        require(row["requests"] not in seen, "duplicate history")
        seen.add(row["requests"])
        emit(row)
    require(not frozen, "missing histories")


def collect(work,out,mode):
    pair = builds.roots(work,out)
    start = monotonic()
    with (out/(mode+".jsonl")).open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            require(monotonic()-start < 900, "study deadline")
        try:
            if mode == "native":
                emit(dict(clients={r.name:link(r) for r in pair}, seeds=cases.SEEDS,
                          grid=project_trial.cumulative(work)))
                print("database", flush=True)
                database(pair,emit)
                print("scale and mixed cases", flush=True)
                for spec in cases.cells():
                    emit(cell(pair,*spec))
            else:
                require(mode == "histories", mode)
                for root in pair:
                    require(run.invoke(root,[history.CLIENT,"cancel"],
                            history.messages(history.cases.target("dispute")[0]))[0] ==
                            b"cancelled and recovered\n", "history stop")
                histories(pair,emit)
                print("history costs",flush=True)
                history.costs(work,emit)
            builds.roots(work,out)
            emit(run.completion(monotonic()-start))
        except Exception as e:
            stream.write(encode(dict(error=str(e)))+"\n")
            raise


if __name__ == "__main__":
    collect(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[1])
