"""Public and development assignments only. No answer files or variant recipes."""

from datetime import date
from hashlib import sha256
from pathlib import Path

from policy_map import Row, START
from zen_graph import Source, decode, document


ROOT = Path(__file__).parent
DESIGN = "c752ba656c92bfbcbf2049ac8cc1d053078d27f9"
PUBLIC = "522d0e6b1317aca3f50d9ab889c14e81c6ecafa3"
FAMILIES = ("rewrite", "expansion", "restriction", "scoped", "threshold",
            "prerequisite", "objection", "approval")
TASKS = {
    "discovery": ("examples", "property", "python"),
    "shipping": ("examples", "property", "python"),
    "review": ("python", "zen-python"),
    "controls": ("python", "zen-python"),
    "dispatch": ("python", "zen-python"),
    "history": ("python",),
}


def seed(task, family, index, purpose):
    split = "development" if task == "discovery" else "public"
    text = f"northstar-45-v1/{PUBLIC}/{split}/{task}/{family}/{index}/{purpose}"
    return int.from_bytes(sha256(text.encode("ascii")).digest()[:8], "big")


def shipping():
    end = date(2026, 1, 1)
    flags = ["member", "promo", "hold"]

    def source(name, guards):
        rows = [Row(f"SH{i}", f"shipping/{name}/{i}", needs, "shipping.support",
                    floor, 10001, START, end) for i, (needs, floor) in enumerate(guards)]
        rows.append(Row("SH2", "shipping/hold", ("hold",), "shipping.opposition",
                        0, 10001, START, end))
        graph = document(Source(name, frozenset(flags), (tuple(rows),), end))
        return dict(version=name, graph=graph)

    original = source("ship-original", [((), 5000)])
    for i in sorted((0, 1), key=lambda j: seed("shipping", "shipping", j, "order")):
        new = source(f"ship-{i}", [(("member",), 5000), (("promo",), (5000, 0)[i])])
        domain = dict(id=f"shipping-{i}", flags=flags, fixed=[], question="shipping",
                      days=["2025-07-01"], active_days=["2025-07-01"], prices=[0, 10000],
                      contract="no_new_permissions")
        yield dict(domain=domain, sources=[original, new],
                   seed=seed("shipping", "shipping", i, "property"))


def history():
    from history_cases import CHANGES, catalog, points

    with (ROOT / "history_run/graphs.jsonl").open() as stream:
        graphs = list(map(decode, stream))
    flags = list(catalog())
    for month in sorted(CHANGES, key=lambda m: seed("history", "adjacent", m - 2, "order")):
        orders = []
        for item in points(month, flags):
            mask = sum(1 << i for i, f in enumerate(flags) if item["reports"][f])
            orders.append([item["order"], item["day"], item["cents"], mask])
        domain = dict(id=f"history-{month:02}", flags=flags, fixed=[], orders=orders,
                      question=CHANGES[month].question)
        yield dict(domain=domain, sources=graphs[month - 2:month])


def jobs(task):
    if task in ("discovery", "review", "controls"):
        seeds = {f'ns-{seed("discovery", family, i, "order"):016x}':
                 seed("discovery", family, i, "property") for family in FAMILIES for i in (0, 1)}
        with (ROOT / "challenge_run" / task / "inputs.jsonl").open() as stream:
            for case in map(decode, stream):
                if task == "discovery":
                    case["seed"] = seeds[case["domain"]["id"]]
                yield case
    elif task == "shipping":
        yield from shipping()
    elif task == "history":
        yield from history()
    elif task == "dispatch":
        versions = ("original", "director", "bypass")
        flags = "sale stock insurance current waiver director hold adverse promotion".split()
        sources = [dict(version=v, graph=decode((ROOT / "zen_run" / f"{v}.json").read_bytes()))
                   for v in versions]
        yield dict(domain=dict(id=task, question=task, flags=flags, fixed=[], days=[None],
                               prices=[None]), sources=sources)
    else:
        raise ValueError("unregistered baseline task")


def assignments(task):
    for case in jobs(task):
        for method in TASKS[task]:
            yield dict(task=task, method=method, **case)
