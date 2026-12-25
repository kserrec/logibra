"""Review supplement. Additional disposable clients, separate archive."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_trial as trial
from profiles_trial import run,builds,BUILDS,cases,digest,encode,require,report
from bindings import replace

LIVE = "_build/default/live/client.exe"


def sources():
    return {**trial.sources(),**{p:run.digest((HERE/p).read_bytes()) for p in
            ("profiles-supplement.md","profiles_supplement.py")}}


def split(root):
    lib = root/"lib/tfl"
    meter = lib/"profiles_meter.ml"
    meter.write_text(replace(meter.read_text(),'"display";"other"','"display";"rebuild";"other"'))
    path = lib/"counted_general.ml"
    s = replace(path.read_text(),"let expand b p = Profiles_meter.phase 5",
                "let search_expand b p = Profiles_meter.phase 5")
    s = replace(s,"let roots,proof=expand b p in","let roots,proof=search_expand b p in")
    path.write_text(replace(s,"let rebuilt=lazy (expand b p) in",
                           "let rebuilt=lazy (Profiles_meter.phase 16 (fun () -> expand b p)) in"))


def link(root):
    src = root/"profiles"
    live = root/"live"
    live.mkdir()
    for module in ("dune","core.ml","tour.ml","tour_check.ml","tour_database.ml","tour_logic.ml",
                   "tour_numbers.ml","tour_profiles.ml"):
        (live/module).write_bytes((src/module).read_bytes())
    s = (src/"client.ml").read_text()
    first = s[:s.index("let measured n solve")]
    result = s[s.index("  let result = match answer"):s.index("  let costs = if mode")]
    text = first+"""let live () = Gc.full_major (); (Gc.stat ()).live_words
let[@inline never] one solve =
  let mode="live" and time _ f=f () in
  let answer=solve () in
  let held=live () in
""" + result + """
  print_endline (J.to_string (`Assoc result));
  held

let () =
  let solve=prepare (J.from_string (read_line ())) in
  ignore (Sys.opaque_identity (solve ()));
  let before=live () in
  let held=one solve in
  let after=live () in
  ignore (Sys.opaque_identity solve);
  Printf.printf "[%d,%d,%d]\\n" before held after
"""
    (live/"client.ml").write_text(text)
    subprocess.run(["dune","build",*run.FLAGS,"live/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/LIVE).read_bytes())


def prepare(work,images):
    for n in BUILDS[2:]:
        split(work/n)
    meta = builds.finish(work,images)
    meta["live"] = {n:link(work/n) for n in BUILDS[:2]}
    return meta


def schedule():
    for name,j,_,batch in cases.jobs():
        for i in range(3):
            for n in BUILDS[:2][::1 if i%2==0 else -1]:
                yield j,dict(name=name,i=i,build=n,batch=1)
        if j["op"]=="general":
            yield j,dict(name=name,i=0,build="counts",batch=1)
            for i in range(3):
                yield j,dict(name=name,i=i,build="timed",batch=batch)


def collect(work,directory,meta):
    import profiles_report as reader
    rows = reader.read(directory,"check")
    source = reader.answers(rows[1:-1])
    path = directory/"supplement.jsonl"
    def experiment(emit):
        emit(dict(meta,load=os.getloadavg(),flags=run.FLAGS,sources=sources(),
                  affinity=sorted(os.sched_getaffinity(0)),parent=cases.PARENT))
        for j,spec in schedule():
            name,n = spec["name"],spec["build"]
            if n in BUILDS[:2]:
                root = work/n
                require(run.digest((root/LIVE).read_bytes())==meta["live"][n],"live client")
                start = monotonic()
                raw,_ = run.invoke(root,[LIVE],(encode(j)+"\n").encode())
                elapsed = (monotonic()-start)*1000
                result,words = raw.splitlines()
                answer = json.loads(result,object_pairs_hook=report.unique)
                fields = dict(words=json.loads(words))
            else:
                mode = "count" if n=="counts" else "profile"
                raw,elapsed = trial.invoke(work,meta,n,j,mode,spec["batch"])
                fields = json.loads(raw,object_pairs_hook=report.unique)
                answer = fields.pop("result")
            emit(dict(spec,input=digest(j),response=digest(answer),process_ms=elapsed,**fields))
            require(digest(answer)==source[name]["response"],("changed answer",name,n))
    trial.record(path,experiment)
    path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        images = {n:run.prepare(work/n,run.BASE if n=="original" else cases.PARENT) for n in BUILDS}
        for n in BUILDS[2:]:
            builds.instrument(work/n,n=="counts")
        collect(work,directory,prepare(work,images))
