"""Step 41.2 controls for shared preparation and its paired reader."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import report
import run
import shared
import shared_report as reader

PATH = HERE/"shared.jsonl"


class Sharing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(PATH)
        cls.summary = reader.validate(PATH)
        cls.indices = {r["case"]:i for i,r in enumerate(cls.rows) if "boundaries" in r}

    def reject(self, index, change, why):
        rows = self.rows.copy()
        rows[index] = deepcopy(rows[index])
        change(rows[index])
        with self.assertRaisesRegex(ValueError,why):
            reader.summarize(rows)

    def test_full_and_interrupted_results(self):
        self.assertEqual(len(self.summary),23)
        self.assertEqual(sum(r["limits"] for r in self.summary.values()),1312)
        self.assertEqual(sum(r["thresholds"] for r in self.summary.values()),399)
        for name,n,unchecked,calls,hits in (
            ("polarity",3,0,1,3), ("unnamed",0,0,1,0), ("people-64",22,42,1,23),
            ("people-128",6,122,1,7), ("conflict-64",64,0,1,64),
            ("conflict-128",99,29,1,100), ("conflict-256",50,206,2,50)):
            r = self.summary[name]
            self.assertEqual((r["rows"],r["unchecked"],r["compile"][0],r["reuse"][0]),
                             (n,unchecked,calls,hits))
            if unchecked:
                self.assertEqual((r["status"],r["work"]),("partial-work",8_000_000))
            if not n:
                self.assertIsNone(r["cells_per_row"])
                self.assertNotIn("retained/row",r["heap"]["ranges"]["original"])
        self.assertEqual(self.summary["conflict-64"]["cells"],[65*66,66])

    def test_cost_preserving_forgeries(self):
        def shift(t):
            charges = t["scan"]["calls_work"]
            charges["reuse"][1] += 1
            charges["compile"][1] -= 1
        def skip_fallback(t):
            scan = t["scan"]
            self.assertEqual(scan["order"][-1],"compile")
            scan["order"][-1] = "reuse"
            counts = scan["calls_work"]
            counts["compile"][0] -= 1
            counts["reuse"][0] += 1
        for change in (shift,skip_fallback,lambda t:t.update(fresh_vocabulary=1),
                       lambda t:t["scan"]["copies"].update(vocabulary_cells=0),
                       lambda t:t["export_scan"]["order"].append("compile")):
            self.reject(self.indices["conflict-256"]+1,change,"wrong reuse")

    def test_boundary_discount_and_stale_record(self):
        def accept_early(row):
            cuts = row["boundaries"]["cuts"]
            ix = next(i for i,(limit,n) in enumerate(cuts) if limit==18672)
            cuts[ix][1] = 1
        self.reject(self.indices["polarity"],accept_early,"changed budget")
        self.reject(self.indices["people-64"],lambda r:r["result"]["unchecked"].reverse(),"changed budget")
        self.reject(1,lambda r:r["alternate"].update(responses="0"*64),"interleaved")
        self.reject(0,lambda r:r["private"]["reusable"].update(
            fingerprint=r["strict"]["fingerprint"]),"process controls")
        self.reject(0,lambda r:r.update(discount=18673),"process controls")

    def test_sample_pairing_and_provenance(self):
        i = self.indices["conflict-64"]+2
        for delta,change in ((0,dict(pair=False)),(1,dict(wire_sha256="0"*64)),
                             (8,dict(reverse=1)),(8,dict(mode="trial")),
                             (26,dict(build="reviewed")),(44,dict(reverse=0))):
            self.reject(i+delta,lambda r:r.update(change),"wrong order")
        self.reject(i,lambda r:r.update(before=r["live_words"]),"heap or time")
        self.reject(i,lambda r:r.update(process_ms=0.000001),"shorter than timed")
        self.reject(self.indices["people-64"]+10,lambda r:r.update(length=256),"wrong order")
        self.reject(i,lambda r:r.update(probe=self.rows[0]["builds"]["original"]["executables"][run.PROBE]),
                    "wrong order")

    def test_two_orders_noise_and_eight_pairs(self):
        def decide(control,trial):
            data = {}
            for mode,other,lists in (("control","reviewed",control),("trial","reusable",trial)):
                for i,ratios in enumerate(lists):
                    data[mode,i] = [dict(original={"cpu":100},**{other:{"cpu":n}}) for n in ratios]
            return reader.decisions(data)["cpu"]["decision"]
        quiet = [[100]*9]*2
        wins = [90]*8+[105]
        self.assertEqual(decide(quiet,[wins,wins]),"gain")
        self.assertEqual(decide(quiet,[wins,[90]*7+[105]*2]),"no confirmed gain")
        self.assertEqual(decide(quiet,[wins,[95]*9]),"no confirmed gain")
        self.assertEqual(decide(quiet,[wins,[106]*9]),"investigate")
        self.assertEqual(decide([quiet[0],[100]*7+[112]*2],[wins,wins]),"inconclusive")

    def test_blocks_have_four_pairs_and_six_timed_calls(self):
        path = HERE/"shared-blocks.jsonl"
        rows = report.read(path)
        results = reader.validate(path,blocks=True)
        self.assertEqual(len(rows[3:-1]),288)
        self.assertEqual(len(results["solve.cpu_ms"]["series"]),2)
        self.assertEqual([r["side"] for r in rows[3:11]],[0,1,1,0,1,0,0,1])
        self.assertEqual([r["side"] for r in rows[147:155]],[1,0,0,1,0,1,1,0])
        for update in (dict(subpair=2),dict(batch=1),dict(series=1),dict(comparison="prototype"),
                       dict(build="reviewed"),dict(probe="0"*64)):
            changed = rows.copy()
            changed[3] = dict(rows[3],**update)
            with self.assertRaisesRegex(ValueError,"wrong order"):
                reader.summarize(changed,blocks=True)
        short = rows.copy()
        # Plausible for one call, impossible for the declared six.
        short[3] = dict(rows[3],process_ms=2*max(sum(s[k] for s in rows[3]["stages"].values())
                                               for k in ("wall_ms","cpu_ms")))
        with self.assertRaisesRegex(ValueError,"shorter than timed"):
            reader.summarize(short,blocks=True)
        with self.assertRaises(ValueError):
            reader.summarize(rows[:-2]+rows[-1:],blocks=True)
        with self.assertRaisesRegex(ValueError,"grouped fixture"):
            reader.summarize([dict(rows[0],input_sha256="0"*64)]+rows[1:],blocks=True)

    def test_incomplete_series_or_modified_copy(self):
        for rows in (self.rows[:-1],self.rows[:-2]+self.rows[-1:],
                     self.rows[:-1]+[dict(self.rows[-1],timeout=True)],
                     self.rows[:3]+[dict(completed=True)]+self.rows[3:]):
            with self.assertRaises(ValueError):
                reader.summarize(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"new.jsonl"
            path.write_bytes(PATH.read_bytes().replace(b'"peak_kib":',b'"peak_kib": ',1))
            path.with_suffix(".sha256").write_bytes(PATH.with_suffix(".sha256").read_bytes())
            with self.assertRaisesRegex(ValueError,"changed recording"):
                reader.validate(path)
            path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")
            with self.assertRaisesRegex(ValueError,"archived"):
                reader.validate(path)


if __name__=="__main__":
    unittest.main()
