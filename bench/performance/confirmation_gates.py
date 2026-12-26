"""Run the established long checks on the final integrated commit."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_gates as gates
from phase43_gates import run, require

PARENT = "95174647066c9b2298f8c5e928934a9088f8fac4"


def validate(data):
    with patch.object(gates,"PARENT",PARENT):
        counts = gates.validate(data)
    require(counts["generated"]==884000 and counts["differential_groups"]==18,
            "incomplete differential")
    return counts


if __name__=="__main__":
    folder = Path(sys.argv[1]).resolve()
    subprocess.run(["git","diff","--exit-code",gates.PARENT,PARENT,"--",
                    *run.build.INPUTS,"engine","test",*run.build.EXCLUDE],check=True)
    with patch.object(gates,"PARENT",PARENT):
        gates.rerun(folder)
    validate(gates.json.loads((folder/"gates.json").read_bytes()))
