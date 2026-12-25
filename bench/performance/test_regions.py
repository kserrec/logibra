"""Step 43.1. Offline, including negative controls on archived records."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import regions_report as reader
from regions_report import trial,run,cases,oracle
from common import encode

ARCHIVE = HERE/"regions"


class Controls(unittest.TestCase):
    def test_all_three_count_assignments(self):
        for i,(low,high) in enumerate(((0,5),(1,4),(5,7))):
            states = cases.triples(i)
            self.assertEqual(set(map(sum,states)),set(range(low,high+1)))
        self.assertFalse(cases.triples(3))

    def test_exhaustive_includes_empty_and_all_false(self):
        data = {name:cases.exhaustive(name,j,want) for name,j,want,_ in cases.jobs()}
        self.assertEqual(sum(bool(x) for x in data.values()),24)
        self.assertEqual(data["tight-width-4"],dict(limit=5,populations=435897,question=146337,denial=0))
        self.assertEqual(data["outside"]["question"],35)
        self.assertEqual(data["parity"]["question"],0)
        self.assertEqual(data["impossible"]["denial"],0)
        self.assertEqual(data["repeat-128"],data["tight-bound-1"])
        self.assertEqual(data["width-1"]["populations"],5)
        self.assertIsNone(data["large"])

    def test_grid_and_alternation(self):
        self.assertEqual(sum(1 for _ in trial.schedule()),1800)
        self.assertEqual({n for n,j,_,_ in cases.jobs() if n in cases.SCALE},set(cases.SCALE))
        for name in ("width-13","tight-width-8","bound-256","singular"):
            seq = [s["build"] for j,s in trial.schedule() if s["name"]==name]
            self.assertEqual(seq,[b for o in range(2) for i in range(9)
                                  for b in ("original","reviewed")[::(-1)**(o+i)]])


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {m:reader.read(ARCHIVE,m) for m in reader.ARCHIVES}
        cls.spec = {n:(j,want) for n,j,want,_ in cases.jobs()}
        cls.cases = {r["name"]:r["result"] for r in cls.data["check"][1:-1]}
        cls.summary = reader.answers(cls.data["check"][1:-1])

    def test_comparison(self):
        d = reader.validate(ARCHIVE)["cases"]
        self.assertEqual(len(d),50)
        self.assertEqual(sum("work" in v for v in d.values()),43)
        self.assertEqual(d["width-13"]["events"]["completed"],16384)
        self.assertEqual(d["width-13"]["events"]["singles"],2)
        self.assertEqual(d["width-14"]["events"]["visited"],d["width-14"]["events"]["completed"]+1)
        self.assertNotIn("visited",d["width-16"]["events"])
        self.assertEqual(d["tight-width-8"]["stopped"],"search")
        self.assertNotIn("replay.wall_ms",d["tight-width-8"]["costs"])
        self.assertEqual(d["tight-width-6"]["closures"],[(244,64,6)])
        self.assertEqual(d["repeat-128"]["closures"],d["tight-bound-1"]["closures"])
        self.assertEqual(d["large"]["bits"],40)

    def reject(self,name,mutate):
        wire = json.loads(self.cases[name]["wire"])
        mutate(wire["evidence"][1])
        with self.assertRaises(ValueError):
            oracle.certificate(*self.spec[name],encode(wire))

    def test_invalid_model_and_wrong_polarity(self):
        for change in (dict(size=0),dict(size=True),dict(size=2**62),dict(classes=["Badge","Badge"]),
                       dict(classes=["Ghost"]),dict(classes=["Badge","Applicant","Diploma"]),dict(size=1)):
            self.reject("bound-1",lambda c:c["answer"][1]["positive"][1][0].update(change))
        self.reject("bound-1",lambda c:c["answer"][1].update(negative=c["answer"][1]["positive"]))
        self.reject("outside",lambda c:c["answer"][1]["base"][0].update(classes=["A"]))

    def test_missing_or_invented_states(self):
        for name in ("tight-bound-1","parity","impossible","equal"):
            def refutation(c):
                kind,a = c["answer"]
                if kind=="Inconsistent":
                    return a
                return a["negative" if name=="parity" else "positive"][1]
            for edit in (lambda p:p.pop(),lambda p:p[0].reverse(),lambda p:p[0].pop(0),
                         lambda p:p[0].append(p[0][0]),lambda p:p[0][0].pop(),
                         lambda p:p[0].append([0]*len(p[0][0]))):
                self.reject(name,lambda c:edit(refutation(c)))
        self.reject("equal",lambda c:c["answer"][1]["positive"][1].reverse())

    def test_request_provenance_and_profile(self):
        self.reject("repeat-4",lambda c:c["premises"].reverse())
        self.reject("equal",lambda c:c.update(domain=["Finite"]))
        self.reject("equal",lambda c:c["goal"]["span"]["start_pos"].update(column=0))
        self.reject("equal",lambda c:c["goal"]["written"][1].update(body="+B+A"))
        with self.assertRaisesRegex(ValueError,"wrong request"):
            oracle.certificate(*self.spec["bound-2"],self.cases["bound-1"]["wire"])

    def test_refusal_not_a_verdict(self):
        for name in ("width-16","over","singular","tight-width-8"):
            for key,x in (("status","no"),("wire",""),("work",1),("message","")):
                with self.assertRaises(ValueError):
                    oracle.verify(name,*self.spec[name],dict(self.cases[name],**{key:x}))

    def test_build_roles_and_stamps(self):
        for field in ("clients","builds","private","sources"):
            m = deepcopy(self.data["check"][0])
            if field=="clients":
                m[field]["timed"] = m[field]["original"]
            elif field=="private":
                m[field]["observed"] = m[field]["timed"]
            elif field=="builds":
                m[field]["observed"]["instrumented"] = False
            else:
                del m[field]["regions_probe.ml"]
            with self.assertRaises(ValueError):
                reader.header(m,"check")

    def test_drift_in_charges_and_diagnostics(self):
        for name,key in (("equal","work"),("width-1","verify_work"),("singular","message")):
            rows = deepcopy(self.data["check"][1:-1])
            result = next(r["result"] for r in rows if r["name"]==name)
            result[key] += "!" if key=="message" else 1
            with self.assertRaises(ValueError):
                reader.answers(rows)

    def test_traces_agree_with_actual_proofs(self):
        for k in ("check_states","check_transitions","check_sums","check_kept","visited","completed"):
            r = next(r for r in self.data["profile"][1:-1] if r["name"]=="tight-width-6")
            p = deepcopy(r["profile"])
            p["events"][k] += 1
            with self.assertRaises(ValueError):
                reader.trace(self.spec[r["name"]][0],self.summary[r["name"]],p)

    def test_profiles_need_all_stages_and_unmodified_work(self):
        rows = self.data["profile"][1:-1]
        for edit in (lambda r:r["profile"]["stages"].pop("single"),
                     lambda r:r["profile"]["stages"]["search"].update(work=1),
                     lambda r:r["profile"]["events"].update(visited=1),
                     lambda r:r.update(cpu_ms=1e9),lambda r:r.update(process_ms=0)):
            sample = deepcopy(rows[1])
            edit(sample)
            with self.assertRaises(ValueError):
                reader.profiles([rows[0],sample,*rows[2:]],deepcopy(self.summary),900)

    def test_timing_order_bounds_and_associations(self):
        rows = self.data["cost"][1:-1]
        for key,v in (("batch",True),("order",False),("build","reviewed"),("response","a"*64),
                      ("input","b"*64),("peak",1),("live",10**15),("process_ms",float("inf"))):
            with self.assertRaises(ValueError):
                reader.costs([dict(rows[0],**{key:v}),*rows[1:]],self.summary,900)
        for broken in (rows[1:],rows[:-1],rows[::-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):
                reader.costs(broken,self.summary,900)
        with self.assertRaisesRegex(ValueError,"duration"):
            reader.costs(rows,self.summary,.0001)

    def test_clock_order_and_process_limit(self):
        for key in ("order","clock"):
            rows = deepcopy(self.data["clock"])
            if key=="order":
                rows[1]["first"]="wrapped"
            else:
                rows[1]["wrapped"]["inside_us"]=1201
            with self.assertRaises(ValueError):
                reader.overhead(rows,self.data["check"][0])

    def test_rehashed_and_truncated_archives(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            for mode,rows in self.data.items():
                path = d/(mode+".jsonl")
                for change in (rows[:-1],rows[:2]+rows[1:]):
                    raw = "".join(encode(row)+"\n" for row in change).encode()
                    path.write_bytes(raw)
                    path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
                    with self.assertRaises(ValueError):
                        reader.read(d,mode)


if __name__=="__main__":
    unittest.main()
