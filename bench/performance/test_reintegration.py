"""Step 44.3c regression and archive checks. No live tools or speed targets."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reintegration_report as reader
from reintegration_report import ARCHIVE, PRIOR, fresh, read, run, study


class Inputs(unittest.TestCase):
    def test_seeds(self):
        text = ("logibra-holdout-44"+study.PARENT).encode("ascii")
        seed = int.from_bytes(hashlib.sha256(text).digest()[:8],"big")
        self.assertEqual(study.SEEDS,{"mixed":44303,"holdout":seed})
        self.assertTrue(set(study.SEEDS.values()).isdisjoint(reader.cases.SEEDS.values()))

    def test_disjoint_requests(self):
        rows = [row for row in read(PRIOR/"native.jsonl") if row.get("stage")=="cell"]
        for group,count in (("scale",72),("mixed",30),("holdout",30)):
            self.assertEqual(len({r["request"] for r in rows if r["group"]==group}),count)
        earlier = {r["request"] for r in rows}
        cases = list(fresh.cells())
        keys = {run.digest(reader.history.messages(request)) for *_,request in cases}
        self.assertEqual((len(cases),len(keys),len(earlier)),(60,60,132))
        self.assertTrue(earlier.isdisjoint(keys))
        for group,offset in (("mixed",33),("holdout",43)):
            self.assertEqual([n for g,k,n,_ in cases if g==group and k=="bound"],
                             [offset,offset+1,offset+2])
            self.assertEqual(Counter(k for g,k,*_ in cases if g==group),
                             {k:3 for k in fresh.scale.SERIES})

    def test_graph_families(self):
        prior = {r["requests"] for r in read(PRIOR/"histories.jsonl") if r.get("stage")=="history"}
        sequences = list(fresh.histories())
        inputs = {run.digest(reader.history.messages(events)) for _,_,events,_ in sequences}
        self.assertEqual((len(sequences),len(inputs),len(prior)),(80,80,376))
        self.assertTrue(prior.isdisjoint(inputs))
        for group in study.SEEDS:
            families = Counter(name.split("-")[0] for g,name,_,_ in sequences if g==group)
            self.assertEqual(families,dict(diamond=8,alias=8,repeated=8,skew=8,irrelevant=8))

    def test_previous_transcripts(self):
        server,engine,*other = fresh.clients()
        old = read(HERE/"editor-recheck/sessions.jsonl")[1]
        fresh.validate(*server,old["responses"].encode())
        old = read(HERE/"utf8/lengths.jsonl")[1]["checks"]["fresh"]
        for name,query,answer in zip(("valid","malformed"),engine[2].split(b"\n")[:2],
                                    engine[3].split(b"\n")[:2],strict=True):
            self.assertEqual(run.digest(query+b"\n"),old[name]["input"])
            self.assertEqual(run.digest(answer+b"\n"),old[name]["output"])
        self.assertEqual(len({spec[2] for spec in (server,engine,*other)}),6)


class Recording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native,cls.histories,cls.sessions,cls.new = [
            read(ARCHIVE/(name+".jsonl")) for name in ("native","histories","stress","fresh")]

    def test_rebuild(self):
        result = reader.summary(ARCHIVE)
        self.assertEqual(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",
                         (ARCHIVE/"report.json").read_text())
        self.assertEqual(result["historical"]["cells"]["scale"],
                         {"ok":60,"partial-work":4,"resource_limit":10})
        for side in study.SIDES:
            self.assertEqual(result["stops"][side],dict(exchanges=7750,interrupts=500,
                                                         timeouts=750,rejections=500))

    def test_plausible_but_different_historical_result(self):
        # Matching each other on the same build is insufficient.
        for key,value in (("proof","f"*64),("bytes",90),("request","c"*64)):
            altered = self.native.copy()
            altered[33] = dict(altered[33],**{key:value})
            with self.assertRaisesRegex(ValueError,"changed answer"):
                reader.historical(altered,self.histories,self.sessions)
        history = self.histories.copy()
        history[300] = dict(history[300],answers="e"*64)
        with self.assertRaisesRegex(ValueError,"changed history"):
            reader.historical(self.native,history,self.sessions)
        rows = deepcopy(self.sessions)
        for r in rows:
            if "transcript" in r:
                r["transcript"] = "d"*64
        with self.assertRaisesRegex(ValueError,"changed stress"):
            reader.historical(self.native,self.histories,rows)

    def test_bad_new_question_and_evidence(self):
        rows = self.new[7:67]
        for change in (dict(request=self.native[33]["request"]),dict(proof=run.digest(b"")),
                       dict(costs={"original":rows[0]["costs"]["original"]}),dict(bytes=0)):
            with self.assertRaises(ValueError):
                reader.new_cells([dict(rows[0],**change),*rows[1:]],self.native)
        with self.assertRaises(ValueError):
            reader.new_cells(rows[:-1],self.native)

    def test_graph_state_and_reversal(self):
        for key in (0,1,4):
            rows = deepcopy(self.new[67:-1])
            observation = rows[0]["observations"][3]
            observation[key] = "unknown" if key==0 else observation[key]+1
            with self.assertRaisesRegex(ValueError,"graph observation"):
                reader.new_histories(rows,self.histories)

    def test_changed_response_even_with_correct_hash(self):
        for index in (0,1):
            rows = deepcopy(self.new[1:7])
            row = rows[index]
            row["output"] += "\n"
            for cost in row["costs"].values():
                cost["wire"] = run.digest(row["output"].encode())
            with self.assertRaises(ValueError):
                reader.clients(rows)

    def test_full_signal_schedule(self):
        for side in study.SIDES:
            for mode in ("engine","repl"):
                blocks = [r for r in self.sessions if r.get("mode")==mode and r["side"]==side]
                self.assertEqual(len(blocks),13)
                self.assertEqual(blocks[-1]["group_signals"],[False,True]*125)
                self.assertTrue(all(r["fds"]==[0,1,2] for r in blocks[:-1]))
                lengths = [len(t) for r in blocks[:-1] for t in r["times_ms"]]
                self.assertEqual((len(lengths),sum(lengths)),(3000,4000 if mode=="engine" else 3750))
        rows = deepcopy(self.sessions)
        first = rows[0]["times_ms"]
        first[0],first[2] = first[2],first[0]
        with self.assertRaisesRegex(ValueError,"position"):
            reader.stops(rows)
        with self.assertRaises(ValueError):
            reader.stops(read(PRIOR/"short.jsonl"))

    def test_metadata_and_schedule(self):
        stages = {k:read(ARCHIVE/"meta"/(k+".jsonl")) for k in study.STAGES}
        for key,value in (("stage","missing"),("sources",{}),("seeds",{}),("revisions",[])):
            changed = deepcopy(stages)
            changed["fresh"][0][key] = value
            with self.assertRaises(ValueError):
                reader.stages(changed)
        start,end = stages["grids"]
        stages["repeat"][0]["start"] = start["start"]
        stages["repeat"][1] = end
        with self.assertRaisesRegex(ValueError,"overlap"):
            reader.stages(stages)

    def test_archive_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for name in reader.FILES:
                (folder/name).parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ARCHIVE/name,folder/name)
            path = folder/"fresh.jsonl"
            path.write_bytes(path.read_bytes().replace(b'"peak_kib":',b'"peak_kib": ',1))
            with self.assertRaisesRegex(ValueError,"changed Step"):
                reader.summary(folder)


if __name__=="__main__":
    unittest.main()
