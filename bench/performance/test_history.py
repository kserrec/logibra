"""Offline Step 42.1 checks. No speed assertions."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import history_report as reader
import history_cases as cases
import history_occurrences as occurrences
import history_trial as trial
import run

ARCHIVE = HERE/"history"


class Fixtures(unittest.TestCase):
    def apply(self,events):
        latest = {}
        for event in events:
            slot = event["client"]
            edit = event["edit"]
            if event["kind"]=="open":
                self.assertNotIn(slot,latest)
                self.assertIsNone(edit)
                latest[slot] = event["source"]
            elif event["kind"]=="invalid":
                self.assertEqual(edit[:2],["replace",1])
                self.assertTrue(edit[2].endswith("+"))
            elif edit is not None:
                lines = latest[slot].splitlines(keepends=True)
                if edit[0]=="replace":
                    _,n,text = edit
                    lines[n-1] = text+("\n" if lines[n-1].endswith("\n") else "")
                elif edit[0]=="add":
                    lines.extend(["\n",edit[1]])
                else:
                    self.assertEqual(edit[0],"retract")
                    lines.pop(edit[1]-1)
                latest[slot] = "".join(lines)
            else:
                self.assertIn(event["kind"],("amend","restore"))
            self.assertEqual(latest[slot],event["source"])

    def test_actual_edits_and_reverse_traversal(self):
        counts = Counter()
        for _,events,_ in cases.histories():
            self.apply(events)
            counts.update(e["kind"] for e in events)
        self.assertEqual((counts["withdraw"],counts["invalid"],counts["relocate"]),(2064,552,40))
        events = cases.long_run()
        self.apply(events)
        self.assertEqual(len(events),1026)
        self.assertEqual([e["client"] for e in events[2:514]],[0,1]*256)
        for slot in (0,1):
            ids = [cases.snapshot(e) for e in events if e["client"]==slot]
            self.assertEqual(ids,list(reversed(ids)))
            self.assertTrue(all(a!=b for a,b in zip(ids,ids[1:])))

    def test_all_observations_and_minimal_withdrawals_execute(self):
        lost = []
        for mask in range(256):
            events = cases.payments(mask)
            answers = []
            for v in (1,2):
                initial = events[v-1]
                self.assertEqual((initial["version"],initial["mask"]),(v,mask))
                answers.append(4 in cases.expected(v,mask))
                observed = [mask^e["mask"] for e in events
                            if e["client"]==v-1 and e["kind"]=="withdraw"]
                required = {1<<k for k in range(8) if (mask>>k)&1}
                for target in (4,5):
                    required.update(cases.dispute.truth(v,mask,target)[1])
                self.assertCountEqual(observed,required)
            if answers[0]!=answers[1]:
                self.assertEqual(answers,[True,False])
                lost.append(mask)
        self.assertEqual(lost,[77,109,205,237])

    def test_unchanged_state_loses_alternative_and_changes_cut(self):
        for v,reasons,cuts,after in ((1,[75,77],[1,6,8,64],"both"),
                                     (2,[75],[1,2,8,64],"opposed-only")):
            event = cases.invoice(v,239)
            self.assertEqual(cases.approval(event)[1],["both"])
            self.assertEqual(cases.dispute.truth(v,239,4),(reasons,cuts))
            self.assertEqual(cases.approval(cases.invoice(v,237))[1],[after])
        self.assertEqual(cases.snapshot(cases.invoice(1,239)),cases.snapshot(cases.invoice(2,239)))
        for v in (1,2):
            self.assertEqual(cases.dispute.truth(v,239,5),([160],[32,128]))

    def test_same_state_does_not_license_a_different_explanation(self):
        e = cases.invoice(1,239)
        steps,_ = cases.approval(e)
        data = dict(steps=steps,snapshot=cases.snapshot(e),state="both",assignments=2,
                    violations=[[i,0,[["?x","pay"]]] for i in (1,2)],locations=cases.locations(e["source"]))
        self.assertEqual(cases.inspect(e,None,data),"both")
        self.assertEqual(steps[-2][-1][-1][0],[["+Validated","pay"],11])
        for field in ("older","missing","location","snapshot","sign","binding"):
            row = deepcopy(data)
            if field=="older":
                row["steps"][-2][-1][-1][0][1] = 10
            elif field=="missing":
                del row["steps"][9]
            elif field=="location":
                row["locations"][-1][2][0] += 1
            elif field=="snapshot":
                row["snapshot"] = cases.snapshot(cases.invoice(1,237))
            elif field=="binding":
                row["violations"][1][2][0][1] = "other"
            else:
                row["violations"].pop()
            with self.subTest(field=field),self.assertRaises(ValueError):
                cases.inspect(e,None,row)

    def test_relations_and_codepoint_offsets(self):
        source = "-- 🦉\n@object a*\n@relation Likes 2\n±a*+(Likes±a*)"
        self.assertEqual(cases.locations(source),
                         [[1,"@object a*",[5,2,1],[15,2,11]],
                          [2,"±a*+(Likes±a*)",[34,4,1],[48,4,15]]])
        self.assertEqual(cases.locations(source,True)[1],
                         [2,"@relation Likes 2",[16,3,1],[33,3,18]])

    def test_identical_text_cannot_substitute_for_another_occurrence(self):
        fact = "±a*+Reader"
        source = fact+"\n"+fact
        def pos(line,column):
            return dict(codepoint_offset=(line-1)*11+column-1,line=line,column=column)
        steps = [dict(id=n,reason=["Written",dict(id=n,text=fact,
                      span=dict(start_pos=pos(n,1),end_pos=pos(n,11)))]) for n in (1,2)]
        self.assertEqual(occurrences.written(source,steps),2)
        for field in ("id","span","both"):
            changed = deepcopy(steps)
            first,last = [s["reason"][1] for s in changed]
            for key in (("id","span") if field=="both" else (field,)):
                first[key],last[key] = last[key],first[key]
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"written occurrence"):
                occurrences.written(source,changed)

    def test_new_round_and_dropped_round_are_different(self):
        events = cases.payments(3)
        cold = "-CCCCCCCCCC"
        before = "-RRHHH"
        after = "-RRHHHSSNNN"
        self.assertEqual(reader.suffix_counts(events[8:11],[before,before,after]),
                         {"discarded":0,"new":2})
        shrunk = reader.suffix_counts([events[0],events[8]],[cold,before])
        self.assertEqual((shrunk["discarded"],shrunk["revisited"],shrunk["new"]),(2,0,0))
        same = reader.suffix_counts([events[0],events[10]],[cold,after])
        self.assertEqual((same["discarded"],same["revisited"],same["new"]),(2,2,0))

    def test_first_support_changed_parent_and_discarded_suffix(self):
        before,after = cases.payments(239)[:2]
        domain,passes,state = reader.history(before,None)
        self.assertEqual(state,"both")
        self.assertEqual(reader.predict_trace(None,before,domain,passes),"-"+"C"*15)
        prior = before,domain,passes
        self.assertEqual(reader.predict_trace(prior,before,domain,passes),"+"+"H"*15)
        _,new_reads,_ = reader.history(after,None)
        self.assertEqual(reader.predict_trace(prior,after,domain,new_reads),"+HQHHHHQHRRHQHSS")
        alias = next(c for c in cases.model.seeded(40032) if c.family=="alias")
        original,_,split,*_ = cases.graph(alias)
        roots,history,_ = reader.history(original,alias)
        changed_domain,new_passes,_ = reader.history(split,alias)
        self.assertNotEqual(roots,changed_domain)
        self.assertEqual(reader.predict_trace((original,roots,history),split,changed_domain,new_passes),
                         "-"+"D"*len(new_passes))
        changed = deepcopy(passes)
        changed[0][0] = (changed[0][0][0],None)
        self.assertEqual(reader.predict_trace((before,domain,changed),before,domain,passes),
                         "+RHHHHSHHHHSHHHH")


class Recordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = reader.read(ARCHIVE,"first")
        cls.cost = reader.read(ARCHIVE,"costs")
        cls.targets = {"dispute":(cls.first[241]["observations"][0],cls.first[241]["observations"][8]),
                       "diamond":(cls.first[258]["observations"][0],cls.first[258]["observations"][2])}

    def test_both_complete_passes_and_all_53_controls(self):
        data = reader.validate(ARCHIVE)
        self.assertEqual(self.first[0]["strict"]["frozen_per_build"],53)
        self.assertEqual(data["families"]["approval"]["events"],6208)
        self.assertEqual(sum(g["events"] for g in data["families"].values()),6528)
        self.assertEqual(sum(g["H"] for g in data["families"].values()),30129)
        self.assertEqual(data["events"]["relocate"]["-"],40)
        self.assertEqual(data["events"]["relocate"]["H"],480)
        self.assertEqual(data["suffix"],dict(discarded=10181,revisited=8432,new=1749))
        self.assertEqual(set(data["timings"]),set(cases.TARGETS))
        for name in trial.BUILDS[:2]:
            self.assertEqual(len(data["heap"][name]),3)
            for case in cases.TARGETS:
                f = data["timings"][case][name]
                r = data["reverse"][case][name]
                self.assertNotEqual(f["work"],r["work"])
                self.assertEqual((f["work"],f["changed"]),(r["changed"],r["work"]))

    def test_archived_parent_occurrences(self):
        data = (ARCHIVE/"occurrences.jsonl").read_bytes()
        self.assertEqual(run.digest(data),"be5fec0224070de87c2120c172110fb782509bb17f488da48ff1dba3e794536d")
        rows = [trial.decode(line) for line in data.splitlines()]
        self.assertEqual(rows[0],dict(parent=trial.PARENT,client=self.first[0]["clients"]["reviewed"],
                         verifier=run.digest(Path(occurrences.__file__).read_bytes()),archive=reader.FROZEN))
        self.assertIs(rows[-1]["completed"],True)
        self.assertLess(rows[-1]["seconds"],900)
        for row,(name,events,_) in zip(rows[1:-1],cases.histories(),strict=True):
            count = sum(line.startswith("±") for e in events for line in e["source"].splitlines())
            self.assertEqual(row,dict(name=name,events=len(events),links=count))

    def test_swapped_or_changed_builds(self):
        for mode in ("swap","rename","private","flags","source"):
            h = deepcopy(self.first[0])
            if mode=="swap":
                h["clients"]["original"],h["clients"]["observed"] = h["clients"]["observed"],h["clients"]["original"]
            if mode=="rename":
                h["clients"]["reviewed"] = h["builds"][1]["executables"][run.PROBE]
            if mode=="private":
                h["private"]["old_pin"] = "accepted"
            if mode=="flags":
                h["flags"][-1] = "8"
            if mode=="source":
                h["sources"]["history_probe.ml"] = "1"*64
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                reader.validate_header(h,"first")

    def test_different_trace_or_preserved_state_with_wrong_charge(self):
        events = cases.payments(239)
        for mode in ("request","trace","missing","work","state","sign"):
            row = deepcopy(self.first[241])
            if mode=="request":
                row["requests"] = self.first[240]["requests"]
            if mode=="trace":
                row["traces"][2] = row["traces"][2].replace("Q","H")
            if mode=="missing":
                del row["traces"][-1]
            if mode=="work":
                row["observations"][4][1] -= 1
            if mode=="state":
                row["observations"][0][0] = "supported-only"
            if mode=="sign":
                row["observations"][4][3] = row["observations"][4][2]
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                reader.compare(row,"pay-239",events,None)

    def test_measurement_order_memory_and_time(self):
        rows = self.cost[1:-1]
        seconds = self.cost[-1]["seconds"]
        reader.costs(rows,self.targets,seconds)
        for issue in ("missing","launch","work","wrong_heap","wrong_step","peak","fraction",
                      "batch","calls","negative","seconds","truncated","repeat"):
            copy = deepcopy(rows)
            row = copy[0]
            if issue=="missing":
                del row["metrics"]["failed"]
            elif issue=="launch":
                copy[0],copy[1] = copy[1],copy[0]
            elif issue=="work":
                row["changed"] = row["work"]
            elif issue=="wrong_heap":
                copy[-1]["heap"][-1][1] = 128*copy[-1]["heap"][-1][2]+1
            elif issue=="wrong_step":
                copy[-1]["heap"][1][0] = 0
            elif issue=="peak":
                row["peak"] = 768*1024+1
            elif issue=="fraction":
                row["live"] += .5
            elif issue=="batch":
                row["batch"] = True
            elif issue=="calls":
                row["metrics"]["fresh"]["cpu_ms"] = 401
                row["metrics"]["cached"]["wall_ms"] = 401
            elif issue=="negative":
                row["metrics"]["edit"]["allocated"] = -1
            elif issue=="truncated":
                copy[-1]["heap"].pop()
            elif issue=="repeat":
                copy.pop(1)
            with self.subTest(issue=issue),self.assertRaises(ValueError):
                reader.costs(copy,self.targets,1e-6 if issue=="seconds" else seconds)

    def test_incomplete_or_resealed_copy(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            path = folder/"first.jsonl"
            path.write_bytes(b'{}\n{}\n{"completed":false,"timeout":true}\n')
            with self.assertRaisesRegex(ValueError,"timeout"):
                reader.read(folder,"first")
            raw = (ARCHIVE/path.name).read_bytes().replace(b'"observations":',b'"observations": ',1)
            path.write_bytes(raw)
            path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            with self.assertRaisesRegex(ValueError,"archived"):
                reader.read(folder,"first")


if __name__=="__main__":
    unittest.main()
