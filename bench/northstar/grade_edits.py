"""Grade the sealed destination searches and test proof-based withdrawals."""

from collections import Counter, defaultdict
from pathlib import Path
import resource
import signal
import sys

from baseline_inputs import ROOT
from check_edits import source_table, verify_search
from check_python import STATES
from check_zen import require, same
from collect_edits import DESIGN, LIMIT, SECOND, assignments, identity
from edits import blockers
from logibra_records import read
from zen_graph import decode, encode


SIGNS = ("support", "opposition")
METHODS = ("python", "zen-python", "logibra")
ADAPTER = "927655da4bdec9ae0ebaba6e3f9d6f88ed9d415f"


def lines(path):
    with path.open() as stream:
        yield from map(decode, stream)


def references():
    public = {(r["version"], r["mask"]): r for r in lines(ROOT / "fixtures/dispatch.jsonl")}
    challenge = ROOT / "challenge_run"
    pairs = {row["id"]: row["answers"] for d in (challenge, challenge / "controls")
             for row in lines(d / "answers.jsonl")}
    readings = {}
    for item in lines(ROOT / "reason_run/records.jsonl"):
        if item["task"] == "graphs":
            break
        key = item["version"], item["mask"]
        require(key not in readings, "duplicate reading")
        readings[key] = item
    require(len(readings) == 2176, "missing policy readings")
    return public, pairs, readings


def prior_reviews(task, name, side, size):
    # The reasons target already checks the archived assignments, points,
    # derivations and source hits. Retrieve the separate edit claims here.
    result = {}
    for method in METHODS[:2]:
        path = ROOT / "python_run" / f"{task}-{method}-{name}.json"
        records = decode(path.read_bytes())["records"]
        result[method] = [{k: r["outcomes"][side][k] for k in ("withdraw", "add", "reverse")}
                          for r in records]
    archive = read(ROOT / "logibra_run" / f"{task}-logibra-{name}.jsonl")
    for entry in archive:
        if "summary" in entry:
            result["logibra"] = entry["summary"]["edits"][side]
    require(result.keys() == set(METHODS) and all(len(v) == size for v in result.values()),
            "missing prior review")
    return result


def diagnose(stats, states, mask, allowed, edits, native):
    for i, sign in enumerate(SIGNS):
        if not states[mask] & (1 << i):
            continue
        expected = set(edits["withdraw"][i])
        for mode in ("one", "cited", "full"):
            reasons = native[mode][i]
            require(all(type(r) is int and 0 <= r <= mask and r & mask == r for r in reasons),
                    "reason outside starting order")
            proposed = set(blockers(reasons, mask & allowed))
            ineffective = sum(bool(states[mask ^ edit] & (1 << i)) for edit in proposed)
            stats[sign][mode].update(present=1, proposed=len(proposed), ineffective=ineffective,
                                     affected=int(ineffective > 0), omitted=len(expected - proposed),
                                     extra=len(proposed - expected), exact=int(proposed == expected))


def population():
    return dict(assigned=0, complete=0, stops=Counter(), answers=defaultdict(Counter),
                reference=Counter(), methods={m: Counter() for m in METHODS},
                shortcuts={s: defaultdict(Counter) for s in SIGNS}, work=Counter())


def score(stats, key, mask, states, allowed, record, native, ref, prior):
    statuses = verify_search(states, mask, allowed, record)
    edits = record["edits"]
    stats["complete"] += 1
    stats["work"].update(candidates=record["candidates"], comparisons=record["comparisons"])
    for name, status in statuses.items():
        stats["answers"][name][status] += 1
    for i, sign in enumerate(SIGNS):
        for keyname in ("add", "withdraw"):
            stats["answers"][sign + "_" + keyname]["solutions"] += len(edits[keyname][i])
    reverse = edits["reverse"]
    mixed = sum(bool(m & mask and m & ~mask) for m in reverse)
    stats["answers"]["reverse"].update(
        solutions=len(reverse), multiple=int(len(reverse) > 1), mixed=mixed,
        mixed_required=int(bool(reverse) and mixed == len(reverse)),
        unequal_sizes=int(len({m.bit_count() for m in reverse}) > 1))
    expected = dict(reverse=ref["reverse"], **{k: [ref[s][k] for s in SIGNS]
                                               for k in ("add", "withdraw")})
    same(STATES[states[mask]], ref["state"], "independent sign reference")
    same(states[mask] == 1, ref[key], "independent permission reference")
    for counts, answer in [(stats["reference"], expected)] + [
            (stats["methods"][m], prior[m][mask]) for m in METHODS]:
        counts["exact" if encode(answer) == encode(edits) else "different"] += 1
    diagnose(stats["shortcuts"], states, mask, allowed, edits, native)


