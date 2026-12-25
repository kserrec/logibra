"""Term Logibra Step 41.6. Run only after reading codec-protocol.md."""
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checker_trial as prior
import replay_trial as replay
import report
import run
import signed_scan as scan
from bindings import replace
from common import encode, require

PARENT = "ea9f537fb56a524360cb150d41872ce2a09d1f1d"
SEED = int.from_bytes(sha256(("logibra-holdout-41"+PARENT).encode()).digest()[:8],"big")
BUILDS = ("original","reviewed","directly")
CLIENT = "_build/default/codec/client.exe"
TARGET = "conflict-256"
SECONDARY = ("v1","aliases","people-64","finite","invalid")
LIMIT = 16*1024*1024


def prototype(text):
    section = prior.fragment(text,"  let rec scan () =", "  let token=String.sub s.text first")
    return replace(text,section,(HERE/"codec_string.ml").read_text())


def patch(root):
    path = root/"lib/tfl/evidence_json.ml"
    path.write_text(prototype(path.read_text()))


def link(root):
    source = (HERE/"probe.ml").read_text().split("\nlet () =\n")[0]
    source += "\n"+(HERE/"codec_probe.ml").read_text()
    original = run.committed(PARENT,"lib/tfl/evidence_json.ml").decode()
    source = replace(source,"(* ORIGINAL *)",prior.fragment(original,"let read_string","let read_tuple2"))
    direct = prior.fragment(prototype(original),"let read_string","let read_tuple2")
    source = replace(source,"(* NO DEL *)",replace(direct,
                     r"    | '\127' -> s.pos<-s.pos+1; scan false",""))
    source = replace(source,"(* NO UTF8 *)",replace(direct,
                     "if String.is_valid_utf_8 text then text else raise Invalid","text"))
    source = replace(source,"(* READER *)",(root/"lib/tfl/evidence_json.ml").read_text())
    source = replace(source,"(* GENERATED *)",(root/"_build/default/lib/tfl/evidence_codec.ml").read_text())
    folder = root/"codec"
    folder.mkdir(exist_ok=True)
    (folder/"client.ml").write_text(source)
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"codec/client.exe"],cwd=root,check=True,timeout=600)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {}
    for name in BUILDS:
        root = work/name
        builds[name] = run.prepare(root,run.BASE if name=="original" else PARENT)
        if name=="directly":
            patch(root)
        prior.link(root,name)
        link(root)
    return metadata(work,builds)


def metadata(work,builds):
    meta = prior.metadata(work,builds)
    for name,item in builds.items():
        item["executables"][CLIENT] = run.digest((work/name/CLIENT).read_bytes())
    return meta


def call(root,mode,data=b"",wire=b"",value=scan.CAP):
    raw,_ = run.invoke(root,[CLIENT,mode,str(len(wire)),str(value)],data+wire)
    return json.loads(raw,object_pairs_hook=report.unique)


def finite(root):
    return run.invoke(root,[CLIENT,"finite"])[0]


def produced(root,data):
    raw,_ = run.invoke(root,[run.PROBE,"profile"],data)
    return json.loads(raw,object_pairs_hook=report.unique)


def holdout():
    rng = random.Random(SEED)
    for i in range(12):
        labels = [f"m{i}n{j}" for j in range(3+i%5)]
        rng.shuffle(labels)
        lines = ["@term Reader",*(f"@object {s}*" for s in labels)]
        sign = ("+","−")[i%2]
        want = []
        for j,name in enumerate(labels):
            fact = ("+","−",None)[(i+j)%3]
            if fact:
                lines.append(f'±"{name}"*{fact}Reader')
            want.append([name,"conflict" if i%4==3 else
                         "open" if not fact else "yes" if sign==fact else "no"])
        if i%4==3:
            lines.extend(["±"+labels[0]+"*"+s+"Reader" for s in ("+","−")])
        yield f"catalog-{i}",dict(task="classes",source="\n".join(lines),query="±?who"+sign+"Reader"),want
    for n in range(3,7):
        names = [f"v{i}" for i in range(n)]
        rng.shuffle(names)
        links = [(a,b) for a in names for b in names if a!=b and rng.randrange(3)==0]
        if not links:
            links.append((names[0],names[1]))
        rng.shuffle(links)
        lines = ["@relation Reach 2",*(f"@object {s}*" for s in names)]
        lines.extend(f"±{a}*+(Direct±{b}*)" for a,b in links)
        reach = set(links)
        for k in names:
            reach.update({(a,b) for a in names for b in names if (a,k) in reach and (k,b) in reach})
        rows = [[a+" "+b,"supported-only" if (a,b) in reach else "neither"] for a in names for b in names]
        yield f"graph-{n}",dict(run.fixture("path",n),source="\n".join(lines)),rows


def padded(size):
    wire = replay.frozen()["v1"].encode()
    key = b"Ada is a reader"
    return replace(wire,key,b"x"*(size-len(wire)+len(key)))


