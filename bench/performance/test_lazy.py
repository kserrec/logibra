"""Offline controls for Step 43.2. No assertions about experimental speed."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lazy_report as reader
from lazy_report import trial,run,encode,digest

ARCHIVE = HERE/"lazy"


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = reader.read(ARCHIVE,"check")
        cls.cost = reader.read(ARCHIVE,"cost")
        cls.answers,cls.history = trial.history()

    def test_archive(self):
        result = reader.validate(ARCHIVE)
        self.assertEqual(len(result["cases"]),50)
        self.assertEqual(result["budgets"],{"open":10,"resource_limit":41})
        self.assertEqual(len(result["finite"]),4)
        self.assertEqual(result["singletons"],256)
        self.assertEqual(result["complement_matches"],54)
        self.assertEqual(result["capacity"]["work"],47094905)
        self.assertLess(result["capacity"]["verify_work"],trial.builds.PUBLIC)
        self.assertNotIn("decision",result["capacity"]["costs"]["ask.wall_ms"])
        for n,v in [(12,8192),(13,16384)]:
            case = result["cases"][f"width-{n}"]
            self.assertEqual(case["events"]["completed"],v)
            self.assertEqual(case["search"]["S"],2)
            self.assertEqual(case["verify"],{})
        for n,v in [(14,22886),(15,11469)]:
            case = result["cases"][f"width-{n}"]
            self.assertEqual(case["search"]["V"],v)
            self.assertEqual(case["search"]["C"],v-1)
            self.assertIsNone(case["verify"])
            self.assertNotIn("check.wall_ms",case["costs"])
        self.assertEqual(result["cases"]["width-16"]["search"],{"M":1})

    def test_schedule(self):
        grid = list(trial.schedule())
        self.assertEqual(len(grid),828)
        for name in [*trial.BATCH,"capacity"]:
            groups = ["capacity"] if name=="capacity" else ["control","trial"]
            for group in groups:
                order = [s["build"] for j,s in grid if s["name"]==name and s["group"]==group]
                pair = trial.GROUPS[group]
                self.assertEqual(order,[b for o in range(2) for i in range(9)
                                        for b in (pair[::-1] if (i+o)%2 else pair)])

    def test_supplement_changes_only_batches(self):
        repeated = reader.read(ARCHIVE,"repeat")
        self.assertEqual(len(repeated),362)
        batches = {"width-12":24,"width-13":12,"width-14":8,"tight-width-6":6,"tight-width-8":8}
        before = [(j,dict(s,batch=batches[s["name"]])) for j,s in trial.schedule() if s["name"] in batches]
        self.assertEqual(list(reader.repeat.schedule()),before)
        header = deepcopy(repeated[0])
        header["supplement"].popitem()
        with self.assertRaises(ValueError):
            reader.header(header,"repeat")
        with self.assertRaises(ValueError):
            reader.sample(dict(repeated[1],batch=4),before[0][1],self.history["width-12"])

    def test_thresholds(self):
        for n,first,step in [(12,2275647,104),(13,4883152,112)]:
            rows = {r["budget"]:r for r in self.check if "budget" in r and r["name"]==f"width-{n}"}
            self.assertEqual(rows[first]["search"]["H"],1)
            self.assertEqual(rows[first-1]["search"]["D"],1)
            self.assertEqual(rows[first-step]["search"]["C"],2**(n+1))
            self.assertEqual(rows[first-step-1]["search"]["C"],2**(n+1)-1)
            full = self.answers[f"width-{n}"]["work"]
            self.assertNotEqual(rows[full-1]["response"],rows[full]["response"])
            self.assertEqual(rows[full]["response"],rows[full+1]["response"])

    def test_pattern_polarity_source_and_mask(self):
        body = dict(trial.signed())[13]
        row = next(r for r in self.check if r.get("pattern")==13)
        for change in ("source","request","wrong","reverse","duplicate"):
            value = deepcopy(row["result"])
            obj = json.loads(value["wire"])
            c = obj["evidence"][1]
            answer = c["answer"][1]
            if change=="source":
                c["goal"]["span"]["end_pos"]["line"] = 2
            elif change=="request":
                obj["request"][-1]["goal"][-1]["value"] = 2
            elif change=="wrong":
                answer["negative"][1][0]["classes"].pop()
            elif change=="duplicate":
                answer["negative"][1]*=2
            else:
                answer["positive"],answer["negative"] = answer["negative"],answer["positive"]
            value["wire"] = encode(obj)
            with self.assertRaises(ValueError):
                reader.pattern(dict(row,result=value,response=digest(value)),13,body)

    def test_fallback_and_prefix(self):
        signed = dict(trial.signed())
        for i in (0,15,16,255,256):
            row = next(r for r in self.check if r.get("pattern")==i)
            for k in ("P","H","D","F","C"):
                search = dict(row["search"])
                search[k] = search.get(k,0)+1
                with self.assertRaises(ValueError):
                    reader.pattern(dict(row,search=search),i,signed[i])

    def test_checker_counts_stay_separate(self):
        for name in ("tight-width-6","width-13","width-15","tight-width-8"):
            row = next(r for r in self.check if r.get("name")==name)
            for k in ("search","verify"):
                with self.assertRaises(ValueError):
                    reader.original(dict(row,**{k:dict(P=1)}),name,self.answers[name],self.history[name])

    def test_profile_and_short_budget(self):
        for key,value in (("outside",""),("work",1),("short",""),("status","no")):
            profiles = deepcopy(self.check[-3]["profiles"])
            profiles[2][key] = value
            with self.assertRaises(ValueError):
                reader.profiles(profiles)
        n,j = next(trial.limits(self.history))
        row = next(r for r in self.check if "budget" in r)
        with self.assertRaises(ValueError):
            reader.boundary(dict(row,response=digest(self.answers[n])),n,j,self.answers)

    def test_changed_stamp_control_or_binary(self):
        for field in ("private","clients","builds","strict","extra","sources"):
            data = deepcopy(self.check[0])
            if field=="private":
                data[field]["lazy"]["old_pin"] = "accepted"
            elif field=="clients":
                data[field]["seen"] = data[field]["lazy"]
            elif field=="builds":
                data[field]["wide"]["instrumented"] = True
            elif field=="extra":
                data[field]["original"] = data["clients"]["original"]
            else:
                data[field].popitem()
            with self.assertRaises(ValueError):
                reader.header(data,"check")

    def test_invalid_timing_or_result(self):
        _,spec = next(trial.schedule())
        row = self.cost[1]
        ref = self.history[spec["name"]]
        for key,v in (("build","seen"),("order",True),("input",""),("response",""),("peak",1),
                      ("live",True),("process_ms",0.0001),("batch",1),("group","trial"),
                      ("stages",{"ask":row["stages"]["ask"]})):
            with self.assertRaises(ValueError):
                reader.sample(dict(row,**{key:v}),spec,ref)
        for field in ("allocated","cpu_ms","wall_ms","minor_gc"):
            sample = deepcopy(row)
            sample["stages"]["ask"][field] = -1
            with self.assertRaises(ValueError):
                reader.sample(sample,spec,ref)

    def test_incomplete_or_rewritten_recording(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"cost.jsonl"
            for changed in (self.cost[:-1],[*self.cost[:4],*self.cost[5:]]):
                raw = "".join(encode(row)+"\n" for row in changed).encode()
                path.write_bytes(raw)
                path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
                with self.assertRaises(ValueError):
                    reader.read(path.parent,"cost")


if __name__=="__main__":
    unittest.main()
