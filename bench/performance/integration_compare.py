"""Compare the live Phase 37 recordings with the immutable historical results."""
from statistics import median
from unittest.mock import patch

from integration_builds import HERE, SIDES, run, require, history, encode
from integration_live import ORIGINAL, EXTENDED
import dispute
import verify

TRIALS = HERE.parent/"trials"
ALL = ("scale", *ORIGINAL)
EXTRA = ("baselines","policies","trust","holdout","dispute","dispute_summary")


def originals(directory, log):
    result = {}
    for name in ORIGINAL:
        raw = (directory/(name+".json")).read_bytes()
        require(run.digest(raw) == log[name]["stdout"], "trial stream")
        old = history.decode((TRIALS/(name+".json")).read_bytes())
        result[name] = []
        for before, after in zip(old, history.decode(raw), strict=True):
            timings = ("cold",) if name == "counts" else ("cold","warm")
            require(set(before) == set(after) and all(encode(before[k]) == encode(after[k])
                    for k in before if k not in timings), ("trial disagreement",name))
            summary = {}
            for key in timings:
                native, other = after[key]
                for times in (native,other):
                    verify.timings(times,9)
                summary[key] = [median(native),median(other)]
            result[name].append(summary)
    return result


def scale(rows):
    changes = []
    frozen = verify.load("scale")
    def content(r):
        return tuple(r.get(k) for k in ("status","work","answer_count","bytes","phase",
                                        "reason","edit_status","input_bytes"))
    for old,new in zip(frozen["series"], rows["series"], strict=True):
        key = ("tool","series","n")
        require(all(old[k] == new[k] for k in key), "scale request")
        for index,(before,after) in enumerate(zip(old["samples"],new["samples"],strict=True)):
            if content(before) != content(after):
                require(new["tool"] == "SQLite" and {before["status"],after["status"]} ==
                        {"ok","timeout"}, ("different result",new["series"],new["n"]))
                changes.append([new["series"],new["n"],index,before["status"],after["status"]])
    return changes


def trust(data):
    frozen = verify.load("trust")
    require(set(data) == set(frozen), "explanation cases")
    for edit,sides in data.items():
        require(set(sides) == {"before","after"}, edit)
        for side,row in sides.items():
            old = frozen[edit][side]
            for k in ("point","expected","reasons"):
                require(encode(row[k]) == encode(old[k]), "different explanation")
            for k in ("status","work","bytes","wire","answer"):
                require(row["logibra"][k] == old["logibra"][k], "different evidence")
            require(row["python"]["value"] == row["expected"] and
                    row["zen"]["value"]["result"] == old["zen"]["value"]["result"] and
                    row["z3"]["value"]["state"] == row["expected"]["state"] and
                    row["z3"]["value"]["proof"], "explanation answer")
    return 2*len(data)


def payment(data, counts):
    old = verify.load("dispute")
    require(data["population"] == old["population"] and
            counts == dispute.score(data["population"]) == verify.load("dispute_summary"), "payment")
    for version,rows in old["records"].items():
        new = data["records"][version]
        require(set(new) == set(rows), "payment records")
        for mask,tools in rows.items():
            for tool in tools:
                obs = new[mask][tool]
                dispute.check(tool,int(version),int(mask),obs["wire"])
                if tool != "ZEN":
                    require(obs["wire"] == tools[tool]["wire"], "payment proof")
                verify.timings(obs["external"],9)
    return counts


def extended(data):
    # Only use the historical preparation supplement for trial identity
    # and order. The supplementary query plans were not remeasured.
    data["preparation"] = verify.load("preparation")
    with patch.object(verify, "load", data.__getitem__):
        verify.originals()
        result = dict(policies=verify.policies(),holdout=verify.policies(fresh=True))
    return dict(result,baselines=len(data["baselines"]["runs"]),explanations=trust(data["trust"]))


def limited(directory, expected):
    result = {}
    for group in (*SIDES,"extended"):
        root = directory/("limited-"+group)
        records = run.report.read(root/"runs.jsonl")
        order = EXTENDED[:-1] if group == "extended" else ORIGINAL
        logs = {}
        for row,name in zip(records,order,strict=True):
            require(row["side"] == ("reviewed" if group == "extended" else group)
                    and row["study"] == name and 0 < row["seconds"] <= 900 and
                    row["protocol"] == run.digest((HERE/"integration-limits.md").read_bytes()),
                    "memory-limited repeat")
            logs[name] = row
        if group != "extended":
            result[group] = originals(root,logs)
        else:
            checked = extended({k:history.decode((root/(k+".json")).read_bytes())
                                for k in EXTRA[:4]})
            for suite in ("policies","holdout"):
                for tool in ("Logibra","Python","Z3","ZEN"):
                    require(checked[suite][tool] == expected[suite][tool], "different coverage")
            result[group] = checked
    return result


def live(directory):
    order = [(s,k) for s in SIDES for k in ALL]+[("reviewed",k) for k in EXTENDED]
    logs = {s:{} for s in SIDES}
    records = run.report.read(directory/"live.jsonl")
    for row,(side,name) in zip(records,order,strict=True):
        require(row["side"] == side and row["study"] == name and
                0 < row["seconds"] <= (180 if name == "dispute" else 900) and
                all(run.report.hex_id(row[k]) for k in ("stdout","stderr")), "incomplete live study")
        logs[side][name] = row
    result = {}
    for side in SIDES:
        root = directory/side
        data = {k:history.decode((root/(k+".json")).read_bytes())
                for k in (("scale",) if side == "original" else ("scale",*EXTRA))}
        require(data["scale"]["env"]["packages"] == verify.load("scale")["env"]["packages"],
                "comparison versions")
        with patch.object(verify, "load", data.__getitem__):
            samples = verify.scales()
        result[side] = dict(trials_ms=originals(root,logs[side]), scale_samples=samples,
                            operational_changes=scale(data["scale"]))
    result.update(extended(data),approvals=payment(data["dispute"],data["dispute_summary"]))
    return result
