"""Step 43.7. Offline regression checks with no timing gates."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pairs_report as reader
from pairs_report import ARCHIVE,trial,oracle,encode,run


class Searches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")[1:-1]
        cls.summary = reader.checks(cls.rows)
        n = len(list(trial.cases.boards()))
        cls.boards = {r["name"]:r for r in cls.rows[1:n+1]}
        cls.jobs = {r["name"]:r for r in cls.rows[n+1:]}

    def test_exact_hits_and_occurrence_order(self):
        for key,want in (("alias","+S+Z"),("wild","+S−(R−Zoo)"),("role","+(R+Z)+S"),
                         ("obverse","+(−Z)+A"),("twice","+(R+Z+M)+S"),("second","+(R+M+Z)+S")):
            result = self.boards[key]["result"]
            self.assertEqual(result["lines"][result["hit"]],[want,"DON",[1,0]])
        first,second = (self.boards[k]["result"]["lines"] for k in ("twice","second"))
        self.assertEqual(first,second[:-1])
        self.assertEqual(len(second),4)
        self.assertIsNone(self.boards["different"]["result"]["hit"])

    def test_sign_parity_and_both_directions(self):
        for name,row in self.boards.items():
            if not name.startswith("signed-"):
                continue
            sign,which = name[-3:-1],int(name[-1])
            r = row["result"]
            if sign[0]!=sign[1]:
                self.assertIsNone(r["hit"])
                self.assertEqual(oracle.profile(row["trace"])["no_key"],1)
            else:
                self.assertEqual(r["lines"][2][2],[1-which,which])

    def test_preparation_limits_do_not_hide_a_donation(self):
        for name in ("index-399","index-400","large","long"):
            row = self.boards[name]
            result = row["result"]
            self.assertEqual(result["lines"][result["hit"]][1],"DON")
            self.assertEqual(oracle.profile(row["trace"])["stream"],int(name!="index-399"))

    def test_first_hit_and_duplicate_keep_original_index(self):
        self.assertEqual(self.boards["setup"]["result"]["hit"],0)
        self.assertEqual(self.boards["duplicate"]["result"]["lines"][2][2],[1,0])
        self.assertEqual(oracle.profile(self.boards["duplicate"]["trace"])["duplicate"],1)

    def test_add_and_dedup_are_separate(self):
        for i,(don,add) in enumerate(((0,0),(2,0),(0,1),(2,1))):
            r = self.boards[f"rules-{i}"]
            v = oracle.profile(r["trace"])
            self.assertEqual((v["don"],v["add"],v["add_outputs"],v["duplicate"]),(don,add,2*add,add))
            if add:
                self.assertEqual(r["result"]["lines"][2],["−S+(+A+B)","Add",[1,0]])

    def test_passives_and_simplification(self):
        self.assertEqual(self.boards["pass"]["result"]["lines"][1],["−Cat+(Sees₂₁−Dog)","Pass",[0]])
        self.assertIsNone(self.boards["blocked-pass"]["result"]["hit"])
        self.assertEqual(self.boards["simp"]["result"]["lines"][1:],
                         [["−S+B","Simp",[0]],["−S+A","Simp",[0]]])

    def test_work_line_and_size_boundaries(self):
        exact = self.boards["recovery"]["result"]
        self.assertEqual(exact["spent"],2+2+4+4+2)
        for n in (1,3,4,7,8,11,12,13):
            self.assertEqual(self.boards[f"work-{n}"]["result"],dict(status="work_limit",spent=n))
        for name in ("work-14","work-15","line-3","line-4"):
            self.assertEqual(self.boards[name]["result"],exact)
        self.assertIsNone(self.boards["line-2"]["result"]["hit"])
        self.assertEqual([self.boards[f"size-{n}"]["result"]["hit"] for n in (3,4,5)],[None,2,2])

    def test_ordered_stream_changes_even_with_equal_totals(self):
        stats = self.boards["both"]["trace"]["before"]
        def pack(data,summary):
            raw = encode(summary).encode()
            return data+raw+struct.pack(">I",len(raw))
        a = pack(b"abcd",stats)
        for other in (pack(b"abdc",stats),pack(b"abc",stats),a[:-2]):
            with self.assertRaises(ValueError):
                oracle.compare([a,other])
        with self.assertRaisesRegex(ValueError,"verification stream"):
            wrong = pack(b"aabbcc",stats)
            oracle.compare([wrong,wrong],3)

    def test_corrupted_counts_or_probe_calibration(self):
        for key in ("work","debits","hits","pairs","duplicate","stored","add_outputs","don","push"):
            changed = deepcopy(self.boards["both"]["trace"])
            changed["after"]["passes"][0][key] += 1
            with self.assertRaises(ValueError):
                oracle.inspect(changed)
        bad = deepcopy(self.boards["both"]["trace"])
        bad["before"]["blank"] = 0
        with self.assertRaises(ValueError):
            oracle.inspect(bad)

    def test_stops_and_unknowns_are_separate(self):
        stop = self.summary["distributed"]
        self.assertEqual((stop["status"],stop["stops"],stop["work"]),("resource_limit",1,8000000))
        self.assertNotIn("bytes",stop)
        for n in (0,2,4,8):
            c = self.summary[f"abstain-{n}"]
            self.assertEqual((c["status"],c["calls"],c["stops"]),("unknown",4,0))
            self.assertIn("bytes",c)
        self.assertEqual(self.summary["contradicted"]["status"],"contradicted")

    def test_changed_parents_and_external_request(self):
        for name,j,want,_ in trial.cases.jobs():
            if name not in ("indirect","passive","wild","contradicted"):
                continue
            row = self.jobs[name]
            original = row["result"]
            with self.assertRaises(ValueError):
                oracle.answer(name,dict(j,premises=[]),want,original,row["trace"])
            for change in ([-1],[999]):
                value = json.loads(original["wire"])
                value["evidence"][1]["proof"][0]["lines"][-1]["parents"] = change
                with self.assertRaises(ValueError):
                    oracle.answer(name,j,want,dict(original,wire=encode(value)),row["trace"])

    def test_proof_mutations_preserve_the_request(self):
        for job in self.jobs.values():
            wire = job["result"].get("wire")
            if not wire:
                continue
            for bad in oracle.damage(wire):
                self.assertEqual(json.loads(bad)["request"],json.loads(wire)["request"])
                self.assertNotEqual(json.loads(bad)["evidence"],json.loads(wire)["evidence"])

    def test_changed_event_digest_and_proof_controls(self):
        for key in ("controls","trace"):
            changed = deepcopy(self.rows)
            row = next(r for r in changed if r.get("name")=="substitution-0")
            if key=="controls":
                row[key] = "0"*64
            else:
                row["trace"]["stream"] = "0"*64
            with self.assertRaises(ValueError):
                reader.checks(changed)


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
            changed[key]["pruned"] = changed[key]["reviewed"]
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
            if spec["name"] not in ("distributed","abstain-0") or spec["i"]!=0:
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

    def test_coverage_and_primary_metrics(self):
        result = reader.validate(ARCHIVE)
        self.assertFalse(result["strict_v1"])
        self.assertEqual(result["boards"],47)
        self.assertEqual(len(result["cases"]),42)
        self.assertEqual(len(list(trial.schedule("live"))),216)
        self.assertEqual(len(list(trial.schedule("cost"))),1728)
        self.assertEqual(len(list(trial.schedule("repeat"))),216)
        self.assertEqual("repeat" in result["targets"],reader.retry(result["cases"]))
        for name,j,_,batch in trial.cases.jobs():
            case = result["cases"][name]
            self.assertEqual("cost" in case,bool(batch))
            self.assertEqual("live" in case,bool(batch))
            if batch:
                self.assertEqual("check.wall_ms" in case["cost"],"bytes" in case)
        for mode,targets in result["targets"].items():
            self.assertEqual(sum(len(v) for v in targets.values()),14)
            self.assertEqual(set(targets),set(trial.cases.TARGETS))


if __name__=="__main__":
    unittest.main()
