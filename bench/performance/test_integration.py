"""Offline checks for Step 44.3. No optional tools or performance thresholds."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from statistics import median
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import integration_report as reader
from integration_report import cases, compare, read, stress

DATA = HERE/"integration"


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = read(DATA/"native.jsonl")
        cls.sessions = read(DATA/"stress.jsonl")
        cls.result = reader.summary(DATA)

    def test_reproduce(self):
        self.assertEqual(json.dumps(self.result,indent=2,allow_nan=False)+"\n",
                         (DATA/"report.json").read_text())
        self.assertEqual(self.result["cells"]["scale"],dict(ok=60,**{"partial-work":4},
                                                               resource_limit=10))
        self.assertEqual(self.result["grid"],29)
        self.assertEqual(self.result["histories"]["groups"]["original"]["observations"],6528)

    def test_database_from_raw(self):
        # Read the final column without the collector's parser. Keep
        # build and replay mode separate and pair by recorded round.
        pairs = {}
        for r in self.native[5:33]:
            for line in r["raw"].splitlines()[1:]:
                parts = line.split()
                key = (r["side"],r["direct"],parts[0],r["pair"])
                self.assertNotIn(key,pairs)
                pairs[key] = float(parts[-1])
        self.assertEqual(len(pairs),280)
        for side,table in self.result["database"].items():
            for name,entry in table.items():
                ratios = [pairs[side,False,name,i]/pairs[side,True,name,i] for i in range(7)]
                self.assertEqual(entry["indexed_over_direct"],median(ratios))
                self.assertEqual(entry["lower"],sum(v<1 for v in ratios))

    def test_database_identity(self):
        for key in ("plan","records","direct","side"):
            rows = deepcopy(self.native[1:33])
            rows[1][key] = rows[2][key] if key != "records" else "1"*64
            with self.assertRaises(ValueError):
                reader.database(rows)
        rows = deepcopy(self.native[1:33])
        rows[4],rows[5] = rows[5],rows[4]
        with self.assertRaises(ValueError):
            reader.database(rows)

    def test_wrong_request_proof_or_status(self):
        rows = deepcopy(self.native)
        for key,value in (("proof","0"*63),("request","0"*64),("bytes",0),
                          ("output",dict(status="timeout"))):
            old = rows[33][key]
            rows[33][key] = value
            with self.assertRaises(ValueError):
                reader.cells(rows)
            rows[33][key] = old

    def test_prefix_and_unchecked_tail(self):
        rows = deepcopy(self.native)
        partial = [r for r in rows if r.get("output",{}).get("status") == "partial-work"]
        self.assertEqual(len(partial),4)
        for r in partial:
            out = r["output"]
            ids = [f"u{i}" for i in range(r["n"])]
            self.assertEqual(list(out["answer"])+out["unchecked"], ids)
            for part in ("answer","unchecked"):
                altered = deepcopy(out)
                if part == "answer":
                    first = next(iter(altered[part]))
                    altered[part][first] = "no"
                else:
                    altered[part].pop()
                with self.assertRaises(ValueError):
                    cases.check("scale",r["series"],r["n"],altered,r["bytes"])

    def test_exact_interrupt_counts(self):
        for mode,success,failure,n in (("engine","parse","timeout",750),("repl","lines","reject",500)):
            for side in ("original","reviewed"):
                rows = [r for r in self.sessions if r.get("mode")==mode and r["side"]==side]
                groups = rows[-1]["group_signals"]
                self.assertEqual(groups,[False,True]*125)
                self.assertEqual(rows[-1]["counts"],{success:3000,failure:n,"cancelled":250})
                events = [len(batch) for row in rows[:-1] for batch in row["times_ms"]]
                self.assertEqual(Counter(events),{1:2750-n,2:n+250})
                self.assertEqual(len(rows),13)

    def test_short_attempt_is_ineligible(self):
        with self.assertRaises(ValueError):
            reader.sessions(read(DATA/"short.jsonl"))

    def test_session_recovery(self):
        for key,value in (("fds",[0,1,2,3]),("rate",200),("controls",249)):
            rows = deepcopy(self.sessions)
            rows[0][key] = value
            with self.assertRaises(ValueError):
                reader.sessions(rows)
        for change in ("transcript","worker","target"):
            rows = deepcopy(self.sessions)
            if change == "worker":
                rows[26]["reaped"] = None
            elif change == "target":
                rows[12]["group_signals"][1] = False
            else:
                rows[12]["transcript"] = "0"*64
            with self.assertRaises(ValueError):
                reader.sessions(rows)

    def test_stop_is_not_an_answer(self):
        rows = compare.verify.load("scale")
        row = next(r for r in rows["series"] if r["tool"]=="Logibra")
        row["samples"][0]["status"] = "timeout"
        with self.assertRaises(ValueError):
            compare.scale(rows)
        data = read(DATA/"repeat.jsonl")
        data[0]["sample"] = dict(status="unknown",wall=12001)
        with self.assertRaises(ValueError):
            reader.repeat(data)

    def test_missing_observation(self):
        with self.assertRaises(ValueError):
            reader.cells(self.native[:-2]+self.native[-1:])
        for bad in ({"completed":False},{"timeout":True},{"error":"stop"}):
            with self.assertRaises(ValueError):
                reader.complete([dict(self.native[-1],**bad)])


if __name__ == "__main__":
    unittest.main()
