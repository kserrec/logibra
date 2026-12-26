"""Step 44.4. Challenge final comparison claims without depending on machine speed."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import confirmation_report as reader
from confirmation_report import ARCHIVE, cases, encode, load, read, run


def records(name):
    return read(ARCHIVE/(name+".jsonl"))


class Installed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for mode in ("clean","comparisons","packages"):
            name = mode+".jsonl"
            shutil.copyfile(ARCHIVE/name,self.folder/name)
        self.platform = load(ARCHIVE/"profile.json")["platform"]
        reader.installation(self.folder,self.platform)

    def reject(self,mode,edit,reason):
        rows = records(mode)
        edit(rows)
        path = self.folder/(mode+".jsonl")
        try:
            path.write_text("".join(encode(r)+"\n" for r in rows))
            with self.assertRaisesRegex(ValueError,reason):
                reader.installation(self.folder,self.platform)
        finally:
            shutil.copyfile(ARCHIVE/path.name,path)

    def test_record_that_replays_only_against_its_own_question(self):
        def accepted(rows):
            rows[-1]["readers"][2][-1] = "yes"
        self.reject("packages",accepted,"installed project")
        self.reject("packages",lambda r:r[-1].update(stale=r[-1]["pin"]),"installed project")

    def test_program_substituted_under_correct_parent(self):
        def swap(rows):
            rows[3]["programs"]["bin/tfl"] = rows[1]["programs"]["bin/tfl"]
        self.reject("packages",swap,"release bytes")

    def test_passing_checks_of_other_archive(self):
        for mode in ("clean","comparisons"):
            for index,side in enumerate(("tag","base","parent"),1):
                with self.subTest(mode=mode,side=side):
                    def substitute(rows):
                        self.assertEqual(rows[index]["side"],side)
                        rows[index]["archive"] = rows[index%3+1]["archive"]
                    self.reject(mode,substitute,"distribution check")


class Inputs(unittest.TestCase):
    def test_separate_reserved_inputs(self):
        self.assertEqual(cases.SEEDS,dict(holdout=182546787273309552,final=13797967671727097471))
        self.assertEqual(cases.predictions(),reader.review.INPUTS)

    def test_true_answer_for_wrong_request(self):
        rows = records("questions")[1:-1]
        a,b = [r for r in rows if r.get("family")=="ranks" and r["want"]=="yes"][:2]
        self.assertNotEqual(a["request"],b["request"])
        a["result"] = b["result"]
        with self.assertRaisesRegex(ValueError,"wrong request"):
            reader.questions(rows)

    def test_previous_answer_for_current_seed(self):
        rows = records("applications")[11:265]
        rows[-1]["request"] = rows[0]["request"]
        with self.assertRaisesRegex(ValueError,"cell input"):
            reader.cells(rows,cases.previous()[0])

    def test_inconsistent_charge_on_return_to_same_version(self):
        rows = records("applications")[265:-1]
        events = next(cases.histories())[2]
        seen = set()
        for i,event in enumerate(events):
            if event["source"] in seen:
                rows[456]["observations"][i][1] -= 1
                break
            seen.add(event["source"])
        else:
            self.fail("expected a repeated source")
        with self.assertRaisesRegex(ValueError,"graph observation"):
            reader.histories(rows,cases.previous()[1])

    def test_successful_exit_with_lost_coverage(self):
        data = load(ARCHIVE/"gates.json")
        data["checks"]["differential"]["output"].pop()
        with self.assertRaisesRegex(ValueError,"groups or coverage"):
            reader.gates.validate(data)


class Measurement(unittest.TestCase):
    def test_rotation_and_control_noise(self):
        for order,first in (("forward","ABCDBCDA"),("reverse","DCBAADCB")):
            launches = list(reader.profile.launches(order))
            self.assertEqual("".join(s for _,s in launches[:8]),first)
            self.assertEqual(sorted(launches),[(i,s) for i in range(9) for s in "ABCD"])
        # D is faster than A but slower than C. Changing B alone may
        # invalidate both judgments. Never average the two references.
        group = {(i,s):v for i in range(9) for s,v in zip("ABCD",[100,100,70,85])}
        def decision(s):
            orders = [{k:{"m":v} for k,v in group.items()} for _ in range(2)]
            return reader.score(orders,"m",s)["decision"]
        self.assertEqual(decision("A"),"gain")
        self.assertEqual(decision("C"),"investigate")
        group[1,"B"] = group[2,"B"] = 111
        for side in "AC":
            self.assertEqual(decision(side),"inconclusive")
        group[1,"B"] = group[2,"B"] = 100
        group[0,"A"] = 0
        self.assertEqual(decision("C"),"inconclusive")

    def test_mixed_clocks_cannot_fit_inside_child(self):
        head,*rows = records("forward")[:-1]
        row = rows[0]
        row["process_ms"] = 100
        for stage in row["stages"].values():
            stage.update(cpu_ms=.01,wall_ms=.01)
        # The two batches together need at least 128 ms. Neither
        # sum taken over a single clock detects the contradiction.
        row["stages"]["compile"]["wall_ms"] = 2
        row["stages"]["solve"]["cpu_ms"] = 2
        with self.assertRaisesRegex(ValueError,"shorter than sequential stages"):
            reader.samples(head,rows,load(ARCHIVE/"profile.json"),"forward")

    def test_refusal_partial_and_replay(self):
        head,*rows = records("reverse")[:-1]
        meta = load(ARCHIVE/"profile.json")
        for name,edit in (("path-16",dict(status="ok")),("people-64",dict(rows=64)),
                          ("cycle-8",dict(work=1))):
            changed = deepcopy(rows)
            next(r for r in changed if r["case"]==name)["answer"].update(edit)
            with self.assertRaisesRegex(ValueError,"answer"):
                reader.samples(head,changed,meta,"reverse")
        next(r for r in rows if r["case"]=="people-64")["cross"] = None
        with self.assertRaisesRegex(ValueError,"replay"):
            reader.samples(head,rows,meta,"reverse")

    def test_mixed_runs_and_aborted_order(self):
        name = "forward.jsonl"
        rows = records("forward")
        token = run.digest((ARCHIVE/"profile.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ARCHIVE/name,root/name)
            with self.assertRaisesRegex(ValueError,"series or deadline"):
                reader.series(root,"forward","f"*64,900)
            for fields in (dict(seconds=901),dict(completed=False),dict(timeout=True)):
                (root/name).write_text("".join(encode(r)+"\n" for r in
                                             [*rows[:-1],dict(rows[-1],**fields)]))
                with self.assertRaises(ValueError):
                    reader.series(root,"forward",token,900)

    def test_saved_measurement_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in reader.FILES:
                shutil.copyfile(ARCHIVE/name,folder/name)
            rows = records("forward")
            rows[1]["peak_kib"] += 4
            (folder/"forward.jsonl").write_text("".join(encode(r)+"\n" for r in rows))
            with self.assertRaisesRegex(ValueError,"changed final archive"):
                reader.summary(folder)

    def test_rebuild_report(self):
        summary = reader.summary(ARCHIVE)
        expected = json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        self.assertEqual(expected.encode(),(ARCHIVE/"report.json").read_bytes())


if __name__=="__main__":
    unittest.main()
