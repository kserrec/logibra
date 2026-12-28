"""Step 46.1. Exercise existing replay modes on a small recursive input."""

import json
from pathlib import Path
import subprocess


BIN = Path(__file__).resolve().parents[2] / "_build/default/bench/northstar"
SOURCE = """±A*+Reached
±A*+(Calls±B*)
±A*+(Calls±C*)
±B*+(Calls±C*)
±C*+(Calls±B*)
±X*+(Calls±Y*)
±Y*+(Calls±X*)"""
RULE = {"body": ["±?u+Reached", "±?u+(Calls±?v)"], "head": "±?v+Reached"}


def run(driver, request, record=b""):
    data = json.dumps(request).encode() + b"\n" + record
    return subprocess.run([BIN / driver], input=data, stdout=subprocess.PIPE,
                          timeout=10, check=True).stdout


def issue(request, state):
    result, _, wire = run("support_driver.exe", request).partition(b"\n")
    if json.loads(result).get("state") != state or wire.count(b"\n") != 1:
        raise ValueError((state, result))
    return wire


def check(label, request, wire, expected, *, limit=8_000_000):
    response = run("review_replay.exe", dict(request, limit=limit, embedded=True), wire)
    result = json.loads(response)
    modes = tuple(result[k]["status"] for k in ("embedded", "expected"))
    if modes != expected:
        raise ValueError((label, modes, expected))
    print(label, *modes)


def main():
    c = dict(source=SOURCE, rules=[RULE], goal="±C*+Reached")
    x = dict(c, goal="±X*+Reached")
    other = SOURCE.replace("±A*+(Calls±C*)\n", "")
    if other == SOURCE:
        raise ValueError("expected a different snapshot")
    intact = issue(c, "supported-only")
    print("case embedded expected")
    for name, request, state in (("C", c, "supported-only"), ("X", x, "neither")):
        wire = intact if name == "C" else issue(request, state)
        check(name, request, wire, ("accepted", "accepted"))
        changed = issue(dict(request, source=other), state)
        check("changed-" + name, request, changed, ("accepted", "different_request"))
    check("other-question", x, intact, ("accepted", "different_request"))
    check("limited", c, intact, ("resource_limit", "resource_limit"), limit=1)


if __name__ == "__main__":
    main()
