"""Check each serialized result against the controller's independent input."""

import sys
from time import monotonic_ns as now

from check_external import replayer
from check_zen import same, require
from history_trace import expand
from hybrid_check import manifest, model_for, original, requests, trace_check
from review_native import Expected
from review_source import Rejected, Unsupported, decode, encode


def check(job, method, mask, items, replay, phases):
    indexed = method.endswith("python")
    require(len(items) == len(job["sources"]) == 2, "both versions required")
    for side, item in enumerate(items):
        tick = now()
        review = original(job, side, indexed)
        req = next(req for i, req in enumerate(requests(review)) if i == mask)
        point = review.coordinate(req)
        stats = dict(source_ns=now() - tick)
        phases.append(stats)
        if method.startswith("zen-"):
            start = now()
            trace_check(review, model_for(review), req, expand(item["trace"], item["guards"]))
            stats.update(trace_ns=now() - start)
        start = now()
        count = review.check(item, point)
        if indexed:
            same(item["eligible"], manifest(review), "eligible rows")
        stats.update(comparisons=count, receipt_ns=now() - start)
        if not indexed:
            start = now()
            proof = Expected(review)
            query = proof.query(req)
            proof.verify(item, query, mask)
            stats["proof_ns"] = now() - start
            start = now()
            response = replay(query, item["wire"], False)["expected"]
            stats.update(replay_ns=now() - start, replay=response)
            same(response, dict(status="accepted", work=item["work"]), "expected replay")
            require(type(item["work"]) is int and 0 < item["work"] <= 8_000_000, "work")
        stats["total_ns"] = now() - tick


def serve(exe):
    stream = sys.stdin.buffer
    job, method, mask = decode(stream.readline())
    with replayer(exe if method.endswith("logibra") else None) as replay:
        for line in stream:
            phases = []
            try:
                tick = now()
                items = decode(line)
                restore_ns = now() - tick
                check(job, method, mask, items, replay, phases)
                result = dict(status="complete", restore_ns=restore_ns)
            except (KeyError, ValueError, TypeError, Rejected, Unsupported, MemoryError, OverflowError) as exc:
                status = {Unsupported: "unsupported", OverflowError: "work_refusal",
                          MemoryError: "memory_limit"}.get(type(exc), "rejected")
                result = dict(status=status, detail=str(exc))
            print(encode(dict(result, phases=phases)), flush=True)
            if result["status"] != "complete":
                break


if __name__ == "__main__":
    print("ready", flush=True)
    serve(sys.argv[1])
