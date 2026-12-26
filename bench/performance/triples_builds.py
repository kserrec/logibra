"""Step 43.10. Patch only private, locked exports of Synthetic."""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as prior
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT

PARENT = "f749f57a3e88ee4a432a1f8843b366b83fd16253"
BUILDS = ("original","reviewed","guard","before","after")
EXTRA = "_build/default/triples/client.exe"
SUITES = ("synthetic","evidence")


ENTRY = "let instantiate b a major minor substitution ="
CLAIMS = "  let m=major.claim and s=minor.claim and q=a.goal.claim in"
PAY = "  pay b (weight major+weight minor+weight a.goal);"
FAIL = "  then None\n  else Option.bind (if modal a.profile"


def guard(text):
    # Reuse the exact condition and success path from the pinned source.
    start = text.index(ENTRY)
    body = text.index("  if major.flag=minor.flag",start)
    end = text.index(FAIL,body)
    find = text.index("let find b a =",end)
    replay = text.index("let replay b a p =",find)
    condition = text[body+5:end].strip()
    return (text[:start]+"let incompatible a major minor =\n"+CLAIMS+"\n  "+condition+"\n\n"
            +"let matched b a major minor substitution =\n"+CLAIMS+"\n  "
            +text[text.index("Option.bind",end):find]+(HERE/"triples_guard.ml").read_text()
            +"\n"+text[replay:])


def observe(text):
    text = replace(text,"let pay = Derive.consume_work",(HERE/"triples_trace.ml").read_text())
    slot = "Trace.slot (number major) (number minor) "
    text = replace(text,PAY,"  "+slot+"(Option.fold ~none:0 ~some:number substitution);\n"+PAY)
    if "let incompatible" in text:
        text = replace(text,"if incompatible a major minor then None",
                       "if incompatible a major minor then (Trace.reject (); None)")
        text = replace(text,"pay b cost;","""%s(number first);
          pay b cost;""" % slot)
        text = replace(text,"if incompatible a major minor then (\n",
                       "if incompatible a major minor then (\n            Trace.reject ();\n")
        text = replace(text,"pay b (cost*tail_count);",
                       "Trace.group tail_count; pay b (cost*tail_count);")
    else:
        text = replace(text,FAIL,FAIL.replace("then None","then (Trace.reject (); None)"))
    return replace(text,"let replay b a p =","let replay b a p =\n  Trace.replay ();")


def patch(root,name):
    path = root/"lib/tfl/synthetic.ml"
    text = path.read_text()
    if name in ("guard","after"):
        text = guard(text)
    if name in BUILDS[3:]:
        text = observe(text)
    path.write_text(text)


def extra(root):
    folder = root/"triples"
    folder.mkdir()
    (folder/"client.ml").write_bytes((HERE/"triples_checks.ml").read_bytes())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
    subprocess.run(["dune","build",*run.FLAGS,"triples/client.exe"],cwd=root,check=True,timeout=600)
    return run.digest((root/EXTRA).read_bytes())


def interface(root):
    return subprocess.check_output(["ocamlc","-I","_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open","Tfl","-i","lib/tfl/synthetic.mli"],cwd=root)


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
        client = root/"profiles/client.ml"
        source = replace(client.read_text(),'"synthetic" -> (fun () -> Synthetic.derive ~profile:Synthetic.Alpha',
                         '"synthetic" -> let profile=List.nth Synthetic.profiles n in (fun () -> Synthetic.derive ~profile')
        client.write_text(replace(source,"Synthetic (Synthetic.Alpha,a)","Synthetic (profile,a)"))
        subprocess.run(["dune","build",*run.FLAGS,"profiles/client.exe"],cwd=root,check=True,timeout=600)
        clients[n] = run.digest((root/CLIENT).read_bytes())
        for path,old in image["executables"].items():
            current = run.digest((root/path).read_bytes())
            require(image["instrumented"] or current==old,"changed release")
            image["executables"][path] = current
        tools[n] = retention.link(root) if n in BUILDS[:3] else extra(root)
    signatures = [interface(work/n) for n in BUILDS]
    require(len(set(signatures))==1,"different Synthetic interface")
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
    require(results["reviewed"]==results["guard"],"maintained suite counts")
    return results["reviewed"]
