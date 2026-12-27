"""Offline reconstruction, direct-result comparison and cost attribution."""

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import resource
import signal
import sys

from baseline_inputs import ROOT, jobs
from check_external import replayer
from check_python import STATES
from check_zen import require, same
from collect_hybrid import DESIGN, LIMIT, SECOND, prerequisites, sequence
from grade_external import expected as previous_layers
from hybrid_cases import BRANCHES, DROPS, archive, artifact, evidence_input, evidence_units, path, traces
from hybrid_check import challenge, manifest, original, requests, verify_batch
from logibra_records import read
from review_native import Expected
from zen_graph import decode, encode


IMPLEMENTATION = "92d323ad9eb95b909eaae95247248fbb06885872"
FINAL = dict(zip(BRANCHES, ("index", "replace", "extra")))


def lines(file):
    with file.open() as stream:
        yield from map(decode, stream)


def answers():
    public = defaultdict(list)
    for row in lines(ROOT / "fixtures/dispatch.jsonl"):
        public[row["version"]].append(row)
    challenge_dir = ROOT / "challenge_run"
    other = {row["id"]: row["answers"] for d in (challenge_dir, challenge_dir / "controls")
             for row in lines(d / "answers.jsonl")}
    return public, other


def prior(job, side):
    """Restore both direct methods' business results including all five edit lists."""
    task, name = job["task"], job["domain"]["id"]
    py = decode((ROOT / "python_run" / f"{task}-python-{name}.json").read_bytes())
    stream = read(ROOT / "logibra_run" / f"{task}-logibra-{name}.jsonl")
    next(stream)
    native = []
    for entry in stream:
        if "summary" in entry:
            for item, edits in zip(native, entry["summary"]["edits"][side], strict=True):
                item.update(edits)
            break
        if entry["side"] == side:
            native.append(entry["claim"])
    for record, claim in zip(py["records"], native, strict=True):
        direct = record["outcomes"][side]
        same({k: direct[k] for k in claim}, claim, "prior direct agreement")
    return native


def compare(claim, ref):
    same([STATES[claim["state"]], claim["permit"], claim["reverse"]],
         [ref["state"], ref.get("dispatch", ref.get("permit")), ref["reverse"]], "decision or edits")
    for key in ("reasons", "withdraw", "add"):
        same(claim[key], [ref[s][key] for s in ("support", "opposition")], key)


def check_omission(job, side, stage, header, rows, public, exe):
    # The earlier original graph supplies an independently authored version
    # of the omitted condition. Retain the actual director binding and tag.
    altered = deepcopy(job)
    altered["sources"][side]["graph"] = job["sources"][0]["graph"]
    indexed = stage == "drop-index"
    review = original(altered, side, indexed)
    review.assignment = original(job, side, indexed).assignment
    if indexed:
        same(header["eligible"], manifest(review), "altered rows")
    else:
        proof = Expected(review)
    with replayer(None if indexed else exe) as call:
        for mask, (req, row) in enumerate(zip(requests(review), rows, strict=True)):
            item = artifact(header, row)
            review.check(item, review.coordinate(req))
            compare(item["claim"], public["original"][mask])
            if not indexed:
                query = proof.query(req)
                proof.verify(item, query, mask)
                same(call(query, item["wire"], False)["expected"],
                     dict(status="accepted", work=row["work"]), "altered proof")


def semantic(entry):
    return {k: v for k, v in entry.items() if not k.endswith("_ns")}


def measurements(entry, records):
    producer, check = entry["producer"], entry.get("check", {})
    counters = Counter(batches=1, artifact_bytes=entry["artifact_bytes"], children=entry["children"],
                       elapsed_ns=entry["elapsed_ns"], producer_ns=producer["elapsed_ns"],
                       check_ns=check.get("elapsed_ns", 0), charged_ns=entry["charged_ns"])
    for key in ("prepare_ns", "extraction_ns", "edits_ns"):
        counters[key] += producer.get(key, 0)
    for row in records:
        for key in ("elapsed_ns", "translate_ns", "derive_ns", "trace_ns", "reason_ns", "wire_bytes", "work"):
            counters["zen_call_ns" if key == "elapsed_ns" else key] += row.get(key, 0)
        for k, v in row.get("cpu_us", {}).items():
            counters[k + "_cpu_us"] += v
    for row in check.get("results", []):
        for key in ("common_ns", "proof_ns", "replay_ns"):
            counters[key] += row.get(key, 0)
    return counters


