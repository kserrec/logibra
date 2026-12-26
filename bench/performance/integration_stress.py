"""Linux only. Drive two private sessions and collect our own orphaned workers."""
from contextlib import contextmanager
from collections import Counter
import ctypes
from hashlib import sha256
import os
from pathlib import Path
import signal
import subprocess
import sys
from time import monotonic, sleep

sys.path.insert(0, str(Path(__file__).resolve().parent))
from integration_builds import roots, run, require, encode, json

RATES = (100, 400, 0)
LOSS = (signal.SIGTERM, signal.SIGHUP, signal.SIGKILL)


def crowded():
    names = "".join(f"−s{i}*" for i in range(5))
    def witness(i):
        bits = "".join(("+" if i & (1 << j) else "−")+f"X{j}" for j in range(3))
        return "+A+("+bits+")"
    return "\n".join(["−("+names+")+(+A−A)", *map(witness, range(6))])


def expired(*_):
    raise TimeoutError("exchange")


@contextmanager
def deadline():
    signal.setitimer(signal.ITIMER_REAL, 12)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


@contextmanager
def client(root, args):
    with subprocess.Popen(args, stdin=-1, stdout=-1, stderr=-1, cwd=root,
                          preexec_fn=run.limits, start_new_session=True) as p:
        try:
            yield p
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)


def children(p):
    return Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()


def worker(p):
    while not (ids := children(p)):
        sleep(.0002)
    require(len(ids) == 1, ids)
    return int(ids[0])


def snapshot(p):
    root = Path(f"/proc/{p.pid}")
    stats = (root/"stat").read_text().rsplit(")",1)[1].split()
    status = {s.split(":")[0]:int(s.split()[1]) for s in (root/"status").read_text().splitlines()
              if s.startswith(("VmRSS:", "VmHWM:"))}
    # The entries are descriptor numbers only. Never follow the links.
    fds = sorted(int(n) for n in os.listdir(root/"fd") if n.isdecimal())
    require(fds == [0,1,2], fds)
    return dict(cpu_s=sum(map(int,stats[11:15]))/os.sysconf("SC_CLK_TCK"),
                rss_kib=status["VmRSS"], peak_kib=status["VmHWM"], fds=fds)


def check(repl, kind, raw):
    row = json.loads(raw)
    require(raw.endswith(b"\n"), "framing")
    if repl:
        require(row["schema"] == "tfl-repl-0.1", "schema")
        if kind in ("ready", "lines", "quit"):
            require(row["operation"] == kind and row["ok"] is True and
                    row["command_exit_status"] == 0, kind)
            if kind == "lines":
                require(row["lines"] == crowded().splitlines(), "changed state")
        else:
            status, error = (2, "syntactic") if kind == "reject" else (3, "cancelled")
            require(row["command_exit_status"] == status and row["ok"] is False and
                    [v["class"] for v in row["errors"]] == [error], kind)
    elif kind == "parse":
        require(raw == b'{"ok":true,"tfl":"+A+B","english":"some a is b"}\n', "parse")
    else:
        require(set(row) == {"error","class"} and row["class"] == kind, kind)


def schedule(repl, i):
    if i % 12 == 0:
        yield "cancelled", i % 24 == 0
    elif i % (4 if repl else 3) == 0:
        yield "reject" if repl else "timeout", False
    yield "lines" if repl else "parse", False


def totals(repl):
    return (Counter(lines=3000, reject=500, cancelled=250) if repl else
            Counter(parse=3000, timeout=750, cancelled=250))


def message(kind):
    if kind in ("lines","quit","reject"):
        return {"reject":b"add +A\n", "lines":b"lines\n", "quit":b"quit\n"}[kind]
    if kind == "parse":
        return b'{"cmd":"parse","tfl":"+A+B","timeout_ms":5000}\n'
    return (encode(dict(cmd="signed-consistency", program=crowded(),
                        timeout_ms=1 if kind == "timeout" else 5000))+"\n").encode()


