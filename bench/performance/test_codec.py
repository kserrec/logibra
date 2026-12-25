"""Offline regression checks for the Step 41.6 experiment."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import codec_report as reader
import codec_trial as trial
import run

DATA = HERE/"codec"


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = reader.read(DATA,"controls")
        cls.rules = reader.read(DATA,"rules")

    def test_holdout_and_rule_coverage(self):
        facts = reader.controls(self.saved)
        self.assertEqual(trial.SEED,7727344739711397405)
        generated = list(trial.holdout())
        self.assertEqual(len(generated),16)
        for name,fixture,want in generated:
            self.assertEqual(facts[name]["input_sha256"],run.digest((trial.encode(fixture)+"\n").encode()))
            self.assertEqual(facts[name]["result"]["rows"],want)
        self.assertEqual(reader.rules(self.rules),1254)
        self.assertEqual(facts["path-16"]["outcome"],"resource_limit")
        self.assertEqual(facts["finite"]["size"],16271331)
        self.assertEqual(facts["invalid"]["size"],trial.LIMIT)
        self.assertEqual(facts["conflict-256"]["result"]["status"],"partial-work")
        self.assertEqual(len(facts["people-64"]["result"]["unchecked"]),42)

    def test_forgery_has_a_matching_hash_but_alternate_spelling(self):
        _,_,wire,_,_ = next(x for x in trial.malformed() if x[0]=="rehash")
        obj = json.loads(wire)
        raw = wire.split(b',"request":')[1].split(b',"evidence":')[0]
        self.assertEqual("sha256:"+run.digest(b"logibra-evidence-1\0"+raw),obj["source_id"])
        self.assertEqual(json.loads(trial.replay.frozen()["v1"])["request"],obj["request"])
        with self.assertRaises(ValueError):
            trial.binding("v1",wire)

    def test_precedence_and_count_substitutions(self):
        for key in ("rehash","binding-before-id","integer-5","ceiling+0","work-before-bytes"):
            rows = deepcopy(self.saved)
            rows[1]["edits"][key] = "accepted"
            with self.assertRaises(ValueError):
                reader.controls(rows)
        rows = deepcopy(self.saved)
        rows[1]["checks"]["directly"]["strings"]["mutants"] = True
        with self.assertRaises(ValueError):
            reader.controls(rows)

    def test_rule_outcome_and_measurement_substitution(self):
        for field in ("work","records","inputs","model"):
            rows = deepcopy(self.rules)
            rows[1][field] = rows[2][field]
            with self.assertRaises(ValueError):
                reader.rules(rows)
        for key,value in (("peak_kib",False),("peak_kib",0.5),("peak_kib",768*1024+1),
                          ("live_words",0.25),("live_words",10**10)):
            rows = deepcopy(self.rules)
            rows[1]["observations"][0][1][key] = value
            with self.subTest(field=key,value=value), self.assertRaises(ValueError):
                reader.rules(rows)

    def test_known_executable_cannot_change_owner(self):
        saved = self.saved[0]
        for field in ("locked","interfaces","codec","executables","difference"):
            row = deepcopy(saved)
            build = row["builds"]["directly"]
            if field=="executables":
                build[field][trial.CLIENT] = saved["builds"]["original"][field][trial.CLIENT]
            else:
                build[field] = {}
            with self.assertRaises(ValueError):
                reader.header(row,"controls",saved)

    def test_rule_observers_keep_their_role_and_compiler(self):
        saved = self.saved[0]
        original = self.rules[0]
        for change in ("duplicate","swap","wrong-role","fresh-duplicate"):
            row = deepcopy(original)
            ids = row["observers"]
            if change=="swap":
                ids["directly"],ids["original"] = ids["original"],ids["directly"]
            elif change=="wrong-role":
                ids["directly"] = saved["builds"]["directly"]["executables"][run.CLI]
            elif change=="fresh-duplicate":
                ids["directly"] = ids["original"] = "1"*64
            else:
                ids["directly"] = ids["original"]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError,"executable reassignment"):
                reader.header(row,"rules",saved)

    def test_trial_only_still_knows_rule_observers(self):
        saved = self.saved[0]
        for role in saved["builds"]["directly"]["executables"]:
            row = deepcopy(saved)
            images = row["builds"]["directly"]["executables"]
            images[role] = self.rules[0]["observers"]["original"]
            with self.subTest(role=role), self.assertRaisesRegex(ValueError,"executable reassignment"):
                reader.header(row,"controls",saved)

    def test_half_word_median_requires_even_batch(self):
        for parity in (0,1):
            rows = deepcopy(self.rules)
            sample = next(r for r in rows[1:-1] if r["count"]%2==parity)
            sample["observations"][0][0]["live_words"] = 15600.5
            if parity:
                with self.assertRaisesRegex(ValueError,"rule observer metrics"):
                    reader.rules(rows)
            else:
                self.assertEqual(reader.rules(rows),1254)

    def test_early_stop_and_resealed_archive(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"controls.jsonl"
            for end in ({"completed":False,"error":"stopped"},
                        dict(self.saved[-1],timeout=False),self.saved[-1]):
                rows = self.saved[:-2]+[end]
                path.write_text("".join(trial.encode(r)+"\n" for r in rows))
                path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")
                with self.assertRaises(ValueError):
                    reader.read(root,"controls")


class Measurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = reader.controls(reader.read(DATA,"controls"))
        cls.blocks = reader.read(DATA,"blocks")
        cls.grid = reader.read(DATA,"grid")

    def test_archived_comparison(self):
        result = reader.validate(DATA,cumulative=True)
        self.assertIs(result["strict_v1"],False)
        self.assertEqual(result["change"]["old_pin"],"different_build")
        self.assertEqual(set(result["grid"]),set(trial.SECONDARY))
        self.assertEqual(len(self.blocks),146)
        self.assertEqual(len(self.grid),34)
        self.assertEqual(len(result["blocks"][trial.TARGET]["metrics"]),5)

    def test_no_loss_reordering_or_substitution(self):
        for field,value in (("probe","0"*64),("outcome","invalid"),("side",False),
                            ("wire_sha256","0"*64),("batch",True),("process_ms",1e-9),
                            ("delta_bytes",1),("peak_kib",0)):
            changed = deepcopy(self.blocks)
            changed[1][field] = value
            with self.assertRaises(ValueError):
                reader.timing(changed,"blocks",self.facts)
        for rows in (self.grid[:-2]+self.grid[-1:],self.grid[:1]+self.grid[1:3][::-1]+self.grid[3:],
                     self.grid[:-1]+self.grid[-2:]):
            with self.assertRaises(ValueError):
                reader.timing(rows,"grid",self.facts)

    def test_invalid_metrics_and_relocated_sample(self):
        for key,value in (("wall_ms",float("nan")),("allocated",-1),("cpu_ms",0),("minor_gc",False)):
            changed = deepcopy(self.grid)
            changed[1]["stages"]["replay"][key] = value
            with self.assertRaises(ValueError):
                reader.timing(changed,"grid",self.facts)
        changed = deepcopy(self.grid)
        next(row for row in changed if row.get("length")==24)["length"] = 33
        with self.assertRaises(ValueError):
            reader.timing(changed,"grid",self.facts)

    def test_both_live_heap_readings_must_fit(self):
        sample = self.blocks[1]
        after = 8*sample["live_words"]
        for delta in (-2**32,after,after-1024*sample["peak_kib"]-8):
            rows = deepcopy(self.blocks)
            rows[1]["delta_bytes"] = delta
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                reader.timing(rows,"blocks",self.facts)
        # A small net release is possible after a collection.
        rows = deepcopy(self.blocks)
        rows[1]["delta_bytes"] = -8
        reader.timing(rows,"blocks",self.facts)


if __name__=="__main__":
    unittest.main()
