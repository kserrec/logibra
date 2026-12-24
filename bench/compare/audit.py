"""Replay the original evidence with an outside request and valid-shaped edits."""
import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trials"))
from programs import PROGRAMS, encode


def main(native, trial):
    jobs = []
    cases = []

    def record(spec):
        raw = subprocess.check_output([trial, "check"], input=encode(spec).encode(), timeout=10)
        wire = json.loads(raw)["record"]
        obj = json.loads(wire)
        if encode(obj) != wire:
            raise ValueError("wire round-trip changed")
        return obj

    def case(name, obj, expected, status, limit=None):
        jobs.append(encode(dict(wire=encode(obj), expected=expected, limit=limit)))
        cases.append([name, status])

    for task, make in PROGRAMS.items():
        specs = [json.loads(make(i)[0]) for i in range(4)]
        records = [record(s) for s in specs]
        for i, (spec, obj) in enumerate(zip(specs, records)):
            label = f"{task}/{i}/"
            case(label + "embedded", obj, None, "verified")
            case(label + "bound", obj, spec, "verified")
            case(label + "wrong-revision", obj, specs[(i+1) % 4], "different")
            case(label + "low-budget", obj, spec, "limit", 1)

        spec = deepcopy(specs[0])
        if task == "classes":
            spec["query"] = "±?who+Reader"
        elif task == "routes":
            spec["columns"].reverse()
        else:
            spec["goal"][1] = 5

        for label, other, obj in [("premise", specs[1], records[1]), ("question", spec, record(spec))]:
            # Transfer the new, genuine header together with its own source id.
            # These tests reach semantic verification even with an intact identifier.
            case(task + "/" + label + "/self", obj, None, "verified")
            case(task + "/" + label + "/external", obj, specs[0], "different")
            stale = dict(obj, evidence=records[0]["evidence"])
            case(task + "/" + label + "/stale", stale, other, "invalid")

        def change(name, edit):
            altered = deepcopy(records[0])
            edit(altered["evidence"][1])
            case(task + "/" + name, altered, specs[0], "invalid")

        if task == "classes":
            change("swapped-name", lambda d: d["rows"][0]["candidate"]["key"].__setitem__(0, "ben"))
            change("missing-row", lambda d: d["rows"].pop())
        elif task == "routes":
            def application(d):
                return next(s["reason"][1] for s in d["evidence"]["steps"]
                            if s["reason"][0] == "Applied" and len(s["reason"][1]["parents"]) == 2)
            change("missing-parent", lambda d: application(d)["parents"].pop())
            change("wrong-binding", lambda d: d["rows"][0]["binding"][0][1].__setitem__(0, "ops"))
            change("wrong-parent", lambda d: application(d)["parents"][0].__setitem__(1, 999))
        else:
            def model(d):
                return d["answer"][1]["positive"][1]
            change("wrong-size", lambda d: model(d)[0].__setitem__("size", 1))
            change("missing-region", lambda d: model(d).pop())

    results = subprocess.check_output([native], input=("\n".join(jobs)+"\n").encode(),
                                      timeout=30).decode().splitlines()
    if len(results) != len(jobs) or len(jobs) != 73:
        raise ValueError("incomplete audit")
    for (name, expected), actual in zip(cases, results):
        if actual != expected:
            raise ValueError((name, expected, actual))
    print(encode(dict(cases=dict(cases), total=len(results))))


if __name__ == "__main__":
    main(*sys.argv[1:])
