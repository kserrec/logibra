"""Reconcile the saved history with the registered assignments and intent ledger."""

from collections import Counter
import json
from pathlib import Path
import sys

from check_zen import check_record, require, same
from history import END, build
from history_cases import CHANGES, assignments
from history_reference import expected
from history_trace import expand
import policy_map as policy
from zen_graph import checked_document, decode, encode


def signs(states):
    positive = {q for q, state in states.items() if state in ("support-only", "both")}
    negative = {"!" + q for q, state in states.items() if state in ("opposition-only", "both")}
    return positive | negative


def compare(contract, old, new):
    a, b = signs(old), signs(new)
    delta = {"+" + s for s in b - a} | {"-" + s for s in a - b}
    require(delta.issubset(contract.allowed.split()), f"outside ledger scope: {delta}")
    actions = {q for q in old if (old[q] == "support-only") != (new[q] == "support-only")}
    return delta, actions


def read_graphs(directory, models):
    graphs = {}
    with (directory / "graphs.jsonl").open() as stream:
        for month, line in zip(models, stream, strict=True):
            saved = decode(line)
            model = models[month]
            same(saved["version"], model.version, "graph version")
            graphs[month] = checked_document(model, encode(saved["graph"]))
    return graphs


def checked_answer(saved, cache, model, graph, kind, order, reference):
    same(saved["kind"], kind, "assignment type")
    require(not cache.keys() & saved["guards"].keys(), "redefined native guard")
    cache.update(saved["guards"])
    request = dict(order, version=model.version)
    entry = expand(saved["entry"], cache)
    fired, states = check_record(model, graph, entry, request, *reference)
    require(saved["guards"].keys() <= fired, "unused native guard")
    return fired, states


def check_orders(stream, models, graphs):
    january = policy.load(stop=END)[1]
    native = {m: {} for m in models}
    sample, controls = {}, {}
    counts = Counter()
    pairs = {}
    for month, kind, order in assignments():
        name, day = order["order"], order["day"]
        key = name, day
        contract = CHANGES[month]
        # Independent of the collector's calendar selector and request builder.
        selected = month - 1 if day < f"2025-{month:02}-01" else month
        versions = (selected,) if kind == "calendar" else (month - 1, month)
        results = {}
        for index in versions:
            line = next(stream, None)
            require(line is not None, f"missing record for {name} on {day}")
            results[index] = checked_answer(
                decode(line), native[index], models[index], graphs[index], kind, order,
                expected(january, index, order))
            counts[kind + "_calls"] += 1
            counts["row_matches"] += len(results[index][0])
        if kind == "calendar":
            require(results[selected] == pairs[key][selected], f"wrong rollover for {key}")
            counts["calendar_checks"] += 1
            continue

        (old_hits, old), (new_hits, new) = results.values()
        delta, actions = compare(contract, old, new)
        if kind == "history":
            group = sample.setdefault(models[month].version, dict(
                question=contract.question, threshold=contract.threshold, orders=0,
                changed_matches=0, changed_states=0, changed_permissions=0,
                changed_question=0, changed_question_permission=0))
            group["orders"] += 1
            group["changed_matches"] += old_hits != new_hits
            group["changed_states"] += old != new
            group["changed_permissions"] += bool(actions)
            group["changed_question"] += old[contract.question] != new[contract.question]
            group["changed_question_permission"] += contract.question in actions
            continue

        pairs[key] = results
        if day.endswith("-01"):
            control = contract.controls[int(name.split("-")[-1])]
            require(delta == set(control[2].split()), f"unexpected control signs for {name}")
            controls[name] = dict(added_rows=sorted(new_hits - old_hits),
                                  removed_rows=sorted(old_hits - new_hits),
                                  signs=sorted(delta), changed_permissions=sorted(actions))

    require(next(stream, None) is None, "extra recording")
    for name in controls:
        before, on, after = [pairs[key] for key in sorted(pairs) if key[0] == name]
        old, new = on
        require(before[old] == on[old] and on == after, f"unexpected date effect for {name}")
        require((before[new] != on[new]) == (new == 2), f"wrong renewal date for {name}")
        counts["date_only_changes"] += before[new] != on[new]
    return dict(counts=counts, history=sample, effective_day_controls=controls,
                observed_rules={models[m].version: len(guards) for m, guards in native.items()})


def verify(directory):
    info = decode((directory / "environment.json").read_bytes())
    for field, value in dict(design="8ca0472aa891881b9547c23b342f8a89957d9f9f",
                             zen="2.1.8", trace=True, assigned=469, children=0,
                             deadline_seconds=12, address_bytes=768 * 1024**2).items():
        same(info[field], value, field)
    models, sizes = build()
    graphs = read_graphs(directory, models)
    with (directory / "records.jsonl").open() as stream:
        summary = check_orders(stream, models, graphs)
    return dict(summary, snapshots=sizes)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a history recording directory")
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
