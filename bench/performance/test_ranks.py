"""Step 43.5. Offline semantic controls and archive tests, no time assertions."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ranks_report as reader
from ranks_report import trial,oracle,run,encode

ARCHIVE = HERE/"ranks"
JOBS = {n:j for n,j,_,_ in oracle.jobs()}


def binary(words):
    return struct.pack(">"+"i"*len(words),*words)


class Coordinates(unittest.TestCase):
    def test_direct_census(self):
        for name,expected in (("finite-1",2),("carrier-1",8),("finite-2",64),
                              ("carrier-2",256),("converse",64)):
            j = JOBS[name]
            structures = set()
            for rank in range(expected):
                r,m,base,denial,query = oracle.decode(j,rank)
                self.assertEqual(r,rank)
                self.assertEqual(denial+query,int(base))
                structures.add(encode(m))
            self.assertEqual(len(structures),expected)

    def test_direction_and_aliasing(self):
        j = JOBS["converse"]
        # Both names at zero. The forward and reverse edges coincide.
        self.assertEqual(oracle.decode(j,4)[2:],[True,False,True])
        _,(_,owners,_,edges),*truth = oracle.decode(j,10)
        self.assertEqual([v[2] for v in owners],[0,1])
        self.assertEqual(edges,[["Visits",2,[0,1]]])
        self.assertEqual(truth,[True,True,False])
        self.assertEqual(oracle.decode(j,18)[2:],[False,False,False])

    def test_counted_members_must_match_the_edge(self):
        j = JOBS["carrier-2"]
        # A at zero and B at one. Only the second tuple bit fits.
        self.assertTrue(oracle.decode(j,1+8+32)[2])
        for rank in (1+8+16,1+8+64,8+32,1+32):
            self.assertFalse(oracle.decode(j,rank)[2])

    def test_miss_and_empty_visit_stream_are_different(self):
        j = JOBS["finite-4"]
        self.assertEqual(list(oracle.expected_visits(oracle.size(j),None,False)),[])
        r = oracle.compare(j,None,[binary([10]),binary([10])])
        oracle.inspect("finite-4",j,None,r)
        for stream in ([-1,0],[-4,0],[0]):
            with self.assertRaises(ValueError):
                oracle.trace(binary(stream),j,None,False)

    def test_debit_order_and_side_are_observable(self):
        j = JOBS["finite-1"]
        ranks = [1,None,1]
        raw = [1,2]
        for code,rank in oracle.expected_visits(2,ranks,True):
            raw += [code,rank,-19,3]
        original = binary(raw)
        oracle.inspect("finite-1",j,ranks,oracle.compare(j,ranks,[original]*2,True),True)
        for change in ([2,1,*raw[2:]],[1,2,-2,*raw[3:]],[1,2,-1,1,*raw[4:]],raw[:-4]):
            with self.assertRaises(ValueError):
                oracle.compare(j,ranks,[original,binary(change)],True)

    def test_unchanged_envelopes_with_damaged_evidence(self):
        for n,j in JOBS.items():
            if j["n"]==4:
                continue
            wire = oracle.history()[0][n]["wire"]
            damages = oracle.damage(j,wire)
            self.assertEqual(len(set(damages.values())),9)
            for altered in damages.values():
                self.assertEqual(json.loads(altered)["request"],json.loads(wire)["request"])
                self.assertNotEqual(json.loads(altered)["evidence"],json.loads(wire)["evidence"])
            model = json.loads(damages["wrong premise model"])["evidence"][1]["answer"][1]["base"]
            self.assertEqual(model,oracle.witness(j,0))
            self.assertFalse(oracle.decode(j,0)[2])


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")
        cls.checks = cls.rows[1:-1]
        cls.cases = reader.checks(cls.checks)
        cls.cost = reader.read(ARCHIVE,"cost")

    def test_total_coverage(self):
        self.assertEqual(sum(c.get("enumerated",0) for c in self.cases.values()),394)
        self.assertEqual(len(self.cases),9)
        self.assertEqual(self.cases["finite-3"]["first"],[9,None,9])
        self.assertEqual(self.cases["carrier-3"]["first"],[73,None,73])
        self.assertEqual(self.cases["converse"]["first"],[4,10,4])
        for name,original in (("finite-3",9238),("carrier-3",65686)):
            ask,check,replay = self.cases[name]["segments"]
            self.assertEqual(ask["baseline"],original)
            self.assertEqual(ask["prototype"],4)
            self.assertEqual(check,replay)

    def test_work_cutoff_and_damaged_proof_cannot_pass(self):
        sample = self.checks[4]
        limits = oracle.limits(sample["trace"])
        for field,value in (("asks","ok"),("asks",None),("asks",{}),
                            ("asks",dict(status="resource_limit",message=True)),
                            ("checks","ok"),("damaged","ok")):
            result = deepcopy(sample["boundaries"]["result"])
            result[field][0] = value
            with self.assertRaises(ValueError):
                oracle.controls(sample["trace"],limits,result)

    def test_changed_measurement_record(self):
        for field in ("work","search","check","baseline","prototype","prefix"):
            changed = deepcopy(self.checks[4])
            changed["trace"]["segments"][0][field] += 1
            with self.assertRaises(ValueError):
                oracle.inspect(changed["name"],JOBS[changed["name"]],changed["first"],changed["trace"])

    def test_stale_census_or_case(self):
        for field in ("input","response","first","enumeration"):
            rows = deepcopy(self.checks)
            rows[4][field] = rows[5][field]
            with self.assertRaises(ValueError):
                reader.checks(rows)

    def test_wrong_compiler(self):
        current = dict(self.rows[0],sources=trial.sources())
        reader.header(current,"check")
        for field in ("compiler","old_pin"):
            meta = deepcopy(current)
            meta["private"]["rank"][field] = "same"
            with self.assertRaises(ValueError):
                reader.header(meta,"check")

    def test_historical_guard_only_for_the_archived_header(self):
        meta = dict(self.rows[0],load=[0,0,0])
        with self.assertRaisesRegex(ValueError,"metadata"):
            reader.header(meta,"check")

    def test_truncated_or_reordered_pairs(self):
        rows = self.cost[1:-1]
        for bad in (rows[:-1],[rows[1],rows[0],*rows[2:]]):
            with self.assertRaises(ValueError):
                reader.costs(bad,self.cost[-1]["seconds"],deepcopy(self.cases))

    def test_stage_ownership(self):
        j,spec = next(trial.schedule("cost"))
        ref = self.cases[spec["name"]]
        row = self.cost[1]
        reader.sample(row,spec,ref)
        for key,wrong in (("response",self.cost[73]["response"]),("process_ms",1e-9),
                          ("build","rank"),("stages",{"ask":row["stages"]["ask"]})):
            with self.assertRaises(ValueError):
                reader.sample(dict(row,**{key:wrong}),spec,ref)

    def test_changed_archive_even_with_new_sidecar(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            data = (ARCHIVE/path.name).read_bytes().replace(b'"order":0',b'"order":1',1)
            path.write_bytes(data)
            path.with_suffix(".sha256").write_text(run.digest(data)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archived recording"):
                reader.read(Path(folder),"cost")


class Recording(unittest.TestCase):
    def test_complete_recording(self):
        result = reader.validate(ARCHIVE)
        for case in result["cases"].values():
            for phase in ("cost","repeat"):
                self.assertEqual(len(case[phase]["ask.wall_ms"]["series"]),2)
                self.assertEqual("replay.wall_ms" in case[phase],"bytes" in case)
            self.assertEqual([len(case["live"][b]) for b in trial.BUILDS[:3]],[3,3,3])

    def test_bad_heap_and_mixed_batch(self):
        rows = reader.read(ARCHIVE,"live")
        rows[1]["words"][0] = True
        cases = reader.checks(reader.read(ARCHIVE,"check")[1:-1])
        with self.assertRaisesRegex(ValueError,"live words"):
            reader.live(rows[1:-1],rows[-1]["seconds"],cases)
        repeat = reader.read(ARCHIVE,"repeat")
        repeat[1]["batch"] = 128
        with self.assertRaises(ValueError):
            reader.costs(repeat[1:-1],repeat[-1]["seconds"],cases,"repeat")


if __name__=="__main__":
    unittest.main()
