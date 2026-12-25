"""Adversarial Step 41.3 tests. Never assert machine performance in CI."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import base_trial as trial
import base_capacity as capacity
import base_report as reader
import report
import run

PATH = HERE/"base"


class BaseSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = reader.validate(PATH)
        cls.archive = report.read(HERE/"signed.jsonl")
        cls.facts = {r["case"]:r for r in cls.archive if "boundaries" in r}
        cls.grid = reader.read(PATH,"grid")
        cls.blocks = reader.read(PATH,"blocks")
        cls.capacity = reader.read(PATH,"capacity")

    def test_first_missing_and_completed_rows(self):
        cases = self.results["grid"]|self.results["blocks"]
        self.assertEqual(len(cases),23)
        self.assertEqual(sum(r["limits"] for r in cases.values()),1312)
        self.assertEqual({k:(r["rows"],r["unchecked"]) for k,r in cases.items() if r["unchecked"]},
                         {"people-64":(22,42),"people-128":(6,122),
                          "conflict-128":(99,29),"conflict-256":(50,206)})
        self.assertEqual({k:r["rows"] for k,r in self.results["capacity"].items()},
                         {"people-64":64,"conflict-128":128})
        for case in trial.LARGE:
            self.assertGreater(self.results["capacity"][case]["work"],8_000_000)
            self.assertLess(self.results["capacity"][case]["work"],64_000_000)

    def test_tiny_truth_table_and_opposed_queries(self):
        programs = list(trial.tiny())
        self.assertEqual(len(programs),64)
        for i,(_,actual) in enumerate(programs):
            alias = i%32>=16
            mask = i%16
            a,b = mask%4,mask//4
            order = ["open","yes","no","conflict"]
            if a==3 or b==3 or (alias and (a|b)==3):
                a = b = 3
            elif alias:
                a = b = a|b
            self.assertEqual(actual[0],[["Ada",order[a]],["Ben",order[b]]])
            self.assertEqual(actual[1],[["Ada",order[(a%2)*2+a//2]],["Ben",order[(b%2)*2+b//2]]])
        self.assertEqual(sum(a+b+2 for _,a,b in self.grid[1]["costs"]),16746)
        for key,value in (("responses","0"*64),("costs",[]),("programs",63)):
            with self.assertRaisesRegex(ValueError,"small probes"):
                reader.strict([self.grid[0],dict(self.grid[1],**{key:value}),*self.grid[2:]],"grid",self.facts)

    def test_independent_points_check_assumption_and_denotation(self):
        # On people 2, u0 is a Person and u1 a Reader. Neither the base
        # nor the countermodel for u0 may replace the positive witness.
        base = [[1,3],[2,4]]
        witness = [[1,2,3],[2,4]]
        vocab = [["Person",False],["Reader",False],["u0",True],["u1",True]]
        def binding(name,positive,negative):
            result = dict(answer=["Compared",dict(base=base,positive=positive,negative=negative)])
            return dict(candidate=dict(key=[name,True]),evidence=dict(vocabulary=vocab,result=result))
        bindings = dict(base=dict(vocabulary=vocab,result=["Model",base]),rows=[
            binding("u0",["Model",base],["Model",witness]),
            binding("u1",["Closed",None],["Model",base])])
        expected = capacity.predict("people-2")
        self.assertEqual(expected,[["u0","open"],["u1","yes"]])
        self.assertEqual(capacity.models("people-2",bindings,expected),4)
        for model,why in ((base,"wrong model"),([[1,2,3],[2,3,4]],"named object"),
                          ([[1,2,3],[4]],"wrong model"),([[2,1,3],[2,4]],"invalid point")):
            wrong = deepcopy(bindings)
            wrong["rows"][0]["evidence"]["result"]["answer"][1]["negative"][1] = model
            with self.assertRaisesRegex(ValueError,why):
                capacity.models("people-2",wrong,expected)
        self.assertEqual(capacity.predict("conflict-2"),[["u0","conflict"],["u1","conflict"]])

    def test_work_proof_and_base_identity(self):
        first = self.blocks[1]
        for changes in (dict(shared=dict(reusable=0,fragment=31)),dict(wire_sha256="0"*64),
                        dict(result=dict(first["result"],work=first["result"]["work"]-1))):
            with self.assertRaisesRegex(ValueError,"identity or limits"):
                reader.strict([self.blocks[0],dict(first,**changes),*self.blocks[2:]],"blocks",self.facts)
        wrong = deepcopy(self.grid)
        case = next(r for r in wrong if r.get("case")=="people-64" and "boundaries" in r)
        case["boundaries"]["cuts"][-1][1] += 1
        with self.assertRaisesRegex(ValueError,"identity or limits"):
            reader.strict(wrong,"grid",self.facts)

    def test_pairing_and_calibration_integrity(self):
        self.assertEqual(len(self.blocks[2:-1]),144)
        for i,changes in ((2,dict(pair=False)),(2,dict(series=1)),(3,dict(build="fragment")),
                          (4,dict(subpair=0)),(6,dict(comparison="control")),(74,dict(side=0)),
                          (2,dict(probe="0"*64)),(2,dict(wire_sha256="0"*64))):
            rows = self.blocks.copy()
            rows[i] = dict(rows[i],**changes)
            with self.assertRaisesRegex(ValueError,"wrong order"):
                reader.strict(rows,"blocks",self.facts)
        self.assertEqual([r["side"] for r in self.blocks[2:6]],[0,1,1,0])
        self.assertEqual([r["side"] for r in self.blocks[74:78]],[1,0,0,1])
        with self.assertRaisesRegex(ValueError,"missing strict block"):
            reader.strict(self.blocks[:-2]+self.blocks[-1:],"blocks",self.facts)

    def test_capacity_is_separate_from_strict(self):
        for i,change,why in (
            (1,dict(models=0),"models"),(1,dict(wire_sha256="1"*64),"private record"),
            (2,dict(build="longbase"),"capacity order"),(2,dict(cpu_ms=0.0001),"stage totals"),
            (2,dict(peak_kib=1),"measurement"),(11,dict(shared=dict(longmemo=64)),"models")):
            rows = self.capacity.copy()
            rows[i] = dict(rows[i],**change)
            with self.assertRaisesRegex(ValueError,why):
                reader.funded(rows,self.facts)
        rows = deepcopy(self.capacity)
        rows[1]["thresholds"][22] += 1
        with self.assertRaisesRegex(ValueError,"models"):
            reader.funded(rows,self.facts)

    def test_real_ids_and_rejected_partial_runs(self):
        for name in ("fragment","extended","longmemo"):
            header = deepcopy(self.blocks[0])
            header["builds"][name]["difference"]["fingerprint"] = header["strict"]["fingerprint"]
            with self.assertRaisesRegex(ValueError,"compiler or executable"):
                reader.check_series([header,*self.blocks[1:]],"blocks",self.archive[0])
        for rows in (self.blocks[:-1],self.blocks[:-1]+[dict(self.blocks[-1],timeout=True)],
                     self.blocks[:2]+[dict(completed=False)]+self.blocks[2:]):
            with self.assertRaises(ValueError):
                reader.check_series(rows,"blocks",self.archive[0])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"blocks.jsonl"
            path.write_bytes((PATH/path.name).read_bytes().replace(b'"peak_kib":',b'"peak_kib": ',1))
            path.with_suffix(".sha256").write_bytes((PATH/"blocks.sha256").read_bytes())
            with self.assertRaisesRegex(ValueError,"changed recording"):
                reader.read(path.parent,"blocks")
            path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")
            with self.assertRaisesRegex(ValueError,"archived"):
                reader.read(path.parent,"blocks")


def identity(work):
    """Replay the extra equality and table experiment on isolated exports."""
    outputs = []
    for name in ("original","reusable","fragment"):
        root = work/name
        run.prepare(root,run.BASE if name=="original" else trial.PARENT)
        trial.link(root,name)
        folder = root/"observer"
        folder.mkdir()
        (folder/"client.ml").write_bytes((HERE/"base_identity.ml").read_bytes())
        (folder/"dune").write_text("(executable (name client) (libraries tfl))\n")
        subprocess.run(["dune","build",*run.FLAGS,"observer/client.exe"],cwd=root,timeout=600,check=True)
        raw,_ = run.invoke(root,["_build/default/observer/client.exe"])
        outputs.append(name+"\n"+raw.decode())
    return "".join(outputs)


if __name__=="__main__":
    if sys.argv[1:]==["--identity"]:
        os.chdir(run.ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            observed = identity(Path(tmp))
            print(observed,end="")
            if observed!=(PATH/"identity.txt").read_text():
                raise ValueError("changed low-level observation")
    else:
        unittest.main()
