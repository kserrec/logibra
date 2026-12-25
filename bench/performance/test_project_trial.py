"""Step 42.3 replay, provenance and measurement rejection tests. Offline."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project_report as reader
import project_cli as cli
from project_report import cases,trial,run

ARCHIVE = HERE/"project"


class Fixtures(unittest.TestCase):
    def test_relocation_and_opaque_data(self):
        source = {n:f for n,f,want in cases.projects()}
        stamp = trial.records.ORIGINAL
        base = source["shared"]
        for name in ("relocated","normalized","manifest-limit"):
            self.assertEqual(cases.fingerprint(stamp,source[name]),cases.fingerprint(stamp,base))
        for name in ("data","json","data-limit","moved","reordered","edited"):
            self.assertNotEqual(cases.fingerprint(stamp,source[name]),cases.fingerprint(stamp,base))
            same = name in ("data","json","data-limit")
            self.assertEqual(cases.expected_request(cases.job(name),source[name],"yes")==
                             cases.expected_request(cases.job("shared"),base,"yes"),same)
        self.assertEqual(cases.linked(source["moved"]),cases.linked(base))
        self.assertNotEqual(cases.linked(source["reordered"]),cases.linked(base))

    def test_spans_are_code_points_and_cover_exact_fields(self):
        f = cases.files(prefix="-- 🦉 λ\n")
        j = cases.job("moved")
        sources,premises,decls,rules,goal = cases.provenance(j,f)
        self.assertEqual(premises[0]["span"]["start_pos"]["codepoint_offset"],41)
        inputs = dict(f,**{"<query>":j["goal"]})
        locations = [s["header"] for s in sources]+premises+[d[1] for d in decls]+[goal]
        for rule in rules:
            locations.extend([rule["site"],rule["head"],*rule["conditions"]])
        for loc in locations:
            span = loc["span"]
            text = inputs[loc["path"]]
            start,end = [span[k]["codepoint_offset"] for k in ("start_pos","end_pos")]
            self.assertEqual(text[start:end],loc["text"])
            self.assertEqual(text[:start].count("\n")+1,span["start_pos"]["line"])

    def test_format_and_label_bind_equal_expansions(self):
        pairs = {n:j for n,j,_ in cases.imports()}
        csv,data = pairs["csv-2"],pairs["json-2"]
        a,aa = cases.expansion(csv,2)
        b,bb = cases.expansion(data,2)
        self.assertEqual(a,b)
        self.assertEqual(aa[1][-1],["friend",2,3])
        self.assertEqual(bb[1][-1],["friend",None,None])
        self.assertEqual([r[0] for r in aa],[5,6,7])
        for changed in (data,dict(csv,label="another.csv"),pairs["csv-changed"]):
            self.assertNotEqual(cases.snapshot(csv),cases.snapshot(changed))

    def test_shared_graph_is_read_once_per_build(self):
        job,f = cases.job("shared"),cases.files()
        for reuse in (False,True):
            trace = cases.trace(job,f,"yes",reuse)
            self.assertEqual(trace.count("parse people.tfl"),2)
            self.assertEqual(sum(x.startswith("read people.tfl ") for x in trace),1)
            self.assertFalse(any(x.startswith("read ") for x in trace[trace.index("@ask"):]))
            self.assertEqual(reader.profile(trace)["compile"],4 if reuse else 6)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checks = reader.read(ARCHIVE,"checks")
        cls.costs = reader.read(ARCHIVE,"costs")
        cls.jobs = {row["name"]:row for row in cls.checks[2:-2]}
        cls.specs = {spec[0]:spec for spec in cases.jobs()}

    def test_complete_comparison(self):
        report = reader.validate(ARCHIVE)
        self.assertEqual(len(report["outcomes"]),41)
        self.assertEqual(report["review"]["events"],6528)
        self.assertEqual(report["review"]["holdout"],40)
        self.assertEqual(set(report["metrics"]),set(cases.TIMED))

    def test_phase_checks_retain_both_failures_and_all_refusals(self):
        raw = (ARCHIVE/"gates.json").read_bytes()
        self.assertEqual(run.digest(raw),"0781a052b3e9d334cff4c617d4f4276d2c6ec47b74540d4578909d1ea46ab812")
        gates = json.loads(raw)
        self.assertEqual(gates["commit"],trial.PARENT)
        self.assertEqual(gates["probe"],run.digest((HERE/"phase41/costs.ml").read_bytes()))
        for name in ("project-gates.md","project-cpu.md"):
            self.assertEqual(gates["protocol"][name],run.digest((HERE/name).read_bytes()))
        self.assertEqual([(s["run"],s["exit"]) for s in gates["checks"]],
                         [("oracle",0),("differential",0)])
        self.assertEqual([(s["run"],s["exit"]) for s in gates["suite"]],
                         [("runtest",1),("safe",0),("seeded",1),("rerun",0)])
        for group in ("concurrent","alone"):
            self.assertEqual([(i,k) for i,k,_,_ in gates[group]],
                             [(i,k) for i in range(1,13) for k in range(1,5)])
            self.assertTrue(all(seconds>0 and ok is True for _,_,seconds,ok in gates[group]))

    def test_holdout_is_distinct_from_prior_requests(self):
        rows = reader.read(ARCHIVE,"review")[2:-1]
        prior = {r["requests"] for r in rows[:296]}
        fresh = {r["requests"] for r in rows[296:]}
        self.assertEqual(len(fresh),40)
        self.assertTrue(prior.isdisjoint(fresh))

    def test_complete_command_bytes(self):
        rows,digest = reader.records.read(ARCHIVE/"cli.jsonl")
        self.assertEqual(digest,"a8a6997afc3f67aa3f0c5368a1135a89ec07a9cb42ffc004ddf6b4d959d0f45b")
        self.assertEqual(cli.validate(ARCHIVE),99)
        wires = {}
        for (spec,expected),row in zip(cli.commands(self.jobs),rows[1:-4],strict=True):
            cli.check(self.jobs,wires,spec,expected,row)
            for field,value in (("stderr","warning"),("exit",3),("stdout",row["stdout"][:-1])):
                with self.assertRaises(ValueError):
                    cli.check(self.jobs,wires,spec,expected,dict(row,**{field:value}))
            if spec["kind"] in ("json","replay","stale"):
                reordered = dict(reversed(list(json.loads(row["stdout"]).items())))
                with self.assertRaisesRegex(ValueError,"command output"):
                    cli.check(self.jobs,wires,spec,expected,
                              dict(row,stdout=trial.h.messages(reordered).decode()))

    def test_edited_and_held_snapshots_need_fresh_answers(self):
        rows,_ = reader.records.read(ARCHIVE/"cli.jsonl")
        wires = {r["name"]:r["stdout"].encode() for r in rows[1:-4]
                 if r["kind"]=="export" and r["build"]=="original"}
        for row in rows[-4:-1]:
            for index in range(4):
                for field in ("pin","state","work","wire"):
                    altered = deepcopy(row)
                    altered["answers"][index][field] = row["answers"][int(index!=1)][field]
                    with self.assertRaisesRegex(ValueError,"same-path"):
                        cli.snapshots(self.jobs,wires,row["build"],altered)

    def test_unsupported_active_cannot_replace_v1(self):
        roster = deepcopy(self.checks[1]["roster"])
        roster["installed"] = roster["active"]
        with self.assertRaises(ValueError):
            reader.roster(self.checks[0],roster)

    def test_wrong_image_or_compiler(self):
        for key in ("clients","private","history","builds"):
            meta = deepcopy(self.checks[0])
            if key=="clients":
                meta[key]["reuse"] = meta[key]["original"]
            elif key=="history":
                meta[key]["original"] = meta["clients"]["original"]
            elif key=="builds":
                meta[key]["seen"]["instrumented"] = False
            else:
                meta[key]["reuse"] = meta[key]["seen"]
            with self.assertRaises(ValueError):
                reader.header(meta,"checks")

    def test_stale_snapshot_source_and_fingerprint(self):
        for a,b,key in (("csv-16","json-16","snapshot"),("data","shared","pins"),
                        ("shared","moved","source_id"),("edited","shared","state")):
            row = dict(self.jobs[a],**{key:self.jobs[b][key]})
            with self.assertRaisesRegex(ValueError,"identity or state"):
                reader.sample(self.checks[0],row,*self.specs[a])

    def test_removed_and_extra_reads_and_compilations(self):
        for actor in ("seen","seen_reuse"):
            for kind in ("read ","parse ","compile ","pattern ","claim "):
                for operation in ("omit","duplicate"):
                    row = deepcopy(self.jobs["shared"])
                    seq = row["traces"][actor]
                    k = next(i for i,text in enumerate(seq) if text.startswith(kind))
                    seq[k:k+1] = [] if operation=="omit" else [seq[k],seq[k]]
                    with self.assertRaisesRegex(ValueError,"parser or read"):
                        reader.sample(self.checks[0],row,*self.specs["shared"])

    def test_wrong_error_order_or_location(self):
        for name in ("precedence","overlap","missing-import","missing-data","csv-bad","json-bad"):
            row = deepcopy(self.jobs[name])
            row["error_detail"]["column"] = 999
            with self.assertRaisesRegex(ValueError,"location"):
                reader.sample(self.checks[0],row,*self.specs[name])
        row = deepcopy(self.jobs["precedence"])
        row["error_detail"]["kind"] = "file"
        with self.assertRaisesRegex(ValueError,"refusal"):
            reader.sample(self.checks[0],row,*self.specs["precedence"])

    def test_changed_work_and_wire(self):
        for key,value in (("work",[1,2]),("wire_sha256","0"*64)):
            rows = deepcopy(self.checks[1:-1])
            rows[1][key] = value
            with self.assertRaises(ValueError):
                reader.checks(self.checks[0],rows)

    def test_pair_order_and_timing_bounds(self):
        first = self.costs[1]
        spec = next(trial.schedule())
        ref = self.jobs[spec["case"]]
        for key in ("build","series","batch","input","identity","peak","live"):
            with self.assertRaises(ValueError):
                reader.measurement(dict(first,**{key:False}),spec,ref)
        for key,value in (("allocated",0),("cpu_ms",3000),("wall_ms",float("nan")),("minor_gc",-1)):
            row = deepcopy(first)
            row["metrics"]["apply"][key] = value
            with self.assertRaises(ValueError):
                reader.measurement(row,spec,ref)
        for rows in (self.costs[2:-1],self.costs[1:-2],self.costs[1:-1][::-1]):
            with self.assertRaises(ValueError):
                reader.costs(rows,900,self.jobs)
        with self.assertRaisesRegex(ValueError,"duration"):
            reader.costs(self.costs[1:-1],0.0001,self.jobs)

    def test_every_group_changes_order(self):
        order = list(trial.schedule())
        self.assertEqual(len(order),648)
        for n in cases.TIMED:
            for group,pair in (("control",["original","reviewed"]),("trial",["reviewed","reuse"])):
                for i in range(2):
                    names = [s["build"] for s in order if (s["case"],s["group"],s["series"])==(n,group,i)]
                    self.assertEqual(names,sum([pair[::-1] if (i+k)%2 else pair for k in range(9)],[]))

    def test_stopped_or_rehashed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/"costs.jsonl"
            rows = deepcopy(self.costs)
            rows[1]["metrics"]["full"]["allocated"] += 12
            for expected in ("archived","timeout"):
                if expected=="timeout":
                    rows[-1] = dict(completed=False,timeout=True)
                raw = b"".join(map(trial.h.messages,rows))
                path.write_bytes(raw)
                path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
                with self.assertRaisesRegex(ValueError,expected):
                    reader.read(folder,"costs")


if __name__=="__main__":
    unittest.main()
