"""Reconcile all maintenance cells, old receipts, stops and the shared change."""

from collections import Counter
from pathlib import Path
import resource
import sys

from challenge_cases import assignment, fingerprint
from check_challenge import check_record
from check_zen import require, same
from grade_hybrid import semantic, worker_count
from grade_reserved import aggregate, environment
from hybrid_cases import archive, path
from hybrid_check import verify_batch
from maintenance_cases import ARCHIVE, DESIGN, FREEZE, PILOT, ROOT, archived, cases, check_distinct
from maintenance_reference import compare, predict
from maintenance_replay import challenge
from reserved_cases import LIMIT, REVIEW, SECOND, digest, file_record, job_for, lines, order
from reserved_review import review
from zen_graph import decode, encode


RUN = "c4ecf0ce521381307b2dd33673872bbd661cb0dc"


def breakdown(answers, fired):
    """Partition by the first observable difference. Counts for edits can overlap."""
    result = Counter()
    for row, (before, after) in zip(answers, fired, strict=True):
        a, b = row["old"], row["new"]
        if a["permit"] != b["permit"]:
            first = "permission"
        elif a["state"] != b["state"]:
            first = "sign"
        elif any(a[s]["reasons"] != b[s]["reasons"] for s in ("support", "opposition")):
            first = "reasons"
        elif a != b:
            first = "edits"
        else:
            first = "applications" if before != after else "identical"
        result[first] += 1
    return dict(result)


def generated(pair):
    """Count mechanically changed representations independently of authored edits."""
    def cells(source):
        return {r["_id"]: (node["id"], i, r) for node in source["graph"]["nodes"][1:-1]
                for i, r in enumerate(node["content"]["rules"])}
    sources = assignment(pair)["sources"]
    before, after = map(cells, sources)
    require(before.keys() <= after.keys(), "missing prior rules")
    return dict(rules=[len(before), len(after)], added=sorted(after.keys() - before.keys()),
                existing_rows_reserialized=sum(before[k][2] != after[k][2] for k in before),
                moved=sum(before[k][:2] != after[k][:2] for k in before),
                graph_bytes=[len(encode(s["graph"]).encode()) for s in sources])


def reference(pair, stream):
    """Validate every native row and projected decision against the separate brief."""
    d = pair.domain
    day, = d["days"]
    price, = d["prices"]
    tables = [[], []]
    matches, hits = {}, []
    for mask in range(64):
        active = set(d["fixed"]) | {k for j, k in enumerate(d["flags"]) if mask & (1 << j)}
        for i, model in enumerate(pair.models):
            row = next(stream, None)
            require(row is not None, "missing source run")
            actual = check_record(row, model, d, day, price, mask, active)
            expected = predict(bool(i), day, price, active)
            same(actual, expected[pair.family], "independent signs")
            fired = sum(row["matches"], [])
            for key, value in expected["rows"].items():
                same(key in fired, value, f"{key} at mask {mask}")
            matches[model.version, row["order"]] = fired
            hits.append(fired)
            tables[i].append(actual)
    require(next(stream, None) is None, "extra source run")
    counts, answers = compare(tables)
    counts.update(changed_applications=sum(a != b for a, b in zip(hits[::2], hits[1::2], strict=True)),
                  changed_reversals=sum(r["old"]["reverse"] != r["new"]["reverse"] for r in answers))
    for key, value in breakdown(answers, zip(hits[::2], hits[1::2], strict=True)).items():
        counts["first_" + key] = value
    return counts, answers, matches


def source_result(folder, pair, row):
    name = pair.domain["id"]
    same(row["id"], name, "source assignment")
    if row["status"] != "complete":
        return None, row["status"]
    require(0 < row["elapsed_ns"] <= 12 * SECOND and row["children"] == 1, "source timing")
    file = folder / (name + ".jsonl")
    same(row["record"], file_record(file), "source file")
    try:
        return reference(pair, lines(file)), None
    except (KeyError, ValueError, IndexError) as exc:
        return None, str(exc)


def scheduled(folder, source, n, checkout):
    tools = environment(folder, FREEZE, "review", "reserved", source, n)
    env = decode((folder / "environment.json").read_bytes())
    same(tools, decode((ARCHIVE / "environment.json").read_bytes())["executables"], "frozen builds")
    same(env["maintenance_design"], DESIGN, "registered brief")
    same(env["checkout"], checkout, "runner checkout")
    same(env["amendment"], file_record(PILOT), "amendment")


def replay_charge(row, prior, payload, native):
    if prior and prior["status"] != "complete":
        same(row, dict(status="unattempted", children=0), "blocked replay")
        return
    data = encode(payload).encode()
    same([row["input_bytes"], row["input_sha256"]], [len(data), digest(data)], "original input")
    charged = row["elapsed_ns"] + (prior["elapsed_ns"] if prior else 0)
    same(charged, row["charged_ns"], "shared replay cost")
    check = row["check"]
    same(row["children"], worker_count(check, native, charged), "replay children")
    require(0 < check["elapsed_ns"] <= row["elapsed_ns"], "replay elapsed")
    expected = check["status"]
    if expected == "complete" and payload[1] == 0:
        if len(check["results"]) != 64 or any(
                r.get("replay", {}).get("status", "accepted") != "accepted" for r in check["results"]):
            expected = "rejected"
    same(row["status"], "timeout" if charged > 12 * SECOND else expected, "replay deadline")


