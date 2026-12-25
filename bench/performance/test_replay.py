"""Adversarial checks for the Term Logibra replay experiment. No latency assertions."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay_report as reader
import replay_trial as trial
import report
import run

PATH = HERE/"replay.jsonl"


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = reader.validate(PATH)
        cls.rows = report.read(PATH)
        cls.controls = {s["case"]:s for s in cls.rows if "controls" in s}
        cls.frozen = trial.frozen()
        cls.refs = trial.anchors()

    def test_corpus_and_refusal(self):
        cases = self.summary["cases"]
        self.assertEqual(len(cases),63)
        self.assertEqual(self.summary["reconstructed"],35)
        self.assertEqual({k for k in list(self.frozen)[1:] if cases[k]["rebuilt"]},reader.REBUILT)
        self.assertEqual(cases["v1"]["work_at"],5984)
        self.assertEqual(cases["Signed_find"]["work_at"],18144)
        self.assertNotIn("path-16",cases)
        generated = {s["generated"]:s for s in self.rows if "generated" in s}
        self.assertEqual({k:len(s["result"]["rows"]) for k,s in generated.items()
                          if s["result"]["status"]=="partial-work"},
                         {"people-64":22,"conflict-128":99,"conflict-256":50})
        row = deepcopy(generated["path-16"])
        row["result"]["status"] = "ok"
        with self.assertRaisesRegex(ValueError,"refusal"):
            reader.generated(row,"path-16",self.refs["path-16"])

    def test_request_id_is_not_a_proof_check(self):
        obj = json.loads(self.frozen["v1"])
        obj["request"][1]["query"] = "±Ada*−Reader"
        with self.assertRaisesRegex(ValueError,"identity"):
            trial.describe(run.encode(obj))
        obj = json.loads(self.frozen["v1"])
        obj["evidence"][1]["inputs"].pop()
        forged = trial.describe(run.encode(obj))
        self.assertEqual(forged["source_id"],obj["source_id"])
        self.assertNotEqual(forged["wire_sha256"],self.controls["v1"]["wire_sha256"])

    def test_self_contained_and_external_are_distinct(self):
        for case in ("v1","Signed_ask","people-64","conflict-128","path-8"):
            other = self.controls[trial.companion(case)]
            self.assertEqual(other["operation"],self.controls[case]["operation"])
            self.assertNotEqual(other["source_id"],self.controls[case]["source_id"])
            for side in trial.ORDINARY:
                for name,outcome in reader.AUDIT.items():
                    row = deepcopy(self.controls[case])
                    row["controls"][side]["audit"][name] = (
                        "different" if outcome=="accepted" else "accepted")
                    with self.assertRaisesRegex(ValueError,"substitution"):
                        reader.controls(row,case,self.frozen,self.refs)

    def test_exact_refusals_and_precedence(self):
        for key,v in self.rows[1]["limits"]["original"].items():
            for i in range(3 if isinstance(v,list) else 1):
                row = deepcopy(self.rows[1])
                original = row["limits"]["original"]
                if isinstance(v,list):
                    original[key][i] = "limit"
                else:
                    original[key] = "accepted"
                with self.assertRaisesRegex(ValueError,"precedence"):
                    reader.limits(row)
        for kind,op in (("bytes","export"),("bytes","replay"),("work","check"),("work","replay")):
            for i in range(3):
                row = deepcopy(self.controls["Signed_find"])
                row["controls"]["reviewed"][kind][op][i] = "invalid"
                with self.assertRaisesRegex(ValueError,"transition"):
                    reader.controls(row,"Signed_find",self.frozen,self.refs)

    def test_codec_comparisons_and_independent_counts(self):
        ref = self.controls["people-64"]
        original = next(s for s in self.rows if s.get("build")=="counting" and s["case"]=="people-64")
        calls = {"people-64":70}
        counts = reader.events(ref,original,calls)
        self.assertEqual(counts["replay"]["signed_replay"],70)
        self.assertEqual(counts["check"]["consistency"],70)
        for key in ("nodes","depth","bytes","substring_bytes"):
            sample = deepcopy(original)
            sample["replay"]["events"][key] = 0
            with self.assertRaises(ValueError):
                reader.events(ref,sample,calls)
        with self.assertRaisesRegex(ValueError,"signed search"):
            reader.events(ref,original,{"people-64":69})
        for key in ("expected_equal","result_equal","read_proof","verify"):
            sample = deepcopy(original)
            del sample["replay"]["stages"][key]
            with self.assertRaisesRegex(ValueError,"comparison path"):
                reader.sample(sample,0,"counting",self.rows[0],ref,1)

    def test_nested_equality_and_timing(self):
        original = next(s for s in self.rows if s.get("build")=="stagecpu" and s["case"]=="path-8")
        replay = original["replay"]
        for field in reader.FIELDS:
            self.assertAlmostEqual(replay[field],reader.residual(replay,field)+sum(
                replay["stages"][k][field] for k in reader.STAGES["replay"]))
        for key,v in (("result_equal",replay["cpu_ms"]+1),("read_proof",float("nan")),
                      ("hash",-1),("expected_write",True)):
            sample = deepcopy(original)
            sample["replay"]["stages"][key]["cpu_ms"] = v
            with self.assertRaises(ValueError):
                reader.sample(sample,0,"stagecpu",self.rows[0],self.controls["path-8"],1)

    def test_incomplete_or_mixed_recordings(self):
        for rows in (self.rows[:-1], self.rows[:14]+self.rows[15:],
                     self.rows[:14]+[self.rows[15]]+self.rows[15:],
                     [*self.rows[:-1],dict(self.rows[-1],timeout=True)]):
            with self.assertRaises(ValueError):
                reader.analyze(rows)
        for key in ("private","artifacts","clients"):
            header = deepcopy(self.rows[0])
            if key=="private":
                header[key]["stagecpu"]["old_pin"] = "ok"
            elif key=="clients":
                del header[key]["reviewed"]
            else:
                header[key]["counting"]["evidence_codec.ml"] = "0"*64
            with self.assertRaises(ValueError):
                reader.header(header)

    def test_resigned_copy_and_unpinned_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)/"copy.jsonl"
            raw = PATH.read_bytes()+b"\n"
            copy.write_bytes(raw.replace(b"\n\n",b" \n"))
            copy.with_suffix(".sha256").write_text(run.digest(copy.read_bytes())+"\n")
            with self.assertRaisesRegex(ValueError,"changed archive"):
                reader.validate(copy)
        rows = deepcopy(self.rows)
        rows[0]["load"][0] += 1
        for build in rows[13]["controls"].values():
            build["work"]["at"] += 1
        with self.assertRaisesRegex(ValueError,"deterministic controls"):
            reader.analyze(rows)


if __name__=="__main__":
    unittest.main()
