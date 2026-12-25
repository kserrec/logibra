"""Additional Step 42.3 command checks. See project-cli.md."""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project_report as reader
from project_report import trial,run,cases,require
from capacity import record

NAMES = ("shared","relocated","data","edited","moved","reordered","json")
EDIT = "_build/default/inplace/client.exe"


def inputs(directory):
    rows = reader.read(directory,"checks")
    reader.header(rows[0],"checks")
    _,jobs = reader.checks(rows[0],rows[1:-1])
    images = {b:rows[0]["builds"][b]["executables"][run.CLI] for b in trial.BUILDS[:3]}
    return dict(images=images,checks=run.digest((directory/"checks.jsonl").read_bytes()),
                protocol=run.digest((HERE/"project-cli.md").read_bytes()),
                edit=run.digest((HERE/"project_edit.ml").read_bytes()),
                client=run.digest(Path(__file__).read_bytes())),jobs


def commands(jobs):
    for name in NAMES:
        row = jobs[name]
        j = cases.job(name)
        state = row["state"]
        code = int(state=="open")
        for build in trial.BUILDS[:3]:
            pin = row["pins"][build]
            args = ["--expect-fingerprint",pin,j["path"],j["goal"]]
            def spec(kind,argv,status=0,data=None):
                return dict(name=name,build=build,kind=kind,argv=argv,exit=status,stdin=data,stderr="")
            yield spec("human",["project-ask",*args],code),(state+"\n").encode()
            answer = dict(ok=True,schema="tfl-cli-0.1",operation="project-ask",
                          status="logical-non-entailment" if code else "success",exit_status=code,
                          file=j["path"],fingerprint=pin,profile=cases.PROFILE,
                          source_id=row["source_id"],verdict=state)
            yield spec("json",["project-ask","--json",*args],code),trial.h.messages(answer)
            yield spec("export",["evidence","project-ask",*args]),None
            replay = dict(ok=True,schema="tfl-cli-0.1",operation="replay",status="success",
                          exit_status=0,fingerprint=pin,evidence_schema="logibra-evidence-1",
                          source_id=row["source_id"],inputs="supplied",method="modules",
                          outcome=state,bytes=row["bytes"])
            prefix = ["replay","--json","project-ask"]
            yield spec("replay",[*prefix,*args],0,name),trial.h.messages(replay)
            if name not in ("shared","relocated"):
                old = [args[0],jobs["shared"]["pins"][build],*args[2:]]
                failure = dict(ok=False,schema="tfl-cli-0.1",operation="replay",
                               status="input-failure",exit_status=2,errors=[{
                                   "class":"different_build",
                                   "message":"The current project does not match the expected build fingerprint",
                                   "source":"replay","line":None,"column":None,"span":None,"source_line":None}])
                yield spec("stale",[*prefix,*old],2,"shared"),trial.h.messages(failure)


def check(jobs,wires,spec,expected,row):
    raw = row["stdout"].encode()
    require(reader.history.same(row,dict(spec,stdout=row["stdout"])),"command, exit or stderr")
    name = spec["name"]
    if spec["kind"]=="export":
        require(run.digest(raw)==jobs[name]["wire_sha256"],"different proof")
        expected = wires.setdefault(name,raw)
    require(raw==expected,("command output",name,spec["build"],spec["kind"]))


def link(work):
    for build in trial.BUILDS[:3]:
        root = work/build
        folder = root/"inplace"
        folder.mkdir()
        (folder/"client.ml").write_bytes((HERE/"project_edit.ml").read_bytes())
        (folder/"dune").write_text("(executable (name client) (libraries tfl yojson))\n")
        subprocess.run(["dune","build",*run.FLAGS,"inplace/client.exe"],cwd=root,check=True,timeout=600)


def snapshots(jobs,wires,build,row):
    expected = []
    for name in ("shared","edited","shared","shared"):
        job = jobs[name]
        expected.append(dict(state=job["state"],work=job["work"],pin=job["pins"][build],
                             wire=wires[name].decode()))
    require(reader.report.hex_id(row["image"]) and
            reader.history.same(row,dict(build=build,image=row["image"],answers=expected)),
            "same-path edit or held snapshot")


def validate(directory):
    header,jobs = inputs(directory)
    rows,_ = reader.records.read(directory/"cli.jsonl")
    require(rows[0]==header and reader.report.number(rows[-1]["seconds"],True)
            and rows[-1]["seconds"]<900,"command collection")
    wires = {}
    for (spec,expected),row in zip(commands(jobs),rows[1:-4],strict=True):
        check(jobs,wires,spec,expected,row)
    for build,row in zip(trial.BUILDS[:3],rows[-4:-1],strict=True):
        snapshots(jobs,wires,build,row)
    return len(rows)-5


def collect(work,directory):
    header,jobs = inputs(directory)
    def series(emit):
        emit(header)
        for build,digest in header["images"].items():
            require(run.digest((work/build/run.CLI).read_bytes())==digest,"wrong executable")
            for name,j,f,_ in cases.jobs():
                if name in NAMES:
                    root = (work/build/j["path"]).parent
                    require(all((root/p).read_bytes()==s.encode() for p,s in f.items()),"changed project")
        wires = {}
        for spec,expected in commands(jobs):
            proc = subprocess.run([run.CLI,*spec["argv"]],cwd=work/spec["build"],
                                  input=wires[spec["stdin"]] if spec["stdin"] else b"",
                                  capture_output=True,timeout=12,preexec_fn=run.limits)
            row = dict(spec,exit=proc.returncode,stdout=proc.stdout.decode(),stderr=proc.stderr.decode())
            emit(row)
            check(jobs,wires,spec,expected,row)
        for build in trial.BUILDS[:3]:
            root = work/build
            output,_ = run.invoke(root,[EDIT],trial.h.messages(cases.job("shared")))
            row = dict(build=build,image=run.digest((root/EDIT).read_bytes()),answers=trial.h.decode(output))
            emit(row)
            snapshots(jobs,wires,build,row)
    path = directory/"cli.jsonl"
    record(path,series)
    with path.with_suffix(".sha256").open("x") as file:
        print(run.digest(path.read_bytes()),file=file)


if __name__=="__main__":
    directory = HERE/"project"
    if len(sys.argv)>1:
        directory = Path(sys.argv[1]).resolve()
        directory.mkdir()
        with tempfile.TemporaryDirectory() as scratch:
            work = Path(scratch)
            meta = trial.builds.prepare(work)
            trial.collect(work,directory,meta,"checks")
            link(work)
            collect(work,directory)
    print(validate(directory),"command responses and three edit histories matched")
