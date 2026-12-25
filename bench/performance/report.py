"""Summarize complete paired observations. No timing threshold is a test."""
import json
from pathlib import Path
from statistics import median
import sys


def paired(pairs, calibration):
    a, b = zip(*pairs)
    ratios = [y/x for x, y in pairs if x]
    return dict(reference=[min(a), median(a), max(a)],
                candidate=[min(b), median(b), max(b)],
                median_ratio=median(ratios) if len(ratios) == 9 else None,
                lower=sum(y < x for x, y in pairs),
                margin=max(.05, sorted(abs(x-1) for x in ratios)[7])
                if calibration and len(ratios) == 9 else None)


def measures(sample):
    for name in ("peak_kib", "live_words", "process_ms"):
        yield name, sample[name]
    for stage, values in sample["stages"].items():
        for key in ("wall_ms", "cpu_ms", "allocated"):
            yield stage + "." + key, values[key]


def summarize(rows):
    header = rows[0]
    calibration = header["base"] == header["candidate"]
    if not rows[-1].get("completed") or any(r.get("completed") is False for r in rows):
        raise ValueError("incomplete run")
    expected = ["path-2", "path-4", "path-8", "path-16", "cycle-8", "dense-8",
                "people-32", "people-64"]
    if [r["case"] for r in rows if "wire_sha256" in r] != expected:
        raise ValueError("missing or duplicate workload")
    result = {}
    for case in expected:
        group = [r for r in rows if r.get("case") == case]
        samples = [r for r in group if "pair" in r]
        order = [(i, side) for i in range(9) for side in
                 (("candidate", "reference") if (i+header["reverse"]) % 2
                  else ("reference", "candidate"))]
        if [(r["pair"], r["side"]) for r in samples] != order:
            raise ValueError(f"{case} missing or out-of-order sample")
        stages = {"compile", "solve"}
        if case != "path-16":
            stages.update(["check", "export", "replay", "full"])
        if any(set(s["stages"]) != stages for s in samples):
            raise ValueError(f"{case} incomplete stages")
        a = [dict(measures(r)) for r in samples if r["side"] == "reference"]
        b = [dict(measures(r)) for r in samples if r["side"] == "candidate"]
        metrics = {k: paired([(x[k], y[k]) for x, y in zip(a, b)], calibration) for k in a[0]}
        profiles = [r for r in group if "profile" in r]
        if case.startswith("people") or case == "path-16":
            if profiles:
                raise ValueError(f"{case} unexpected profile")
            profile = None
        else:
            if [p["profile"] for p in profiles] != [0, 1, 2]:
                raise ValueError(f"{case} incomplete profile")
            profile = {}
            for key in ("rounds", "visits", "parents", "missing", "renders", "text_bytes"):
                if len({p[key] for p in profiles}) != 1:
                    raise ValueError(f"{case} unstable {key}")
                profile[key] = profiles[0][key]
            for k in ("ms", "alloc"):
                profile["net_render_" + k] = median(p["render_"+k] - p["blank_"+k]
                                                     for p in profiles)
        result[case] = dict(outcome=group[0], metrics=metrics, profile=profile)
    return result


if __name__ == "__main__":
    print(json.dumps(summarize([json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]),
                     indent=2, allow_nan=False))
