"""Step 43.8. Offline checks for expansion, replay and measurements."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import transitions_report as reader
from transitions_report import ARCHIVE,trial,oracle,encode,run

cases = trial.cases


class Expansions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")[1:-1]
        cls.summary = reader.checks(cls.rows)
        cls.direct = cls.rows[1:1+len(cases.questions())]
        cls.jobs = {r["name"]:r for r in cls.rows if "name" in r}

    def test_complete_ordered_trees(self):
        self.assertEqual(sum(len(ts) for *_,ts in cases.matrices()),377)
        self.assertEqual(len(self.direct),324)
        self.assertEqual(len({r["input"] for r in self.direct}),324)
        self.assertEqual(sum(len(r["trees"]["roots"]) for r in self.direct),1116)
        self.assertEqual(Counter(r["result"]["status"] for r in self.direct),
                         {"yes":50,"no":40,"open":234})

    def test_matrix_detects_wrong_mask_shape_and_families(self):
        c = ("+1","+","+1")
        i = next(i for i,(_,p,q,*_) in enumerate(cases.questions()) if p==q==c)
        row = self.direct[i]
        self.assertEqual(row["trees"]["layers"],[[[0],[0,3]]]*2)
        for tree in ([[False]],[[True],[]],[[1]]):
            bad = deepcopy(row["trees"])
            bad["roots"][-1] = [3,tree]
            with self.assertRaises(ValueError):
                cases.check_small(cases.questions()[i],row["result"],bad)
        bad = deepcopy(row["trees"])
        bad["layers"].pop()
        with self.assertRaises(ValueError):
            cases.check_small(cases.questions()[i],row["result"],bad)

    def test_equal_masks_allow_further_growth(self):
        for n in (3,65):
            name = f"residual-{n}"
            c = self.summary[name]
            self.assertGreater(c["before"]["same_masks"],0)
            record = json.loads(self.jobs[name]["result"]["wire"])
            tree = record["evidence"][1]["answer"][1]["base"]
            self.assertEqual(tree[1][0],["Members",[["Edge",True]]*n])
        event = self.summary["residual-65"]["after"]
        self.assertGreater(event["built"],128)
        self.assertGreater(event["collisions"],0)

    def test_map_and_tree_operations_survive_cache_hits(self):
        for name in cases.TARGETS:
            c = self.summary[name]
            a,b = c["before"],c["after"]
            self.assertGreater(c["hits"],0)
            self.assertEqual(c["hits"]+b["built"],a["built"])
            for k in (*oracle.EVENTS,"cons_bytes","members_bytes"):
                self.assertEqual(a[k],b[k])
            self.assertEqual(b["cons_bytes"],24*b["steps"])
            self.assertEqual(b["members_bytes"],16*b["vectors"])
        c = self.summary["general-32"]
        self.assertEqual((c["after"]["steps"],c["after"]["work"]),(1141,50264))

    def test_open_and_closed_branches(self):
        for name,want in (("exact","yes"),("exception","yes"),("shared","yes"),
                          ("conflict","conflict"),("negated","no"),("open","open")):
            self.assertEqual(self.summary[name]["status"],want)
            self.assertEqual(self.summary[name]["passes"],1 if want=="open" else 4)

    def test_wrong_roles_and_bit_limit_are_not_decisions(self):
        self.assertEqual(self.summary["width-61"]["status"],"yes")
        self.assertEqual(self.summary["reverse"]["status"],"yes")
        for name,want in (("wrong-role","outside_fragment"),("general-mix","outside_fragment"),
                          ("width-62","resource_limit")):
            self.assertEqual(self.summary[name]["status"],want)
            self.assertNotIn("bytes",self.summary[name])
            self.assertEqual(self.jobs[name]["trace"]["length"],0)

    def test_one_count_per_distinct_damage(self):
        for row in self.jobs.values():
            wire = row["result"].get("wire")
            if wire:
                original = json.loads(wire)
                bad = oracle.damage(wire)
                self.assertEqual(len(bad),len(set(bad)))
                for damaged in map(json.loads,bad):
                    self.assertEqual(original["request"],damaged["request"])
                    self.assertNotEqual(original["evidence"],damaged["evidence"])
        # Removing either identical layer gives the same record.
        bad = oracle.damage(self.jobs["general-1"]["result"]["wire"])
        layers = [json.loads(x)["evidence"][1]["answer"][1]["positive"][1]["layers"] for x in bad]
        self.assertEqual([v for v in layers if len(v)==1],[[[[0],[0,3]]]])
        self.assertEqual(sum(len(v)==3 for v in layers),1)

    def test_adjacent_budgets_and_different_requests(self):
        name = "exact"
        row = self.jobs[name]
        j = next(j for n,j,*_ in cases.jobs() if n==name)
        wire = row["result"]["wire"]
        data = oracle.controls(j,wire,self.summary[name])
        for k in ("ask","verify"):
            for index in (2,3,4):
                bad = deepcopy(row["controls"])
                bad[k][index] = "ok" if index==2 else "fail"
                with self.assertRaises(ValueError):
                    oracle.budgets(bad,data)
        with self.assertRaises(ValueError):
            oracle.answer(name,dict(j,premises=[]),"yes",row["result"],row["trace"])

    def test_replay_must_rebuild(self):
        row = self.jobs["negated"]
        j = next(j for n,j,*_ in cases.jobs() if n=="negated")
        for k in ("built","work","masks","levels","charges","transition_bytes","stable"):
            bad = deepcopy(row["trace"])
            bad["after"]["passes"][2][k] += 1
            with self.assertRaises(ValueError):
                oracle.answer("negated",j,"no",row["result"],bad)
        bad = deepcopy(row["trace"])
        for side in ("before","after"):
            bad[side]["passes"].pop()
        with self.assertRaises(ValueError):
            oracle.answer("negated",j,"no",row["result"],bad)

    def test_order_and_digest(self):
        def pack(data):
            raw = encode({"passes":[{},{}]}).encode()
            return data+raw+struct.pack(">I",len(raw))
        for a,b in [(b"xyxy",b"yxyx"),(b"xyyx",b"xyyx"),(b"x",b"x")]:
            with self.assertRaises(ValueError):
                oracle.compare([pack(a),pack(b)])
        rows = deepcopy(self.rows)
        next(r for r in rows if r.get("name")=="exact")["trace"]["stream"] = "0"*64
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
            changed[key]["memo"] = changed[key]["reviewed"]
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
            if spec["name"] not in ("general-mix","general-1") or spec["i"]!=0:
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

    def test_split_detects_changed_work_order_and_hidden_time(self):
        rows = reader.read(ARCHIVE,"split")
        for change in ({"work":1},{"passes":[]},{"process_ms":0.001}):
            with self.assertRaises(ValueError):
                reader.split([dict(rows[1],**change),*rows[2:-1]],rows[-1]["seconds"],deepcopy(self.cases))
        rows[1]["passes"][2]["phase"] = "check"
        with self.assertRaises(ValueError):
            reader.split(rows[1:-1],rows[-1]["seconds"],deepcopy(self.cases))

    def test_observer_matches_actual_source_at_both_sites(self):
        # Verify that the tracer still matches the original call sites
        # even if no native toolchain is installed on the reader's host.
        path = HERE.parent.parent/"lib/tfl/counted_general.ml"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root/"lib/tfl/counted_general.ml"
            source.parent.mkdir(parents=True)
            for name in ("memo","before","after"):
                source.write_bytes(path.read_bytes())
                trial.builds.patch(root,name)
                text = source.read_text()
                self.assertEqual("let traced b p" in text,name!="memo")
                self.assertEqual(text.count("transition i add_child counts child"),
                                 {"memo":1,"before":0,"after":2}[name])
                self.assertNotIn("add_child counters child) (tree::trees)",text)

    def test_coverage_and_primary_metrics(self):
        result = reader.validate(ARCHIVE)
        self.assertFalse(result["strict_v1"])
        self.assertEqual((result["questions"],result["matrices"]),(324,377))
        self.assertEqual(len(result["cases"]),19)
        for mode,n in (("cost",864),("repeat",144),("split",36),("live",108)):
            self.assertEqual(len(list(trial.schedule(mode))),n)
        self.assertEqual("repeat" in result["targets"],reader.retry(result["cases"]))
        for name,_,_,batch in cases.jobs():
            case = result["cases"][name]
            self.assertEqual("cost" in case,bool(batch))
            self.assertEqual("live" in case,bool(batch))
            if batch:
                self.assertEqual("check.wall_ms" in case["cost"],"bytes" in case)
        for targets in result["targets"].values():
            self.assertEqual(sum(len(v) for v in targets.values()),12)
            self.assertEqual(set(targets),set(cases.TARGETS))


if __name__=="__main__":
    unittest.main()
