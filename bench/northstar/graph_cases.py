"""The public delegation inputs. No closures or labels."""

from baseline_inputs import seed
from zen_graph import encode


FAMILIES = ("depth", "branch", "shared", "duplicates", "irrelevant", "started", "empty")
SIZES = (2, 4, 8, 16, 32)


def graph(family, n):
    if family not in FAMILIES or n < 2:
        raise ValueError("unregistered graph shape")
    copies = n if family == "duplicates" else 1
    starts = [["R0", 0, 0, 1], ["R1", 0, 1, 2], ["R2", 1, 0, 2]]
    starts += [[f"{key}.{i}", *fact] for key, *fact in starts[:2] for i in range(1, copies)]
    if family in ("started", "empty"):
        count = n
        edges = [[i, (i + 1) % n] for i in range(n)]
        starts = starts[:1] if family == "started" else []
    elif family in ("branch", "shared"):
        count = 2 * n + 1
        edges = [[0, i] for i in range(1, n + 1)]
        edges += [[i, n + (1 if family == "shared" else i)] for i in range(1, n + 1)]
    else:
        count = n + 1 if family == "depth" else 3
        edges = [[i, i + 1] for i in range(count - 1)]
    return dict(id=f"{family}-{n}", names=count, edges=edges, reports=starts,
                flags=[f"Flag{i}" for i in range(n if family == "irrelevant" else 0)])


def cases():
    return sorted((dict(order=seed("graphs", f, i, "order"), family=f, size=n,
                        graph=graph(f, n)) for f in FAMILIES for i, n in enumerate(SIZES)),
                  key=lambda case: case["order"])


def assignments():
    methods = ("python", "logibra")
    for i, case in enumerate(cases()):
        for method in methods[::-1] if i % 2 else methods:
            yield method, case["graph"]


if __name__ == "__main__":
    for case in cases():
        print(encode(case))
