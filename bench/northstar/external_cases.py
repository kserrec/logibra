"""Project earlier review receipts. Build requests separately from the Step 45.13 inputs."""

from itertools import islice
import json

from baseline_inputs import ROOT, jobs, seed
from logibra_records import read
from zen_graph import decode, encode


METHODS = ("python", "zen-python", "logibra")
CHALLENGES = ("order", "revision", "facts", "question", "unused", "binding",
              "sign", "parent", "uncited")


def schedule():
    units = []
    for method in METHODS:
        for task in ("dispatch", "review", "controls"):
            for case in jobs(task):
                for side, source in enumerate(case["sources"]):
                    units.append(dict(method=method, task=task, version=source["version"],
                                      side=side, case="batch"))
        for change in CHALLENGES:
            side = int(change == "revision")
            for arm in ("control", "challenge"):
                units.append(dict(method=method, task="dispatch", version=("original", "director")[side],
                                  side=side, case=change, arm=arm))
    yield from sorted(units, key=lambda u: seed("evidence", encode(u), 0, "order"))
    for method in METHODS:
        yield dict(method=method, task="dispatch", version="original", side=0, case="after_update")


def records(job, side):
    task, method, name = job["task"], job["method"], job["domain"]["id"]
    if method == "logibra":
        stream = read(ROOT / "logibra_run" / f"{task}-logibra-{name}.jsonl")
        header = next(stream)
        projected = []
        for entry in stream:
            if "summary" in entry:
                edits = entry["summary"]["edits"][side]
                if next(stream, None) is not None:
                    raise ValueError("trailing archive entries")
                for item, changes in zip(projected, edits, strict=True):
                    item["claim"].update(changes)
                break
            if entry["side"] == side:
                if entry["index"] != len(projected):
                    raise ValueError("archive order")
                projected.append(dict(point=entry["point"], claim=entry["claim"],
                                      mapping=header["maps"][side], wire=entry["wire"].decode()))
        else:
            raise ValueError("no edit summary")
    else:
        header = decode((ROOT / "python_run" / f"{task}-{method}-{name}.json").read_bytes())
        projected = []
        for record in header["records"]:
            claim = record["outcomes"][side]
            for field in ("answer_ns", "explanation_ns", "native"):
                claim.pop(field, None)
            projected.append(dict(point=record["point"], claim=claim))
    if (header["id"], header["task"], header["method"]) != (name, task, method):
        raise ValueError("wrong artifact header")
    return [dict(item, side=side, versions=header["versions"], assignment=header["assignment"])
            for item in projected]


def omit(steps, result, removed):
    """Remove an uncited application and renumber all later references."""
    def shift(index):
        if index == removed:
            raise ValueError("cannot drop a cited step")
        return index - int(index > removed)

    steps.pop(removed - 1)
    for step in steps:
        step["id"] = shift(step["id"])
        if step["reason"][0] == "Applied":
            for parent in step["reason"][1]["parents"]:
                parent[1] = shift(parent[1])
    for sign in ("support", "opposition"):
        result[sign] = list(map(shift, result[sign]))


def alter_wire(wire, case):
    def serialize(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

    data = decode(wire)
    if serialize(data) != wire:
        raise ValueError("wire changed on round trip")
    report = data["evidence"][1]
    steps = report["evidence"]["steps"]
    applied = {s["reason"][1]["rule_id"]: s for s in steps if s["reason"][0] == "Applied"}
    final = applied[3]
    if case == "binding":
        final["reason"][1]["binding"][0][1][0] = "p"
    elif case == "sign":
        final["conclusion"]["positive"] = False
    elif case == "parent":
        parent = final["reason"][1]["parents"][0]
        if parent[1] != applied[1]["id"]:
            raise ValueError("unexpected credit parent")
        parent[1] = 1
    elif case == "uncited":
        omit(steps, report["result"], applied[1]["id"])
    else:
        raise ValueError("unknown proof change")
    return serialize(data)


def substitute(case, job, request, artifact):
    if case == "facts":
        request["reports"]["current"] = False
    elif case == "question":
        job["domain"]["question"] = "credit"
    elif case == "unused":
        cells = job["sources"][0]["graph"]["nodes"][2]["content"]["rules"]
        row = next(r for r in cells if r["_id"] == "D04")
        row["stock"] = "true"
    elif case not in ("order", "revision"):
        native = "wire" in artifact
        if native:
            artifact["wire"] = alter_wire(artifact["wire"], case)
        claim = artifact["claim"]
        if case == "uncited":
            claim["rows"].remove("D01")
            claim["reasons"][0].remove(15)
        elif not native:
            if case == "binding":
                artifact["point"][0] = "another-order"
            elif case == "sign":
                claim.update(state=2, permit=False)
            elif case == "parent":
                claim["rows"].remove("D01")


def project(unit):
    task, side, version, case = (unit[k] for k in ("task", "side", "version", "case"))
    pair = case != "batch"
    job = next(j for j in jobs(task) if j["sources"][side]["version"] == version)
    job = dict(job, method=unit["method"], task=task)
    size = 1 << len(job["domain"]["flags"])
    with (ROOT / "edit_run" / (version + ".jsonl")).open() as stream:
        orders = [decode(line)["request"] for line in islice(stream, size)]
    challenge = unit.get("arm") == "challenge"
    artifacts = records(job, 0 if challenge and case == "revision" else side)
    if len(artifacts) != size or len(orders) != size:
        raise ValueError("incomplete batch")
    if pair:
        mask = 15 if case == "parent" else 31
        orders = [orders[mask]]
        artifacts = [artifacts[15 if challenge and case == "order" else mask]]
        if challenge:
            substitute(case, job, orders[0], artifacts[0])
    source = dict(job=job, side=side, intent="complete_review", orders=orders)
    return (encode(source) + "\n").encode(), b"".join((encode(a) + "\n").encode() for a in artifacts)
