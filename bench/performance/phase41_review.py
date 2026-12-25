"""Untimed Phase 41 follow-up. See phase41-review-protocol.md."""
from itertools import batched, product
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import base_trial as base
import checker_trial as checker
import codec_trial as codec
import replay_trial as replay
import report
import run
import signed_scan as scan
from common import encode, require

PARENT = "18c3171e05f18a58cc9988ad021ccc242c6cc20c"
BUILDS = ("original","reviewed","reusable","fragment","memoized","directly")
CLIENT = "_build/default/review/check.exe"
NAMES = ("A λ","B 🦉")
ANSWERS = "363b7208cde90d33720850d6922af07960f891be9124f6224734dd29d0c304da"


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record","test/test_safe.ml","test/test_oracle.ml",
                    "test/test_differential.ml",*run.build.EXCLUDE],check=True)
    locks = {}
    for name in BUILDS:
        print("Building",name,flush=True,file=sys.stderr)
        root = work/name
        info = run.prepare(root,run.BASE if name=="original" else PARENT)
        locks[name] = info["locked"]
        if name in ("reusable","fragment"):
            base.link(root,name)
        if name=="memoized":
            checker.patch(root,name)
        if name=="directly":
            codec.patch(root)
        checker.link(root,name)
        codec.link(root)
        observer = root/"comparison"
        observer.mkdir()
        (observer/"identity.ml").write_bytes((HERE/"base_identity.ml").read_bytes())
        (observer/"dune").write_text("(executable (name identity) (libraries tfl))\n")
        subprocess.run(["dune","build",*run.FLAGS,"comparison/identity.exe"],
                       cwd=root,check=True,timeout=600)
    require(len({encode(lock) for lock in locks.values()})==1,"different dependency locks")
    return locks["original"]



