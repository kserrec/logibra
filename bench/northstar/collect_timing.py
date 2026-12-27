"""Serial Linux controller. Start each cold pair member with fresh processes."""

from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryFile
from time import monotonic_ns as now

from timing_cases import CALLS, DESIGN, FREEZE, ROOT, SPLITS, require, schedule
from zen_graph import decode, encode


LIMIT = 768 << 20
UNIT = 12_000_000_000
ROW = 1_800_000_000_000


def expire(*_):
    raise TimeoutError("shared execution deadline")


def memory(pid):
    directory = Path("/proc") / str(pid)
    try:
        status = (directory / "status").read_text()
        peak = next(int(line.split()[1]) for line in status.splitlines() if line.startswith("VmHWM:"))
        children = (directory / "task" / str(pid) / "children").read_text().split()
    except (FileNotFoundError, StopIteration, ProcessLookupError):
        return []
    return [peak] + [value for child in children for value in memory(child)]


def stop(proc):
    try:
        proc.stdin.close()
        proc.wait(timeout=1)
    except (OSError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.wait()
    proc.stdout.close()


def line(proc):
    data = proc.stdout.readline()
    if not data.endswith(b"\n"):
        raise RuntimeError(f"incomplete response from {proc.args[2]} ({proc.poll()})")
    return data


def send(proc, data):
    proc.stdin.write(data)
    proc.stdin.flush()


def save(data, record, seen, output):
    """Factor only variable trace telemetry after the measured response."""
    items = decode(data)
    require(data == (encode(items) + "\n").encode(), "unexpected serialization")
    times = []
    for item in items:
        if "trace" in item:
            entry = item["trace"]
            response = entry["response"]
            times.append([entry.pop("elapsed_ns"), response.pop("performance"),
                          [n.pop("performance") for n in response["nodes"].values()]])
    payload = encode(items)
    key = sha256(payload.encode()).hexdigest()
    if key not in seen:
        print(payload, file=output, flush=True)
        seen.add(key)
    record.update(artifact=key, trace_times=times, bytes=len(data) - 1,
                  sha256=sha256(data[:-1]).hexdigest())


def measure(procs, errors, request, method, support, replay, remaining):
    minimal = method.startswith("minimal-")
    record, data = {}, None

    def start(name, script, exe, flags):
        launching = now()
        proc = subprocess.Popen([sys.executable, flags, ROOT / script, exe],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=errors, start_new_session=True)
        procs[name] = proc
        if line(proc) != b"ready\n":
            raise RuntimeError("unexpected startup response")
        record[name + "_start_ns"] = now() - launching
        send(proc, request)

    tick = now()
    limit = min(UNIT, remaining)
    signal.setitimer(signal.ITIMER_REAL, limit / 1e9)
    try:
        if not procs:
            start("producer", "timing_worker.py", support, "-EB")
        else:
            send(procs["producer"], b"repeat\n")
        result = record["produce"] = decode(line(procs["producer"]))
        data = line(procs["producer"])
        produced = now()
        record.update(producer_ns=produced - tick)
        if result["status"] == "complete" and not minimal:
            if "checker" not in procs:
                start("checker", "timing_check.py", replay, "-ESB")
            send(procs["checker"], data)
            result = record["check"] = decode(line(procs["checker"]))
        record["status"] = result["status"]
    except TimeoutError:
        record.update(status="timeout", detail="execution deadline")
    except (OSError, ValueError, RuntimeError) as exc:
        record.update(status="process_failure", detail=str(exc))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    elapsed = now() - tick
    if elapsed > limit or record["status"] == "timeout":
        record.update(status="timeout", detail="row deadline" if remaining < UNIT else "execution deadline")
    peaks = {name: memory(proc.pid) for name, proc in procs.items()}
    record.update(elapsed_ns=elapsed, peak_kib=peaks, children=sum(map(len, peaks.values())))
    if record["status"] != "complete":
        errors.seek(0)
        record.update(stderr=errors.read().decode(errors="replace"))
    return record, data


def sequence(job, unit, support, replay, remaining, seen, output):
    method = unit["method"]
    request = (encode([job, method, unit["mask"]]) + "\n").encode()
    calls, procs = [], {}
    failed = False
    with TemporaryFile() as errors:
        try:
            for temperature in CALLS:
                if failed or remaining <= 0:
                    calls.append(dict(status="unattempted", detail="prior stop" if failed else "row cap"))
                    continue
                record, data = measure(procs, errors, request, method, support, replay, remaining)
                remaining -= record["elapsed_ns"]
                calls.append(record)
                if data:
                    save(data, record, seen, output)
                failed = record["status"] != "complete"
        finally:
            for proc in procs.values():
                stop(proc)
    return dict(unit=unit, request_bytes=len(request) - 1, request_sha256=sha256(request[:-1]).hexdigest(),
                calls=calls)


def environment(support, replay):
    def cmd(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()

    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    require(version("zen-engine") == "2.1.8", "ZEN version")
    return dict(revision=FREEZE, design=DESIGN, timer=cmd("git", "rev-parse", "HEAD"),
                cpu=cpu, platform=platform.platform(), load=os.getloadavg(),
                python=platform.python_version(), zen=version("zen-engine"), ocaml=cmd("ocamlc", "-version"),
                dune=cmd("dune", "--version"), build="dune build (default profile)",
                executables={e.name: sha256(e.read_bytes()).hexdigest() for e in (support, replay)},
                unit_ns=UNIT, address_bytes=LIMIT, work=8_000_000, row_ns=ROW)


def collect(directory, support, replay):
    env = environment(support, replay)
    directory.mkdir(exist_ok=False)
    seen = set()
    with (directory / "artifacts.jsonl").open("x") as artifacts:
        for split in (*SPLITS, "public"):
            tick = now()
            cases, charged = {}, defaultdict(int)
            units = list(schedule(split, cases))
            folder = directory / split
            folder.mkdir()
            with (folder / "inputs.jsonl").open("x") as inputs:
                for key, job in cases.items():
                    print(encode([key, job]), file=inputs)
            prepared = now()
            require(prepared - tick < ROW, "schedule cap")
            with (folder / "attempts.jsonl").open("x") as out:
                for i, unit in enumerate(units, 1):
                    key, method = unit["key"], unit["method"]
                    record = sequence(cases[key], unit, support, replay, ROW - charged[method], seen, artifacts)
                    charged[method] += sum(call.get("elapsed_ns", 0) for call in record["calls"])
                    print(encode(record), file=out, flush=True)
                    if i % 144 == 0 or i == len(units):
                        print(split, i, "of", len(units), flush=True)
            env[split] = dict(preparation_ns=prepared - tick, elapsed_ns=now() - tick,
                              charged_ns=charged, load=os.getloadavg())
    env["files"] = {}
    for name in ("artifacts.jsonl", *(f"{s}/{f}.jsonl" for s in (*SPLITS, "public")
                                       for f in ("inputs", "attempts"))):
        data = (directory / name).read_bytes()
        env["files"][name] = dict(bytes=len(data), sha256=sha256(data).hexdigest())
    (directory / "environment.json").write_text(encode(env) + "\n")


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, expire)
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(*(Path(s).resolve() for s in sys.argv[1:]))
