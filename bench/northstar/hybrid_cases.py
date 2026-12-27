"""Assignment and archive formats shared by the matched review and offline grader."""

from copy import deepcopy

from baseline_inputs import jobs, seed
from external_cases import CHALLENGES, substitute
from history_trace import expand
from logibra_records import read
from zen_graph import decode, encode


BRANCHES = ("zen-python", "zen-logibra", "zen-both")
DROPS = ("drop-same", "drop-change")


def batches():
    cases = []
    for task in ("dispatch", "review", "controls"):
        for job in jobs(task):
            for side, source in enumerate(job["sources"]):
                version = source["version"]
                cases.append((seed("review", version, side, "order"), dict(job, task=task), side))
    for rank, job, side in sorted(cases):
        # The extra check always immediately follows its baseline.
        order = ("index", "extra", "replace") if rank % 2 else ("replace", "index", "extra")
        yield job, side, ("zen", *order)


def evidence_units():
    units = []
    for method in ("python", "logibra", *BRANCHES):
        cases = (*CHALLENGES, *DROPS) if method in ("zen-logibra", "zen-both") else DROPS
        for case in cases:
            for arm in ("control", "challenge"):
                units.append(dict(method=method, case=case, arm=arm))
    return sorted(units, key=lambda u: seed("evidence", encode(u), 1, "order"))


def path(directory, version, stage):
    return directory / f"{version}-{stage}.jsonl"


def traces(directory, version):
    with path(directory, version, "zen").open() as stream:
        records = list(map(decode, stream))
    guards = records.pop()["guards"]
    return records, guards


def archive(directory, version, stage):
    data = read(path(directory, version, stage))
    header = next(data)
    records = list(data)
    changes = records.pop()["edits"]
    if stage == "extra":
        if changes:
            raise ValueError("unexpected extra edit table")
    else:
        for record, entry in zip(records, changes, strict=True):
            record["claim"].update(entry)
    return header, records


def artifact(header, record):
    item = dict(header, point=record["point"], claim=record["claim"])
    if "wire" in record:
        item["wire"] = record["wire"].decode()
    return item


def evidence_input(directory, unit):
    """Mutate projections only. The trusted ZEN trace remains as recorded."""
    method, case = unit["method"], unit["case"]
    challenge = unit["arm"] == "challenge"
    side = int(case == "revision" or case in DROPS)
    job = dict(next(jobs("dispatch")), task="dispatch")
    target = job["sources"][side]["version"]
    mask = {"parent": 15, "drop-same": 15, "drop-change": 23}.get(case, 31)
    stored, guards = traces(directory, target)
    trace = expand(stored[mask], guards)
    request = dict(order=f"dispatch-{mask}", version=target,
                   reports={f: bool(mask & 1 << i) for i, f in enumerate(job["domain"]["flags"])})
    version = "original" if challenge and case == "revision" else target
    index = 15 if challenge and case == "order" else mask
    prefix = "drop-" if challenge and case in DROPS else ""

    def get(stage):
        header, records = archive(directory, version, prefix + stage)
        return artifact(header, records[index])

    parts = {}
    if method in ("python", "zen-python", "zen-both"):
        parts["index"] = get("index")
    if method in ("logibra", "zen-logibra", "zen-both"):
        if method == "zen-both" and not prefix:
            proof = get("extra")
            proof["claim"] = {**deepcopy(parts["index"]["claim"]), **proof["claim"]}
        else:
            proof = get("replace")
        parts["native"] = proof
    if challenge and not prefix:
        for part in parts.values():
            # Changes to the expected request are idempotent across both components.
            substitute(case, job, request, part)
    return dict(job=job, side=side, request=request, parts=parts,
                trace=trace if method in BRANCHES else None)
