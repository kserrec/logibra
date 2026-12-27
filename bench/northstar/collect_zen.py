"""Execute the public source controls once in the pinned optional ZEN engine."""

from importlib.metadata import version as package_version
import os
from pathlib import Path
import platform
import resource
import signal
import sys
from time import monotonic_ns

from zen_cases import dispatch_requests, january_requests
from zen_graph import VERSIONS, checked_document, encode, document, source


def deadline(*_):
    raise TimeoutError("ZEN execution exceeded 12 seconds")


def collect(directory):
    import zen

    if package_version("zen-engine") != "2.1.8":
        raise ValueError("this recording requires zen-engine 2.1.8")
    directory.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(python=platform.python_version(), system=platform.platform(), cpu=cpu,
                zen=package_version("zen-engine"), load=os.getloadavg(), trace=True,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0], deadline_seconds=12)
    failed = False
    for version in VERSIONS:
        model = source(version)
        text = encode(document(model))
        (directory / f"{version}.json").write_text(text + "\n")
        checked_document(model, text)
        signal.alarm(12)
        decision = zen.ZenEngine().create_decision(text)
        requests = (dispatch_requests(version) if version != "2025-01"
                    else january_requests())
        with (directory / f"{version}.jsonl").open("x") as stream:
            for request in requests:
                start = monotonic_ns()
                entry = dict(request=request)
                try:
                    point = model.point(request)
                    entry["response"] = decision.evaluate(point, {"trace": True})
                except Exception as exc:
                    failed = True
                    entry["failure"] = dict(kind=type(exc).__name__, detail=str(exc))
                finally:
                    signal.alarm(0)
                entry["elapsed_ns"] = monotonic_ns() - start
                stream.write(encode(entry) + "\n")
                signal.alarm(12)
        signal.alarm(0)
    info.update(peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, children=0)
    (directory / "environment.json").write_text(encode(info) + "\n")
    if failed:
        raise SystemExit("ZEN stopped on one or more requests. See the saved failures.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a new output directory")
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2,) * 2)
    signal.signal(signal.SIGALRM, deadline)
    collect(Path(sys.argv[1]))
