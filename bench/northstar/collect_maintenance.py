"""Use the untouched 45.16 collectors. Keep grading and independent labels out."""

from pathlib import Path
import resource
import subprocess
import sys
from time import monotonic_ns

from challenge_cases import assignment, first_freeze
from collect_hybrid import count_children, run_child
from collect_reserved import collect, host
from hybrid_cases import path
from maintenance_cases import ARCHIVE, DESIGN, FREEZE, PILOT, ROOT, archived, cases, check_distinct
from reserved_cases import LIMIT, SECOND, digest, file_record, order, save
from zen_graph import decode, encode


def frozen(support, replay):
    if first_freeze() != FREEZE:
        raise ValueError("expected the first 45.16 freeze")
    excluded = [":(exclude,glob)**/" + name for name in (".env", "*.env", ".env.*", "*.env.*")]
    subprocess.run(["git", "diff", "--quiet", "--diff-filter=DMRT", FREEZE, "--",
                    "lib", "bench/northstar/policies", ":(glob)bench/northstar/*.py",
                    ":(glob)bench/northstar/*.ml", *excluded], cwd=ROOT.parent.parent, check=True)
    info = host(FREEZE, support, replay)
    old = decode((ARCHIVE / "environment.json").read_bytes())
    if info["executables"] != old["executables"]:
        raise ValueError("native executables differ from the frozen run")
    return dict(info, maintenance_design=DESIGN, amendment=file_record(PILOT))


def replay_old(job, revised, exe):
    # The archived execution already supplies the trace. Charge its validation
    # inside the hybrid checks, plus the indexed check before the extra proof.
    rows = {}
    for stage in (*order(job), "stale"):
        if stage == "zen":
            continue
        prior = rows["index"] if stage == "extra" else None
        if prior and prior["status"] != "complete":
            rows[stage] = dict(status="unattempted", children=0)
            continue
        start = monotonic_ns()
        spent = prior["elapsed_ns"] if prior else 0
        if stage == "stale":
            data = encode([job, revised]).encode()
            args = ["maintenance_replay.py", ARCHIVE, exe]
        else:
            data = encode([job, 0]).encode()
            args = ["hybrid_check.py", stage, ARCHIVE, exe]
        check = run_child([sys.executable, "-ESB", ROOT / args[0], *args[1:]], data,
                          start + 12 * SECOND - spent)
        elapsed = monotonic_ns() - start
        status = check["status"]
        if status == "complete" and stage != "stale":
            if len(check["results"]) != 64 or any(
                    r.get("replay", {}).get("status", "accepted") != "accepted"
                    for r in check["results"]):
                status = "rejected"
        rows[stage] = dict(status="timeout" if spent + elapsed > 12 * SECOND else status,
                           check=check, children=count_children(check), elapsed_ns=elapsed,
                           charged_ns=spent + elapsed, input_bytes=len(data), input_sha256=digest(data))
    return rows


def run(dest, support, replay):
    info = frozen(support, replay)
    pairs = cases()
    check_distinct(pairs)
    dest.mkdir(exist_ok=False)
    collect(dest, "review", "reserved", pairs, info, support, replay)
    old = archived()
    pair, = (p for p in pairs if p.family == "dispatch" and p.index == 0)
    revised = assignment(pair)["sources"][1]
    records = [file_record(path(ARCHIVE, old["sources"][0]["version"], s)) for s in order(old)]
    save(dest / "replay.json", dict(records=records, results=replay_old(old, revised, replay)))
    collect(dest, "review", "reserved", pairs, info, support, replay, source=True)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    run(*(Path(a).resolve() for a in sys.argv[1:]))
