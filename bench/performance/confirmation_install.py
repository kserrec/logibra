"""Step 44.4. Disposable offline distribution and installed-client checks."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_gates import run, require, PARENT
from project_builds import TAG
from common import encode

IMAGE = "ubuntu@sha256:561618e2c15bf2397621dd04f96926663a3b5616c189cf7e38db7e82f5c538ea"
PUBLISHED = "b1b93cbc7971fbde2add4ab28db5a96fc5649ba0f3e79cc6842733eef11b88c2"
ROLES = {"tag":TAG,"base":run.BASE,"parent":PARENT,"repeat":PARENT}
PROJECT = "examples/logibra.json"
GOAL = "±Mei*+(PathsV1.Reach±Eve*)"
OTHER = "±Mei*+(PathsV1.Direct±Eve*)"
COMMANDS = ("tfl","logibra-engine","logibra-lsp")


def command(folder,args,env=None):
    result = subprocess.run(args,cwd=folder,env=env,capture_output=True,timeout=600)
    require(result.returncode==0,(args,result.returncode,result.stdout[-400:],result.stderr[-600:]))
    return result.stdout


def build(base,side):
    rev = ROLES[side]
    root,dest = base/(side+"-src"),base/(side+"-archive")
    root.mkdir()
    dest.mkdir(mode=0o755)
    files = run.build.unpack_source(root,rev)
    lock = run.build.check_versions(root)
    command(root,["dune","build",*run.FLAGS,*run.build.PROGRAMS.values()])
    bundle = run.build.package(root,files,rev,lock)
    run.build.write_archive(dest,bundle)
    digest = run.digest((dest/(run.build.NAME+".tar.gz")).read_bytes())
    if side=="tag":
        require(digest==PUBLISHED,"published bytes")
    return dict(side=side,revision=rev,archive=digest,manifest=json.loads(bundle["BUILD.json"]),
                programs={k:run.digest(bundle[k]) for k in run.build.PROGRAMS})


def consumer(base,side):
    root = base/(side+"-src")
    prefix = base/(side+"-install")
    command(root,["dune","build",*run.FLAGS,"@install"])
    command(root,["dune","install","--root",".","--profile","release","--prefix",str(prefix)])
    client = base/(side+"-consumer")
    client.mkdir()
    for name in ("consumer.ml","dune"):
        data = run.committed(ROLES[side],"test/installed/"+name)
        require(data==run.committed(PARENT,"test/installed/"+name),"consumer source")
        (client/name).write_bytes(data)
    (client/"dune-project").write_text("(lang dune 3.6)\n")
    env = dict(os.environ,OCAMLPATH=str(prefix/"lib"))
    linked = subprocess.run(["dune","build","--root",".","--verbose","consumer.exe"],
                            cwd=client,env=env,capture_output=True,check=True,timeout=600)
    require(any(str(prefix/"lib/logibra").encode() in line and b".cmxa" in line
                for line in linked.stderr.splitlines()),"consumer did not use this prefix")
    result = command(client,["_build/default/consumer.exe"],env)
    require(result==b"Installed Logibra library checks passed\n","installed client")
    return dict(side=side,consumer=result.decode().strip(),
                source=run.digest((client/"consumer.ml").read_bytes()),
                commands={n:run.digest((prefix/"bin"/n).read_bytes()) for n in COMMANDS})


def compatibility(base):
    def ask(side,args,data=b"",code=0):
        tool = str(base/(side+"-install")/"bin/tfl")
        return run.invoke(base/(side+"-src"),[tool,*args],data,code,stderr_expected=code!=0)
    pin = run.report.baseline()[2]["controls"]["fingerprint"]
    stale = pin[:-1]+("1" if pin[-1]=="0" else "0")
    writers = {}
    readers = []
    for side in ("tag","base","parent"):
        help_text = ask(side,["--help"])[0]
        require((b"--expect-fingerprint" in help_text)==(side!="tag"),"guard availability")
        writers[side] = ask(side,["evidence","project-ask",PROJECT,GOAL])[0]
        if side!="tag":
            for args in (["project-ask"],["evidence","project-ask"],["replay","project-ask"]):
                data = writers[side] if args[0]=="replay" else b""
                good = ask(side,[*args,"--expect-fingerprint",pin,PROJECT,GOAL],data)[0]
                if args[0]=="evidence":
                    require(good==writers[side],"guard changed evidence")
                out,err = ask(side,[*args,"--expect-fingerprint",stale,PROJECT,GOAL],data,2)
                require(not out and b"different_build" in err,"stale project accepted")
    for writer,wire in writers.items():
        require(wire==writers["tag"],"tag project bytes")
        for reader in writers:
            replay = ["replay","--json","project-ask",PROJECT]
            good = json.loads(ask(reader,[*replay,GOAL],wire)[0])
            bad = json.loads(ask(reader,[*replay,OTHER],wire,2)[0])
            require(good["outcome"]=="yes" and bad["errors"][0]["class"]=="different_request",
                    "external question")
            readers.append([writer,reader,good["outcome"],bad["errors"][0]["class"]])
    return dict(wire=run.digest(wire),bytes=len(wire),readers=readers,pin=pin,stale=stale)


def distribution(base,side,mode):
    folder = base/(side+"-archive")
    script = run.ROOT/"release/check.sh"
    revision = ROLES[side]
    if mode=="clean":
        args = ["docker","run","--pull=never","--rm","--network","none","--read-only",
                "--user","65534:65534","--cap-drop","ALL","--security-opt","no-new-privileges",
                "--tmpfs","/tmp:exec,nosuid,nodev,size=512m","-v",str(folder)+":/release:ro",
                "-v",str(script)+":/check.sh:ro",IMAGE,"bash","/check.sh","/release",revision,"clean"]
        output = command(base,args)
    else:
        home = base/(side+"-homes")
        home.mkdir()
        output = command(base,["bash",str(script),str(folder),revision,"comparisons"],
                         dict(os.environ,TMPDIR=str(home)))
    require(b"96 records verified" in output and b"52 records verified" in output and
            output.endswith(b"Install, tutorial, project, replay and uninstall passed.\n") and
            (b"Recorded comparisons verified." in output)==(mode=="comparisons"),"distribution checks")
    return dict(side=side,mode=mode,archive=run.digest((folder/(run.build.NAME+".tar.gz")).read_bytes()),
                output=run.digest(output),records=[96,52],comparisons=mode=="comparisons",
                result=output.splitlines()[-1].decode())


def collect(base,mode):
    osinfo = platform.freedesktop_os_release()
    require((osinfo["ID"],osinfo["VERSION_ID"],platform.machine())==("ubuntu","24.04","x86_64"),
            "distribution target")
    require(run.build.output("git","rev-parse","v1.0.0^{commit}")==TAG,"release tag")
    files = ["release/build.py","release/check.sh","test/installed/consumer.ml","test/installed/dune",
             "bench/performance/confirmation_install.py","bench/performance/confirmation-protocol.md"]
    with (base/(mode+".jsonl")).open("x") as stream:
        def record(f,*args):
            start = monotonic()
            value = f(base,*args)
            print(encode(dict(value,seconds=monotonic()-start)),file=stream,flush=True)
        print(encode(dict(mode=mode,sources={n:run.digest((run.ROOT/n).read_bytes()) for n in files},
                          image=IMAGE,platform=platform.platform())),file=stream,flush=True)
        try:
            if mode=="packages":
                for side in ROLES:
                    record(build,side)
                for side in ("tag","base","parent"):
                    record(consumer,side)
                record(compatibility)
            else:
                require(mode in ("clean","comparisons"),mode)
                for side in ("tag","base","parent"):
                    record(distribution,side,mode)
        except Exception as exc:
            print(encode(dict(error=str(exc))),file=stream)
            raise


if __name__=="__main__":
    collect(Path(sys.argv[2]).resolve(),sys.argv[1])