def link(root):
    prefix = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    direct = checker.fragment((HERE/"base_probe.ml").read_text(),"let direct program","let mix data")
    probe = checker.replace((HERE/"phase41_probe.ml").read_text(),"(* GROUND CHECKS *)",direct)
    folder = root/"review"
    folder.mkdir(exist_ok=True)
    (folder/"check.ml").write_text(prefix+"\n"+probe)
    (folder/"dune").write_text("(executable (name check) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"review/check.exe"],cwd=root,check=True,timeout=600)


def cases():
    # Each name's two bits describe Reader and Staff at its point.
    # Distinct points can realize any two assignments. Equal values
    # are always possible, and mandatory under an explicit alias.
    for alias in (False,True):
        for fact in product(range(4),repeat=4):
            lines = ["@term Reader","@term Staff",*(f'@object "{n}"*' for n in NAMES)]
            if alias:
                lines.append(f'±"{NAMES[0]}"*+"{NAMES[1]}"*')
            for i,mask in enumerate(fact):
                for bit,sign in ((1,"+"),(2,"−")):
                    if mask & bit:
                        lines.append(f'±"{NAMES[i//2]}"*{sign}'+("Reader","Staff")[i%2])
            possible = [bits for bits in product((False,True),repeat=4)
                        if (not alias or bits[:2]==bits[2:]) and
                        all(mask in (0,1 if bit else 2) for mask,bit in zip(fact,bits,strict=True))]
            def verdict(i,positive):
                values = {(m[i] and not m[i+1])==positive for m in possible}
                if len(values)==2:
                    return "open"
                if not values:
                    return "conflict"
                return "yes" if True in values else "no"
            yield "\n".join(lines),[[[name,verdict(i*2,sign)] for i,name in enumerate(NAMES)]
                                      for sign in (True,False)]


def batch(work,examples):
    sources,expected = zip(*examples,strict=True)
    inputs = (encode([dict(source=s) for s in sources])+"\n").encode()
    def invoke(name,mode,data):
        return run.invoke(work/name,[CLIENT,mode],data)[0]
    reference = invoke("original","produce",inputs)
    for name in BUILDS[1:]:
        require(invoke(name,"produce",inputs)==reference,"changed production "+name)
    answers = json.loads(reference,object_pairs_hook=report.unique)
    cross = []
    for src,pairs,truth in zip(sources,answers,expected,strict=True):
        for pair,want,sign in zip(pairs,truth,("+","−"),strict=True):
            require(len(pair)==2,"full and partial")
            spent = pair[0]["result"]["work"]
            require(1<spent<scan.CAP,"unexpected work")
            for index,entry in enumerate(pair):
                wire = entry["wire"]
                result = entry["result"]
                require(result==dict(rows=want[:2-index],unchecked=list(NAMES[2-index:]),
                                     work=spent-index,status=("ok","partial-work")[index]),
                        ("prediction",src,sign,result,want))
                saved = json.loads(wire,object_pairs_hook=report.unique)
                query = "±?who"+sign+"(+Reader−Staff)"
                req = ["Signed_find",dict(source=src,query=query,limit=spent-1 if index else scan.CAP)]
                require(saved["request"]==req and saved["evidence"][1]["spent"]==spent-index and
                        saved["source_id"]=="sha256:"+run.digest(b"logibra-evidence-1\0"+
                                                                 encode(saved["request"]).encode()) and
                        encode(saved)==wire,"source ID, request or charge")
                saved["evidence"][1]["spent"] -= 1
                entry["edited"] = encode(saved)
        cross.append(dict(source=src,pairs=pairs))
    payload = (encode(cross)+"\n").encode()
    for name in BUILDS:
        require(json.loads(invoke(name,"cross",payload))==[[True,True]]*len(examples),"cross replay")
    return dict(count=len(examples),requests=run.digest(inputs),answers=run.digest(reference))



def clients(work,lock):
    import base_report
    import checker_report
    import codec_report
    observed = {}
    controls = codec_report.read(HERE/"codec","controls")
    codec_report.controls(controls)
    evidence = controls[1]["checks"]["original"]
    frozen = replay.frozen()
    data = "".join(wire+"\n"+frozen[replay.companion(case)]+"\n" for case,wire in frozen.items()).encode()
    identity = (HERE/"base/identity.txt").read_text()
    good = identity.split("original\n")[1].split("reusable\n")[0]
    rejected = identity.split("fragment\n")[1]
    require("same=false" in rejected and "false" not in good,"missing identity contrast")
    stamps = dict(base_report.COMPILERS,memoized=checker_report.STAMPS["memoized"],
                  directly=codec_report.DIRECT)
    strict = controls[0]["strict"]
    for name in BUILDS:
        root = work/name
        compiler = run.identity.compiler(root,lock)
        require(compiler=="logibra-sha256:"+stamps[name],"compiler "+name)
        if name!="original":
            facts,diff = run.check_processes([work/"original",root],name!="reviewed")
            require(facts==strict and (diff is None if name=="reviewed" else
                    diff["old_pin"]=="different_build" and diff["compiler"]==compiler),"process identity")
        raw = run.invoke(root,["_build/default/comparison/identity.exe"])[0]
        require(raw.decode()==(rejected if name=="fragment" else good),"key identity "+name)
        actual = checker.call(root,"frozen",data)
        require(run.digest(encode(actual).encode())==evidence["frozen"] and
                checker.call(root,"limits")==evidence["limits"] and
                codec.call(root,"strings")==evidence["strings"],"frozen or token drift "+name)
        for key,q,wire,budget,expected in codec.malformed():
            require(codec.call(root,"check",q,wire,budget)==expected,(key,name))
        observed[name] = dict(compiler=compiler,client=run.digest((root/CLIENT).read_bytes()),
                              identity=run.digest(raw))
    return observed


def measure(work,lock,path):
    from capacity import record
    for name in BUILDS:
        link(work/name)
    def series(emit):
        images = clients(work,lock)
        emit(dict(parent=PARENT,base=run.BASE,lock=lock,flags=run.FLAGS,clients=images,
                  python=sys.version,platform=os.uname().release,load=os.getloadavg()))
        for group in batched(cases(),16):
            emit(batch(work,group))
    record(path,series)
    rows = report.read(path)
    require(len(rows)==34 and sum(r["count"] for r in rows[1:-1])==512,"missing cases")
    digest = run.digest(encode(rows[1:-1]).encode())
    require(digest==ANSWERS,"changed review requests, results or proofs")
    print("Compound checks",digest,flush=True)


if __name__=="__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        locked = prepare(work)
        for i in range(3):
            measure(work,locked,out/f"pass-{i+1}.jsonl")
