"""Offline checks for the private Step 42.2 experiment. No timing assertions."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import suffix_report as reader
from suffix_report import trial, h, cases, run
from common import encode

ARCHIVE = HERE/"suffix"


class Reuse(unittest.TestCase):
    def model(self,parent=1,assignment=0):
        return ["rule"],["a","b"],[[("input",parent)],[("later",4)],[]],[[assignment],[],[]]

    def test_newest_parent_can_change_without_discarding_later_passes(self):
        self.assertEqual(reader.predict(self.model(),self.model(2)),"MHH")

    def test_first_support_changes_the_next_assignment_set(self):
        missing = self.model(None)
        missing[3][0].clear()
        for a,b in ((missing,self.model()),(self.model(),missing)):
            self.assertEqual(reader.predict(a,b),"MMM")

    def test_changed_fields_include_absence_and_newest_parent(self):
        before = [("x",1),("y",None),("y",None),("z",2)]
        after = [("x",None),("y",1),("y",1),("z",3)]
        self.assertEqual(reader.changes(before,after),dict(first=2,lost=1,replaced=1))
        for invalid in (before,after[:-1],after[::-1]):
            with self.assertRaises(ValueError):
                reader.changes(before,invalid)

    def test_count_cannot_identify_the_fired_set(self):
        a,b = self.model(),self.model(2,1)
        self.assertEqual(reader.predict(a,b),"MMM")
        self.assertEqual(reader.predict(b,a),"MMM")

    def test_reconsidered_pass_checks_its_own_reads(self):
        b = self.model(2)
        b[2][1] = [("later",5)]
        self.assertEqual(reader.predict(self.model(),b),"MMH")

    def test_domain_source_and_new_round(self):
        current = self.model()
        for field in (0,1):
            other = self.model()
            other[field][0] = "changed"
            self.assertEqual(reader.predict(other,current),"MMM")
        shorter = self.model()
        for field in (2,3):
            shorter[field].pop()
        self.assertEqual(reader.predict(shorter,current),"HHM")
        self.assertEqual(reader.predict(current,shorter),"HH")

    def test_coordinates_and_both_directions(self):
        histories = {name:events for name,events,_ in cases.histories()}
        batches = trial.batches()
        self.assertEqual({k:len(v) for k,v in batches.items()},dict(withdraw=64,remove=40,duplicate=40))
        for key,batch in batches.items():
            for n,(name,i,j,a,b) in enumerate(batch):
                self.assertEqual((histories[name][i],histories[name][j]),(a,b))
                self.assertEqual(a["client"],b["client"])
                self.assertEqual(a["rules"],b["rules"])
                self.assertNotEqual(a["source"],b["source"])
                if n%2==0:
                    self.assertEqual(b["kind"],key)
                    self.assertEqual(batch[n+1][:2],(name,j))
                    if key=="withdraw":
                        self.assertEqual((a["mask"]^b["mask"]).bit_count(),1)
                else:
                    self.assertEqual(b["source"].rstrip("\n"),batch[n-1][3]["source"].rstrip("\n"))
                    self.assertIn(b["kind"],("undo","retract"))

    def test_pair_order(self):
        order = list(trial.schedule())
        self.assertEqual(len(order),216)
        for i in range(0,216,2):
            a,b = order[i:i+2]
            names = ["original","reviewed"] if a["group"]=="control" else ["reviewed","selective"]
            if (a["repeat"]+a["series"])%2:
                names.reverse()
            self.assertEqual([a["build"],b["build"]],names)
            self.assertEqual(dict(a,build=b["build"]),b)


class Recordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = reader.read(ARCHIVE,"checks")
        cls.costs = reader.read(ARCHIVE,"costs")

    def test_validated_comparison(self):
        result = reader.validate(ARCHIVE)
        self.assertEqual(result["total"],dict(events=6528,passes=60637,old=30129,hits=33201,
                                               recovered=3072,empty=2872,reads=3488,
                                               first=2550,lost=2550,replaced=12798))
        self.assertEqual(set(result["metrics"]),set(trial.CASES))
        self.assertEqual(set(result["longer"]),set(trial.CASES))

    def test_longer_control_binds_cpu_and_batches(self):
        primary = self.costs[0]
        longer = reader.read(ARCHIVE,"longer")
        for change in (dict(affinity=primary["affinity"]),dict(extra={}),dict(mode="costs")):
            with self.assertRaises(ValueError):
                reader.check_longer(primary,dict(longer[0],**change))
        for a,b in zip(self.costs[1:-7],longer[1:-1],strict=True):
            self.assertEqual(b["batch"],12 if a["case"]=="withdraw" else 4)
            for k in ("case","group","series","repeat","build","work","requests"):
                self.assertEqual(a[k],b[k])

    def test_missing_and_spurious_hits(self):
        saved = trial.reference()[0]
        events = cases.payments(0)
        for before,after in (("H","M"),("M","H")):
            row = deepcopy(self.checks[3])
            k = next(i for i,t in enumerate(row["hits"]) if before in t)
            row["hits"][k] = row["hits"][k].replace(before,after,1)
            with self.assertRaisesRegex(ValueError,"pass decisions"):
                list(reader.compare(row,saved,events,None))

    def test_answers_and_requests_are_bound(self):
        for field in ("requests","answers"):
            row = dict(self.checks[3],**{field:"0"*64})
            with self.assertRaisesRegex(ValueError,"request or response"):
                list(reader.compare(row,trial.reference()[0],cases.payments(0),None))

    def test_reassigned_images_and_wrong_pins(self):
        for key in ("clients","private","builds"):
            meta = deepcopy(self.costs[0])
            if key=="clients":
                meta[key]["selective"][trial.TIMER] = meta[key]["reviewed"][trial.TIMER]
            elif key=="private":
                meta[key]["selective"]["fingerprint"] = meta["strict"]["fingerprint"]
            else:
                meta[key]["collide"]["instrumented"] = False
            with self.assertRaises(ValueError):
                reader.header(meta,"costs")

    def test_reject_changed_job_or_measurement(self):
        first = self.costs[1]
        expected = {k:v for k,v in first.items() if k not in ("live","peak","metrics")}
        for key in ("work","batch","build","series","repeat","requests","live","peak"):
            with self.assertRaises(ValueError):
                reader.measurement(dict(first,**{key:False}),expected)
        for key,value in (("allocated",0),("cpu_ms",12001),("wall_ms",float("nan")),("minor_gc",-1)):
            row = deepcopy(first)
            row["metrics"]["edit"][key] = value
            with self.assertRaises(ValueError):
                reader.measurement(row,expected)

    def test_heap_requires_all_checkpoints(self):
        heap = deepcopy(self.costs[-7:-1])
        heap[0]["heap"].pop(1)
        with self.assertRaises(ValueError):
            reader.heaps(heap)

    def test_interrupted_and_modified_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory/"costs.jsonl"
            rows = deepcopy(self.costs)
            rows[1]["metrics"]["edit"]["allocated"] += 1
            raw = b"".join(map(h.messages,rows))
            path.write_bytes(raw)
            path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            with self.assertRaisesRegex(ValueError,"archived"):
                reader.read(directory,"costs")
            path.write_text("\n".join(map(encode,rows[:-1]+[dict(completed=False,timeout=True)])))
            with self.assertRaisesRegex(ValueError,"timeout"):
                reader.read(directory,"costs")


if __name__=="__main__":
    unittest.main()
