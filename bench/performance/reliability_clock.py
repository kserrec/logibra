"""Step 44.4a. Linux-only diagnostics, always in a disposable tree."""
from contextlib import contextmanager
from functools import cache
from itertools import permutations
from pathlib import Path
import json
import os
import platform
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import editor_recheck
from reliability_joins import PROTOCOL, REV, run, require, encode

TESTS = ("test_safe","test_resource_limits")
CONDITIONS = ("ambient","logical","sibling")
BATCHES = {"A":16,"B":16,"N":16,"L":12,"H":20}
ORDERS = ("forward","reverse")
COSTS = "_build/default/diagnosis/costs.exe"
CPU = Path("/sys/devices/system/cpu")


def program(name):
    return f"_build/default/test/{name}.exe"


def read_int(path):
    try:
        return int(path.read_text())
    except OSError:
        return None


def sensors(cpu):
    root = CPU/f"cpu{cpu}"
    zone = package_zone()
    return dict(load=os.getloadavg(),khz=read_int(root/"cpufreq/scaling_cur_freq"),
                package_count=read_int(root/"thermal_throttle/package_throttle_count"),
                package_ms=read_int(root/"thermal_throttle/package_throttle_total_time_ms"),
                core_count=read_int(root/"thermal_throttle/core_throttle_count"),
                temp_mC=read_int(zone/"temp") if zone else None)


@cache
def package_zone():
    for i in range(64):
        zone = Path(f"/sys/class/thermal/thermal_zone{i}")
        if (zone/"type").is_file() and (zone/"type").read_text().strip()=="x86_pkg_temp":
            return zone


def prepare(base):
    root = base/"checks"
    root.mkdir()
    archive = subprocess.Popen(["git","archive",REV,"--",".",":(exclude)graphify-out",
                                *run.build.EXCLUDE],cwd=run.ROOT,stdout=subprocess.PIPE)
    subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                    "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],cwd=root,
                   stdin=archive.stdout,check=True)
    require(archive.wait()==0,"export")
    lock = run.build.check_versions(root)
    folder = root/"diagnosis"
    folder.mkdir()
    old = (root/"bench/performance/phase41/costs.ml").read_text()
    source = (root/"test/test_safe.ml").read_text()
    require(old[old.index('        [ ("−'):].split(" ]")[0] in source,"four inputs")
    # Fresh process per quartet. Keep the original CPU clock and refusal.
    data = old.replace("to 12 do","to 1 do").replace(
        "let start =", "let wall = now () in let start =").replace(
        "%.6f %b\\n%!\" i (j+1) cpu ok", "%.12f %b %.12f %b\\n%!\" i (j+1) cpu ok (now () -. wall) (cpu < 1.)")
    require("cpu < 1." in data,"diagnostic columns")
    (folder/"costs.ml").write_text('external now : unit -> float = "logibra_monotonic"\n'+data)
    (folder/"dune").write_text("(executable (name costs) (libraries tfl unix))\n")
    subprocess.run(["dune","build","--root",".","-j","2","diagnosis/costs.exe",
                    *[f"test/{t}.exe" for t in TESTS]],cwd=root,timeout=600,check=True)
    probe = run.prepare(base/"profile",REV)
    require(lock==probe["locked"]==run.report.baseline()[1]["builds"][0]["locked"],"lock")
    return dict(locked=lock,probe=probe,tests={p:run.digest((root/p).read_bytes())
                for p in [COSTS,*map(program,TESTS)]})


def check(root,name):
    start = time.monotonic()
    executable = program(name)
    result = subprocess.run([executable],cwd=root,timeout=180,capture_output=True)
    # Skip progress counter rewrites, keep final groups and any failure.
    output = [line for line in re.sub(r"\x1b\[[0-9;]*[mK]","",
              (result.stdout+result.stderr).decode()).splitlines() if line and not line.startswith("[ ]")]
    return dict(test=name,exit=result.returncode,seconds=time.monotonic()-start,output=output)


@contextmanager
def worker(cpu):
    if cpu is None:
        yield
        return
    code = """import time,select,sys
stop=time.monotonic()+35
print('ready',flush=True)
while time.monotonic()<stop and not select.select([sys.stdin],[],[],0)[0]:
    sum(range(20000))
"""
    args = ["taskset","-c",str(cpu),sys.executable,"-IB","-c",code]
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as process:
        try:
            require(process.stdout.readline()==b"ready\n" and
                    os.sched_getaffinity(process.pid)=={cpu},"worker placement")
            yield
            require(process.poll() is None,"worker expired")
        finally:
            process.stdin.close()
            process.wait(timeout=5)