def changes(original, revised):
    if original is None or revised is None:
        return dict(status="incomplete")
    counts = Counter()
    for before, after in zip(original, revised, strict=True):
        counts["pairs"] += 1
        if before[0] != after[0]:
            counts["changed"] += 1
            counts["state" if before[1] != after[1] else
                   "reasons" if before[2] != after[2] else "same_state_and_reasons"] += 1
    return counts


def grade(directory, expected_revision=ADAPTER):
    env = decode((directory / "environment.json").read_bytes())
    same([env[k] for k in ("design", "adapter", "zen", "address_bytes", "unit_seconds",
                            "overall_seconds", "trace")],
         [DESIGN, expected_revision, "2.1.8", LIMIT, 12, 1800, False], "recording environment")
    require(0 < env["elapsed_ns"] <= 1800 * SECOND, "row budget")
    public, pairs, readings = references()
    report = {task: population() for task in ("dispatch", "review", "controls")}
    versions, comparisons = {}, {}
    for job, attempt in zip(assignments(), lines(directory / "attempts.jsonl"), strict=True):
        ident = identity(job)
        same({k: attempt[k] for k in ident}, ident, "assigned source and edit domain")
        task, name, side, version = (ident[k] for k in ("task", "id", "side", "version"))
        size, allowed = (512, 511) if task == "dispatch" else (64, 31)
        stats = report[task]
        stats["assigned"] += size
        status = attempt["status"]
        require(version not in versions, "duplicate assignment")
        detail = versions[version] = dict(status=status, question=job["domain"]["question"])
        if status != "complete":
            stats["stops"][status] += size
            continue
        path = directory / (version + ".jsonl")
        require(attempt["children"] == 1 and attempt["bytes"] == path.stat().st_size
                and 0 < attempt["total_ns"] <= 12 * SECOND and 0 < attempt["peak_kib"] <= LIMIT // 1024,
                "attempt size or budget")
        records = list(lines(path))
        require(len(records) == 2 * size, "incomplete source execution or search")
        states = source_table(job, records[:size])
        prior = prior_reviews(task, name, side, size)
        require(all(type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0 for r in records)
                and sum(r["elapsed_ns"] for r in records) <= attempt["total_ns"], "measurement")
        detail.update(source_ns=sum(e["elapsed_ns"] for e in records[:size]),
                      search_ns=sum(e["elapsed_ns"] for e in records[size:]),
                      max_comparisons=max(e["comparisons"] for e in records[size:]),
                      no_reversal=0, mixed_required=0)
        for mask, entry in enumerate(records[size:]):
            row = readings[version, mask]
            same([row["task"], row["id"], row["side"], row["mask"]], [task, name, side, mask],
                 "reading coordinates")
            if task == "dispatch":
                ref = public[version, mask]
                comparisons.setdefault(version, []).append(
                    (entry["edits"]["reverse"], states[mask], row["methods"]["logibra"]["full"]))
            else:
                pair = pairs[name][mask]
                same(pair["mask"], mask, "reference order")
                ref = pair[("old", "new")[side]]
            score(stats, "dispatch" if task == "dispatch" else "permit", mask, states,
                  allowed, entry, row["methods"]["logibra"], ref, prior)
            reverse = entry["edits"]["reverse"]
            detail["no_reversal"] += not reverse
            detail["mixed_required"] += bool(reverse) and all(m & mask and m & ~mask for m in reverse)
    same([r["assigned"] for r in report.values()], [1536, 384, 256], "population")
    report["versions"] = versions
    report["changes"] = {v: changes(comparisons.get("original"), comparisons.get(v))
                         for v in ("director", "bypass")}
    return report


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    signal.alarm(1800)
    if len(sys.argv) not in (2, 3):
        raise SystemExit("supply a run directory and optionally the expected revision")
    print(encode(grade(Path(sys.argv[1]), *sys.argv[2:])))
