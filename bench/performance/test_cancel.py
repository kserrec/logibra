"""Offline search semantics and study-integrity checks. No timing assertions."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cancel_report as reader
from cancel_report import ARCHIVE,trial,oracle,encode,run

JOBS = {n:j for n,j,_ in oracle.jobs()}


class Order(unittest.TestCase):
    def test_preorder_counts_include_internal_nodes(self):
        for depth in range(6):
            visited = 0
            def walk(prefix):
                nonlocal visited
                visited += 1
                if len(prefix)==depth:
                    self.assertEqual(oracle.position(prefix),visited)
                else:
                    for count in range(4):
                        walk([*prefix,count])
            walk([])
            self.assertEqual(visited,oracle.tree(depth))
        self.assertGreater(oracle.tree(32),2**63)

    def test_real_cutoff_and_adjacent_limits(self):
        for name in oracle.EDGES:
            pos = int(name.split("-")[1])
            for cap in range(499998,500004):
                display,stats = oracle.forecast(name,JOBS[name],cap)
                self.assertEqual(stats["nodes"],min(cap,pos))
                self.assertEqual(stats["stopped"],pos>=cap)
                self.assertEqual(display is not None,pos<cap)
                if display:
                    self.assertEqual(display,["+S-T",[["-S+Ada*",1],["-Ada*+T",1]]])

    def test_full_cap_finishes_before_testing_the_leaf(self):
        for cap in (1,2,3):
            hit,stats = oracle.small(("+A-B","-A+B"),cap)
            self.assertIsNone(hit)
            self.assertTrue(stats["stopped"])
        self.assertIsNotNone(oracle.small(("+A-B","-A+B"),4)[0])
        self.assertIsNone(oracle.small(("+A+A","-A+B"),6)[0])
        self.assertFalse(oracle.small(("+A+A","-A+B"),6)[1]["stopped"])

    def test_first_occurrences_and_reuse(self):
        for name,q in (("paths","+S-T"),("repeated","+S-T"),("double","+S+S"),
                       ("several","+P0-P4"),("wild-1","+S-T"),("wild-8","+S-T")):
            props = tuple(JOBS[name]["premises"]+[q])
            self.assertEqual(oracle.small(props,oracle.CAP),oracle.forecast(name,JOBS[name]))
        self.assertEqual(oracle.winner("+S-T",tuple(JOBS["repeated"]["premises"])),(0,0,1,1))
        self.assertEqual(oracle.winner("+S+S",tuple(JOBS["double"]["premises"])),(2,1))

    def test_wild_readings_share_attempts_and_budget(self):
        p = ("-S+Ada*","±Ada*+T","+S-T")
        for cap in (5,10,18,19,20):
            hit,stats = oracle.small(p,cap)
            self.assertEqual(hit is not None,cap>19)
            self.assertEqual(stats["readings"],1 if cap<=10 else 2)
        hit,stats = oracle.forecast("wild-9",JOBS["wild-9"])
        self.assertIsNone(hit)
        self.assertEqual((stats["readings"],stats["attempts"]),(1,10))

    def test_census_includes_all_ordered_inputs_and_caps(self):
        rows = {(tuple(j["props"]),j["cap"]) for j,_ in oracle.census()}
        self.assertEqual(len(rows),10897)
        for n in range(5):
            for p in product(oracle.ALPHABET,repeat=n):
                for cap in oracle.CAPS:
                    self.assertIn((p,cap),rows)

    def test_too_few_or_too_many_visits(self):
        want = dict(calls=1,readings=1,attempts=1,nodes=5,stopped=True)
        left = dict(calls=1,readings=1,attempts=1,physical=5,skipped=0,stopped=True,charges=[2,1])
        right = dict(left,physical=1,skipped=4)
        oracle.compare(left,right,want)
        for edit in (dict(skipped=3),dict(skipped=5),dict(physical=0,skipped=5),
                     dict(stopped=False),dict(stopped=1),dict(attempts=2),dict(charges=[1,2])):
            with self.assertRaises(ValueError):
                oracle.compare(left,dict(right,**edit),want)
        with self.assertRaises(ValueError):
            oracle.compare(right,left,want)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")
        cls.body = cls.rows[1:-1]
        cls.cases = reader.checks(cls.body)
        cls.by_name = {r["name"]:r for r in cls.body[1:]}

    def test_omitted_display_and_invalid_verdict_are_distinct(self):
        self.assertEqual(len(self.cases),17)
        self.assertEqual(self.cases["invalid"]["calls"],0)
        for name in ("disconnected","wild-9"):
            self.assertFalse(self.cases[name]["stopped"])
            self.assertFalse(self.cases[name]["displayed"])
        for name in ("chain-16","chain-32","edge-500000","edge-500001"):
            case = self.cases[name]
            self.assertTrue(case["stopped"])
            self.assertFalse(case["displayed"])
            self.assertEqual(case["status"],"valid")

    def test_changed_verdict_display_point_and_request(self):
        for name,row in self.by_name.items():
            result = row["result"]
            j = JOBS[name]
            for bad in oracle.damage(name,j,result["wire"]):
                self.assertEqual(json.loads(bad)["request"],json.loads(result["wire"])["request"])
                with self.assertRaises(ValueError):
                    reader.evidence(name,j,dict(result,wire=bad))
            other = dict(j,premises=[])
            with self.assertRaises(ValueError):
                oracle.answer(name,other,result)

    def test_algebraically_true_later_solutions_are_rejected(self):
        for name in ("edge-500000","edge-500001","paths","chain-16","chain-32"):
            result = self.by_name[name]["result"]
            j = JOBS[name]
            altered = oracle.damage(name,j,result["wire"])[-1]
            with self.assertRaisesRegex(ValueError,"first display"):
                oracle.answer(name,j,dict(result,wire=altered))

    def test_wrong_multiplicity_and_clash_order(self):
        for name in ("paths","edge-499999"):
            result = self.by_name[name]["result"]
            value = json.loads(result["wire"])
            cert = value["evidence"][1]["certificate"][0]
            cert["cancellation"][0]["universals"][0][1] = 2
            with self.assertRaises(ValueError):
                oracle.answer(name,JOBS[name],dict(result,wire=encode(value)))
        result = self.by_name["edge-499999"]["result"]
        value = json.loads(result["wire"])
        value["evidence"][1]["certificate"][0]["clash"][0].reverse()
        with self.assertRaisesRegex(ValueError,"point order"):
            reader.evidence("edge-499999",JOBS["edge-499999"],dict(result,wire=encode(value)))

    def test_ordinary_work_and_display_charges_are_separate(self):
        for edit in ("work","debits","charges","controls"):
            rows = deepcopy(self.body)
            old = rows[1][edit]
            rows[1][edit] = "0"*64 if isinstance(old,str) else old+1
            with self.assertRaises(ValueError):
                reader.checks(rows)

    def test_changed_compiler_or_signature(self):
        for field in ("compiler","old_pin"):
            meta = deepcopy(self.rows[0])
            meta["private"]["pruned"][field] = "same"
            with self.assertRaises(ValueError):
                reader.header(meta,"check")
        with self.assertRaises(ValueError):
            reader.header(dict(self.rows[0],signature="0"*64),"check")

    def test_wrong_executable_role(self):
        meta = deepcopy(self.rows[0])
        meta["clients"]["pruned"] = meta["clients"]["reviewed"]
        with self.assertRaisesRegex(ValueError,"image role"):
            reader.header(meta,"check")

    def test_missing_census_or_duplicated_case(self):
        for change in ("census","order"):
            rows = deepcopy(self.body)
            if change=="census":
                rows[0]["census"]["totals"]["cases"] -= 1
            else:
                rows[2] = rows[1]
            with self.assertRaises(ValueError):
                reader.checks(rows)


class Recordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = reader.checks(reader.read(ARCHIVE,"check")[1:-1])
        cls.live = reader.read(ARCHIVE,"live")
        cls.cost = reader.read(ARCHIVE,"cost")

    def test_missing_replay_or_wrong_case(self):
        row = self.cost[1]
        _,spec = next(trial.schedule("cost"))
        ref = self.cases[spec["name"]]
        reader.sample(row,spec,ref)
        bad = dict(row["stages"])
        del bad["replay"]
        for edit in (dict(stages=bad),dict(response="0"*64),dict(batch=1),dict(group="trial"),
                     dict(process_ms=1e-9),dict(peak_kib=True)):
            with self.assertRaises(ValueError):
                reader.sample(dict(row,**edit),spec,ref)

    def test_missing_and_swapped_pairs(self):
        rows = self.cost[1:-1]
        for bad in (rows[:-1],[rows[1],rows[0],*rows[2:]]):
            with self.assertRaises(ValueError):
                reader.costs(bad,self.cost[-1]["seconds"],deepcopy(self.cases),"cost")

    def test_heap_snapshot_not_a_number(self):
        rows = deepcopy(self.live[1:-1])
        rows[0]["words"][2] = False
        with self.assertRaises(ValueError):
            reader.live(rows,self.live[-1]["seconds"],deepcopy(self.cases))

    def test_changed_archive_with_fresh_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            changed = (ARCHIVE/path.name).read_bytes().replace(b'"order":0',b'"order":1',1)
            path.write_bytes(changed)
            path.with_suffix(".sha256").write_text(run.digest(changed)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archive"):
                reader.read(path.parent,"cost")

    def test_all_cases_and_conditional_confirmation(self):
        data = reader.validate(ARCHIVE)
        self.assertFalse(data["strict_v1"])
        self.assertEqual("repeat" in data["seconds"],reader.retry(data["cases"]))
        self.assertEqual(len(list(trial.schedule("cost"))),720)
        self.assertEqual(len(list(trial.schedule("live"))),90)
        self.assertEqual(len(list(trial.schedule("repeat"))),216)
        for name,j,batch in oracle.jobs():
            case = data["cases"][name]
            self.assertEqual("cost" in case,bool(batch))
            self.assertEqual("live" in case,bool(batch))
            if batch:
                self.assertEqual([len(case["live"][n]) for n in trial.BUILDS[:3]],[3]*3)
            for mode in data["targets"]:
                self.assertEqual("replay.wall_ms" in case.get(mode,{}),
                                 bool(batch) and (mode=="cost" or name in oracle.TARGETS))


if __name__=="__main__":
    unittest.main()
