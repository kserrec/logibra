"""Compile Step 43.6 only inside temporary exports of locked releases."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as prior
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT

PARENT = "391fa9e5616c7b8ff46da81ec7c8cd1a38eed1b7"
BUILDS = ("original","reviewed","pruned","before","after")
EXTRA = "_build/default/cancel/client.exe"
SUITES = ("decide","safe","runtime","evidence")


def patch(root,name):
    lib = root/"lib/tfl"
    path = lib/"decide.ml"
    text = path.read_text()
    if name in ("pruned","after"):
        marker = "    let rec try_particular = function"
        text = replace(text,marker,(HERE/"cancel_skip.ml").read_text()+marker)
        leaf = "if i = n_u then all_zero total"
        text = replace(text,leaf,leaf+"\n            else if stranded total i then skip i")
    if name in BUILDS[3:]:
        (lib/"cancel_trace.ml").write_bytes((HERE/"cancel_trace.ml").read_bytes())
        dune = lib/"dune"
        dune.write_text(replace(dune.read_text(),"(:inputs","(:inputs cancel_trace.ml"))
        derive = lib/"derive.ml"
        anchor = "let amount = max 1 amount in"
        derive.write_text(replace(derive.read_text(),anchor,anchor+
            "\n  if !(Cancel_trace.recording) then Cancel_trace.charges := amount :: !(Cancel_trace.charges);"))
        text = replace(text,"let budget = ref cancellation_node_budget in",
                       "incr Cancel_trace.calls; let budget = ref !(Cancel_trace.cap) in")
        for marker,counter in (("let try_resolved (resolved : prop list) : cancellation option =","readings"),
                               ("| particular :: rest -> (","attempts"),("let rec dfs i =","nodes")):
            text = replace(text,marker,marker+" incr Cancel_trace."+counter+";")
        text = replace(text,"with Budget_exhausted -> None",
                       "with Budget_exhausted -> Cancel_trace.stopped := true; None")
        if name=="after":
            # Only direct observer calls can vary the cap. Use the same
            # bound to saturate the precomputation on those calls.
            text = replace(text,"min cancellation_node_budget (4","min !(Cancel_trace.cap) (4")
            text = replace(text,"budget := !budget - omitted;",
                           "Cancel_trace.skipped := !(Cancel_trace.skipped) + omitted; budget := !budget - omitted;")
    path.write_text(text)


def extra(root):
    folder = root/"cancel"
    folder.mkdir()
    (folder/"client.ml").write_bytes((HERE/"cancel_checks.ml").read_bytes())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"cancel/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/EXTRA).read_bytes())


def interface(root):
    return subprocess.check_output(["ocamlc","-I","_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open","Tfl","-i","lib/tfl/decide.ml"],cwd=root)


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
    require(len(set(signatures))==1,"different Decide interface")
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
            command = ["_build/default/"+path]
            if suite=="safe":
                proc = subprocess.run(command,cwd=root,timeout=180,preexec_fn=run.limits,
                                      capture_output=True,check=True)
                out,err = proc.stdout,proc.stderr
                require(b"adversarial inputs: 102000," in out,"incomplete safety run")
            else:
                out,err = run.invoke(root,command,stderr_expected=True)
            # Keep the deterministic unit summary. The separate Safe
            # property runner also prints its own seed and CPU statistics.
            summary = re.findall(r"^.*?: (\d+) passed, 0 failed$",out.decode(),re.M)
            require(len(summary)==1,(n,suite,out[:500],err[:500]))
            results[n][suite] = int(summary[0])
    require(results["reviewed"]==results["pruned"],"maintained suite counts")
    return results["reviewed"]
