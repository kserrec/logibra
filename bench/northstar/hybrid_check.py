"""Fresh checker for the shared native trace, complete receipt and additional proof."""

from pathlib import Path
import resource
import sys
from time import monotonic_ns

from check_external import inspect, replayer
from check_python import STATES, scan_plan
from check_zen import check_record, require, same
from history_trace import expand
from hybrid_cases import archive, artifact, traces
from review_native import Expected
from review_source import Rejected, Review, Unsupported, decode, digest, encode


def original(job, side, indexed):
    return Review(dict(job, method="python" if indexed else "logibra"), side, "complete_review")


def requests(review):
    for mask in range(len(review.states)):
        active = review.present(mask)
        if review.day is None:
            order = f"dispatch-{mask}"
        else:
            d = review.job["domain"]
            order = f'{d["id"]}-{review.day}-{review.price}-{mask}'
        req = dict(order=order, version=review.version, reports={k: k in active for k in review.reports})
        if review.day is not None:
            req.update(day=review.day, cents=review.price)
        yield req


def trace_check(review, model, request, entry):
    mask = review.coordinate(request)[-1]
    graph = review.job["sources"][review.side]["graph"]
    check_record(model, graph, entry, request, set(review.hits[mask]),
                 {review.question: STATES[review.states[mask]]})


def model_for(review):
    d = review.job["domain"]
    return scan_plan(review.job["sources"][review.side], d["flags"] + d["fixed"], review.day is not None)


def manifest(review):
    return [[row, needs, head] for row, (needs, head) in review.rules.items()]


def verify_batch(job, side, stage, directory, exe):
    indexed = stage in ("index", "python")
    direct = stage in ("python", "logibra")
    review = original(job, side, indexed)
    version = review.version
    header, records = archive(directory, version, stage)
    proof = None if indexed else Expected(review)
    if indexed:
        same(header["eligible"], manifest(review), "eligible translation")
    if stage == "extra":
        # This stage runs only after the baseline passed. Compare directly to
        # its complete outputs without redoing the common explanation search.
        baseline, checked = archive(directory, version, "index")
        same(baseline["assignment"], digest(dict(job, method="python")), "prior baseline")
        same(len(checked), len(records), "baseline length")
    elif not direct:
        stored, guards = traces(directory, version)
        same(len(stored), len(records), "trace length")
        model = model_for(review)
    with replayer(None if indexed else exe) as replay:
        for mask, (req, record) in enumerate(zip(requests(review), records, strict=True)):
            item = artifact(header, record)
            point = review.coordinate(req)
            start = monotonic_ns()
            if stage == "extra":
                old = checked[mask]
                same(old["point"], point, "prior point")
                same(item["point"], point, "additional point")
                same([item["assignment"], item["versions"], item["side"]],
                     [review.assignment, review.versions, side], "additional binding")
                same(item["claim"], {k: old["claim"][k] for k in ("rows", "state")}, "extra derivation")
                work = 0
            else:
                if not direct:
                    trace_check(review, model, req, expand(stored[mask], guards))
                work = review.check(item, point)
            verified = monotonic_ns()
            result = dict(mask=mask, common_ns=verified-start, comparisons=work)
            if proof:
                query = proof.query(req)
                proof.verify(item, query, mask)
                tick = monotonic_ns()
                response = replay(query, item["wire"], False)["expected"]
                result.update(proof_ns=tick-verified, replay_ns=monotonic_ns()-tick, replay=response)
                if response["status"] == "accepted":
                    same(response["work"], record["work"], "native work")
                    require(0 < record["work"] <= 8_000_000, "work allowance")
                    same(len(record["wire"]), record["wire_bytes"], "wire length")
            yield result


def challenge(payload, exe):
    job, side, req, trace = (payload[k] for k in ("job", "side", "request", "trace"))
    result = {}
    for name, item in payload["parts"].items():
        indexed = name == "index"
        review = original(job, side, indexed)
        point = review.coordinate(req)
        status, work = inspect(review.check, item, point)
        state = item["claim"]["state"]
        part = dict(business=status, comparisons=work, state=state,
                    source=review.states[point[-1]], permit=item["claim"]["permit"])
        if indexed:
            part["translation"] = "accepted" if encode(item["eligible"]) == encode(manifest(review)) else "different"
        else:
            proof = Expected(review)
            query = proof.query(req)
            part["translation"] = inspect(proof.verify, item, query, point[-1])[0]
            with replayer(exe) as replay:
                part["replay"] = replay(query, item["wire"], True)
        if trace is not None:
            try:
                trace_check(review, model_for(review), req, trace)
            except (KeyError, TypeError, ValueError):
                part["trace"] = "different"
            else:
                part["trace"] = "accepted"
        result[name] = part
    return result


if __name__ == "__main__":
    stage, directory, exe = sys.argv[1:]
    try:
        args = decode(sys.stdin.buffer.read())
        if stage == "evidence":
            print(encode(challenge(args, exe)), flush=True)
        else:
            for outcome in verify_batch(*args, stage, Path(directory), exe):
                print(encode(outcome), flush=True)
        final = dict(status="complete")
    except (ValueError, KeyError, Rejected, Unsupported, OverflowError, MemoryError) as exc:
        status = {Unsupported: "unsupported", OverflowError: "work_refusal",
                  MemoryError: "memory_limit"}.get(type(exc), "rejected")
        final = dict(status=status, detail=str(exc))
    print(encode(dict(final, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)))
