"""Reproduce or read the standalone local Phase 43 checks."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from phase43_builds import run,PARENT,require

ARCHIVE = HERE/"phase43/gates.json"
PIN = "f9f8e884a629c5b36f2d135c86d88d4af2fa1208ec3af7b00bce194a089f55f3"
COMMANDS = {
    "runtest":["dune","runtest","--root",".","-j","1"],
    "oracle":["_build/default/test/test_oracle.exe","-n","20000"],
    "differential":["_build/default/test/test_differential.exe","-mass","-seed","431143"],
}
CAPS = dict(runtest=3600,oracle=7200,differential=7200)


def completed(raw):
    # Remove terminal control codes and in-progress counter rewrites.
    clean = re.sub(r"\033\[[0-9;]*[mK]","",raw.decode())
    return [s for s in clean.splitlines() if s and not s.startswith("[ ]")]


def collect(folder):
    rows = {}
    for name,command in COMMANDS.items():
        raw = (folder/(name+".log")).read_bytes()
        token,code,seconds = (folder/(name+".status")).read_text().split()
        require(token==name and seconds.endswith("s"),"gate status")
        rows[name] = dict(command=command,exit=int(code),seconds=int(seconds[:-1]),
                          sha256=run.digest(raw),output=completed(raw))
    return dict(parent=PARENT,protocol=run.digest((HERE/"phase43-gates.md").read_bytes()),
                oracle_seed=20260704,differential_seed=431143,checks=rows)


def validate(data):
    require(data["protocol"]==run.digest((HERE/"phase43-gates.md").read_bytes())
            and data["parent"]==PARENT and data["oracle_seed"]==20260704
            and data["differential_seed"]==431143 and set(data["checks"])==set(COMMANDS),"gate inputs")
    checks = data["checks"]
    for name,row in checks.items():
        require(row["command"]==COMMANDS[name] and type(row["exit"]) is int and row["exit"]==0
                and 0<row["seconds"]<=CAPS[name] and run.report.hex_id(row["sha256"]),
                "gate failure "+name)
    reference = json.loads((HERE/"profiles/gates.json").read_bytes())["checks"]
    suite = checks["runtest"]["output"]
    require(Counter(s for s in suite if "passed" in s)==Counter(reference[0]["output"])
            and not any("[✗]" in s for s in suite),"maintained suite coverage")
    oracle = checks["oracle"]["output"]
    def untimed(lines):
        return [re.sub(r"\d+\.\d+s","",s) for s in lines]
    require(untimed(oracle)==untimed(reference[1]["output"]),"oracle groups or coverage")
    diff = checks["differential"]["output"]
    groups = [s for s in diff if s.startswith("[✓]")]
    require(diff[0]=="random seed: 431143" and diff[1:6]==reference[2]["output"][1:6]
            and len(groups)==18 and "success (ran 18 tests)" in diff,"differential assertions")
    total = 0
    for line,old in zip(groups,(s for s in reference[2]["output"] if s.startswith("[✓]")),strict=True):
        fields = line.split()
        require(fields[1:7]==old.split()[1:7] and fields[2:4]==["0","0"] and
                line.split("differential: ",1)[1]==old.split("differential: ",1)[1],"generated coverage")
        total += int(fields[1])
    return dict(seconds={n:r["seconds"] for n,r in checks.items()},summaries=len(reference[0]["output"]),
                oracle_groups=7,differential_groups=len(groups),generated=total)


def archived():
    raw = ARCHIVE.read_bytes()
    require(run.digest(raw)==PIN,"changed local gates")
    return validate(json.loads(raw,object_pairs_hook=run.report.unique))


def rerun(folder):
    folder.mkdir()
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for name in ("suite","dune"):
            root = work/name
            root.mkdir()
            archive = subprocess.Popen(["git","archive",PARENT,"--",".",":(exclude)graphify-out",
                                        *run.build.EXCLUDE],cwd=run.ROOT,stdout=subprocess.PIPE)
            subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                            "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],cwd=root,
                           stdin=archive.stdout,check=True)
            require(archive.wait()==0,"export")
            run.build.check_versions(root)
        subprocess.run(["dune","build","--root",".","-j","3","test/test_oracle.exe",
                        "test/test_differential.exe"],cwd=work/"suite",timeout=600,check=True)
        def gate(name):
            root = work/("dune" if name=="runtest" else "suite")
            start = monotonic()
            with (folder/(name+".log")).open("xb") as out:
                try:
                    code = subprocess.run(COMMANDS[name],cwd=root,timeout=CAPS[name],stdout=out,
                                          stderr=subprocess.STDOUT).returncode
                except subprocess.TimeoutExpired:
                    code = 124
            (folder/(name+".status")).write_text(f"{name} {code} {monotonic()-start:.0f}s\n")
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(gate,COMMANDS))
    results = collect(folder)
    (folder/"gates.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(validate(results)))


if __name__=="__main__":
    rerun(Path(sys.argv[1]).resolve())
