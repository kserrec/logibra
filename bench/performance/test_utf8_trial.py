"""Step 44.3b byte, cohort and decision checks. No CI timing assertions."""
from copy import deepcopy
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import utf8_report as reader
from utf8_report import trial, inputs, report, run, encode

DATA = HERE/"utf8"


class Encoding(unittest.TestCase):
    def test_only_the_guard(self):
        source = (HERE.parents[1]/"bin/runtime_json.ml").read_text()
        changed = trial.candidate(source)
        guard = "  if String.is_valid_utf_8 text then text else\n"
        self.assertEqual(changed.count(guard),1)
        self.assertEqual(changed.replace(guard,""),source)
        self.assertNotEqual(run.digest(changed.encode()),reader.old.WRITER)
        with self.assertRaises(ValueError):
            trial.candidate(changed)

    def test_oracle_examples(self):
        for data,want in ((b'\xc0\x80',r'\xC0\x80'),(b'\xed\xa0\x80',r'\xED\xA0\x80'),
                          (b'\xe2\x82a',r'\xE2\x82a'),(b'\xf4\x90\x80\x80',r'\xF4\x90\x80\x80'),
                          (b'\xff\xef\xbf\xbd',r'\xFF�'),(b'\xe2\x82\xac\x80',r'€\x80'),
                          ('😀é\x7f'.encode(),'😀é\x7f')):
            self.assertEqual(inputs.escaped(data),want)

    def test_each_key_and_value(self):
        data,output = inputs.scalar_bytes()
        strings = [bytes.fromhex(line.decode()) for line in data.split(b"\n")[:-1]]
        self.assertEqual(strings[:256],list(map(bytes,([i] for i in range(256)))))
        lines = output.split(b"\n")
        self.assertEqual(lines[-2:], [b'"recovered"',b""])
        for original,wire in zip(strings,lines[:-2],strict=True):
            key = inputs.escaped(original)
            self.assertEqual(json.loads(wire,object_pairs_hook=list),
                             [(key,[key,[(key,key)]]),(key,None)])

    def test_fresh_inputs(self):
        valid,bad = inputs.fresh().values()
        self.assertEqual(valid[0][:-3]+b'\xff'+valid[0][-3:],bad[0])
        line = json.loads(valid[0])["program"]
        self.assertGreater(len(line.encode()),len(line))
        self.assertEqual(json.loads(valid[1])["statements"][0]["source_line"],line)
        error = json.loads(bad[1])["errors"][0]
        self.assertEqual(error["source_line"],line+r"\xFF")
        self.assertEqual(error["span"]["start"]["codepoint_offset"],len(line))


