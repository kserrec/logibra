"""Step 43.9 offline replay, charge and archive checks."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import flags_report as reader
from flags_report import ARCHIVE,trial,oracle,encode,run

cases = trial.cases


class Proofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")[1:-1]
        cls.summary = reader.checks(cls.rows)
        cls.jobs = {r["name"]:r for r in cls.rows[1:]}
        cls.spec = {n:(j,want) for n,j,want,_ in cases.jobs()}

    def report_for(self,name):
        return json.loads(self.jobs[name]["result"]["wire"])["evidence"][1]

    def test_each_duplicate_is_a_different_occurrence(self):
        for count in (1,2,4,8):
            name = f"copies-{count}"
            c = self.summary[name]
            self.assertEqual(c["available"],2*count**3)
            self.assertEqual(c["proofs"],min(256,c["available"]))
            d = self.report_for(name)
            for p in [d["validity"][1],*d["alternatives"]]:
                self.assertEqual(len(p["flags"]),4)
                self.assertEqual([f for f in p["flags"] if f==["Conclusion"]],[["Conclusion"]])
                chosen = [i for tag,i in p["flags"][:-1] if tag=="Premise"]
                self.assertEqual({i%3 for i in chosen},{0,1,2})
                missing = sorted(set(range(1,count*3+1))-set(chosen))
                self.assertEqual(p["defects"],[["Missing",missing],["Unbalanced_terms"]] if missing else [])

    def test_unknown_unused_and_later_first_use(self):
        use = lambda n:self.report_for(n)["usage"]
        self.assertEqual(use("first")[2][1],["Unknown"])
        self.assertEqual(use("prefix-4")[2][1],["Used_in",2])
        self.assertEqual(use("unused")[2][1],["Unused"])
        self.assertEqual(use("unknown-goal")[-1],[["Conclusion"],["Unknown"]])
        self.assertEqual(use("unused-goal")[-1],[["Conclusion"],["Unused"]])
        self.assertEqual(self.report_for("later-2")["relevance"],["Relevant",2])
        self.assertEqual(self.report_for("later-2")["coverage"],["Partial"])
        self.assertEqual(self.report_for("later-3")["coverage"],["Complete"])

    def test_coverage_needs_the_extra_proof(self):
        for a,b in (("prefix-3","prefix-4"),("prefix-4","prefix-5"),("copies-8","limit-1024")):
            x,y = self.report_for(a),self.report_for(b)
            self.assertEqual(x["validity"],y["validity"])
            self.assertEqual(x["alternatives"],y["alternatives"][:len(x["alternatives"])])
            self.assertEqual(self.summary[a]["omitted"],x["coverage"]==["Partial"])
            self.assertEqual(y["coverage"],["Complete"])
        for name in ("limit-0","limit-1025","too-many","work-stop"):
            self.assertNotIn("bytes",self.summary[name])
        self.assertEqual(self.summary["work-stop"]["work"],8000000)
        self.assertEqual(self.summary["limit-0"]["work"],0)

    def test_long_proof_and_conclusion_slot(self):
        p = self.report_for("long")["validity"][1]
        self.assertEqual(len(p["tips"]),65)
        self.assertEqual(p["flags"],[["Premise",i] for i in range(1,65)]+[["Conclusion"]])
        self.assertEqual(p["defects"],[])
        self.assertEqual(self.report_for("tautology")["validity"][1]["defects"],
                         [["Verum_ad"],["Same_origin"],["Too_few_premises"]])

    def test_opposite_facts_cannot_cross_witnesses(self):
        self.assertEqual(list(cases.enumerate_paths(self.spec["separate"][0])),[])
        self.assertEqual(self.report_for("separate")["validity"],
                         ["Countermodel",[["M","S"],["M","P"]]])
        self.assertEqual(self.report_for("separate")["usage"],[])

    def test_repeated_roots_and_defect_order(self):
        d = self.report_for("same")
        for p in [d["validity"][1],*d["alternatives"]]:
            self.assertEqual(p["defects"][1:],[["Petition",[1,2]],["Unbalanced_terms"]])
            self.assertEqual(p["defects"][0][0],"Missing")
        self.assertEqual(self.report_for("explosion")["validity"][1]["defects"][0],["Explosion"])

    def test_direct_checker_rejects_swapped_arms_and_omissions(self):
        for name in ("first","copies-2","units","later-2","separate"):
            j,want = self.spec[name]
            row = self.jobs[name]
            wire = row["result"]["wire"]
            for bad in oracle.damage(wire):
                self.assertEqual(json.loads(bad)["request"],json.loads(wire)["request"])
                # Bypass historical byte comparisons to exercise the path oracle itself.
                with self.assertRaises(ValueError):
                    oracle.answer("edited-"+name,j,want,dict(row["result"],wire=bad),row["trace"])

    def test_external_request_and_limit_binding(self):
        row = self.jobs["diamond"]
        j,want = self.spec["diamond"]
        for change in (dict(n=1),dict(goal="−A+C"),dict(premises=list(reversed(j["premises"])))):
            with self.assertRaises(ValueError):
                oracle.answer("diamond",dict(j,**change),want,row["result"],row["trace"])

    def test_adjacent_individual_proof_limits(self):
        name = "copies-8"
        row,c = self.jobs[name],self.summary[name]
        self.assertEqual(c["path"]+c["classify"],196864)
        self.assertEqual(c["opposed"],2560)
        self.assertEqual(c["work"],391219)
        data = oracle.controls(self.spec[name][0],row["result"]["wire"])
        for delta in (-1,1):
            controls = deepcopy(row["controls"])
            controls["proof_work"][-1] += delta
            with self.assertRaises(ValueError):
                oracle.budgets(controls,data,c,row["trace"])

    def test_ordered_debits_and_stage_boundaries(self):
        def pack(*xs):
            return struct.pack(">"+"i"*len(xs),*xs)
        first = pack(1,0,20,8000000,0,11,7999980,-1)
        other = pack(1,0,11,8000000,0,20,7999989,-1)
        self.assertEqual(oracle.compare([first]*2,1)["work"],31)
        for bad in ([first,other],[first+other]*2,[first[:-4]]*2,
                    [pack(1,-2)]*2,[pack(0,20,7999999)]*2):
            with self.assertRaises(ValueError):
                oracle.compare(bad,2 if bad[0]==first+other else 1)

    def test_event_digest_substitution(self):
        rows = deepcopy(self.rows)
        rows[1]["trace"]["stream"] = "0"*64
        with self.assertRaisesRegex(ValueError,"deterministic"):
            reader.checks(rows)


class Recordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = reader.checks(reader.read(ARCHIVE,"check")[1:-1])
        cls.cost = reader.read(ARCHIVE,"cost")

    def test_wrong_signature_or_image_role(self):
        meta = self.cost[0]
        with self.assertRaises(ValueError):
            reader.header(dict(meta,signature="0"*64),"cost")
        for key in ("clients","tools"):
            changed = deepcopy(meta)
            changed[key]["compact"] = changed[key]["reviewed"]
            with self.assertRaises(ValueError):
                reader.header(changed,"cost")

    def test_archive_change_even_with_new_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            raw = (ARCHIVE/path.name).read_bytes().replace(b'"order":0',b'"order":1',1)
            path.write_bytes(raw)
            path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archive"):
                reader.read(path.parent,"cost")

    def test_unpaired_reordered_and_stale_measurements(self):
        rows = self.cost[1:-1]
        for bad in (rows[:-1],[rows[1],rows[0],*rows[2:]],
                    [dict(rows[0],response="0"*64),*rows[1:]]):
            with self.assertRaises(ValueError):
                reader.costs(bad,self.cost[-1]["seconds"],deepcopy(self.cases),"cost")

    def test_missing_replay_or_invented_stage(self):
        for (_,spec),row in zip(trial.schedule("cost"),self.cost[1:-1],strict=True):
            if spec["name"] not in ("labels","copies-1") or spec["i"]!=0:
                continue
            stages = dict(row["stages"])
            if "replay" in stages:
                del stages["replay"]
            else:
                stages["replay"] = stages["ask"]
            with self.assertRaises(ValueError):
                reader.sample(dict(row,stages=stages),spec,self.cases[spec["name"]])

    def test_retention_is_a_separate_measurement(self):
        rows = reader.read(ARCHIVE,"live")
        rows[1]["words"][1] = True
        with self.assertRaises(ValueError):
            reader.live(rows[1:-1],rows[-1]["seconds"],deepcopy(self.cases))

    def test_split_checks_stages_and_charges(self):
        records = reader.read(ARCHIVE,"split")
        for field in ("path","classify","replay","blank"):
            rows = deepcopy(records[1:-1])
            rows[0]["spans"][field]["work"] += 1
            with self.assertRaises(ValueError):
                reader.split(rows,records[-1]["seconds"],deepcopy(self.cases))

    def test_private_sources_have_real_line_breaks(self):
        source = (HERE.parent.parent/"lib/tfl/relevance.ml").read_text()
        for text in (source,trial.builds.compact(source)):
            value = trial.builds.observe(text)
            self.assertNotIn(r"\n",value)
            self.assertIn("profile_checks ctx proofs;\n",value)
            self.assertIn("\n(* Least interpretation",value)
            self.assertEqual(value.count("let validate_path b ctx p ="),1)
        self.assertNotIn("Flags.",trial.builds.compact(source))

    def test_coverage_and_primary_metrics(self):
        result = reader.validate(ARCHIVE)
        self.assertFalse(result["strict_v1"])
        self.assertEqual(len(result["cases"]),31)
        for mode,n in (("cost",648),("repeat",144),("split",24),("live",81)):
            self.assertEqual(len(list(trial.schedule(mode))),n)
        self.assertEqual("repeat" in result["targets"],reader.retry(result["cases"]))
        for name,_,_,batch in cases.jobs():
            case = result["cases"][name]
            self.assertEqual("cost" in case,bool(batch))
            self.assertEqual("live" in case,bool(batch))
            self.assertEqual("split" in case,name in cases.GRID)
            if batch:
                self.assertEqual("check.wall_ms" in case["cost"],"bytes" in case)
        for targets in result["targets"].values():
            self.assertEqual(sum(len(v) for v in targets.values()),12)
            self.assertEqual(set(targets),set(cases.TARGETS))


if __name__=="__main__":
    unittest.main()
