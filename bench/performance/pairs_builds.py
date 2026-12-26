"""Step 43.7. Export locked releases and patch only generated copies."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as prior
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT

PARENT = "45cbc0e2cced424a0ce55f3646e5cef11f5d8bfe"
BUILDS = ("original","reviewed","pruned","before","after")
EXTRA = "_build/default/pairs/client.exe"
SUITES = ("infer","decide","relational","conformance","evidence")


def instrument(lib,text,candidate):
    (lib/"pairs_trace.ml").write_bytes((HERE/"pairs_trace.ml").read_bytes())
    dune = lib/"dune"
    dune.write_text(replace(replace(dune.read_text(),"(:inputs","(:inputs pairs_trace.ml"),
                            "(private_modules","(private_modules pairs_trace"))
    def after(anchor,s):
        nonlocal text
        text = replace(text,anchor,anchor+" "+s)
    after("let amount = max 1 amount in","Pairs_trace.debit amount budget.remaining;")
    text = replace(text,"  let lines = ref (Array.make 64 None) in",
                   "  Pairs_trace.run size_cap max_lines work.remaining (fun () ->\n"
                   "  let lines = ref (Array.make 64 None) in")
    after("    !hit )",")")
    after("let push prop rule parents =","Pairs_trace.push rule parents;")
    text = replace(text,"let key = Notation.print_proposition prop in\n    match Hashtbl.find_opt seen key with",
                   "let key,prev = Pairs_trace.lookup (fun () -> let key = Notation.print_proposition prop in\n"
                   "      key,Hashtbl.find_opt seen key) in match prev with")
    after("| Some idx ->","Pairs_trace.event 9 idx;")
    text = replace(text,"if nodes > size_cap then None",
                   "if nodes > size_cap then (Pairs_trace.event 10 nodes; None)")
    after("Hashtbl.add seen key idx;","Pairs_trace.event 11 idx;")
    text = replace(text,"if !hit = None then hit := on_new_line idx l (Hashtbl.find_opt seen);",
                   "if !hit = None then (hit := on_new_line idx l (Hashtbl.find_opt seen);\n"
                   "            if Option.is_some !hit then Pairs_trace.event 12 idx);")
    after("let pair_work = li_work + lj_work in","Pairs_trace.pair !i !j;")
    donor = "donate" if candidate else "Rules.donate"
    for call,indices in ((donor+" left right","4 !i !j"),(donor+" right left","4 !j !i"),
                         ("Rules.add left right","6 !i !j")):
        text = replace(text,"("+call+")","(Pairs_trace.outputs "+indices+" (fun () -> "+call+"))")
    if candidate:
        after("match Lazy.force donor.donations with\n    | [] ->",
              "Pairs_trace.incr_at 13;")
        after("when not (contains reading.m_key (Lazy.force targets)) ->","Pairs_trace.incr_at 14;")
        after("match host.targets with","| None -> Pairs_trace.incr_at 15; Rules.donate donor host")
    return text


def patch(root,name):
    lib = root/"lib/tfl"
    path = lib/"derive.ml"
    text = path.read_text()
    candidate = name in ("pruned","after")
    if candidate:
        marker = "  let seen : (string, int) Hashtbl.t = Hashtbl.create 64 in"
        text = replace(text,marker,(HERE/"pairs_guard.ml").read_text()+marker)
        for args in ("left right","right left"):
            text = replace(text,"(Rules.donate "+args+")","(donate "+args+")")
    if name in BUILDS[3:]:
        text = instrument(lib,text,candidate)
    path.write_text(text)


def extra(root):
    folder = root/"pairs"
    folder.mkdir()
    (folder/"client.ml").write_bytes((HERE/"pairs_checks.ml").read_bytes())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"pairs/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/EXTRA).read_bytes())


def interface(root):
    return subprocess.check_output(["ocamlc","-I","_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open","Tfl","-i","lib/tfl/derive.ml"],cwd=root)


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
    require(len(set(signatures))==1,"different Derive interface")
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
    require(results["reviewed"]==results["pruned"],"maintained suite counts")
    return results["reviewed"]