class Recording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {mode:report.read(DATA/(mode+".jsonl")) for mode in reader.MODES}
        cls.result = reader.read(DATA)
        cls.images,cls.checks = reader.controls(cls.data["builds"])
        cls.replies = reader.strings(cls.data["lengths"][1])

    def test_reproduce(self):
        self.assertEqual(encode(self.result)+"\n",(DATA/"report.json").read_text())
        self.assertEqual(sum(self.result["outcomes"].values()),179)

    def test_original_and_extra_lengths(self):
        for case,lengths in (("engine-large",[1,2,4,8,16,32]),
                             ("render-large",[1,2,4,8,16,32]),
                             ("render-search",[1,8,32,128,256,512])):
            rows = self.data["primary"][2:-1]+self.data["lengths"][3:-1]
            batches = [r["batch"] for r in rows if r["key"][0].split("/")[0]==case]
            self.assertEqual(sorted(batches),sorted(lengths*72))

    def test_independent_decisions(self):
        # Re-pair by labels and recompute the two bands and paired
        # medians without the collector's schedule or ratio helpers.
        for mode,start in (("primary",2),("lengths",3),("heap",2)):
            records = {}
            for row in self.data[mode][start:-1]:
                key = tuple(row["key"])
                self.assertNotIn(key,records)
                obs = {**row,**row.get("stage",{})}
                if mode=="heap":
                    obs["allocated"] /= row["count"]
                records[key] = obs
            for label,metrics in self.result[mode].items():
                for field,score in metrics.items():
                    bands,series = [],[]
                    for order in range(2):
                        def values(arm,side):
                            return [records[label,arm,order,i,side][field] for i in range(9)]
                        fixed,parent = values("control","fixed"),values("control","parent")
                        bands.append(sorted(abs(b-a)/a for a,b in zip(fixed,parent))[7])
                        a,b = values("trial","parent"),values("trial","trial")
                        ratio = [y/x for x,y in zip(a,b)]
                        series.append(ratio)
                        self.assertEqual(median(ratio),score["series"][order]["median_ratio"])
                        self.assertEqual(sum(y<x for x,y in zip(a,b)),score["series"][order]["lower"])
                    margin = max(.05,*bands)
                    if margin>.10:
                        decision = "inconclusive"
                    elif any(median(r)>1+margin for r in series):
                        decision = "investigate"
                    elif all(median(r)<1-margin and sorted(r)[7]<1 for r in series):
                        decision = "gain"
                    else:
                        decision = "no confirmed gain"
                    self.assertEqual(max(bands),score["control"]["noise"])
                    self.assertEqual(decision,score["decision"],(label,field))

    def test_wrong_writer_and_pipe(self):
        rows = self.data["builds"]
        with self.assertRaises(ValueError):
            reader.controls(rows[:3]+[dict(rows[3],runtime=reader.old.WRITER)]+rows[4:])
        rows = deepcopy(rows)
        rows[4]["paused"]["trial"]["engine-large"]["queued"] = 0
        with self.assertRaises(ValueError):
            reader.controls(rows)

    def test_different_evidence(self):
        for field in ("answers","names","input","fresh"):
            row = deepcopy(self.data["lengths"][1])
            row["checks"][field] = "incorrect"
            with self.assertRaises(ValueError):
                reader.strings(row)

    def test_missing_and_mixed_samples(self):
        rows = self.data["primary"]
        for bad in (rows[:2]+rows[3:],rows[:2]+[rows[3],rows[2]]+rows[4:],
                    rows[:2]+[dict(rows[2],batch=1)]+rows[3:]):
            with self.assertRaises(ValueError):
                reader.measured(bad,self.images,self.checks,False)
        for mode,rows in self.data.items():
            with self.assertRaises(ValueError):
                reader.envelope(mode,rows[:-1]+[dict(rows[-1],timeout=True)])

    def test_observer_identity_and_window(self):
        rows = self.data["heap"]
        for delta in (dict(binary=self.images["fixed"][run.ENGINE]),dict(count=1),
                      dict(reply="0"*64),dict(allocated=-1),dict(live_words=0),dict(major_gc=True)):
            with self.assertRaises(ValueError):
                reader.memory(rows[:2]+[dict(rows[2],**delta)]+rows[3:],
                              self.data["lengths"][1]["linked"],self.replies)

    def test_archive_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for mode,rows in self.data.items():
                with (folder/(mode+".jsonl")).open("x") as f:
                    for i,row in enumerate(rows):
                        altered = mode=="heap" and i==2
                        f.write(encode(dict(row,live_words=row["live_words"]+1) if altered else row)+"\n")
            with self.assertRaisesRegex(ValueError,"changed Step"):
                reader.read(folder)

    def test_additional_gate(self):
        gains = {k:{"wall_ms":{"decision":"gain"},"allocated":{"decision":"gain"}}
                 for k in reader.old.TARGETS}
        self.assertEqual(reader.verdict(gains,{}, {})["decision"],"reprofile")
        for reason in ("inconclusive","investigate"):
            extra = {"engine-large/32":{"peak_kib":{"decision":reason}}}
            for a,b in ((extra,{}),({},extra)):
                self.assertEqual(reader.verdict(gains,a,b)["decision"],"private")


if __name__=="__main__":
    unittest.main()
