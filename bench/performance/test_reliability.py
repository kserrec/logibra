"""Step 44.4a. Protect comparisons, not particular clock speeds on the test host."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reliability_report as review
from reliability_report import final, encode, run


class FreshAssembly(unittest.TestCase):
    def test_cpu_snapshots_must_advance(self):
        for name in ("forward","reverse"):
            head = final.read(final.ARCHIVE/(name+".jsonl"))[0]
            first,last = head["ticks"]
            other = next(k for k in first if int(k)!=head["selected"])
            # Reverse a nonselected CPU without changing its idle ratio.
            # Equal ticks here would also trigger division by zero.
            mixed = [{**first,other:last[other]},{**last,other:first[other]}]
            for ticks in ([last,first],[first,first],mixed):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError,"CPU interval"):
                    final.placement(dict(head,ticks=ticks),head["allowed"])

    def test_executable_in_different_role(self):
        original = final.load(final.ARCHIVE/"profile.json")
        for side in "ABCD":
            meta = deepcopy(original)
            other = "B" if side=="A" else "A"
            images = meta["builds"][side]["executables"]
            images[run.PROBE] = meta["builds"][other]["executables"][run.ENGINE]
            with self.subTest(side=side), self.assertRaisesRegex(ValueError,"image role"):
                final.environment(meta)

    def test_cpu_cost_may_not_exceed_process(self):
        rows = final.read(final.ARCHIVE/"applications.jsonl")[11:265]
        old = final.cases.previous()[0]
        for side,index in (("original",0),("reviewed",-1)):
            changed = deepcopy(rows)
            item = changed[index]["costs"][side]
            item["cpu_ms"] = item["process_ms"]+1
            with self.subTest(side=side), self.assertRaisesRegex(ValueError,"cell resources"):
                final.cells(changed,old)

    def test_series_must_fit_both_types_of_process(self):
        rows = final.read(final.ARCHIVE/"applications.jsonl")
        sessions = sum(c["wall_ms"] for r in rows[1:11] for c in r["costs"].values())
        cells = sum(c["process_ms"] for r in rows[11:265] for c in r["costs"].values())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for limit in (sessions,cells):
                rows[-1]["seconds"] = limit/1000
                (folder/"applications.jsonl").write_text("".join(encode(r)+"\n" for r in rows))
                with self.assertRaisesRegex(ValueError,"applications shorter"):
                    final.series(folder,"applications",rows[0]["builds"],1800)


class Recheck(unittest.TestCase):
    def test_substituted_join_build_or_proof(self):
        original,guarded = [final.read(review.ARCHIVE/name) for name in review.FILES[:2]]
        for side in ("indexed-fallback","delta-fallback"):
            pos = next(i for i,r in enumerate(guarded) if r.get("side")==side)
            end = next(i for i,r in enumerate(guarded) if r.get("completed")==side)
            for key,value in (("proof","a"*64),("bytes",guarded[pos]["bytes"]+1)):
                with self.subTest(side=side,field=key):
                    bad = guarded.copy()
                    bad[pos] = dict(guarded[pos],**{key:value})
                    with self.assertRaisesRegex(ValueError,"unexpected join result"):
                        review.join_grid(original,bad)
            for key in ("support","ask","observer"):
                bad = deepcopy(guarded)
                bad[end]["build"][key] = original[72]["build"][key]
                with self.subTest(side=side,field=key), self.assertRaisesRegex(ValueError,"join "):
                    review.join_grid(original,bad)

    def test_contradictory_success_reused_probe_and_deadline(self):
        rows = final.read(review.ARCHIVE/"clock.jsonl")
        bad = deepcopy(rows)
        bad[1]["exit"] = 0
        bad[1]["output"][0] = "safe contract: 16 passed, 0 failed"
        with self.assertRaisesRegex(ValueError,"safe suite"):
            review.clocks(bad)
        bad = deepcopy(rows)
        bad[0]["probe"]["executables"][run.PROBE] = bad[0]["tests"][review.trial.COSTS]
        with self.assertRaisesRegex(ValueError,"image role"):
            review.clocks(bad)
        for item in rows[8]["rows"]:
            item["wall"] = 8
        with self.assertRaisesRegex(ValueError,"quartet deadline"):
            review.clocks(rows)

    def test_nested_rule_name(self):
        rows = final.read(review.ARCHIVE/"closures.jsonl")
        for rule in ("add","donate"):
            bad = deepcopy(rows)
            bad[0]["inputs"][0].append(["Tfl__Rules."+rule+".(fun).replace","other",1])
            with self.assertRaisesRegex(ValueError,"misclassified rule"):
                review.stacks(bad,bad[0]["cpu"],True)

    def test_disconnected_condition_and_non_loop(self):
        original,guarded = [final.read(review.ARCHIVE/name) for name in review.FILES[:2]]
        result = review.join_grid(original,guarded)
        for side in ("indexed","delta"):
            self.assertEqual(result[side]["counts"],dict(wrong=4,internal=4,matched=64))
            self.assertEqual(result[side+"-fallback"]["counts"],dict(matched=72))
        for row in original:
            if "case" not in row or not row["case"].startswith("separate-4+"):
                continue
            positive = row["case"].endswith("10")
            if row["side"]=="release" and row["case"][-1]=="0":
                self.assertEqual(row["answer"]["rows"][2],
                                 ["u0 u2","supported-only" if positive else "neither"])
            if "proof" not in row:
                # Reinsert a real pre-guard answer under the right
                # request and fallback name. Include both failure modes.
                side = row["side"]+"-fallback"
                i = next(i for i,r in enumerate(guarded) if r.get("side")==side and r["case"]==row["case"])
                broken = guarded.copy()
                broken[i] = dict(row,side=side)
                with self.subTest(side=side,case=row["case"]), self.assertRaisesRegex(
                        ValueError,"unexpected join result"):
                    review.join_grid(original,broken)

    def test_wrong_refusal_is_not_a_slow_refusal(self):
        rows = final.read(review.ARCHIVE/"clock.jsonl")
        rows[8]["rows"][2]["refusal"] = False
        with self.assertRaisesRegex(ValueError,"search observation"):
            review.clocks(rows)

    def test_confounded_work_or_wrong_batch(self):
        rows = final.read(review.ARCHIVE/"clock.jsonl")[26:-1]
        for side in ("L","N","H"):
            samples = deepcopy(rows)
            item = next(r for r in samples if r.get("side")==side)
            item["batch"] += 1
            with self.assertRaisesRegex(ValueError,"batch or answer"):
                review.batches(samples)
        rows[-2]["answer"]["work"] += 1
        with self.assertRaisesRegex(ValueError,"batch or answer"):
            review.batches(rows)

    def test_control_veto_and_direction(self):
        results = review.historical()
        for ratio in review.RATIOS:
            result = results[str(ratio)]
            self.assertEqual(result["recorded"],dict(inconclusive=192))
            self.assertEqual(result["ideal"],"gain" if ratio<1 else
                             "investigate" if ratio>1 else "no confirmed gain")
        # In the real recording every control vetoes the decision. Make
        # the two references distinguishable and remove noise so scaling
        # the wrong role or forgetting to change the cost becomes visible.
        clean = {"case":{(i,s):{"wall_ms":140 if s=="C" else 100}
                         for s in "ABCD" for i in range(9)}}
        with patch.object(final,"samples",return_value=clean):
            measured = review.historical()
        self.assertEqual(measured["0.9"]["recorded"],dict(gain=2))
        self.assertEqual(measured["1"]["recorded"],{"no confirmed gain":1,"gain":1})
        self.assertEqual(measured["1.25"]["recorded"],dict(investigate=1,gain=1))
        self.assertEqual(measured["2"]["recorded"],dict(investigate=2))

    def test_archived_report(self):
        report = review.summary(review.ARCHIVE)
        self.assertEqual((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode(),
                         (review.ARCHIVE/"report.json").read_bytes())


if __name__=="__main__":
    unittest.main()
