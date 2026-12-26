"""Supplementary SQLite wall-clock control. Run alone after the primary studies."""
import os
from pathlib import Path
import resource
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from integration_builds import command, roots, run, encode, history, HERE


def repeat(py, work, out):
    pair = roots(work,out)
    def cpu():
        u = resource.getrusage(resource.RUSAGE_CHILDREN)
        return u.ru_utime+u.ru_stime
    script = """import sys
sys.path.insert(0,'bench/compare')
from scale import run_other
from common import encode
print(encode(run_other('dense',128)))"""
    with (out/"repeat.jsonl").open("x") as stream:
        for i in range(3):
            for root in pair[::1 if i%2 == 0 else -1]:
                load = list(os.getloadavg())
                before = cpu()
                raw,_ = command(root, [py,"-EB","-c",script],timeout=30)
                result = dict(side=root.name, pair=i, load=load, cpu_s=cpu()-before,
                              protocol=run.digest((HERE/"integration-repeat.md").read_bytes()),
                              sample=history.decode(raw))
                stream.write(encode(result)+"\n")
                stream.flush()
                print(root.name,result["sample"]["status"],flush=True)


if __name__ == "__main__":
    repeat(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
