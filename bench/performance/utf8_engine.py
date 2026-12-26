"""Extra lengths, generated strings, and a separate observer between engine requests."""
import os
from pathlib import Path
import signal
import subprocess
import sys
from time import monotonic

sys.path.insert(0,str(Path(__file__).resolve().parent))
import utf8_trial as trial
import utf8_cases as inputs
from utf8_trial import HERE, SIDES, prior, builds, run, cases, peers, require
from bindings import replace

SCALARS = "_build/default/encoding/strings.exe"
OBSERVER = "_build/default/encoding/observed.exe"


def sources():
    return {name:run.digest((HERE/name).read_bytes()) for name in
            ("utf8_engine.py","utf8_cases.py","utf8_strings.ml","utf8_observer.ml")}


def link(root):
    folder = root/"encoding"
    folder.mkdir()
    (folder/"strings.ml").write_bytes((HERE/"utf8_strings.ml").read_bytes())
    (folder/"embedding_json.ml").write_bytes((root/"bin/embedding_json.ml").read_bytes())
    engine = (root/"bin/tfl_cli.ml").read_text()
    # The one extra argument supplies the observation length.
    marker = "\nlet () =\n  if Array.length Sys.argv > 1 then ("
    observer = replace(engine,marker,"\n"+(HERE/"utf8_observer.ml").read_text()+
                       "\nlet () =\n  if Array.length Sys.argv > 2 then (")
    loop = "let rec loop () =\n    match read_request_line stdin"
    (folder/"observed.ml").write_text(replace(observer,loop,
        "let rec loop () =\n    sample_boundary ();\n    match read_request_line stdin"))
    (folder/"dune").write_text("""(executable (name observed) (modules observed embedding_json)
 (libraries tfl tfl_verify tfl_cli_support yojson))
(executable (name strings) (modules strings) (libraries tfl_cli_support yojson))
""")
    subprocess.run(["dune","build",*run.FLAGS,"encoding/observed.exe","encoding/strings.exe"],
                   cwd=root,check=True,timeout=600)
    return {b:run.digest((root/b).read_bytes()) for b in (SCALARS,OBSERVER)}


def client(root,case,batch,observe):
    request,expected = case
    previous = signal.signal(signal.SIGALRM,peers.alarm)
    p = None
    signal.setitimer(signal.ITIMER_REAL,12)
    try:
        start = monotonic()
        p = peers.launch(root,[OBSERVER,str(batch)] if observe else [run.ENGINE])
        def exchange(data):
            p.stdin.write(data)
            p.stdin.flush()
            return p.stdout.readline()
        require(exchange(request)==expected,"warm-up")
        begin = monotonic()
        for _ in range(batch):
            require(exchange(request)==expected,"response mismatch")
        elapsed = (monotonic()-begin)*1000/batch
        if not observe:
            peak = next(int(s.split()[1]) for s in Path(f"/proc/{p.pid}/status").read_text()
                        .splitlines() if s.startswith("VmHWM:"))
        require(exchange(cases.wire(cases.TINY)+b"\n")==cases.TINY_WIRE+b"\n","bad recovery")
        p.stdin.close()
        require(not p.stdout.read(),"extra output")
        error = p.stderr.read()
        _,status,usage = os.wait4(p.pid,0)
        p.returncode = os.waitstatus_to_exitcode(status)
        process = (monotonic()-start)*1000
        require(p.returncode==0 and (observe or not error),(p.returncode,error[:200]))
        if observe:
            count,allocated,minor,major,live = map(int,error.split())
            require(count==batch,"wrong observer interval")
            return dict(count=count,allocated=allocated,minor_gc=minor,major_gc=major,
                        live_words=live,reply=run.digest(expected),process_ms=process)
        return dict(wall_ms=elapsed,process_ms=process,bytes=len(expected),
                    process_cpu_ms=1000*(usage.ru_utime+usage.ru_stime),peak_kib=peak,
                    calls_per_second=1000/elapsed)
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)
        if p:
            if p.returncode is None:
                p.kill()
                p.wait()
            for stream in (p.stdin,p.stdout,p.stderr):
                stream.close()


def check_links(work,linked):
    for side in SIDES:
        for image in (SCALARS,OBSERVER):
            require(run.digest((work/side/image).read_bytes())==linked[side][image],"changed client")


def collect(work,raw,emit,observe):
    images,replies = trial.verified(work,raw)
    engine = inputs.engine_cases(replies)
    if observe:
        prep = run.report.read(raw/"lengths.jsonl")
        require(prep[-1].get("completed") is True and prep[1]["sources"]==sources(),"lengths")
        linked = prep[1]["linked"]
        check_links(work,linked)
        workloads = trial.ENGINE
    else:
        linked = {s:link(work/s) for s in SIDES}
        checks = inputs.controls([work/s for s in SIDES],SCALARS)
        emit(dict(sources=sources(),linked=linked,checks=checks))
        workloads = trial.SUPPLEMENT
    expected = prior.expected(replies)
    emit(trial.editor_recheck.bind())
    for key in trial.schedule(workloads):
        label,_,_,_,side = key
        if key[1:]==["control",0,0,"fixed"]:
            print(label,flush=True)
        name,n = workloads[label]
        root = work/side
        if observe or name in trial.FRESH:
            binary = linked[side][OBSERVER] if observe else images[side][run.ENGINE]
            result = client(root,engine[name],n,observe)
        else:
            binary = images[side][prior.binary(name)]
            result = (prior.native(root,name,n,expected[name]) if name in prior.NATIVE
                      else peers.peer(root,name,replies,n))
        emit(dict(key=key,batch=n,binary=binary,**result))
    check_links(work,linked)
    trial.verified(work,raw)


if __name__=="__main__":
    mode,folder = sys.argv[1:]
    require(mode in ("lengths","heap"),mode)
    work,raw = Path(folder)/"work",Path(folder)/"raw"
    trial.record(raw,mode,lambda emit:collect(work,raw,emit,mode=="heap"))
