"""Validate Step 44.2 inputs, outputs and fresh pairs before calculating ratios."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boundary as trial
from boundary import builds, run
import ground_report
import report
from common import encode, require

ORIGINAL = "5cad205c4f9038f1600c942c5c92d9a194e18dd2c7dd94557b4515b4a0e8183c"
WRITER = "7c0ee767e02eb55ddd9577d8b0da655b49cf1e3c82d5487882b6587ab588dc48"
CHECKS = "fea266c5ac4e8655e59543d5e4ced89a0fd100b2968361c07d9827b7c4c9594c"
ARCHIVE = "d9a4e2ac0bfc7e2bcb55b15edebff76045c6b05e8aefcfa962b73b16c70a219a"
HEADER = "739ec8f70ca8fb88ee062389ecfae0377ee041e63c2a92453b303042808b90be"
MEMORY = "8a6f9014e5fa2379f8c2cdcd75199766d604ffba49e9106c649751493d5328e9"
MEMORY_HEADER = "0a6c2ca90b1d95b7afdb4e23f1137d4717652214f1745e250e970ac6e7d9bc52"
TARGETS = ("render-tiny", "render-large")
REQUIRED = (*TARGETS, "engine-tiny", "engine-large", "repl-json")
SUITES = dict(operation="operation: 14 passed, 0 failed",
              cli="engine fuzz: 29 accepted, 163 refused, 192 successful follow-ups\n"
                  "cli boundary: 409 checks passed",
              tfl_command="REPL fuzz: 22 accepted, 74 refused, 96 successful follow-ups\n"
                          "tfl command tests: 78 passed, 0 failed",
              embedding="embedding: 4 passed, 0 failed", lsp="editor protocol: 30 passed, 0 failed")


def peer(sample, name, batch, checks, paused=False):
    fields = {"wall_ms", "process_ms", "process_cpu_ms", "peak_kib", "bytes", "calls_per_second"}
    if paused:
        fields.update(("capacity", "queued", "pause_ms"))
        require(type(sample["capacity"]) is int and type(sample["queued"]) is int and
                0 < sample["queued"] <= sample["capacity"] == 4096 < sample["bytes"] and
                report.number(sample["pause_ms"]) and sample["pause_ms"] >= 75, "pipe not held")
    else:
        fields.update(("key", "batch", "binary"))
    require(set(sample) == fields and report.number(sample["wall_ms"], True) and
            report.number(sample["process_cpu_ms"], True) and
            sample["process_cpu_ms"] <= sample["process_ms"] and
            sample["wall_ms"]*batch + sample.get("pause_ms", 0) <= sample["process_ms"] and
            sample["bytes"] == checks["peers"][name], ("pipe costs", name))
    return sample["wall_ms"]


def sample(row, name, batch, checks, paused=False):
    require(type(row["peak_kib"]) is int and 0 < row["peak_kib"] <= 768*1024 and
            type(row["bytes"]) is int and report.number(row["process_ms"], True) and
            row["process_ms"] <= 12000, ("child", name))
    if name in trial.NATIVE:
        require(set(row) == {"key", "batch", "binary", "process_ms", "stage", "peak_kib",
                             "live_words", "bytes", "calls_per_second"} and
                type(row["live_words"]) is int and row["live_words"] > 0 and
                row["bytes"] == checks["native"][name]["bytes"], ("client", name))
        report.check_stages({"call": row["stage"]}, name, batch, row["process_ms"])
        wall = row["stage"]["wall_ms"]
    else:
        wall = peer(row, name, batch, checks, paused)
    require(report.number(row["calls_per_second"], True) and
            row["calls_per_second"] == 1000/wall, "throughput")


def controls(data):
    require(set(data) == {"builds", "checks", "paused"} and
            run.digest(encode(data["checks"]).encode()) == CHECKS, "different checks or responses")
    ref = report.baseline()
    expected = dict(ref[2]["controls"])
    expected.pop("profile_fingerprint")
    require(list(data["builds"]) == list(data["paused"]) == list(trial.SIDES), "builds")
    for side, entry in data["builds"].items():
        keys = {"rev", "binaries", "locked", "runtime", "suites"}
        if side != "fixed":
            keys.add("controls")
            require(entry["controls"] == expected, "frozen records or project approval")
        require(set(entry) == keys and entry["rev"] == (run.BASE if side == "fixed" else builds.PARENT)
                and entry["runtime"] == (WRITER if side == "trial" else ORIGINAL)
                and entry["locked"] == ref[1]["builds"][0]["locked"]
                and entry["suites"] == SUITES and set(entry["binaries"]) == set(builds.BINS)
                and all(map(report.hex_id, entry["binaries"].values())), side)
        paused = data["paused"][side]
        require(list(paused) == list(trial.BLOCKED), "incomplete backpressure checks")
        for name, obs in paused.items():
            sample(obs, name, 1, data["checks"], True)


def decision(metrics):
    blockers = []
    for name, findings in metrics.items():
        for metric, finding in findings.items():
            result = finding["decision"]
            if result == "investigate":
                blockers.append([name, metric, "adverse"])
            elif name in REQUIRED and result == "inconclusive":
                blockers.append([name, metric, "unresolved"])
            elif name in TARGETS and metric in ("wall_ms", "allocated") and result != "gain":
                blockers.append([name, metric, "target missed"])
    return dict(decision="private" if blockers else "reprofile", blockers=blockers, metrics=metrics)


def summary(rows):
    require(len(rows) > 3 and rows[-1].get("completed") is True, "incomplete")
    report.check_observations(rows[:-1])
    header, data, *samples, end = rows
    report.check_load(header)
    report.check_environment(header)
    report.check_load(end)
    require(set(header) == {"sources", "integrated", "load", "platform", "cpu", "affinity"} and
            header["sources"] == trial.sources() and type(header["integrated"]) is bool and
            isinstance(header["cpu"], str) and header["cpu"] and
            report.number(end["seconds"], True) and end["seconds"] <= 900, "run inputs")
    controls(data)
    observations = {}
    for key, row in zip(trial.schedule(), samples, strict=True):
        name, arm, reverse, pair, side = key
        require(encode(row["key"]) == encode(key) and type(row["batch"]) is int and
                row["batch"] == trial.BATCHES[name] and
                row["binary"] == data["builds"][side]["binaries"][trial.binary(name)],
                ("schedule or executable", key))
        sample(row, name, row["batch"], data["checks"])
        observations[tuple(key)] = {**row, **row.get("stage", {})}
    paused = [v for obs in data["paused"].values() for v in obs.values()]
    require(sum(r["process_ms"] for r in samples+paused) <= 1000*end["seconds"], "elapsed")

    def groups(name, metric, arm, left, right):
        def value(r, p, side):
            return observations[name, arm, r, p, side][metric]
        return [[(value(r, p, left), value(r, p, right)) for p in range(9)] for r in range(2)]

    metrics = {}
    for name in trial.BATCHES:
        costs = ("wall_ms", "peak_kib")
        costs += ("allocated", "live_words", "cpu_ms") if name in trial.NATIVE else ("process_cpu_ms",)
        metrics[name] = {k: ground_report.decision(groups(name, k, "control", "fixed", "parent"),
                                                  groups(name, k, "trial", "parent", "trial"))
                         for k in costs}
    return decision(metrics)


def read(path, *, memory=False):
    rows = report.read(path)
    require(rows, "empty")
    canonical = json.dumps(rows[0], sort_keys=True, separators=(",", ":")).encode()
    header, digest, name = ((MEMORY_HEADER, MEMORY, "memory") if memory else
                            (HEADER, ARCHIVE, "samples"))
    if run.digest(canonical) == header or path.resolve() == HERE/f"boundary/{name}.jsonl":
        require(run.digest(path.read_bytes()) == digest, "changed archive")
    if memory:
        import boundary_memory
        return boundary_memory.summarize(rows)
    return summary(rows)


if __name__ == "__main__":
    require(len(sys.argv) == 2 or (len(sys.argv) == 3 and sys.argv[2] == "--memory"),
            "use samples.jsonl or memory.jsonl --memory")
    print(encode(read(Path(sys.argv[1]), memory=len(sys.argv) == 3)))
