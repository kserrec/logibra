"""Step 43.11. Two strict exports with separate test clients."""
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_report as profiles
import ranks_report as ranks
import cancel_report as cancel
import pairs_report as pairs
import transitions_report as transitions
import flags_report as flags
import triples_report as triples
from profiles_review import clients,STRICT,states,lazy,projects
from profiles_builds import replace,run,require,TOUR,CLIENT

PARENT = "2071ef3e46422fec601557df37210891c905f988"
START = "3abefa66627ff0a1930089e4983b13e88d5ddbac"
STEPS = ("regions","lazy","states","profiles","ranks","cancel","pairs","transitions","flags","triples")
STUDIES = dict(zip(STEPS[4:],(ranks,cancel,pairs,transitions,flags,triples),strict=True))
LIVE = ranks.trial.LIVE
DIRECT = "_build/default/direct/client.exe"
TOOLS = (projects.CLIENT,projects.h.CLIENT,states.CLIENT,lazy.EXTRA,TOUR,CLIENT,LIVE,
         ranks.trial.CHECKS,DIRECT,pairs.trial.EXTRA,transitions.trial.EXTRA,flags.trial.EXTRA,triples.trial.EXTRA)


def sources():
    paths = ("phase43-protocol.md","phase43-gates.md","phase43-recheck.md","phase43_builds.py",
             "phase43_cases.py","phase43_review.py","regions_report.py",
             "regions_oracle.py","phase41_records.py","ranks_repeat.py")
    extra = {}
    for module in STUDIES.values():
        extra.update(module.trial.sources())
    for step in STEPS:
        for name in (step+"_report.py",step+"/check.jsonl"):
            extra[name] = run.digest((HERE/name).read_bytes())
    for name in (*paths,"profiles/review.jsonl"):
        extra[name] = run.digest((HERE/name).read_bytes())
    return extra


def revisions():
    # Check each intermediate parent as well as the endpoint.
    history = subprocess.check_output(["git","rev-list","--reverse",START+".."+PARENT],
                                      cwd=run.ROOT,text=True).splitlines()
    require(len(history)==len(STEPS),"phase history")
    baseline = (*run.build.INPUTS,"test/evidence-v1.record",*profiles.trial.TESTS,
                "test/test_oracle.ml","test/test_differential.ml","engine")
    for rev in history:
        subprocess.run(["git","diff","--exit-code",run.BASE,rev,"--",*baseline,*run.build.EXCLUDE],
                       cwd=run.ROOT,check=True)
    return history


def direct(root):
    # Use the existing display printer with the real release cap. No
    # observer or provision for supplying a different cap is linked.
    src = (HERE/"cancel_checks.ml").read_text()
    src = replace(src[:src.index("let direct j =")],"module Trace = Cancel_trace","")
    folder = root/"direct"
    folder.mkdir()
    (folder/"client.ml").write_text(src+"""let () =
  let rec loop () = match read_line () with
    | line ->
        let ps=J.from_string line |> strings |> props in
        output (match Decide.find_cancellation ps with None -> `Null | Some c -> display c);
        loop ()
    | exception End_of_file -> () in
  loop ()
""")
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"direct/client.exe"],cwd=root,timeout=600,check=True)


def link(root,rev,n):
    profiles.trial.builds.link(root,rev,n)
    # Give the historical client the same profile selector as 43.10.
    client = root/"profiles/client.ml"
    source = replace(client.read_text(),'"synthetic" -> (fun () -> Synthetic.derive ~profile:Synthetic.Alpha',
                     '"synthetic" -> let profile=List.nth Synthetic.profiles n in (fun () -> Synthetic.derive ~profile')
    client.write_text(replace(source,"Synthetic (Synthetic.Alpha,a)","Synthetic (profile,a)"))
    subprocess.run(["dune","build",*run.FLAGS,"profiles/client.exe"],cwd=root,timeout=600,check=True)
    direct(root)
    ranks.builds.link_controls(root)
    for study in (pairs,transitions,flags,triples):
        study.builds.extra(root)


def hashes(root,paths):
    return {path:run.digest((root/path).read_bytes()) for path in paths}


def verify(work,meta):
    for n in STRICT:
        root = work/n
        images = meta["builds"][n]["executables"]
        require(hashes(root,images)==images and hashes(root,TOOLS)==meta["tools"][n],"changed executable")


def finish(work,builds):
    history = revisions()
    tools = clients(work)
    for n in STRICT:
        root = work/n
        link(root,builds[n]["commit"],n)
        tools[n] = hashes(root,TOOLS)
    strict,difference = run.check_processes([work/n for n in STRICT])
    require(difference is None,"strict identity")
    meta = dict(history=history,builds=builds,strict=strict,tools=tools,flags=run.FLAGS,
                platform=platform.platform(),python=sys.version,affinity=sorted(os.sched_getaffinity(0)),
                node=run.invoke(run.ROOT,["node","--version"])[0].decode().strip(),
                cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name")))
    verify(work,meta)
    return meta


def prepare(work):
    return finish(work,{n:run.prepare(work/n,rev)
                        for n,rev in zip(STRICT,(run.BASE,PARENT),strict=True)})
