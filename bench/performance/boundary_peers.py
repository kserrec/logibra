"""Linux pipe controls for Step 44.2. A watchdog also covers blocked reads."""
from array import array
import fcntl
import os
from pathlib import Path
import resource
import select
import signal
import subprocess
import termios
from time import monotonic, sleep

import run
import boundary_cases as cases
from common import require


def exchange(name, raw):
    # command, startup input, startup output, trigger, answer, ending, final frame
    if name.startswith("launch-") or name.startswith("once-"):
        cmd, reply = {
            "launch-engine": ([run.ENGINE], b""),
            "launch-cli": ([run.CLI, "--help"], raw["help"]),
            "once-json": (cases.command(True), raw["check-json"]),
            "once-human": (cases.command(False), raw["check-human"]),
        }[name]
        return cmd, b"", reply, b"", b"", b"", b""
    kind, size = name.split("-")
    if kind == "engine":
        return ([run.ENGINE], b"", b"", cases.wire(cases.request(name))+b"\n", raw[size],
                cases.wire(cases.TINY)+b"\n", raw["tiny"])
    if kind == "pipe":
        return [cases.CLIENT, "transport"], raw[size], b"", b"x\n", raw[size], b"", b""
    require(kind == "repl", name)
    return (cases.command(size == "json", True), b"", raw["ready-"+size], b"lines\n",
            raw["lines-"+size], b"quit\n", raw["bye-"+size])


def pause(channel):
    fd = channel.fileno()
    capacity = fcntl.fcntl(fd, fcntl.F_SETPIPE_SZ, 4096)
    select.select([fd], [], [])
    start = monotonic()
    sleep(.075)
    queued = array("i", [0])
    fcntl.ioctl(fd, termios.FIONREAD, queued)
    return dict(capacity=capacity, queued=queued[0], pause_ms=(monotonic()-start)*1000)


def alarm(*args):
    raise TimeoutError("pipe deadline")


def launch(root, cmd):
    # Let the child's exec inherit the comparison ceiling. Avoid charging a
    # Python preexec hook to the executable's startup.
    old = resource.getrlimit(resource.RLIMIT_AS)
    try:
        resource.setrlimit(resource.RLIMIT_AS, (768*1024**2, old[1]))
        return subprocess.Popen(cmd, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True)
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old)


def peer(root, name, raw, batch, blocked=False):
    cmd, pre, initial, trigger, reply, end, final = exchange(name, raw)
    previous = signal.signal(signal.SIGALRM, alarm)
    p = None
    signal.setitimer(signal.ITIMER_REAL, 12)
    try:
        start = monotonic()
        p = launch(root, cmd)

        def send(data):
            p.stdin.write(data)
            p.stdin.flush()

        def read():
            return p.stdout.read(len(reply))

        stats = {}
        if not trigger:
            require(batch == 1 and not blocked, name)
            p.stdin.close()
            first = p.stdout.read()
        else:
            send(pre)
            first = p.stdout.read(len(initial))
            send(trigger)
            if blocked:
                stats = pause(p.stdout)
                require(0 < stats["queued"] <= stats["capacity"] < len(reply), "backpressure")
            warm = read()
            require(warm == reply and first == initial, (name, "warm-up"))
            before = monotonic()
            answers = []
            for _ in range(batch):
                send(trigger)
                answers.append(read())
            elapsed = (monotonic()-before)*1000
            status = Path(f"/proc/{p.pid}/status").read_text().splitlines()
            peak = next(int(s.split()[1]) for s in status if s.startswith("VmHWM:"))
            send(end)
            p.stdin.close()
            tail = p.stdout.read()
        err = p.stderr.read()
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        total = (monotonic()-start)*1000
        require(p.returncode == 0 and not err and first == initial, (name, p.returncode, err[:120]))
        if trigger:
            require(tail == final and all(v == reply for v in answers), (name, "frames"))
        else:
            # Direct wait4.ru_maxrss includes the Python driver's pre-exec
            # footprint on this host. Re-run under a small native parent,
            # outside the launch timer. Check the same bytes again.
            again, rss = run.invoke(root, ["/usr/bin/time", "-f", "%M", *cmd],
                                    stderr_expected=True)
            require(again == first and rss.strip().isdigit(), (name, "RSS observer"))
            peak = int(rss)
        wall = elapsed/batch if trigger else total
        return dict(wall_ms=wall, process_ms=total, process_cpu_ms=1000*(usage.ru_utime+usage.ru_stime),
                    peak_kib=peak, bytes=len(reply if trigger else first),
                    calls_per_second=1000/wall, **stats)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        if p:
            if p.returncode is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            for stream in (p.stdin, p.stdout, p.stderr):
                stream.close()
