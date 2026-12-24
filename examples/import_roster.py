"""Term Logibra example. Resolve one rule step back to a CSV or JSON field."""
import json
from pathlib import Path
import subprocess


VERSION = "logibra-embed-1"
HERE = Path(__file__).resolve().parent
MAPPING = {
    "key": "person",
    "columns": [
        {"field": "reads", "term": "Reader"},
        {"field": "friend", "relation": "Knows", "sign": "positive"},
    ],
}
RULES = [{"body": ["±?x+Reader"], "head": "±?x+Member"}]


def call(engine, op, **fields):
    request = {"cmd": "embed", "op": op, "timeout_ms": 5000, **fields}
    if op != "negotiate":
        request["version"] = VERSION
    engine.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
    engine.stdin.flush()
    reply = json.loads(engine.stdout.readline())
    if reply.get("schema") != VERSION or reply.get("op") != op or not reply["ok"]:
        raise RuntimeError(reply.get("error", "Unexpected engine reply"))
    return reply


def run(engine):
    if call(engine, "negotiate", versions=[VERSION])["version"] != VERSION:
        raise RuntimeError("No compatible version")
    base = (HERE / "roster.tfl").read_bytes().decode("utf-8")
    snapshot = call(engine, "compile", program=base)["snapshot"]
    for fmt in ("csv", "json"):
        path = HERE / ("roster." + fmt)
        batch = call(engine, "import", snapshot=snapshot, format=fmt, label=path.name,
                     mapping=MAPPING, contents=path.read_bytes().decode("utf-8"))
        snapshot = batch["snapshot"]
        for goal in ("±Ada*+Member", "±Ben*+Member", "±Ben*+Reader", "±Ada*+(Knows±Ben*)"):
            result = call(engine, "ask", snapshot=snapshot, rules=RULES, goal=goal)
            print(path.name, goal, result["state"])

        request = {"snapshot": snapshot, "rules": RULES, "goal": "±Ada*+Member"}
        proof = call(engine, "evidence", **request)["proof"]
        checked = call(engine, "replay", proof=proof, **request)
        steps = {step["id"]: step for step in checked["steps"]}
        member = steps[checked["support"]["steps"][0]]
        written = steps[member["parents"][0]["step"]]
        origins = {o["premise"]: o for o in checked["origins"]}
        origin = origins[written["premise"]]
        print("Rule", member["rule"], "used", origin["label"], "record",
              origin["record"], "field", origin["value"]["field"])
    call(engine, "close", snapshot=snapshot)


if __name__ == "__main__":
    with subprocess.Popen(["logibra-engine"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as process:
        run(process)
