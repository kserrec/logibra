"""Extract grounded rows and cited parents, without using saved reason lists."""

from collections import defaultdict
from copy import deepcopy

from baseline_inputs import ROOT
from check_python import check_points, scan, scan_plan
from check_zen import require, same
from logibra_bridge import digest
from logibra_records import read
from python_model import Index, read as read_model
from reasons import cited_proofs, readings, reconstruct
from zen_graph import decode


def zen_rows(task, job):
    rows = {}
    if task == "dispatch":
        for source in job["sources"]:
            path = ROOT / "zen_run" / (source["version"] + ".jsonl")
            for entry in map(decode, path.read_bytes().splitlines()):
                point = entry["response"]["result"]
                rows[point["version"], point["order"]] = [
                    hit["row"] for node in source["graph"]["nodes"][1:-1]
                    for hit in point[node["id"]]]
    else:
        path = ROOT / "challenge_run" / task / (job["domain"]["id"] + ".jsonl")
        for entry in map(decode, path.read_bytes().splitlines()):
            rows[entry["version"], entry["order"]] = sum(entry["matches"], [])
    return rows


def diagnosis(rows, context, hits, targets):
    """Identify every failed condition on all routes upstream of the question."""
    available = {k for k, v in context["reports"].items() if v}
    available.update(rows[k].conclusion for k in hits)
    producers, consumers = defaultdict(list), defaultdict(list)
    for row in rows.values():
        producers[row.conclusion].append(row)
        if row.id in hits:
            for key in row.needs:
                if "." in key:
                    consumers[key].append(row.id)
    shared = {k: ids for k, ids in consumers.items() if len({i[:2] for i in ids}) > 1}
    needed, visited, blocked = list(targets), set(), {}
    while needed:
        key = needed.pop()
        if key in visited:
            continue
        visited.add(key)
        for row in producers[key]:
            missing = sorted(row.needs - available)
            missing += [f"{field} {op} {value}" for field, op, value in row.bounds
                        if (context[field] < value) != (op == "<")]
            require(bool(missing) == (row.id not in hits), "hit and unmet conditions disagree")
            if missing:
                blocked[row.id] = missing
            needed.extend(row.needs)
    return blocked, {k: v for k, v in shared.items() if k in visited}


def native(wire, mapping, seeds, eligible, hits, targets):
    """Interpret native proof IDs and, separately, every applied rule's keys."""
    tag, report = decode(wire)["evidence"]
    require(tag == "Support_report", "wrong operation")
    names = {v: k for k, v in mapping["reports"].items()}
    signs = {v: k for k, v in mapping["decisions"].items()}

    def key(literal):
        kind, name = literal["symbol"]
        require(kind == "Class" and literal["names"] == [["o", True]], "unexpected subject")
        if name in signs:
            return signs[name] + (".support" if literal["positive"] else ".opposition")
        require(literal["positive"], "wrong report sign")
        return None if name == "Here" else names[name]

    observed, applied = {}, {}
    steps = report["evidence"]["steps"]

    def leaf(step):
        fact = key(step["conclusion"])
        require(fact not in observed, "repeated policy observation")
        observed[fact] = 0 if fact is None else seeds[fact]
        return observed[fact]

    roots = cited_proofs(steps, leaf)
    same(key(report["result"]["question"]), targets[0], "native question")
    require(observed == {**seeds, None: 0}, "missing reports")
    for step in steps:
        kind, item = step["reason"]
        if kind != "Applied":
            continue
        require(1 <= item["rule_id"] <= len(eligible) and item["assignment"] == 0
                and item["binding"] == [["?x", ["o", True]]], "wrong rule or binding")
        row = eligible[item["rule_id"] - 1]
        parents = [key(k) for k, _ in item["parents"]]
        require(row.id not in applied and key(step["conclusion"]) == row.conclusion
                and sorted(parents) == (sorted(row.needs) or [None]), "wrong application")
        applied[row.id] = (row.conclusion, tuple(k for k in parents if k is not None))
    same(sorted(applied), sorted(hits), "native grounded rows")
    return readings(reconstruct(seeds.items(), list(applied.values())), targets,
                    roots(report["result"]))


def rename(source, flags):
    changed = deepcopy(source)
    row = changed["graph"]["nodes"][1]["content"]["rules"][1]
    require(row["_id"] == "D02", "wrong rename control")
    row.update(_id="WaiverRoute", row="'WaiverRoute'")
    return Index(read_model(changed, False, flags))


def table_records(task, job):
    domain = job["domain"]
    name, flags = domain["id"], domain["flags"]
    targets = [domain["question"] + suffix for suffix in (".support", ".opposition")]
    versions = [s["version"] for s in job["sources"]]
    archive = read(ROOT / "logibra_run" / f"{task}-logibra-{name}.jsonl")
    header = next(archive)
    same(header["versions"], versions, "native versions")
    same(header["assignment"], digest(dict(job, task=task, method="logibra")), "native assignment")
    native_hits = zen_rows(task, job)
    inputs = []
    for method in ("python", "zen-python"):
        run = decode((ROOT / "python_run" / f"{task}-{method}-{name}.json").read_bytes())
        assignment = dict(job, task=task, method=method)
        same(run["assignment"], digest(assignment), "receipt assignment")
        same(run["versions"], versions, "receipt versions")
        check_points(assignment, run["records"])
        inputs.append(run["records"])

    models, tables = [], []
    for source in job["sources"]:
        model = scan_plan(source, flags + domain["fixed"], task != "dispatch")
        models.append(model)
        tables.append({r.id: r for stage in model.stages for r in stage})
    renamed = rename(job["sources"][0], flags) if task == "dispatch" else None
    for mask, (python, reviewed) in enumerate(zip(*inputs, strict=True)):
        point = python["point"]
        same(point, reviewed["point"], "review coordinate")
        for side, (model, rows) in enumerate(zip(models, tables, strict=True)):
            item = next(archive)
            same([item["point"], item["index"], item["side"]], [point, mask, side], "proof order")
            request, hits, _ = scan(model, domain, point)
            context = model.point(request)
            seeds = {k: 1 << i for i, k in enumerate(flags) if mask >> i & 1}
            seeds.update(dict.fromkeys(domain["fixed"], 0))
            blocked, shared = diagnosis(rows, context, hits, targets)
            eligible = [r for r in rows.values() if all((context[k] < v) == (op == "<")
                                                        for k, op, v in r.bounds)]
            methods = {}
            observed = dict(python=python["outcomes"][side]["rows"],
                            zen=native_hits[model.version, point[0]])
            same(reviewed["outcomes"][side]["rows"], observed["zen"], "reviewed ZEN hits")
            for method, ids in observed.items():
                same(ids, hits, "source applications")
                rules = [(rows[k].conclusion, sorted(rows[k].needs)) for k in ids]
                methods[method] = readings(reconstruct(seeds.items(), rules), targets)
            methods["logibra"] = native(item["wire"], header["maps"][side], seeds, eligible, hits, targets)
            if renamed and side == 0:
                altered = renamed.evaluate(context)
                same(altered, ["WaiverRoute" if k == "D02" else k for k in hits], "renamed hits")
                rules = [(r.conclusion, r.requires) for r in renamed.rows if r.id in altered]
                control = readings(reconstruct(seeds.items(), rules), targets)
                same(control, methods["python"], "renamed reasons")
            yield dict(task=task, id=name, side=side, version=model.version, mask=mask,
                       hits=hits, blocked=blocked, shared=shared, methods=methods)
    require("summary" in next(archive) and next(archive, None) is None, "incomplete archive")