def costs(root,cpu,sibling,condition):
    other = dict(ambient=None,logical=cpu,sibling=sibling)[condition]
    with worker(other):
        before = sensors(cpu)
        result = subprocess.run(["taskset","-c",str(cpu),COSTS],cwd=root,capture_output=True,
                                preexec_fn=run.limits,text=True,timeout=30,check=True)
        after = sensors(cpu)
    rows = []
    for line in result.stdout.splitlines():
        _,i,used,ok,wall,fast = line.split()
        rows.append(dict(i=int(i),cpu=float(used),wall=float(wall),refusal=ok=="true",fast=fast=="true"))
    return dict(condition=condition,worker=other,rows=rows,before=before,after=after)


def launches(order):
    names = list(BATCHES)
    for i in range(9):
        k = i%len(names)
        group = names[k:]+names[:k]
        for side in group if order=="forward" else reversed(group):
            yield i,side


def sensitivity(root,cpu,emit):
    scale = json.loads(run.committed(run.BASE,"bench/compare/results/scale.json"))
    target = next(v["samples"][0] for v in scale["series"] if v["tool"]=="Logibra"
                  and (v["series"],v["n"])==("path",4))
    expected = next(v for v in run.report.baseline() if v.get("case")=="path-4" and "work" in v)
    previous = None
    for order in ORDERS:
        start = time.monotonic()
        for i,side in launches(order):
            batch = BATCHES[side]
            data = (encode(dict(run.fixture("path",4),batch=batch))+"\n").encode()
            before = sensors(cpu)
            sample,ms,invariant,previous = run.observation(root,data,"path",4,target,previous)
            require(all(invariant[k]==expected[k] for k in invariant),"changed path")
            emit(dict(order=order,pair=i,side=side,batch=batch,answer=invariant,
                      process_ms=ms,stages=sample["stages"],before=before,after=sensors(cpu)))
            require(time.monotonic()-start<900,"order deadline")
        emit(dict(finished=order,seconds=time.monotonic()-start))


def collect(base):
    root = base/"checks"
    meta = prepare(base)
    with (base/"clock.jsonl").open("x") as stream:
        def emit(row):
            print(encode(row),file=stream,flush=True)
        emit(dict(revision=REV,platform=platform.platform(),python=platform.python_version(),
                  protocol=run.digest((HERE/PROTOCOL).read_bytes()),**meta))
        try:
            for _ in range(3):
                for name in TESTS:
                    emit(check(root,name))
            placement = editor_recheck.bind()
            cpu = placement["selected"]
            siblings = (CPU/f"cpu{cpu}/topology/thread_siblings_list").read_text().strip().split(",")
            sibling, = set(map(int,siblings)).intersection(placement["allowed"])-{cpu}
            emit(dict(placement=placement,sibling=sibling))
            for order in permutations(CONDITIONS):
                for condition in order:
                    emit(costs(root,cpu,sibling,condition))
            sensitivity(base/"profile",cpu,emit)
            emit(dict(completed=True))
        except Exception as exc:
            emit(dict(completed=False,error=str(exc)))
            raise


def stack_source(nested):
    source = (HERE/"reliability_stacks.ml").read_text()
    if nested:
        for rule in ("donate","add"):
            exact = f'String.ends_with ~suffix:"Rules.{rule}" name'
            require(source.count(exact)==1,"profiling classifier")
            source = source.replace(exact,
                f'({exact} || String.starts_with ~prefix:"Tfl__Rules.{rule}." name)')
    return source


def stacks(base,nested=False):
    root = base/"checks"
    inputs = (root/"bench/performance/phase41/costs.ml").read_text()
    source = stack_source(nested)
    folder = root/("nested_costs" if nested else "profile_costs")
    folder.mkdir()
    (folder/"client.ml").write_text(source+inputs[inputs.index('        [ ("−'):].split(" ]")[0]+" ]\n")
    (folder/"dune").write_text("(executable (name client) (libraries tfl unix yojson))\n")
    exe = folder.name+"/client.exe"
    subprocess.run(["dune","build","--root",".","-j","2",exe],
                   cwd=root,timeout=600,check=True)
    cpu = run.report.read(base/"clock.jsonl")[7]["placement"]["selected"]
    with (base/("closures.jsonl" if nested else "stacks.jsonl")).open("x") as out:
        for i in range(3):
            cmd = ["taskset","-c",str(cpu),"_build/default/"+exe]
            result = subprocess.run(cmd,cwd=root,timeout=30,check=True,stdout=subprocess.PIPE,
                                    preexec_fn=run.limits)
            rows = [json.loads(row) for row in result.stdout.splitlines()]
            print(encode(dict(attempt=i,cpu=cpu,source=run.digest(source.encode()),inputs=rows)),
                  file=out,flush=True)


if __name__=="__main__":
    operation,folder = sys.argv[1:]
    if operation=="closures":
        stacks(Path(folder).resolve(),True)
    else:
        {"collect":collect,"stacks":stacks}[operation](Path(folder).resolve())