def malformed():
    wire = replay.frozen()["v1"].encode()
    q = b"v1\n"
    peer = scan.payload("clash")
    yield "recovery-before",q,wire,scan.CAP,"accepted "+json.loads(wire)["source_id"]
    for i,num in enumerate((b"-0",b"09600",b"9.6e3",b"9"*20,b"0"*21,b"")):
        yield f"integer-{i}",q,replace(wire,b"9600",num),scan.CAP,"invalid"
    for i,text in enumerate((b"\xff",b"\x7f",b"\xc0\x80",b"\xed\xa0\x80",b"\xf0\x90",
                             b"\\u0041da is a reader",b"\\x41",b"\x01")):
        yield f"text-{i}",q,replace(wire,b"Ada is a reader",text),scan.CAP,"invalid"
    for i in (0,1,wire.index(b"\\n")+1,wire.index(b"\xc2")+1,len(wire)//2,len(wire)-1):
        yield f"prefix-{i}",q,wire[:i],scan.CAP,"invalid"
    prefix,rest = wire.split(b',"request":')
    raw,body = rest.split(b',"evidence":')
    alt = raw.replace(b"Ada",b"\\u0041da")
    sid = b"sha256:"+run.digest(b"logibra-evidence-1\0"+alt).encode()
    forged = replace(prefix,json.loads(wire)["source_id"].encode(),sid)+b',"request":'+alt+b',"evidence":'+body
    yield "rehash",q,forged,scan.CAP,"invalid"
    yield "suffix",q,wire+b" ",scan.CAP,"invalid"
    yield "schema-before-body",peer,wire[:40].replace(b"evidence-1",b"evidence-2"),scan.CAP,"schema"
    bad = wire[:wire.index(b',"evidence":')].replace(b"sha256:",b"sha255:")
    yield "binding-before-id",peer,bad,scan.CAP,"different"
    yield "id-and-truncated",q,bad,scan.CAP,"invalid"
    yield "work-before-parse",q,b"",0,"No verification work available"
    for delta in (-1,0,1):
        yield f"ceiling{delta:+}",q,padded(LIMIT+delta),scan.CAP,(
            "invalid" if delta<=0 else "Evidence byte limit exceeded")
    yield "bytes-before-schema",peer,b"!"*(LIMIT+1),scan.CAP,"Evidence byte limit exceeded"
    yield "work-before-bytes",peer,b"!"*(LIMIT+1),0,"No verification work available"
    yield "recovery-after",q,wire,scan.CAP,"accepted "+json.loads(wire)["source_id"]


def preflight(work):
    import replay_report
    archive = report.read(HERE/"replay.jsonl")
    replay_report.validate(HERE/"replay.jsonl")
    expected = [s["controls"]["original"] for s in archive if "controls" in s][:53]
    frozen = replay.frozen()
    data = "".join(wire+"\n"+frozen[replay.companion(case)]+"\n" for case,wire in frozen.items()).encode()
    checks = {}
    for name in BUILDS:
        root = work/name
        limits = prior.call(root,"limits")
        actual = prior.call(root,"frozen",data)
        require(limits==archive[1]["limits"]["original"] and actual==expected,"limits or frozen drift")
        checks[name] = dict(strings=call(root,"strings"),limits=limits,frozen=run.digest(encode(actual).encode()))
    require(len({encode(x) for x in checks.values()})==1,"different preflight")
    edits = {}
    for key,q,wire,budget,want in malformed():
        got = [call(work/n,"check",q,wire,budget) for n in BUILDS]
        require(got==[want]*3,(key,got))
        edits[key] = want
    return dict(checks=checks,edits=edits,seed=SEED)


def cases(work):
    yield "v1",b"v1\n",replay.frozen()["v1"].encode(),None
    answers = [finite(work/n) for n in BUILDS]
    require(15*1024**2<len(answers[0])<=LIMIT and len(set(answers))==1,"finite drift")
    yield "finite",b"finite\n",answers[0],None
    yield "invalid",b"v1\n",padded(LIMIT),None
    facts = {r["case"]:r for r in report.read(HERE/"signed.jsonl") if "boundaries" in r}
    for case in scan.CASES:
        data = scan.payload(case)
        got = [produced(work/n,data) for n in BUILDS]
        wire = got[0]["wire"].encode()
        require(got[0]==got[1]==got[2] and got[0]["result"]==facts[case]["result"] and
                run.digest(wire)==facts[case]["wire_sha256"],"signed drift "+case)
        yield case,data,wire,got[0]["result"]
    anchors = replay.anchors()
    for kind,n in run.GRID:
        case = f"{kind}-{n}"
        if case in scan.CASES:
            continue
        got = [replay.generate(work/b,case,anchors[case]) for b in BUILDS]
        require(got[0]==got[1]==got[2],"support drift "+case)
        wire,result = got[0]
        yield case,replay.payload(case),wire.encode() if wire else None,result
    for case,fixture,want in holdout():
        data = (encode(fixture)+"\n").encode()
        got = [produced(work/b,data) for b in BUILDS]
        result = got[0]["result"]
        require(got[0]==got[1]==got[2] and result["rows"]==want and result["status"]=="ok" and
                result.get("unchecked",[])==[],("holdout",case,want,result))
        yield case,data,got[0]["wire"].encode(),result


def binding(case,wire):
    if wire is None:
        return dict(outcome="resource_limit",wire_sha256=None,size=0)
    record = json.loads(wire)
    sid = "sha256:"+run.digest(b"logibra-evidence-1\0"+encode(record["request"]).encode())
    require(record["source_id"]==sid and encode(record).encode()==wire,"noncanonical record or ID")
    return dict(outcome="invalid" if case=="invalid" else "accepted "+sid,
                wire_sha256=run.digest(wire),size=len(wire))


def controls(work,emit):
    emit(preflight(work))
    for case,data,wire,result in cases(work):
        print(case,flush=True)
        row = dict(case=case,input_sha256=run.digest(data),result=result,**binding(case,wire))
        if wire:
            for name in BUILDS:
                require(call(work/name,"check",data,wire)==row["outcome"],"cross replay "+case)
            if case==TARGET:
                row["allocation"] = {n:call(work/n,"allocation",data,wire) for n in BUILDS}
        emit(row)


def schedule(case):
    for step in prior.schedule(prior.TARGET if case==TARGET else case):
        yield dict(step,build="directly" if step["build"]=="memoized" else step["build"])


def fixture(work,case):
    if case=="finite":
        return b"finite\n",finite(work/"original")
    if case=="invalid":
        return b"v1\n",padded(LIMIT)
    if case=="v1":
        return b"v1\n",replay.frozen()["v1"].encode()
    data = scan.payload(case)
    return data,produced(work/"original",data)["wire"].encode()


def sample(root,step,data,wire,digest,batch):
    def launch(folder):
        start = monotonic()
        row = call(folder,"sample",data,wire,batch)
        return dict(row,process_ms=(monotonic()-start)*1000)
    if step["length"] is None:
        return launch(root)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        location = Path(tmp)/("x"*(step["length"]-len(tmp)-1))
        require(len(bytes(location))==step["length"],"location length")
        path = location/CLIENT
        path.parent.mkdir(parents=True)
        shutil.copy(root/CLIENT,path)
        require(run.digest(path.read_bytes())==digest,"changed probe")
        return launch(location)


def timed(work,directory,emit,meta,mode):
    from checker_report import completion
    path = directory/"controls.jsonl"
    saved = report.read(path)
    completion(saved)
    require(path.with_suffix(".sha256").read_text()==run.digest(path.read_bytes())+"\n" and
            saved[0]["sources"]==sources() and all(saved[0][k]==v for k,v in meta.items()),
            "changed controls before timing")
    facts = {r["case"]:r for r in saved[2:-1]}
    for case in ((TARGET,) if mode=="blocks" else SECONDARY):
        print(case,flush=True)
        data,wire = fixture(work,case)
        fact = facts[case]
        require(run.digest(data)==fact["input_sha256"] and
                all(fact[k]==v for k,v in binding(case,wire).items()),"timed fixture changed")
        for step in schedule(case):
            name = step["build"]
            probe = meta["builds"][name]["executables"][CLIENT]
            batch = 16 if case in ("v1","aliases") else 1
            row = sample(work/name,step,data,wire,probe,batch)
            require(row["outcome"]==fact["outcome"],"replay drift")
            emit(dict(step,case=case,wire_sha256=fact["wire_sha256"],probe=probe,**row))


def sources():
    return {s:run.digest((HERE/s).read_bytes()) for s in
            ("codec-protocol.md","codec_trial.py","codec_probe.ml","codec_string.ml",
             "checker_report.py","capacity.py",*prior.sources(),*replay.SOURCES)}


def measure(work,directory,meta,mode):
    from capacity import record
    for name,item in meta["builds"].items():
        for file,digest in item["executables"].items():
            require(run.digest((work/name/file).read_bytes())==digest,"executable drift")
    path = directory/(mode+".jsonl")
    def series(emit):
        emit(dict(meta,mode=mode,sources=sources(),load=os.getloadavg()))
        if mode=="controls":
            controls(work,emit)
        else:
            timed(work,directory,emit,meta,mode)
    record(path,series)
    with path.with_suffix(".sha256").open("x") as out:
        print(run.digest(path.read_bytes()),file=out)


if __name__=="__main__":
    directory = Path(sys.argv[1]).resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        meta = prepare(work)
        for name in BUILDS:
            prior.native(work/name)
        for mode in ("controls","blocks","grid"):
            measure(work,directory,meta,mode)
    import codec_report
    print(json.dumps(codec_report.validate(directory),indent=2,allow_nan=False))
