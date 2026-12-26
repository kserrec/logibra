"""Step 43.9. Patch only private, locked exports of Relevance."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as prior
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT

PARENT = "b4f5e9c685c956a0843bb8eeb79e212c447cd21f"
BUILDS = ("original","reviewed","compact","before","after")
EXTRA = "_build/default/flags/client.exe"
SUITES = ("relevance","evidence")


def compact(text):
    text = replace(text,"module Flags = Set.Make(struct type t=flag let compare=compare end)","")
    start = text.index("  let used=List.fold_left")
    end = text.index("  let missing=",start)
    text = text[:start]+(HERE/"flags_compact.ml").read_text()+text[end:]
    for flag in ("p","Conclusion","f"):
        text = replace(text,f"Flags.mem {flag} used","mem "+flag)
    return replace(text,"Flags.equal used (Flags.singleton Conclusion)","mem Conclusion && not !has_premise")


def observe(text):
    text = replace(text,"let pay = Derive.consume_work",(HERE/"flags_trace.ml").read_text())
    text = replace(text,"let replay b ctx p =","let validate_path b ctx p =")
    text = replace(text,"check initial seed p.tips && classify b ctx p.point p.tips=p",
                   "check initial seed p.tips")
    marker = "(* Least interpretation"
    replay = """let replay b ctx p =
  let path = if Trace.enabled then Trace.during 4 (fun () -> validate_path b ctx p)
             else validate_path b ctx p in
  path && (if Trace.enabled then Trace.during 5 (fun () -> classify b ctx p.point p.tips=p)
           else classify b ctx p.point p.tips=p)

"""
    text = replace(text,marker,replay+(HERE/"flags_split.ml").read_text()+"\n"+marker)
    text = replace(text,"let opposed b x y =",
                   "let opposed b x y = if Trace.enabled then Trace.word 6;")
    for stage,call in ((1,"model b argument ctx"),(2,"enumerate b ctx max_proofs"),
                       (3,"classify b ctx point (List.rev tips)")):
        text = replace(text,call,f"(if Trace.enabled then Trace.during {stage} (fun () -> {call}) else {call})")
    return replace(text,"      let unseen=", "      profile_checks ctx proofs;\n      let unseen=")


def patch(root,name):
    path = root/"lib/tfl/relevance.ml"
    text = path.read_text()
    if name in ("compact","after"):
        text = compact(text)
    if name in BUILDS[3:]:
        text = observe(text)
    path.write_text(text)


def extra(root):
    folder = root/"flags"
    folder.mkdir()
    (folder/"client.ml").write_bytes((HERE/"flags_checks.ml").read_bytes())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"flags/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/EXTRA).read_bytes())


def interface(root):
    return subprocess.check_output(["ocamlc","-I","_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open","Tfl","-i","lib/tfl/relevance.mli"],cwd=root)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record","test/test_conformance.ml","test/harness.ml",
                    *run.build.EXCLUDE],check=True)
    images = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    return finish(work,images)


def finish(work,images):
    clients,tools,private = {},{},{}
    for n in BUILDS:
        root = work/n
        image = images[n]
        if n in BUILDS[2:]:
            patch(root,n)
        image["instrumented"] = n in BUILDS[2:]
        prior.link(root,image["commit"],n)
        clients[n] = run.digest((root/CLIENT).read_bytes())
        for path,old in image["executables"].items():
            current = run.digest((root/path).read_bytes())
            require(image["instrumented"] or current==old,"changed release")
            image["executables"][path] = current
        tools[n] = retention.link(root) if n in BUILDS[:3] else extra(root)
    signatures = [interface(work/n) for n in BUILDS]
    require(len(set(signatures))==1,"different Relevance interface")
    strict,diff = run.check_processes([work/n for n in BUILDS[:2]])
    for n in BUILDS[2:]:
        controls,private[n] = run.check_processes([work/"original",work/n],True)
        require(strict==controls and diff is None,"process controls")
    return dict(builds=images,clients=clients,tools=tools,strict=strict,private=private,
                signature=run.digest(signatures[0]))


def native(work):
    inputs = subprocess.check_output(["git","archive","--format=tar",PARENT,"--","test",*run.build.EXCLUDE])
    targets = ["test/test_"+s+".exe" for s in SUITES]
    results = {}
    for n in BUILDS[1:3]:
        root = work/n
        subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                        "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],
                       cwd=root,input=inputs,check=True)
        subprocess.run(["dune","build",*run.FLAGS,*targets],cwd=root,check=True,timeout=600)
        results[n] = {}
        for suite,path in zip(SUITES,targets,strict=True):
            out,err = run.invoke(root,["_build/default/"+path],stderr_expected=True)
            summary = re.findall(r"^.*?: (\d+) passed, 0 failed$",out.decode(),re.M)
            require(len(summary)==1,(n,suite,out[:500],err[:500]))
            results[n][suite] = int(summary[0])
    require(results["reviewed"]==results["compact"],"maintained suite counts")
    return results["reviewed"]
