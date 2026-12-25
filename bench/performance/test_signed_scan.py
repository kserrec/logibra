"""Adversarial offline checks for the Step 41.1 attribution."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
import report
import signed_scan as trial
import signed_report as reader

PATH = HERE/"signed.jsonl"


class Catalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(PATH)
        cls.summary = reader.validate(PATH)
        cls.facts = {r["case"]:r for r in cls.rows if "boundaries" in r}
        cls.traces = {r["case"]:r for r in cls.rows if r.get("profile")==0}

    def test_full_grid_and_first_missing_row(self):
        self.assertEqual(set(self.summary),{f"people-{2**i}" for i in range(8)} |
                         {f"conflict-{2**i}" for i in range(9)} |
                         {"aliases","polarity","clash","absent","unnamed","empty-clash"})
        self.assertEqual({name:item["rows"] for name,item in self.summary.items()
                          if item["status"]=="partial-work"},
                         {"people-64":22,"people-128":6,"conflict-128":99,"conflict-256":50})
        self.assertEqual(self.facts["aliases"]["result"]["rows"],[["Alias","yes"],["Ada","yes"]])
        self.assertEqual(self.facts["absent"]["result"]["rows"],[["Ada","open"]])
        self.assertIs(self.facts["empty-clash"]["boundaries"]["consistent"],False)
        for name, item in self.facts.items():
            b = item["boundaries"]
            limits = dict(b["cuts"])
            for i, threshold in enumerate(b["thresholds"]):
                self.assertEqual([limits[threshold+d] for d in (-1,0,1)], [i-1,i,i])
            self.assertEqual(limits[8_000_001],len(item["result"]["rows"]))

    def test_forged_prefix_cost_conflict_or_coverage(self):
        history = trial.history()
        for key in ("reserve","threshold","cost","one_below","blocked","suffix","base"):
            item = deepcopy(self.facts["people-64"])
            b = item["boundaries"]
            if key=="reserve":
                b["reserve"] += 1
            elif key=="threshold":
                b["thresholds"][-1] -= 1
            elif key=="cost":
                b["costs"][3] += 1
            elif key=="one_below":
                b["cuts"][2][1] = 0
            elif key=="blocked":
                b["blocked"] = 1
            elif key=="suffix":
                item["result"]["unchecked"].pop(0)
            else:
                b["consistent"] = False
            with self.subTest(key=key),self.assertRaises(ValueError):
                reader.boundaries("people-64",item,history)

    def test_conflict_never_consults_either_polarity(self):
        for case, side in (("conflict-64","positive"),("clash","replay_negative")):
            profile = deepcopy(self.traces[case])
            scan = profile["scan"]
            self.assertEqual(scan["calls_work"][side],[0,0])
            scan["order"].append(side)
            scan["calls_work"][side][0] += 1
            with self.subTest(case=case),self.assertRaises(ValueError):
                reader.check_counts(self.facts[case],profile)

    def test_failed_attempt_polarity_order_and_replay_are_observable(self):
        item = self.facts["people-64"]
        for key, reason in (("interrupted","wrong interrupted prefix"),
                            ("swapped","changed check order"), ("replay","changed check order"),
                            ("charge","unaccounted work"), ("sharing","input or vocabulary sharing"),
                            ("export","export re-solved")):
            p = deepcopy(self.traces["people-64"])
            scan = p["scan"]
            order = scan["order"]
            if key=="interrupted":
                del order[-10:]
            elif key=="swapped":
                i,j = order.index("positive"),order.index("negative")
                order[i],order[j] = order[j],order[i]
            elif key=="replay":
                order[order.index("replay_base")] = "base"
            elif key=="charge":
                scan["calls_work"]["base"][1] -= 1
            elif key=="sharing":
                p["shared_inputs"] = 0
            else:
                p["export_scan"] = scan
            # Keep frequency totals credible even when the interrupted
            # attempt disappears or a search replaces a replay.
            for stage, counts in scan["calls_work"].items():
                counts[0] = order.count(stage)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,reason):
                reader.check_counts(item,p)

    def test_copies_and_time_are_distinct(self):
        item = self.facts["people-32"]
        p = deepcopy(self.traces["people-32"])
        for key, expected in (("owners",97*32),("fixed_slots",97*35),
                              ("requirement_slots",97*34),("vocabulary_cells",33*34)):
            counters = p["scan"]["copies"]
            self.assertEqual(counters[key],expected)
            counters[key] -= 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.check_counts(item,p)
            counters[key] += 1
        # Keep every charged unit unchanged but move the measured CPU.
        for stage,cost in p["solve"].items():
            cost["cpu_ms"] = {"total":100,"base":3,"replay_base":7,"positive":70}.get(stage,0)
        shares = reader.attribution([p]*3)["cpu_ms"]
        self.assertAlmostEqual(shares["base"],.10)
        self.assertAlmostEqual(shares["all_checks"],.80)
        self.assertAlmostEqual(shares["residual"],.20)
        p["solve"]["base"]["cpu_ms"] = 31
        with self.assertRaisesRegex(ValueError,"overlapping"):
            reader.check_costs(p)

    def test_launch_length_build_order_and_evidence(self):
        rows = [r for r in self.rows if r.get("case")=="people-64" and "pair" in r]
        self.assertEqual(len(rows),16)
        for length in (24,33,128,256):
            builds = [r["build"] for r in rows if r["length"]==length]
            self.assertIn(builds, (["original","reviewed","reviewed","original"],
                                   ["reviewed","original","original","reviewed"]))
        for key,value in (("length",33),("build","reviewed"),("pair",1),
                          ("wire_sha256","0"*64),("probe",rows[1]["probe"])):
            with self.subTest(key=key),self.assertRaises(ValueError):
                reader.samples(self.rows[0],self.facts["people-64"],[dict(rows[0],**{key:value})]+rows[1:])

    def test_incomplete_or_different_measurements(self):
        for rows in ([],self.rows[:1],self.rows[:-1],self.rows[:-2]+self.rows[-1:],
                     self.rows[:-1]+[dict(completed=True,seconds=100)],
                     self.rows[:-1]+[dict(self.rows[-1],timeout=True)]):
            with self.subTest(length=len(rows)),self.assertRaises(ValueError):
                reader.summarize(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"sample.jsonl"
            path.with_suffix(".sha256").write_bytes(PATH.with_suffix(".sha256").read_bytes())
            path.write_bytes(PATH.read_bytes().replace(b'"peak_kib":',b'"peak_kib": ',1))
            with self.assertRaisesRegex(ValueError,"changed recording"):
                reader.validate(path)


if __name__=="__main__":
    unittest.main()