def session(root, repl, emit):
    args = [run.ENGINE]
    if repl:
        with (root/"stress.tfl").open("x") as src:
            src.write(crowded())
        args = [run.CLI,"--timeout-ms","5000","repl","--json","stress.tfl"]
    start = monotonic()
    outputs = {}
    counts = Counter()
    targets = []
    transcript = sha256()
    with client(root,args) as p:
        def exchange(kind, group=False):
            with deadline():
                before = monotonic()
                if kind != "ready":
                    request = b"signed-consistency\n" if repl and kind == "cancelled" else message(kind)
                    p.stdin.write(request)
                    p.stdin.flush()
                    if kind == "cancelled":
                        worker(p)
                        (os.killpg if group else os.kill)(p.pid, signal.SIGINT)
                reply = p.stdout.readline()
                ms = (monotonic()-before)*1000
                if kind not in outputs:
                    check(repl, kind, reply)
                    outputs[kind] = reply
                require(reply == outputs[kind], ("response drift",kind,reply[:240]))
                transcript.update(reply)
                if kind != "quit":
                    require(not children(p), "unreaped worker")
                require(monotonic()-start < 900, "session deadline")
                return ms

        if repl:
            exchange("ready")
        for index,rate in enumerate(RATES):
            times = []
            block = monotonic()
            for i in range(1,1001):
                if rate:
                    sleep(max(0, block+(i-1)/rate-monotonic()))
                batch = []
                for kind,group in schedule(repl,index*1000+i):
                    batch.append(exchange(kind,group))
                    counts[kind] += 1
                    if kind == "cancelled":
                        targets.append(group)
                times.append(batch)
                if i % 250 == 0:
                    emit(dict(rate=rate, controls=i, elapsed=monotonic()-block, times_ms=times,
                              **snapshot(p)))
                    times = []
        require(counts == totals(repl) and targets == [False,True]*125, "exchange totals")
        if repl:
            exchange("quit")
        with deadline():
            p.stdin.close()
            require(p.wait() == 0 and not p.stdout.read() and not p.stderr.read(), "shutdown")
    return dict(transcript=transcript.hexdigest(), replies={k:v.decode() for k,v in outputs.items()},
                counts=counts, group_signals=targets)


def loss(root, sig):
    with client(root,[run.CLI,"--timeout-ms","240","replay","--json"]) as p, deadline():
        p.stdin.write(b" "*262144)
        p.stdin.flush()
        pid = worker(p)
        start = monotonic()
        p.send_signal(sig)
        require(p.wait() == -sig and not p.stdout.read() and not p.stderr.read(), "termination")
        child, status = os.waitpid(pid,0)
        require(child == pid and os.waitstatus_to_exitcode(status) == -signal.SIGKILL, "orphan")
        return dict(signal=sig.name, eof=True, reaped="SIGKILL", ms=(monotonic()-start)*1000)


def collect(work,out):
    signal.signal(signal.SIGALRM, expired)
    # PR_SET_CHILD_SUBREAPER applies only to this disposable driver.
    require(ctypes.CDLL(None).prctl(36,1,0,0,0) == 0, "subreaper")
    start = monotonic()
    with (out/"stress.jsonl").open("x") as log:
        def emit(row):
            log.write(encode(row)+"\n")
            log.flush()
        previous = {}
        try:
            for root in roots(work,out):
                for mode in ("engine","repl"):
                    print(root.name,mode,flush=True)
                    def record(data):
                        emit(dict(side=root.name,mode=mode,**data))
                    result = session(root,mode=="repl",record)
                    record(result)
                    require(previous.setdefault(mode,result) == result, "different transcripts")
                for sig in LOSS:
                    emit(dict(side=root.name,**loss(root,sig)))
            roots(work,out)
            emit(run.completion(monotonic()-start))
        except Exception as exc:
            emit(dict(error=str(exc)))
            raise


if __name__ == "__main__":
    collect(Path(sys.argv[1]),Path(sys.argv[2]))
