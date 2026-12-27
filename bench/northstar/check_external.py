"""One independent review process. First line is trusted input, then one artifact per order."""

from contextlib import contextmanager
import resource
import subprocess
import sys
from time import monotonic_ns

from review_native import Expected
from review_source import Rejected, Review, Unsupported, decode, encode


@contextmanager
def replayer(exe):
    if exe is None:
        yield None
        return
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def replay(query, wire, embedded, limit=8_000_000):
            if "\n" in wire:
                raise Rejected("wire")
            cmd = encode(dict(query, embedded=embedded, limit=limit))
            proc.stdin.write((cmd + "\n" + wire + "\n").encode())
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("native checker stopped")
            return decode(line)

        try:
            yield replay
        finally:
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("native checker exit")


def inspect(call, *args):
    try:
        value = call(*args)
    except Rejected as exc:
        return str(exc), None
    except (IndexError, KeyError, ValueError, TypeError, AttributeError):
        return "malformed", None
    return "accepted", value


def examine(review, proof, replay, request, artifact, embedded):
    start = monotonic_ns()
    point = review.coordinate(request)
    status, work = inspect(review.check, artifact, point)
    result = dict(business=status, comparisons=work)
    if proof:
        query = proof.query(request)
        result["proof"] = inspect(proof.verify, artifact, query, point[-1])[0]
        tick = monotonic_ns()
        result["replay"] = replay(query, artifact["wire"], embedded)
        result["replay_ns"] = monotonic_ns() - tick
    result["elapsed_ns"] = monotonic_ns() - start
    return result


def run(exe, both):
    source = decode(sys.stdin.buffer.readline())
    review = Review(source["job"], source["side"], source["intent"])
    proof = Expected(review) if review.job["method"] == "logibra" else None
    orders = source["orders"]
    if not both:
        masks = [review.coordinate(req)[-1] for req in orders]
        if masks != list(range(len(review.states))):
            raise ValueError("incomplete external assignment")
    elif len(orders) != 1:
        raise ValueError("expected one challenge record")
    with replayer(exe if proof else None) as call:
        for request, raw in zip(orders, sys.stdin.buffer, strict=True):
            result = examine(review, proof, call, request, decode(raw), both)
            print(encode(result), flush=True)
    return "complete"


if __name__ == "__main__":
    try:
        status = run(sys.argv[1], sys.argv[2] == "pair")
    except Unsupported:
        status = "unsupported"
    except MemoryError:
        status = "memory_limit"
    except OverflowError:
        status = "work_refusal"
    except (IndexError, KeyError, TypeError, ValueError):
        status = "invalid_input"
    print(encode(dict(status=status, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)))
