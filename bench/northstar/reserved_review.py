"""Check archived review pairs, then compare each obligation to independent source results."""

from collections import Counter

from check_python import STATES
from check_zen import require, same
from grade_hybrid import accounting, semantic
from hybrid_cases import archive, path
from hybrid_check import verify_batch
from reserved_cases import REVIEW, digest, file_record, requires, stages
from zen_graph import encode


def equal(a, b):
    return encode(a) == encode(b)


def grounded(claim, model, d, mask, hits):
    """One supported chain for each present sign. Absence needs full row coverage."""
    available = set(d["fixed"]) | {r for i, r in enumerate(d["flags"]) if mask >> i & 1}
    cited = set(claim["rows"]) & set(hits)
    for table in model.stages:
        for rule in table:
            if rule.id in cited and available.issuperset(rule.requires):
                available.add(rule.conclusion)
    return all((d["question"] + "." + sign in available if claim["state"] & bit
                else equal(claim["rows"], hits))
               for sign, bit in (("support", 1), ("opposition", 2)))


def obligations(claim, expected):
    fields = {"answer": (equal(claim["state"], STATES.index(expected["state"]))
                         and equal(claim["permit"], expected["permit"])),
              "reverse": equal(claim["reverse"], expected["reverse"])}
    for key in ("reasons", "withdraw", "add"):
        fields[key] = equal(claim[key], [expected[s][key] for s in ("support", "opposition")])
    return fields


def compare(pair, proofs, reference, completed):
    _, answers, matches = reference
    d = pair.domain
    counts, wrong = Counter(), []
    for mask, ref in enumerate(answers):
        fields = []
        for side, model in enumerate(pair.models):
            item = proofs[side][mask]
            name = f'{d["id"]}-{d["days"][0]}-{d["prices"][0]}-{mask}'
            same(item["point"], [name, d["days"][0], d["prices"][0], mask], "review order")
            hits = matches[model.version, name]
            claim = item["claim"]
            check = obligations(claim, ref[("old", "new")[side]])
            check["proof"] = check["answer"] and grounded(claim, model, d, mask, hits)
            check["applications"] = equal(claim["rows"], hits)
            fields.append(check)
        results = {k: all(f[k] for f in fields) for k in fields[0]}
        counts.update({k: int(value) for k, value in results.items()})
        full = all(results.values())
        counts["incomplete_explanations"] += int(results["answer"] and not full)
        counts["incorrect"] += int(not full)
        counts["correct"] += int(completed and full)
        counts["correct_complete"] += int(completed and full)
        if not full:
            wrong.append(dict(mask=mask, failed=[k for k, ok in results.items() if not ok]))
    return counts, wrong


def review(pair, job, directory, attempts, reference, replay):
    done, tables = {}, {}
    for stage, side, prior in stages(job, done):
        row = next(attempts)
        version = job["sources"][side]["version"]
        same([row["version"], row["stage"]], [version, stage], "review stage order")
        accounting(row, done, prior_stages=prior)
        done[stage, side] = row
        if row["status"] == "unattempted":
            continue
        data = encode([job, side]).encode()
        same([row["input_bytes"], row["input_sha256"]], [len(data), digest(data)], "version request")
        dest = path(directory, version, stage)
        if dest.exists():
            same(row["record"], file_record(dest), "review bytes")
            same(row["artifact_bytes"], dest.stat().st_size, "version size")
        else:
            require(row["status"] != "complete" and row["artifact_bytes"] == 0, "missing review")
        if stage == "zen" or row["producer"]["status"] != "complete":
            continue
        _, records = archive(directory, version, stage)
        same(len(records), 64, "review coverage")
        tables[stage, side] = records
        if row["status"] == "complete":
            fresh = verify_batch(job, side, stage, directory, replay)
            checked = row["check"]["results"]
            same(len(checked), 64, "checker coverage")
            for measured, restored in zip(checked, fresh, strict=True):
                same(semantic(measured), semantic(restored), "restored proof or receipt")
                if "replay" in measured:
                    same(measured["replay"]["status"], "accepted", "expected replay")
    results = {}
    for method, stage in REVIEW.items():
        parts = [done[s, i] for s in (*requires(stage), stage) for i in (0, 1)]
        status = next((p["status"] for p in parts if p["status"] != "complete"), "complete")
        counts = Counter(elapsed_ns=sum(p.get("elapsed_ns", 0) for p in parts),
                         children=sum(p["children"] for p in parts),
                         evidence_bytes=sum(p.get("artifact_bytes", 0) for p in parts),
                         source_bytes=sum(p.get("input_bytes", 0) for p in parts))
        item = results[method] = dict(status=status, counts=counts)
        if reference is None:
            continue
        # The additional checker supplies a second derivation of the baseline's
        # hits and signs. Only the baseline contains the explanation and edits.
        primary = "index" if stage == "extra" else stage
        if all((primary, i) in tables for i in (0, 1)):
            claims = [tables[primary, i] for i in (0, 1)]
            score, wrong = compare(pair, claims, reference, status == "complete")
            counts.update(score)
            if wrong:
                item["disagreements"] = wrong
        else:
            counts["incomplete_explanations"] = 64
    return results
