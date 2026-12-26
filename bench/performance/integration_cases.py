"""Phase 32 invariants, Phase 37 expectations, mixed inputs and untouched seed."""
from functools import cache
from random import Random

from integration_builds import HERE, PARENT, history, run, require, encode, json
import scale

SEEDS = {"mixed": 44301, "holdout": int(run.digest(("logibra-holdout-44"+PARENT).encode())[:16], 16)}
DATABASE = {
    "compile-library": (95, "compiled", "-", 0),
    "library-join": (95, "9/9", "463506", 86667),
    "readers": (68, "3/3", "39320", 6019),
    "readers-20k": (68, "1/3", "20000", 3447),
    "ground-converse": (71, "yes", "19930", 3535),
    "pairs": (71, "25/25", "526618", 99056),
    "chain": (125, "6 paths", "919868", 44088),
    "diamond": (141, "5 paths", "824714", 40170),
    "cycle": (141, "16 paths", "1471481", 71469),
    "chain-limit": (125, "resource_limit", "-", 0),
}


@cache
def grid():
    data = json.loads((HERE.parent/"compare/results/scale.json").read_bytes())
    rows = {(r["series"], r["n"]): r["samples"][0] for r in data["series"] if r["tool"] == "Logibra"}
    require(len(rows) == 74, "historical grid")
    return rows


def plan(direct):
    mode = "source terms" if direct else "indexed atoms"
    return (f"incremental-rules-0.1, {mode}, 4 names, 80 initial assignments, 16949 planning units\n"
            "Component 1  rule 1  order ?x ?y  assignments 16  stable inputs 1\n"
            "Component 2  rule 2  order ?x ?m ?y  assignments 64  stable inputs 2\n")


def cells():
    for kind, n in grid():
        yield "scale", kind, n, scale.fixture(kind, n)
    for label, seed in SEEDS.items():
        rng = Random(seed)
        for i in range(3):
            for kind in rng.sample(scale.SERIES, len(scale.SERIES)):
                n = rng.randrange(2, 5)
                if kind == "bound":
                    n = (11 if label == "mixed" else 21)+i
                data = scale.fixture(kind,n)
                if "source" in data:
                    data["source"] = f"-- {label} {i} {kind} 🦉\n"+data["source"]
                elif kind == "width":
                    data = json.loads(encode(data).replace("+C", f"+W{label}{i}C"))
                yield label, kind, n, data


def check(label, kind, n, row, size=None):
    expected = grid()[kind,n] if label == "scale" else {"status": "ok"}
    status = expected["status"]
    require(row["status"] == status, (label,kind,n,row["status"]))
    if status == "resource_limit":
        require(row == dict(status=status, reason=expected["reason"]), "different refusal")
        return
    answer, unchecked = row["answer"], []
    if kind in ("people", "conflict"):
        count = expected.get("answer_count", n)
        want = {f"u{i}": "conflict" if kind == "conflict" else "yes" if i%2 else "open"
                for i in range(count)}
        unchecked = [f"u{i}" for i in range(count,n)]
        require(list(answer) == list(want), "changed membership prefix")
    elif kind in scale.COUNTS:
        want = "open"
    elif kind in scale.GRAPHS:
        want = scale.graph_answer(kind,n)
    else:
        want = {"u0":"supported-only"}
    require(answer == want and row["unchecked"] == unchecked, ("answer",kind,n))
    if size is None:
        size = len(row["wire"].encode())
    require(type(row["work"]) is int and 0 < row["work"] <= 8000000 and
            type(size) is int and 0 < size <= 16*1024**2, "result")
    if label == "scale":
        require(row["work"] == expected["work"] and
                (status == "partial-work" or size == expected["bytes"]),
                ("historical work or proof length",kind,n))


def histories():
    for spec in history.cases.histories():
        yield "original", *spec
    for name, seed in SEEDS.items():
        for index in Random(seed).sample(range(2000000, 3000000),8):
            for case in history.cases.model.seeded(index):
                yield name, case.name, history.cases.graph(case), case
