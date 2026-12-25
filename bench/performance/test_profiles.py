"""Offline tests for the Phase 43 review. No assertion about measured speed."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_report as reader
from profiles_report import trial,oracle,review,cases,run,encode,digest

ARCHIVE = HERE/"profiles"


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")
        cls.data = {r["name"]:r["result"] for r in cls.rows[1:-2]}
        cls.jobs = {name:(j,want) for name,j,want,_ in cases.jobs()}
        cls.previous = reader.read(ARCHIVE,"review")

    def test_coverage(self):
        self.assertEqual((len(cases.TOUR),len(cases.CORPUS),len(self.jobs)),(22,26,102))
        self.assertEqual(len(list(trial.schedule("cost"))),3672)
        self.assertEqual(len(list(trial.schedule("profile"))),408)
        self.assertEqual(len(reader.answers(self.rows[1:-1])),102)
        original = json.loads((ARCHIVE/"preflight.json").read_bytes())
        self.assertEqual(original["original"],digest(self.data))
        self.assertEqual(original["parent"],cases.PARENT)
        for row,(name,j,want,_) in zip(original["sweep"],
                                       (v for v in cases.generated() if v[1]["op"]=="legacy"),strict=True):
            self.assertEqual(name,row["name"])
            oracle.reference(name,want,row["result"])

    def test_archived_checks(self):
        for filename,checksum in (
            ("gates.json","453a698f3f31cb65be582708560168bc92ad1cf4d9ad8a814dd2314f204bab4a"),
            ("preflight.json","9501b5752a6791502e7e986286294dbfbcbc695123adb0572e93838915c45402")):
            self.assertEqual(run.digest((ARCHIVE/filename).read_bytes()),checksum)
        gates = json.loads((ARCHIVE/"gates.json").read_bytes())
        self.assertEqual(gates["parent"],cases.PARENT)
        self.assertEqual(gates["protocol"],run.digest((HERE/"profiles-gates.md").read_bytes()))
        self.assertEqual([(g["name"],g["exit"]) for g in gates["checks"]],
                         [("runtest",0),("oracle",0),("differential",0)])

    def test_new_credential_shapes(self):
        self.assertEqual(cases.SEED,8042331637391534964)
        holdout = list(cases.holdout())
        self.assertEqual(len({digest(j) for _,j,_ in holdout}),24)
        for (_,j,want),row in zip(holdout,self.previous[-25:-1],strict=True):
            bound = sum(s[1] for s in j["premises"])
            self.assertEqual(j["goal"][1],bound-int(want=="open"))
            review.holdout(j,want,row["result"])
            with self.assertRaises(ValueError):
                review.holdout(dict(j,premises=j["premises"][::-1]),want,row["result"])

    def test_private_compilers_reject_old_approval(self):
        for variant in ("counts","timed"):
            header = deepcopy(self.rows[0])
            header["private"][variant]["old_pin"] = "ok"
            with self.assertRaises(ValueError):
                reader.header(header,"check")

    def test_timeout_carries_no_verdict(self):
        oracle.reference("chain-16","valid",dict(timed_out=12,output=0))
        with self.assertRaises(ValueError):
            oracle.reference("chain-16","valid",dict(timed_out=12,output=0,verdict="valid"))
        with self.assertRaises(ValueError):
            oracle.reference("abstain-2","unknown",dict(verdict="unknown",method="derivation",
                                                        spaces=[256,262144],bounded=True))

    def test_unsupported_and_unknown(self):
        for name,wrong in (("majorities","invalid"),("abstain-4","no"),("copies-8","irrelevant, complete"),
                           ("modal-mix","unknown"),("finite-4","outside_fragment")):
            with self.assertRaises(ValueError):
                oracle.check(name,*self.jobs[name],dict(self.data[name],status=wrong))

    def reject(self,name,edit):
        obj = json.loads(self.data[name]["wire"])
        edit(obj["evidence"][1])
        changed = dict(self.data[name],wire=encode(obj))
        with self.assertRaises(ValueError):
            oracle.check(name,*self.jobs[name],changed)

    def test_self_consistent_record_for_another_request(self):
        # Both records pass their original semantic checks. Their public
        # outcome and operation agree, but neither answers the other request.
        for left,right in (("finite-1","finite-2"),("general-2","general-8"),
                           ("chain-8","chain-16"),("transfer-E-4","transfer-E-12")):
            oracle.check(left,*self.jobs[left],self.data[left])
            with self.assertRaisesRegex(ValueError,"external request"):
                oracle.check(right,*self.jobs[right],self.data[left])

    def test_witnesses(self):
        self.reject("converse",lambda d:d["answer"][1]["positive"][1]["structure"]["tuples"].append(
            [["Visits",2],[1,0]]))
        self.reject("finite-3",lambda d:d["answer"][1]["positive"][1].update(exhausted=4607))
        self.reject("carrier-2",lambda d:d["answer"][1]["base"]["structure"]["members"].pop())
        self.reject("general-4",lambda d:d["answer"][1]["base"][1][0][1].pop())
        self.reject("general-8",lambda d:d["answer"][1]["positive"][1]["layers"][0].pop())
        self.reject("anonymous",lambda d:d["answer"][1]["positive"][1]["facts"].append(["Edge",["Reads",0,0]]))
        self.reject("modal-worlds",lambda d:d["outcome"][1]["members"].append(["P",1,0]))

    def test_proof_dependencies(self):
        self.reject("transfer-E-12",lambda d:d["outcome"][1].update(substitution=[1]))
        self.reject("copies-4",lambda d:d["alternatives"][1]["flags"].pop())
        self.reject("copies-2",lambda d:d["usage"][1][1].reverse())
        self.reject("copies-8",lambda d:d.update(coverage=["Complete"]))
        self.reject("first",lambda d:d["usage"][2][1].__setitem__(0,"Unused"))
        self.reject("chain-8",lambda d:d["certificate"][0].update(cancellation=[]))


class Decision(unittest.TestCase):
    def test_both_orders_and_all_three_spans(self):
        ref = dict(events=dict(finite=dict(calls=2,unrank=22),recheck=dict(calls=2,unrank=10)),
                   costs={"ask."+k:dict(series=[dict(candidate=[n,n,n]) for _ in range(2)])
                          for k,n in reader.FLOORS.items()},
                   profiles=[dict(cpu_ms=2,allocated=100,stages=dict(
                       finite=dict(cpu_ms=.8,allocated=40),recheck=dict(cpu_ms=.4,allocated=20)))
                             for _ in range(3)])
        def selected(overhead=0):
            return reader.screen(ref,dict(cpu_ms=overhead,allocated=0))["cpu_ms"]["hits"]
        self.assertEqual(selected(),["interpretations"])
        self.assertFalse(selected(.05))
        ref["events"]["finite"]["unrank"] -= 1
        self.assertFalse(selected())
        ref["events"]["finite"]["unrank"] += 1
        ref["costs"]["ask.cpu_ms"]["series"][1]["candidate"][1] = .99
        self.assertFalse(selected())
        ref["costs"]["ask.cpu_ms"]["series"][1]["candidate"][1] = 1
        ref["profiles"][1]["stages"]["finite"]["cpu_ms"] = .6
        self.assertFalse(selected())

    def test_exclusive_stages(self):
        span = dict(calls=1,cpu_ms=1,allocated=500,events={})
        row = dict(stages=dict(binary=span,binary_check=span),cpu_ms=2,allocated=1000,batch=4,process_ms=10)
        reader.stages(row,False)
        for bad in (dict(cpu_ms=1.9),dict(allocated=999),dict(process_ms=7)):
            with self.assertRaises(ValueError):
                reader.stages(dict(row,**bad),False)

    def test_incomplete_recording(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            path.write_bytes(b'{}\n{}\n{"completed":false,"timeout":true}\n')
            with self.assertRaisesRegex(ValueError,"timeout"):
                reader.read(Path(folder),"cost")


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = reader.answers(reader.read(ARCHIVE,"check")[1:-1])
        cls.profiles = reader.read(ARCHIVE,"profile")
        cls.cost = reader.read(ARCHIVE,"cost")

    def test_full_record(self):
        report = reader.validate(ARCHIVE)
        self.assertEqual(len(report["cases"]),102)
        self.assertEqual(report["cumulative"]["previous"],763)
        for name,case in report["cases"].items():
            self.assertEqual([len(case["live_deltas"][n]) for n in ("original","reviewed")],[3,3])
            if case["op"]=="general" and case["status"]=="yes":
                events = case["split"]["events"]
                self.assertEqual(events["counts"],events["rebuild"])
                self.assertEqual(len(case["split"]["profiles"]),3)
            self.assertEqual(len(case["profiles"]),3)
            self.assertEqual(len(case["costs"]["ask.cpu_ms"]["series"]),2)
            if name.startswith(("finite-","carrier-")) and case["status"]=="yes":
                counts = case["events"]
                self.assertEqual(counts["recheck"]["unrank"],counts["recheck"]["revisited"])
            if name in ("chain-16","chain-32"):
                display = case["events"]["display"]
                self.assertEqual([display["nodes"],display["cap"]],[500000,1])

    def test_split_and_retention_controls(self):
        rows = reader.read(ARCHIVE,"supplement")
        for field in ("words","rebuild"):
            changed = deepcopy(rows)
            if field=="words":
                changed[1]["words"][1] = False
            else:
                one = next(r for r in changed if r.get("build")=="counts")
                one["stages"]["rebuild"]["events"]["children"] += 1
            with self.assertRaisesRegex(ValueError,"live words|different reconstruction"):
                reader.supplement(changed,deepcopy(self.summary))

    def test_count_and_profile_are_distinct(self):
        row = next(r for r in self.profiles if r.get("build")=="counts" and r["name"]=="finite-2")
        with self.assertRaises(ValueError):
            reader.stages(row,False)
        altered = deepcopy(self.profiles[1:-1])
        row = next(r for r in altered if r.get("build")=="counts" and r["name"]=="carrier-2")
        row["stages"]["finite"]["events"]["work"] -= 1
        with self.assertRaisesRegex(ValueError,"reported work"):
            reader.profiles(altered,deepcopy(self.summary),self.profiles[-1]["seconds"])

    def test_stage_missing_or_wrong_launch(self):
        for change in ("build","answer","stage","process"):
            first = deepcopy(self.cost[1])
            if change=="build":
                first["build"] = "reviewed"
            elif change=="answer":
                first["response"] = self.cost[37]["response"]
            elif change=="stage":
                first["stages"].pop("ask")
            else:
                first["process_ms"] = 1e-8
            with self.assertRaises(ValueError):
                reader.costs([first,*self.cost[2:-1]],self.summary,self.cost[-1]["seconds"])

    def test_stale_record_even_with_new_sidecar(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            data = (ARCHIVE/path.name).read_bytes().replace(b'"order":0',b'"order":1',1)
            path.write_bytes(data)
            path.with_suffix(".sha256").write_text(run.digest(data)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archived recording"):
                reader.read(Path(folder),"cost")


if __name__=="__main__":
    unittest.main()
