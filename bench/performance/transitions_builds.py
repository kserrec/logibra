"""Step 43.8. Patch only private, locked exports of Counted_general."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as prior
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT

PARENT = "d507dcf93ffa466dfec0cbe1d54a83d0bf7c9e08"
BUILDS = ("original","reviewed","memo","before","after")
EXTRA = "_build/default/transitions/client.exe"
SUITES = ("counted","counted_general","counted_rules","counted_finite","evidence")


def instrument(body,candidate):
    """A second copy of expand, selected for ordered comparison only."""
    body = replace(body,"let expand b p =", """let traced b p =
  let pay = Trace.pay in
  let module Outer = Masks in
  let module Masks = Map.Make(Trace.Key) in""")
    def before(anchor,code):
        nonlocal body
        body = replace(body,anchor,code+" "+anchor)
    before("pay b p.width;", "Trace.counts a c;")
    before("pay b 1;", "Trace.families a c;")
    before("let emit counters =", """Trace.inc 6; Trace.event (`Family (i,List.map fst (Masks.bindings children)));
      let previous = ref None in""")
    before("let mask=if i=0", "Trace.inc 9;")
    before("let row=Counts.fold", "Trace.inc 5;")
    before("pay b (16+2*p.width);", "Trace.inc 7; Trace.event (`State (counts,trees));")
    before("if not (Families.mem", """Trace.event (`Row key);
        if !previous=Some key then Trace.inc 15;
        previous:=Some key;""")
    if candidate:
        before("let result = compute counters child in",
               "(if Option.is_some slots.(slot) then Trace.inc 10);")
    step = ("transition i " if candidate else "")+"add_child counts child"
    body = replace(body,"Counts.add ("+step+") (tree::trees) acc",
                   "Counts.add (Trace.step (fun () -> "+step+") counts child) "
                   "(Trace.probe 13 (fun () -> tree::trees)) acc")
    body = replace(body,"(Members trees) row","(Trace.probe 14 (fun () -> Members trees)) row")
    body = replace(body,"if not (Counts.equal (fun _ _->true) states next) then sizes next",
                   """let equal=Counts.equal (fun _ _->true) states next in
        Trace.event (`Equal equal);
        if equal then Trace.inc 11 else sizes next""")
    return replace(body,"roots,{layers=", "Outer.of_seq (Masks.to_seq roots),{layers=")


def patch(root,name):
    path = root/"lib/tfl/counted_general.ml"
    text = path.read_text()
    start,end = text.index("let expand b p ="),text.index("(* Direct model check.")
    body = text[start:end]
    candidate = name in ("memo","after")
    if candidate:
        marker = "  let leaves=Masks."
        body = replace(body,marker,(HERE/"transitions_cache.ml").read_text()+marker)
        body = replace(body,"Counts.add (add_child counts child)",
                       "Counts.add (transition i add_child counts child)")
    suffix = text[end:]
    if name in BUILDS[3:]:
        body += (HERE/"transitions_trace.ml").read_text()+instrument(body,candidate)
        body += """
let expand phase b p =
  match Trace.mode with
  | "trace" -> Trace.observed phase (fun () -> traced b p)
  | "split" -> Trace.clock phase (fun () -> expand b p)
  | "small" when phase="search" ->
      let roots,proof=expand b p in Trace.small roots proof; roots,proof
  | _ -> expand b p

"""
        suffix = replace(suffix,"lazy (expand b p)",'lazy (expand "check" b p)')
        suffix = replace(suffix,"roots,proof=expand b p",'roots,proof=expand "search" b p')
        suffix = replace(suffix,"fun () -> f b a (problem b a)",
                         "fun () -> let r=f b a (problem b a) in Trace.total b; r")
    path.write_text(text[:start]+body+suffix)


def extra(root):
    folder = root/"transitions"
    folder.mkdir()
    (folder/"client.ml").write_bytes((HERE/"transitions_checks.ml").read_bytes())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"transitions/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/EXTRA).read_bytes())


def interface(root):
    return subprocess.check_output(["ocamlc","-I","_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open","Tfl","-i","lib/tfl/counted_general.mli"],cwd=root)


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
    require(len(set(signatures))==1,"different Counted_general interface")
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
    require(results["reviewed"]==results["memo"],"maintained suite counts")
    return results["reviewed"]
