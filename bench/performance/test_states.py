"""Offline Step 43.3 controls. Never assert a timing outcome."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import states_report as reader
from states_report import trial,oracle,run
from states_trial import encode

ARCHIVE = HERE/"states"


class Events(unittest.TestCase):
    def test_charge_is_scoped_to_the_same_index(self):
        # Valid duplicate lookup at the root. Changing the vector,
        # changing the index or crossing into verification voids it.
        prefix = ["B -2","I56","T -2","W90","D80"]
        hit = ["T -2","W73","h10","D63"]
        _,stats = trial.events(prefix+hit,{})
        self.assertEqual(stats["search"]["tree_lookups"],1)
        self.assertEqual(stats["search"]["hits"],1)
        for tail in (["T -1",*hit[1:]],["V -2",*hit],["T -3","W77","I112","e0","N66",*hit],
                     [*hit[:-1],"D62"],[*hit[:2],"h11","D62"]):
            with self.assertRaises(ValueError):
                trial.events(prefix+tail,{})

    def test_lookup_and_expansion_are_distinct(self):
        lines = ["B -2","I56","Q1","A -2","T -2","W90","D80","T -2","W73","D63"]
        _,stats = trial.events(lines,{})
        self.assertEqual(stats["search"]["expanded"],1)
        self.assertEqual(stats["search"]["lookups"],2)
        for extra in (["Q1","A -2"],["T -1","W50","D40"],["T -2","W50","N40"]):
            with self.assertRaises(ValueError):
                trial.events(lines+extra,{})


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = reader.read(ARCHIVE,"check")
        cls.cost = reader.read(ARCHIVE,"cost")
        cls.cases = {r["name"]:r for r in cls.check if "name" in r}
        cls.old,cls.refs = trial.prior.history()
        cls.jobs = dict(trial.questions())

    def test_all_recordings(self):
        result = reader.validate(ARCHIVE)
        self.assertEqual(len(result["cases"]),58)
        self.assertEqual(result["limits"],18)
        self.assertEqual(result["cases"]["tight-width-6"]["peak_pending"],158)
        self.assertEqual(result["cases"]["disjoint-2-6"]["peak_pending"],65)
        a = result["cases"]["tight-width-6"]["modes"]
        self.assertEqual(a["memo"]["search"]["expanded"],244)
        self.assertEqual(a["memo"]["search"]["present"],15373)
        self.assertEqual(a["memo"]["search"]["repriced"],86)
        self.assertEqual(a["memo"]["verify"]["states"],244)
        for side in ("verify","search"):
            self.assertGreater(a["memo"][side]["hits"],0)
            self.assertGreater(a["collide"][side]["collisions"],a["memo"][side]["collisions"])
            self.assertEqual(a["bypass"][side]["tree_lookups"],15616)
        stop = result["cases"]["tight-width-8"]
        self.assertEqual(stop["status"],"resource_limit")
        self.assertEqual(stop["modes"]["memo"]["search"]["unfinished"],1)
        self.assertEqual(stop["modes"]["memo"]["verify"],{})
        self.assertNotIn("verify.wall_ms",stop["costs"])

    def test_gate_and_fallback(self):
        for name in ("tight-width-3","parity","repeat-128","disjoint-3-3","width-12"):
            row = self.cases[name]["modes"]
            self.assertEqual(row["memo"],row["bypass"])
        for name in ("tight-width-4","disjoint-3-4"):
            self.assertGreater(self.cases[name]["modes"]["memo"]["search"]["hits"],0)

    def test_disjoint_model_identity(self):
        for name in ("disjoint-2-3","disjoint-3-6"):
            row = self.cases[name]
            for edit in ("size","order","classes","goal"):
                wire = json.loads(row["result"]["wire"])
                people = wire["evidence"][1]["answer"][1]["positive"][1]
                if edit=="size":
                    people[0]["size"] -= 1
                elif edit=="order":
                    people.reverse()
                elif edit=="classes":
                    people[0]["classes"] = people[1]["classes"]
                else:
                    wire["request"][1]["goal"][1]["value"] += 1
                with self.assertRaises(ValueError):
                    reader.disjoint(self.jobs[name],dict(row["result"],wire=encode(wire)))

    def test_independent_closure_rejects_holes(self):
        name = "tight-width-4"
        for i in (0,1,23,45):
            record = json.loads(self.old[name]["wire"])
            states = record["evidence"][1]["answer"][1]["positive"][1][0]
            del states[i]
            with self.assertRaises(ValueError):
                oracle.certificate(self.jobs[name],"yes",encode(record))

    def test_reject_changed_frontier_and_costs(self):
        for k,v in (("states",243),("expanded",245),("lookups",1),("frontier",157),
                    ("hits",True),("repriced",9999),("cache_bytes",reader.MAX_BYTES+1)):
            row = deepcopy(self.cases["tight-width-6"])
            row["modes"]["memo"]["search"][k] = v
            with self.assertRaises(ValueError):
                reader.trace(row)
        row = deepcopy(self.cases["tight-width-6"])
        row["modes"]["memo"]["verify"]["new"] = 1
        with self.assertRaises(ValueError):
            reader.trace(row)

    def test_explicit_allowances(self):
        targets = self.cases["tight-width-6"]["targets"]
        stops = {row["budget"]:row for row in self.check if "budget" in row}
        self.assertEqual(sorted(stops),trial.boundaries(targets))
        for key,(start,end) in targets.items():
            phase = key.split("-")[0]
            for amount in (start-1,start,start+1,end-1,end,end+1):
                stats = stops[amount]["modes"]["memo"][phase]
                self.assertEqual(stats.get("unfinished",0),int(start<=amount<end))
                self.assertEqual(stops[amount]["result"]["status"],"resource_limit")

    def test_roles_and_pins(self):
        for field in ("clients","builds","private","strict","sources"):
            meta = deepcopy(self.check[0])
            if field=="clients":
                meta[field]["memo"] = meta[field]["collide"]
            elif field=="builds":
                meta[field]["seen"]["instrumented"] = False
            elif field=="private":
                meta[field]["memo"]["old_pin"] = "accepted"
            else:
                meta[field].popitem()
            with self.assertRaises(ValueError):
                reader.header(meta,"check")

    def test_schedule_and_bad_samples(self):
        plan = list(trial.schedule())
        self.assertEqual(len(plan),720)
        for group,pair in trial.GROUPS.items():
            seq = [s["build"] for _,s in plan if s["group"]==group and s["name"]=="tight-width-6"]
            self.assertEqual(seq,[n for order in (0,1) for i in range(9)
                                  for n in (pair[::-1] if (order+i)%2 else pair)])
        _,spec = plan[0]
        row = self.cost[1]
        for k,v in (("order",False),("group","trial"),("build","seen"),("process_ms",0.0001),
                    ("live",True),("peak",1),("input",""),("response",""),("stages",{})):
            with self.assertRaises(ValueError):
                reader.sample(dict(row,**{k:v}),spec,self.refs[spec["name"]])

    def test_repeat_preserves_cases_and_order(self):
        rows = reader.read(ARCHIVE,"repeat")
        self.assertEqual(len(rows),362)
        sizes = {"tight-width-4":128,"tight-width-5":64,"tight-width-6":24,
                 "repeat-128":16,"disjoint-3-4":256}
        self.assertEqual(list(reader.repeat.schedule()),[
            (j,dict(s,batch=sizes[s["name"]])) for j,s in trial.schedule() if s["name"] in sizes])
        header = deepcopy(rows[0])
        header["supplement"].popitem()
        with self.assertRaises(ValueError):
            reader.header(header,"repeat")

    def test_incomplete_and_resigned_archive(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"check.jsonl"
            for rows in (self.check[:-1],[*self.check[:2],*self.check[3:]]):
                raw = "".join(encode(x)+"\n" for x in rows).encode()
                path.write_bytes(raw)
                path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
                with self.assertRaises(ValueError):
                    reader.read(path.parent,"check")


if __name__=="__main__":
    unittest.main()
