"""Step 44.3a offline regressions. No host-speed assertions."""
from copy import deepcopy
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import editor_recheck_report as reader
from editor_recheck_report import cases, encode, report, sessions, study

DATA = HERE/"editor-recheck"


class EditorRecheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {k:report.read(DATA/(k+".jsonl")) for k in reader.MODES}
        cls.result = reader.read(DATA)
        cls.images = reader.controls(cls.data["builds"])

    def test_saved_report(self):
        self.assertEqual(encode(self.result)+"\n",(DATA/"report.json").read_text())
        self.assertEqual(len(self.result["calls"]),21)
        self.assertEqual(sum(self.result["outcomes"].values()),116)

    def test_independent_pairs(self):
        # Collect observations directly by their labels rather than
        # through the scheduling or calibration code.
        lookup = {}
        for key,rows in (("calls",self.data["calls"][2:-1]),
                         ("server",self.data["sessions"][3:-1])):
            for row in rows:
                name,repeat,arm,order,pair,side = row["key"]
                label = name,arm,order,pair,side
                self.assertNotIn(label,lookup)
                values = dict(wall_ms=row["wall_ms"],peak_kib=row["peak_kib"],
                              cpu_ms=1000*(row["user_s"]+row["system_s"])) if key=="server" else {
                                  **row["stage"],"peak_kib":row["peak_kib"],"live_words":row["live_words"]}
                if key=="server":
                    for n,point in enumerate(("opened","replaced","invalidated","errors",
                                              "repaired","closed","reopened","closed_again")):
                        values[point] = max(row["live"][8*i+n] for i in range(32))
                lookup[label] = values
        self.assertEqual(len(lookup),22*72)
        for name,metrics in {**self.result["calls"],"server":self.result["server"]}.items():
            for metric,result in metrics.items():
                bands,ratios = [],[]
                for order in (0,1):
                    def vals(arm,side):
                        return [lookup[name,arm,order,i,side][metric] for i in range(9)]
                    base = vals("control","fixed")
                    peers = vals("control","parent")
                    bands.append(sorted(abs(b-a)/a for a,b in zip(base,peers))[7])
                    observed = [v/r for v,r in zip(vals("trial","trial"),vals("trial","parent"))]
                    ratios.append(observed)
                    self.assertEqual(median(observed),result["series"][order]["median_ratio"])
                margin = max(.05,*bands)
                if margin>.10:
                    decision = "inconclusive"
                elif any(median(v)>1+margin for v in ratios):
                    decision = "investigate"
                elif all(median(v)<1-margin and sorted(v)[7]<1 for v in ratios):
                    decision = "gain"
                else:
                    decision = "no confirmed gain"
                self.assertEqual(result["control"]["noise"],max(bands))
                self.assertEqual(result["decision"],decision,(name,metric))

    def test_reject_edited_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for name in reader.MODES:
                path = DATA/(name+".jsonl")
                (copy/path.name).write_bytes(path.read_bytes())
            rows = deepcopy(self.data["sessions"])
            rows[3]["live"][0] += 1
            (copy/"sessions.jsonl").write_text("".join(encode(r)+"\n" for r in rows))
            with self.assertRaises(ValueError):
                reader.read(copy)

    def test_missing_swapped_and_invalid_calls(self):
        rows = self.data["calls"]
        for wrong in (rows[:2]+rows[3:], rows[:2]+[rows[3],rows[2]]+rows[4:],
                      rows[:2]+[dict(rows[2],binary=rows[3]["binary"]+"x")]+rows[3:],
                      rows[:2]+[dict(rows[2],batch=65536)]+rows[3:],
                      rows[:2]+[dict(rows[2],process_ms=0.001)]+rows[3:]):
            with self.assertRaises(ValueError):
                reader.native(wrong,self.images)

    def test_integrity_and_selection(self):
        rows = self.data["builds"]
        with self.assertRaises(ValueError):
            reader.controls(rows[:3]+[dict(rows[3],editor=rows[2]["editor"])]+rows[4:])
        for data in self.data.values():
            with self.assertRaises(ValueError):
                reader.envelope(data[:-1]+[dict(data[-1],timeout=True)],data[0]["mode"])
        rows = deepcopy(self.data["calls"])
        rows[1]["selected"] = -1
        with self.assertRaises(ValueError):
            reader.envelope(rows,"calls")
        self.assertEqual(study.select_cpu([{"4":[0]*8,"2":[0]*8},
            {"4":[0,0,0,7,0,0,0,0],"2":[0,0,0,5,0,0,0,0]}],[4,2]),2)

    def test_frame_structure_and_state(self):
        raw = self.data["sessions"][1]["responses"].encode()
        _,expected,_ = sessions.transcript()
        self.assertEqual(len(expected),578)
        sessions.validate(raw,expected)
        for bad in (raw[:-1],raw+b"\n",raw.replace(b"Length",b"lengTH",1)):
            with self.assertRaises(ValueError):
                sessions.validate(bad,expected)
        frames = []
        while raw:
            header,raw = raw.split(b"\r\n\r\n",1)
            n = int(header.split()[1])
            frames.append(json.loads(raw[:n]))
            raw = raw[n:]
        for i in (2,4,7,10,13,14):
            # Recompute the framing so each mutation is still valid JSON-RPC.
            wrong = deepcopy(frames)
            if "params" in wrong[i]:
                wrong[i]["params"]["version"] = 91
            elif wrong[i]["result"] is None:
                wrong[i]["result"] = frames[2]["result"]
            else:
                wrong[i]["result"]["range"]["end"]["character"] += 1
            with self.assertRaises(ValueError):
                sessions.validate(b"".join(map(sessions.frame,wrong)),expected)

    def test_changed_observer_or_missing_close(self):
        rows = self.data["sessions"]
        for change in (dict(observed="9"*64),dict(server=rows[3]["observer"]),
                       dict(live=rows[3]["live"][:-1]),dict(peak_kib=768*1024+1)):
            with self.assertRaises(ValueError):
                reader.server(rows[:3]+[dict(rows[3],**change)]+rows[4:],self.images)

    def test_long_session_gate(self):
        safe = {"decision":"no confirmed gain","control":{"margin":.05}}
        good = {t:{"allocated":{"decision":"gain"},"wall_ms":{"decision":"gain"}}
                for t in cases.TARGETS}
        server = {"closed_again":safe}
        self.assertEqual(reader.verdict(good,server,[1,1,1])["decision"],"reprofile")
        self.assertEqual(reader.verdict(good,server,[1,1,1.06])["decision"],"private")
        for blocker in ("investigate","inconclusive"):
            denied = dict(good,tiny={"cpu_ms":{"decision":blocker}})
            self.assertEqual(reader.verdict(denied,server,[1,1,1])["decision"],"private")

    def test_positions_and_surrogates(self):
        for data,(locations,answers) in study.maps():
            self.assertEqual(len(locations),len(data["text"])+2)
            split = data["text"].index("\r\n")
            self.assertEqual(locations[split],locations[split+1])
            for col in (0,1,2,3):
                idx = data["cursors"].index(cases.point(2,col))
                offset = data["text"].index("\r😀")+1
                self.assertEqual(answers[idx],(offset,None,offset+1,offset+1)[col])


if __name__=="__main__":
    unittest.main()