def stale_checks(results):
    same(len(results), 10, "stale control count")
    for i, row in enumerate(results):
        stage = ("python", "logibra", "index", "replace", "extra")[i // 2]
        same([row["stage"], row["mask"], row["old"], row["new"]],
             [stage, (0, 10)[i % 2], 0, i % 2], "unchanged and changed controls")
        same(row["business"], "assignment", "stale receipt accepted")
        if stage in ("logibra", "replace", "extra"):
            same(row["translation"], "source map", "stale mapping")
            same(row["replay"]["embedded"]["status"], "accepted", "old proof validity")
            same(row["replay"]["expected"]["status"], "different_request", "stale proof accepted")


def historical(root, anchor, methods, exe):
    old = archived()
    revised = assignment(anchor)["sources"][1]
    earlier = old["sources"][0]["version"]
    saved = decode((root / "replay.json").read_bytes())
    same(saved["records"], [file_record(path(ARCHIVE, earlier, s)) for s in order(old)], "archives")
    attempts = saved["results"]
    same(sorted(attempts), sorted([*REVIEW.values(), "stale"]), "replay roster")
    scores = {}
    for method, stage in REVIEW.items():
        row = attempts[stage]
        prior = attempts["index"] if stage == "extra" else None
        replay_charge(row, prior, [old, 0], stage in ("logibra", "replace", "extra"))
        score = scores[method] = dict(status=row["status"], original=0, regenerated=0)
        if row["status"] == "complete":
            fresh = list(verify_batch(old, 0, stage, ARCHIVE, exe))
            same(len(fresh), 64, "old checks")
            same(list(map(semantic, fresh)), list(map(semantic, row["check"]["results"])), "old replay")
            score.update(original=64, elapsed_ns=row["charged_ns"])
        if methods[method]["status"] == "complete":
            _, before = archive(ARCHIVE, earlier, stage)
            _, current = archive(root / "review" / "reserved", anchor.models[0].version, stage)
            same([r["claim"] for r in current], [r["claim"] for r in before], "unchanged old claims")
            score["regenerated"] = len(current)
    stale = attempts["stale"]
    replay_charge(stale, None, [old, revised], True)
    if stale["status"] == "complete":
        actual = stale["check"]["results"]
        same(list(challenge(old, revised, ARCHIVE, exe)), actual, "reproduce binding challenge")
        stale_checks(actual)
    return dict(assignment=old["domain"]["id"], methods=scores, stale=stale["status"])


def inventory():
    """Physical lines including blanks and comments. Exclude recordings and prose."""
    files = {"policy": ["maintenance/pilot.csv"], "shared_source_loader": ["maintenance_policy.py"],
             "reference": ["maintenance_reference.py"], "assignments": ["maintenance_cases.py"],
             "collection_and_replay": ["collect_maintenance.py", "maintenance_replay.py"],
             "grading": ["grade_maintenance.py"],
             "tests": ["test_maintenance.py", "test_maintenance_records.py"]}
    return {role: {name: len((ROOT / name).read_bytes().splitlines()) for name in names}
            for role, names in files.items()}


def grade(root, exe, checkout=RUN):
    pairs = cases()
    check_distinct(pairs)
    runs, sources = root / "review" / "reserved", root / "reference-review" / "reserved"
    scheduled(runs, False, 12 * len(pairs), checkout)
    scheduled(sources, True, len(pairs), checkout)
    attempts = lines(runs / "attempts.jsonl")
    entries, changes = [], Counter()
    for pair, job, source, attempt in zip(pairs, lines(runs / "inputs.jsonl"),
                                           lines(sources / "inputs.jsonl"),
                                           lines(sources / "attempts.jsonl"), strict=True):
        same(job, job_for(pair, FREEZE), "review request")
        same(source, assignment(pair), "original graph request")
        ref, problem = source_result(sources, pair, attempt)
        d = pair.domain
        entry = dict(id=d["id"], family=pair.family, index=pair.index, day=d["days"][0],
                     cents=d["prices"][0], fingerprint=fingerprint(pair))
        if problem is not None:
            entry["unresolved"] = problem
        else:
            entry["changes"] = ref[0]
            changes.update(ref[0])
        entry["methods"] = review(pair, job, runs, attempts, ref, exe)
        if pair.family == "dispatch" and pair.index == 0:
            anchor = pair, entry["methods"]
        entries.append(entry)
    require(next(attempts, None) is None, "extra review stages")
    counts = aggregate("review", entries)
    archive_result = historical(root, *anchor, exe)
    complete = {}
    for method in REVIEW:
        scores = counts["all"]["full"][method]
        old = archive_result["methods"][method]
        complete[method] = (scores["correct_complete"] == 640 and old["original"] == 64
                            and old["regenerated"] == 64 and archive_result["stale"] == "complete")
    return dict(revision=FREEZE, registration=DESIGN, checkout=checkout, cases=entries,
                changes=changes, reviews=counts, replay=archive_result, requirement_met=complete,
                lines_added=inventory(), generated=generated(pairs[0]))


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    print(encode(grade(Path(sys.argv[1]), Path(sys.argv[2]).resolve(),
                       sys.argv[3] if len(sys.argv) == 4 else RUN)))
