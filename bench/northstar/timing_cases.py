"""Deterministic orders and schedule. No measured output is read here."""

from datetime import date
from pathlib import Path

from challenge_cases import PUBLIC, REVIEW, seed
from policy_map import Row, START
from zen_graph import Source, decode, document


ROOT = Path(__file__).resolve().parent
RESERVED = ROOT / "reserved_run"
FREEZE = "136902c1792679f455734e4c8e71b93bc541268a"
DESIGN = "a411c6646b4b64591292e6eb84c3f81e5172732b"
SPLITS = ("heldout", "confirmation")
P, L = "zen-python", "zen-logibra"
METHODS = ("python", "logibra", P, L, "minimal-python", "minimal-zen")
LANES = ("cross", "python", "logibra")
CALLS = ("cold", "warmup", "warm")
SIZES = (25, 50, 100, 200, 400)
SERIES = ("chain", "unrelated")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def states(source, records):
    heads = {r["_id"]: r["result"][1:-1] for node in source["graph"]["nodes"][1:-1]
             for r in node["content"]["rules"]}
    table = {}
    for rec in records:
        if rec["version"] == source["version"]:
            mask = rec["mask"]
            require(type(mask) is int and mask not in table, "duplicate or invalid original mask")
            table[mask] = {heads[key] for stage in rec["matches"] for key in stage}
    require(set(table) == set(range(64)), "incomplete original grid")
    return table


def selection(job, records):
    d = job["domain"]
    q = d["question"]
    originals = states(job["sources"][0], records)
    first = {}
    for mask in sorted(originals):
        active = originals[mask]
        state = int(q + ".support" in active) + 2 * int(q + ".opposition" in active)
        first.setdefault(state, mask)
    require(len(first) == 4, "missing original state")
    return [first[i] for i in range(4)]


def selected(split):
    require((RESERVED / "freeze.txt").read_text().strip() == FREEZE, "wrong implementation")
    identities = {f'ns-{seed(FREEZE, split, "review", family, i, "order"):016x}': (family, i)
                  for family in REVIEW for i in range(2)}
    path = RESERVED / "review" / split / "inputs.jsonl"
    for line in path.read_bytes().splitlines():
        job = decode(line)
        d = job["domain"]
        name = d["id"]
        family, index = identities.pop(name)
        versions = [s["version"] for s in job["sources"]]
        require(versions == [name + "-old", name + "-new"] and d["question"] == family,
                "bad version pair")
        with (RESERVED / "reference-review" / split / (name + ".jsonl")).open() as f:
            records = list(map(decode, f))
        require(len(records) == 128, "reference length")
        for rec in records:
            m = rec["mask"]
            require(rec["version"] in versions and [rec["day"]] == d["days"]
                    and [rec["cents"]] == d["prices"]
                    and rec["order"] == f'{name}-{rec["day"]}-{rec["cents"]}-{m}', "reference request")
        states(job["sources"][1], records)
        yield job, index, selection(job, records)
    require(not identities, "missing assigned pair")


def scale(series, size):
    flags = ["start", "director", "reserve", "hold", "waiver", "adverse"]
    domain = dict(id=series, question="release", contract="complete_review",
                  days=["2025-07-01"], prices=[5000], fixed=[], flags=flags)
    end = date(2026, 1, 1)
    depth = size - 1 if series == "chain" else 3

    def row(i, needs, head):
        return Row(f"R{i}", f"{series}/{i}", tuple(needs), head, 0, 10001, START, end)

    def gate(i):
        a, b = divmod(i, 26)
        return "gate_" + chr(97 + a) + chr(97 + b) + ".support"

    def source(edited):
        first = [row(1, ["start"], gate(1)), row(size, ["hold"], "release.opposition")]
        first.extend(row(i, ["adverse"], gate(i)) for i in range(depth + 1, size))
        stages = [tuple(first)]
        for i in range(2, depth):
            stages.append((row(i, [gate(i - 1)], gate(i)),))
        needs = [gate(depth - 1)] + (["director"] if edited else [])
        stages.append((row(depth, needs, "release.support"),))
        version = "edited" if edited else "original"
        return dict(version=version, graph=document(Source(version, frozenset(flags), stages, end)))

    return dict(task="review", domain=domain, sources=[source(False), source(True)])


def members(split, n, lane):
    if lane == "cross":
        return (P, L) if n % 2 == SPLITS.index(split) else (L, P)
    return (P, P) if lane == "python" else (L, L)


def schedule(split, cases):
    if split == "public":
        units = []
        for series in SERIES:
            for i, size in enumerate(SIZES):
                key = f"{series}-{size}"
                cases[key] = scale(series, size)
                for j, method in enumerate(METHODS):
                    rank = seed(PUBLIC, split, "scale", series, i * len(METHODS) + j, "order")
                    units.append((rank, dict(key=key, split=split, family=series,
                                              size=size, method=method, mask=1)))
        for _, unit in sorted(units):
            yield unit
        return
    groups = []
    for job, index, masks in selected(split):
        d = job["domain"]
        cases[d["id"]] = job
        for state, mask in enumerate(masks):
            groups.append(dict(key=d["id"], family=d["question"], split=split,
                               index=index, state=state, mask=mask))
    for n in range(9):
        lanes = []
        for group in groups:
            for j, lane in enumerate(LANES):
                i = ((n * 2 + group["index"]) * 4 + group["state"]) * 3 + j
                rank = seed(FREEZE, split, "timing", group["family"], i, "order")
                lanes.append((rank, dict(group, round=n, lane=lane)))
        for _, pair in sorted(lanes):
            for pos, method in enumerate(members(split, n, pair["lane"])):
                yield dict(pair, position=pos, method=method)
