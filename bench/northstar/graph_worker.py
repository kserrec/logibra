"""One cold graph producer or independent process checking its saved output."""

from pathlib import Path
import resource
import sys
from time import monotonic_ns

from graph_methods import index, propagate, translate
from graph_receipts import check, native_receipt
from logibra_bridge import Stopped, digest, driver
from zen_graph import decode, encode


def run(graph, method, stage, path, exe):
    info = {}

    def timed(key, fn, *args):
        start = monotonic_ns()
        try:
            return fn(*args)
        finally:
            info[key + "_ns"] = monotonic_ns() - start

    reading = stage == "check"
    wire = timed("read", path.read_bytes) if reading else None
    try:
        if method == "logibra":
            query = timed("prepare", translate, graph)
            with driver(exe, announce=True) as call:
                info["native"], wire = timed("native", call, query, wire)
            if reading:
                receipt = timed("inspect", native_receipt, graph, wire)
        elif reading:
            receipt = timed("inspect", decode, wire)
        else:
            if method == "python":
                outgoing = timed("prepare", index, graph)
                receipt = timed("answer", propagate, graph, outgoing)
            else:
                from graph_alternatives import produce
                receipt = produce(method, graph, exe, timed, info)
            wire = timed("export", lambda: encode(dict(receipt, request=digest(graph))).encode())
        if reading:
            timed("verify", check, graph, receipt)
        else:
            timed("write", path.write_bytes, wire)
    except Stopped as error:
        info.update(status=error.status, native=error.report)
    except ValueError as error:
        info.update(status="rejected" if reading else "invalid_input", detail=str(error))
    return dict(info, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                native_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == "__main__":
    method, stage, path, exe = sys.argv[1:]
    print(encode(run(decode(sys.stdin.buffer.read()), method, stage, Path(path), exe)))
