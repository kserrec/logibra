"""Offline controls for the Term Logibra Step 41.5 checker trial."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checker_report as reader
import checker_trial as trial
import report
import run
import signed_scan as scan

DIRECTORY = HERE/"checker"


class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = report.read(HERE/"replay.jsonl")
        cls.signed = report.read(HERE/"signed.jsonl")
        cls.facts = {r["case"]:r for r in cls.signed if "boundaries" in r}
        cls.controls = reader.read(DIRECTORY,"controls")
        cls.blocks = reader.read(DIRECTORY,"blocks")
        cls.grid = reader.read(DIRECTORY,"grid")
        cls.results = reader.validate(DIRECTORY)
        cls.cases = {r["case"]:r for r in cls.controls[2:-1]}

    def test_scope_and_fallback(self):
        results = self.results["cases"]
        self.assertFalse(self.results["strict_v1"])
        self.assertEqual(set(results),set(scan.CASES))
        self.assertEqual({k:v["rows"] for k,v in results.items() if v["unchecked"]},scan.PARTIAL)
        for case,checks,assumed,hits in (
                ("people-32",33,64,32),("people-64",24,46,23),("people-128",7,12,0),
                ("conflict-128",100,0,99),("unnamed",1,0,0)):
            trace = results[case]["traces"]
            a,b = trace["baseline"],trace["observed"]
            self.assertEqual((a["base"],b["assumed"],b["hits"]),(checks,assumed,hits))
            self.assertEqual(a["digest"],b["digest"])
            self.assertEqual(a["search"],b["search"])
            if hits:
                self.assertLess(b["members"],a["members"])
            else:
                self.assertEqual(b["members"],a["members"])

    def test_false_hits_changed_charges_and_retained_state(self):
        original = self.cases["people-32"]["traces"]
        for key,bad in (("digest","1"*64),("debits",1),("retained",True),("hits",33),
                        ("search",96),("base",2),("assumed",63),("wire",0),
                        ("paid",0),("members",True),("remaining",-2)):
            changed = deepcopy(original)
            changed["observed"][key] = bad
            with self.subTest(key=key),self.assertRaises(ValueError):
                reader.trace(changed)
        # An identically edited debit fingerprint on both sides must
        # still fail the independent archive of deterministic controls.
        changed = deepcopy(self.controls)
        for row in changed[2]["traces"].values():
            row["digest"] = "1"*64
        with self.assertRaisesRegex(ValueError,"deterministic controls"):
            reader.controls(changed,self.archive,self.signed,self.facts)

    def test_partial_boundaries_and_recovery(self):
        for name,start,last in (("polarity",18120,18673),("clash",15757,15809)):
            cuts = self.cases[name]["cuts"]
            self.assertEqual([s["limit"] for s in cuts],
                             [n+d for n in (start,last) for d in (-1,0,1)])
            self.assertEqual([s["rows"] for s in cuts],[0,0,0,0,1,1])
            self.assertEqual([s["traces"]["observed"]["paid"] for s in cuts[:3]],[0,1,1])
            self.assertEqual(len({s["wire_sha256"] for s in cuts}),6)
        changed = deepcopy(self.controls)
        changed[3]["cuts"][3]["rows"] = 1
        with self.assertRaisesRegex(ValueError,"interrupted first row"):
            reader.controls(changed,self.archive,self.signed,self.facts)

    def test_missed_forgery_or_expected_request(self):
        for name,key in (("polarity","assumption"),("polarity","repeat"),("polarity","swap"),
                         ("polarity","claim"),("clash","branch"),("dense-8","older"),
                         ("dense-8","binding"),("dense-8","missing")):
            changed = deepcopy(self.controls)
            row = next(r for r in changed if r.get("case")==name)
            del row["edits"][key]
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"negative controls"):
                reader.controls(changed,self.archive,self.signed,self.facts)
        changed = deepcopy(self.controls)
        changed[2]["cross"]["memoized"]["audit"]["bound_replacement"] = "accepted"
        with self.assertRaisesRegex(ValueError,"external request"):
            reader.controls(changed,self.archive,self.signed,self.facts)
        changed = deepcopy(self.controls)
        changed[1]["checks"]["memoized"]["keys"]["mutants"] -= 1
        with self.assertRaisesRegex(ValueError,"key controls"):
            reader.controls(changed,self.archive,self.signed,self.facts)

    def test_trace_hooks_and_approval_are_separate(self):
        for build,key,value in (("observed","instrumented",False),("original","instrumented",True),
                                ("memoized","difference",None),("memoized","compiler",reader.ORIGINAL)):
            header = deepcopy(self.blocks[0])
            header["builds"][build][key] = value
            with self.assertRaisesRegex(ValueError,"approval"):
                reader.series([header,*self.blocks[1:]],"blocks",self.archive[0])
        header = deepcopy(self.blocks[0])
        header["builds"]["memoized"]["interfaces"]["Runtime"] = "0"*64
        with self.assertRaisesRegex(ValueError,"interface"):
            reader.series([header,*self.blocks[1:]],"blocks",self.archive[0])

    def test_order_missing_samples_and_location_balance(self):
        self.assertEqual(len(self.blocks)-2,2*9*2*4)
        positions = self.results["cases"]["people-64"]["locations"]
        self.assertEqual(set(positions),{24,33,128,256})
        for samples in positions.values():
            self.assertEqual({n:len(v) for n,v in samples.items()},{"original":2,"memoized":2})
        for mode,rows in (("blocks",self.blocks),("grid",self.grid)):
            for bad in (rows[:-2]+rows[-1:], [rows[0],rows[2],rows[1],*rows[3:]],
                        [*rows[:-1],rows[-2],rows[-1]]):
                with self.assertRaises(ValueError):
                    reader.timing(bad,mode,self.facts)
        for key,value in (("probe","f"*64),("wire_sha256","1"*64),("live_words",True),
                          ("process_ms",0),("peak_kib",800000),("length",24)):
            bad = dict(self.blocks[1],**{key:value})
            with self.assertRaises(ValueError):
                reader.timing([self.blocks[0],bad,*self.blocks[2:]],"blocks",self.facts)

    def test_matching_sample_labels_cannot_disguise_a_diagnostic_executable(self):
        for mode,rows in (("blocks",self.blocks),("grid",self.grid),("controls",self.controls)):
            for build,other,swap in (("memoized","observed",False),("original","baseline",False),
                                     ("memoized","original",False),("memoized","observed",True)):
                changed = deepcopy(rows)
                builds = changed[0]["builds"]
                digest = builds[other]["executables"][run.PROBE]
                if swap:
                    builds[other]["executables"][run.PROBE] = builds[build]["executables"][run.PROBE]
                builds[build]["executables"][run.PROBE] = digest
                for row in changed[1:-1]:
                    if "build" in row:
                        row["probe"] = builds[row["build"]]["executables"][run.PROBE]
                with self.assertRaisesRegex(ValueError,"different compilers"):
                    reader.series(changed,mode,self.archive[0])
            # Equal new digests must fail even when absent from the archive.
            fresh = deepcopy(rows)
            for name in ("memoized","observed"):
                fresh[0]["builds"][name]["executables"][run.PROBE] = "a"*64
            with self.assertRaisesRegex(ValueError,"different compilers"):
                reader.series(fresh,mode,self.archive[0])

    def test_unsealed_partial_files_report_failure_before_missing_checksum(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for mode in reader.ARCHIVES:
                path = folder/(mode+".jsonl")
                raw = (DIRECTORY/path.name).read_bytes()
                prefix = raw.rsplit(b"\n",2)[0]+b"\n"
                for tail in (b"",b'{"completed":false,"timeout":true}\n',b'{"completed":tr'):
                    path.write_bytes(prefix+tail)
                    with self.assertRaisesRegex(ValueError,"incomplete"):
                        reader.read(folder,mode)
                path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError,"recording checksum"):
                    reader.read(folder,mode)

    def test_incomplete_series_are_identified_before_reading_load(self):
        for mode,rows in (("blocks",self.blocks),("grid",self.grid),("controls",self.controls)):
            for tail in ([],[{"completed":False,"timeout":True}],[{"completed":True}],
                         [dict(rows[-1],seconds=900)],[dict(rows[-1],seconds=True)]):
                with self.assertRaisesRegex(ValueError,"incomplete recording"):
                    reader.series(rows[:-1]+tail,mode,self.archive[0])

    def test_calibration_is_per_block_and_order(self):
        # Synthetic observations isolate the decision rules from the host.
        decision = reader.ground_report.decision
        stable = [[[100,100]]*9]*2
        gain = [[[100,90]]*9]*2
        self.assertEqual(decision(stable,gain)["decision"],"gain")
        seven = [gain[0],gain[1][:7]+[[100,100]]*2]
        self.assertEqual(decision(stable,seven)["decision"],"no confirmed gain")
        noisy = [stable[0],stable[1][:7]+[[100,111]]*2]
        self.assertEqual(decision(noisy,gain)["decision"],"inconclusive")
        self.assertEqual(decision(stable,[gain[0],[[100,106]]*9])["decision"],"investigate")

    def test_recomputed_checksum_cannot_replace_archived_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for mode in reader.ARCHIVES:
                path = folder/(mode+".jsonl")
                data = (DIRECTORY/path.name).read_bytes().replace(b"\n",b" \n",1)
                path.write_bytes(data)
                path.with_suffix(".sha256").write_text(run.digest(data)+"\n")
                with self.assertRaisesRegex(ValueError,"archived series"):
                    reader.read(folder,mode)


if __name__=="__main__":
    unittest.main()