def worker_count(child, native, charged):
    """A deadline can expire before launch or kill a worker before its final report."""
    elapsed, status = child["elapsed_ns"], child["status"]
    require(type(elapsed) is int and elapsed >= 0, "worker timing")
    if status == "timeout":
        require(charged >= 12 * SECOND, "early timeout")
    if elapsed == 0:
        same(child, dict(status="timeout", results=[], elapsed_ns=0), "unlaunched worker")
        return 0
    if "code" in child:
        require(status in ("process_failure", "memory_limit", "timeout")
                and "native_kib" not in child and "peak_kib" not in child, "aborted worker")
        return 1  # No report from the parent worker about any nested process.
    require(status in ("complete", "rejected", "unsupported", "incomplete", "work_refusal",
                       "invalid_input", "process_failure", "unavailable", "memory_limit"), "worker status")
    peak, nested = child.get("peak_kib"), child.get("native_kib")
    require(type(peak) is int and 0 < peak <= LIMIT//1024 and type(nested) is int
            and 0 <= nested <= LIMIT//1024, "worker memory")
    # A completed replay prefix or a structured driver failure establishes
    # launch even when a later check fails. Earlier input errors need not.
    driver_failure = isinstance(child.get("detail"), dict) and "failure" in child["detail"]
    if driver_failure or status == "incomplete":
        require(native and driver_failure, "unexpected native failure")
    ran = status == "complete" or child["results"] or driver_failure
    require(not nested or native, "unexpected native process")
    require(not (native and ran) or nested > 0, "missing native process")
    return 1 + int(nested > 0)


def accounting(entry, done, *, prior_stages=None):
    stage, version = entry["stage"], entry["version"]
    previous = ([done[version, k] for k in prerequisites(stage)]
                if prior_stages is None else prior_stages)
    if any(p["status"] != "complete" for p in previous):
        same(entry, dict(stage=stage, version=version, children=0, status="unattempted"),
             "missing prerequisite")
        return
    require(entry["status"] != "unattempted", "available prerequisite")
    require(type(entry["elapsed_ns"]) is int and entry["elapsed_ns"] > 0, "stage timing")
    same(entry["charged_ns"], entry["elapsed_ns"] + sum(p["elapsed_ns"] for p in previous),
         "shared cost")
    charged, producer = entry["charged_ns"], entry["producer"]
    native = stage in ("replace", "extra", "drop-replace", "logibra")
    children = worker_count(producer, native, charged)
    elapsed, status = producer["elapsed_ns"], producer["status"]
    if elapsed == 0:
        same(entry["artifact_bytes"], 0, "unlaunched artifact")
    checking = status == "complete" and stage in (*FINAL.values(), "python", "logibra")
    same("check" in entry, checking, "checker launch")
    if checking:
        check = entry["check"]
        children += worker_count(check, native, charged)
        elapsed += check["elapsed_ns"]
        status = check["status"]
        if native and status == "complete":
            replies = (row["replay"]["status"] for row in check["results"])
            failure = next((s for s in replies if s != "accepted"), None)
            if failure is not None:
                status = {"resource_limit": "work_refusal", "incomplete_search": "incomplete",
                          "internal": "process_failure", "unsupported": "unsupported"}.get(failure, "rejected")
    if status == "complete" and charged > 12 * SECOND:
        status = "timeout"
    same(entry["status"], status, "stage outcome")
    same(entry["children"], children, "process count")
    require(elapsed <= entry["elapsed_ns"], "stage timing")


def evidence_accounting(raw):
    if raw["status"] == "unattempted":
        same(raw, dict(unit=raw["unit"], status="unattempted", detail=raw["detail"], children=0),
             "unattempted evidence")
        return
    elapsed, child = raw["elapsed_ns"], raw["check"]
    require(type(elapsed) is int and elapsed > 0, "challenge deadline")
    native = raw["unit"]["method"] in ("logibra", "zen-logibra", "zen-both")
    same(raw["children"], worker_count(child, native, elapsed), "evidence process count")
    require(child["elapsed_ns"] <= elapsed, "challenge deadline")
    same(raw["status"], "timeout" if elapsed > 12 * SECOND else child["status"], "evidence outcome")


def matrix(directory, exe):
    public, other = answers()
    stats = defaultdict(lambda: defaultdict(Counter))
    done, costs = {}, defaultdict(Counter)
    for assignment, entry in zip(sequence(), lines(directory / "attempts.jsonl"), strict=True):
        job, side, stage = assignment
        task, name = job["task"], job["domain"]["id"]
        version = job["sources"][side]["version"]
        same([entry["version"], entry["stage"]], [version, stage], "stage order")
        accounting(entry, done)
        done[version, stage] = entry
        if entry["status"] != "complete":
            continue
        data = encode([job, side]).encode()
        same([entry["input_bytes"], entry["input_sha256"], entry["artifact_bytes"]],
             [len(data), sha256(data).hexdigest(), path(directory, version, stage).stat().st_size],
             "input identity and artifact length")
        if stage == "zen":
            rows = traces(directory, version)[0]
        else:
            header, rows = archive(directory, version, stage)
            if stage.startswith("drop-"):
                task = "fixtures"
                check_omission(job, side, stage, header, rows, public, exe)
            else:
                fresh = verify_batch(job, side, stage, directory, exe)
                saved = entry["check"]["results"]
                direct = prior(job, side)
                for mask, (item, old, checked, actual) in enumerate(zip(rows, direct, saved, fresh, strict=True)):
                    same(semantic(actual), semantic(checked), "offline verification")
                    if stage != "index":
                        same(checked["replay"]["status"], "accepted", "native completion")
                    claim = item["claim"]
                    if stage == "extra":
                        same(claim, {k: old[k] for k in ("rows", "state")}, "added answer")
                    else:
                        same(claim, old, "direct receipt")
                        ref = (public[version][mask] if task == "dispatch"
                               else other[name][mask][("old", "new")[side]])
                        compare(claim, ref)
        same(len(rows), 1 << len(job["domain"]["flags"]), "version coverage")
        counts = measurements(entry, rows)
        costs[stage].update(counts)
        stats[task][stage].update(counts)

    scores = defaultdict(dict)
    for task in ("dispatch", "review", "controls"):
        for job in jobs(task):
            first, *later = [s["version"] for s in job["sources"]]
            for second in later:
                size = 1 << len(job["domain"]["flags"])
                scores[task][second] = dict(question=job["domain"]["question"], assigned=size)
                for method, stage in FINAL.items():
                    statuses = [done[v, stage]["status"] for v in (first, second)]
                    scores[task][second][method] = dict(statuses=statuses,
                        complete=size if statuses == ["complete", "complete"] else 0)
    for stage in FINAL.values():
        require(costs[stage]["charged_ns"] <= 1800 * SECOND, "method budget")
    return dict(reviews=scores, stages=stats, total=costs,
                stops=[dict(version=v, stage=s, status=e["status"]) for (v, s), e in done.items()
                       if e["status"] != "complete"])


def detected(part):
    checks = [part["business"], part["translation"], part.get("trace", "accepted")]
    if "replay" in part:
        for reply in part["replay"].values():
            if reply["status"] not in ("invalid", "different_request", "accepted"):
                return None
            checks.append(reply["status"])
    return any(k != "accepted" for k in checks)


def right_layer(unit, name, result):
    """Keep a rejection at the wrong layer distinct from a successful check."""
    case = unit["case"]
    bad = unit["arm"] == "challenge"
    indexed = name == "index"
    if case in DROPS and bad:
        prior = dict(business="dependency" if case == "drop-change" else "accepted")
        if not indexed:
            prior.update(proof="translation", embedded="accepted", expected="different_request")
    else:
        prior = previous_layers(dict(unit, method="python" if indexed else "logibra"))
    if indexed:
        altered = bad and (case in DROPS or case in ("revision", "unused"))
        prior["translation"] = "different" if altered else "accepted"
    else:
        prior["translation"] = prior.pop("proof")
    if unit["method"] in BRANCHES:
        prior["trace"] = "different" if bad and case == "facts" else "accepted"
    actual = {k: result[k] for k in ("business", "translation", "trace") if k in result}
    actual.update({k: v["status"] for k, v in result.get("replay", {}).items()})
    return actual == prior


def evidence(directory, exe):
    previous = decode((ROOT / "external_run/summary.json").read_bytes())
    scores = defaultdict(Counter)
    for method, row in previous.items():
        for arm in ("control", "challenge"):
            scores[method][arm + "_assigned"] = row["counts"][arm]["assigned"]
            scores[method][arm + "_correct"] = row["counts"][arm]["correct"]
    for unit, raw in zip(evidence_units(), lines(directory / "evidence.jsonl"), strict=True):
        same(raw["unit"], unit, "evidence assignment")
        evidence_accounting(raw)
        counts = scores[unit["method"]]
        arm, case = unit["arm"], unit["case"]
        counts[arm + "_assigned"] += 1
        if raw["status"] != "complete":
            counts[raw["status"]] += 1
            continue
        payload = evidence_input(directory, unit)
        data = encode(payload).encode()
        same([raw["input_bytes"], raw["input_sha256"]], [len(data), sha256(data).hexdigest()], "evidence bytes")
        fresh = challenge(payload, exe)
        same(raw["check"]["results"], [fresh], "evidence reproduction")
        names = {"python": ["index"], "zen-python": ["index"], "zen-both": ["index", "native"]}
        same(sorted(fresh), names.get(unit["method"], ["native"]), "components")
        results = {k: detected(v) for k, v in fresh.items()}
        if None in results.values():
            counts["inconclusive"] += 1
            continue
        if unit["method"] == "zen-both" and arm == "challenge":
            counts["additional_catches"] += int(results["native"] and not results["index"])
        if any(results.values()) != (arm == "challenge"):
            counts["accepted_false" if arm == "challenge" else "rejected_intact"] += 1
        elif not all(right_layer(unit, name, part) for name, part in fresh.items()):
            counts["wrong_layer"] += 1
        else:
            counts[arm + "_correct"] += 1
        if case in DROPS:
            for name, result in fresh.items():
                bad = arm == "challenge"
                expected = 0 if case == "drop-change" else 1
                same([result["source"], result["state"], result["permit"]],
                     [expected, 1 if bad else expected, bad or expected == 1], "omission effect")
                if bad:
                    counts[name + "_receipt_only_misses"] += int(result["business"] == "accepted")
                    counts[name + "_translation_catches"] += int(result["translation"] != "accepted")
                    if name == "native":
                        counts["embedded_accepts"] += int(result["replay"]["embedded"]["status"] == "accepted")
                        counts["expected_rejects"] += int(result["replay"]["expected"]["status"] == "different_request")
        counts["new_elapsed_ns"] += raw["elapsed_ns"]
    for name in ("python", "logibra", *BRANCHES):
        same([scores[name][arm + "_assigned"] for arm in ("challenge", "control")], [11, 11],
             "paired evidence denominator")
    return scores


def grade(directory, exe, implementation=IMPLEMENTATION):
    env = decode((directory / "environment.json").read_bytes())
    same([env[k] for k in ("design", "implementation", "zen", "address_bytes", "unit_seconds", "work")],
         [DESIGN, implementation, "2.1.8", LIMIT, 12, 8_000_000], "measurement settings")
    return dict(matrix(directory, exe), evidence=evidence(directory, exe))


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    signal.alarm(1800)
    print(encode(grade(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), *sys.argv[3:])))
