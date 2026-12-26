"""Deterministic checks for the local Phase 43 review. No latency targets."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_report as reader
from phase43_report import ARCHIVE,builds,digest,encode,fresh,gates,run,trial


class Holdouts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {k:reader.read(ARCHIVE,k)[1:-1] for k in reader.INPUTS}

    def test_fixed_inputs_and_no_overlap(self):
        seen = set()
        for mode,rows in self.data.items():
            summary = reader.questions(mode,rows)
            self.assertEqual(summary["outcomes"],{
                "yes":18,"open":18,"no":2,"conflict":2,"valid":16,
                "irrelevant, complete":4,"unresolved, partial":4,"derived":4,"not derived":4})
            for r in rows:
                request = digest(r["request"])
                self.assertNotIn(request,seen)
                seen.add(request)
        self.assertEqual(len(seen),144)
        self.assertEqual(reader.stopped(self.data["holdout"]),42)

    def test_rejected_prefix_change_and_forged_prediction(self):
        rows = deepcopy(self.data["holdout"])
        rows[41]["want"] = "unknown"
        with self.assertRaisesRegex(ValueError,"prefix"):
            reader.stopped(rows)
        with self.assertRaisesRegex(ValueError,"case order"):
            reader.questions("holdout",rows)

    def test_extraction_discards_distractions_and_renumbers_in_order(self):
        orders = set()
        gaps = 0
        for rows in self.data.values():
            for row in rows:
                if row["family"]!="pairs":
                    continue
                ps = row["request"]["premises"]
                donor,host = ps.index("-Girl+Human"),ps.index("+S+(Lov+Girl)")
                seq = [1,2] if donor<host else [2,1]
                orders.add(tuple(seq))
                gaps += abs(donor-host)>1
                record = json.loads(row["result"]["wire"])
                lines = record["evidence"][1]["proof"][0]["lines"]
                self.assertEqual([l["n"] for l in lines],[1,2,3])
                self.assertEqual(lines[-1]["parents"],seq)
                self.assertEqual([lines[i-1]["text"] for i in seq],["−Girl+Human","+(Lov+Girl)+S"])
                for parents in ([],[1,1],[0,2],seq[::-1],[1,3]):
                    lines[-1]["parents"] = parents
                    spec = ("pairs",row["i"],row["request"],row["want"])
                    with self.assertRaisesRegex(ValueError,"extracted proof"):
                        fresh.verify(spec,dict(row["result"],wire=encode(record)))
        self.assertEqual(orders,{(1,2),(2,1)})
        self.assertGreater(gaps,0)

    def test_outcome_is_insufficient_without_matching_evidence(self):
        for spec,row in zip(fresh.jobs(),self.data["holdout"],strict=True):
            family,_,j,_ = spec
            if row["i"]!=0:
                continue
            report = json.loads(row["result"]["wire"])
            report["request"][-1]["premises"] = []
            with self.assertRaises(ValueError):
                fresh.verify(spec,dict(row["result"],wire=encode(report)))
            report = json.loads(row["result"]["wire"])
            e = report["evidence"][1]
            if family=="credentials":
                e["answer"][1]["positive"][1][0].pop()
            elif family=="ranks":
                e["answer"][1]["base"]["rank"] += 1
            elif family=="cancel":
                e["certificate"][0]["cancellation"] = []
            elif family=="pairs":
                e["proof"][0]["lines"][0]["text"] = "-X+Y"
            elif family=="transitions":
                e["answer"][1]["base"][1].clear()
            elif family=="flags":
                e["alternatives"].pop()
            else:
                e["outcome"][1]["flags"].pop()
            with self.assertRaises(ValueError):
                fresh.verify(spec,dict(row["result"],wire=encode(report)))

    def test_envelope_and_exact_answer_pin(self):
        for mode,original in self.data.items():
            rows = deepcopy(original)
            answer = rows[0]["result"]
            answer["wire"] += " "
            with self.assertRaisesRegex(ValueError,"envelope"):
                reader.questions(mode,rows)
            # Plausible work counters survive fixture-level validation.
            # Only the binding to the exact results can reject these.
            for field in ("work","verify_work"):
                rows = deepcopy(original)
                rows[0]["result"][field] += 1
                with self.assertRaisesRegex(ValueError,"changed answers"):
                    reader.questions(mode,rows)


class Cumulative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"review")
        cls.body = cls.rows[1:-1]

    def test_all_studies_in_order(self):
        counts = reader.prior(self.body)
        self.assertEqual(counts["earlier"],787)
        self.assertEqual({k:sum(v.values()) for k,v in counts["named"].items()},
                         dict(profiles=102,ranks=12,cancel=17,pairs=42,transitions=19,flags=31,triples=94))
        self.assertEqual(counts["direct"],dict(cancel=1558,pairs=47,transitions=324))
        self.assertEqual(counts["distinct_inputs"],241)
        self.assertEqual(counts["damaged"],dict(ranks=63,cancel=54,pairs=38,transitions=131,
                                               flags=215,triples=712))
        self.assertEqual(len(self.body),1108)

    def test_profile_reader_binds_map_and_tour(self):
        # 43.4's expected digest covers the result map and the two tour outputs.
        rows = trial.historical()
        self.assertEqual(digest([{r["name"]:r["result"] for r in rows[:-1]},rows[-1]]),trial.profiles.CHECKS)
        self.assertEqual(len(trial.profiles.answers(rows)),102)
        with self.assertRaisesRegex(ValueError,"changed record"):
            trial.profiles.answers(rows[:-1]+[dict(rows[-1],human="0"*64)])

    def test_missing_reordered_edited_or_appended(self):
        rows = self.body
        for bad in (rows[:-1],[rows[1],rows[0],*rows[2:]],rows+[rows[-1]]):
            with self.assertRaises(ValueError):
                reader.prior(bad)
        for field in ("response","controls","input"):
            changed = deepcopy(rows)
            next(r for r in changed if "controls" in r)[field] = "1"*64
            with self.assertRaisesRegex(ValueError,"named case"):
                reader.prior(changed)

    def test_reference_pin_order_and_client(self):
        for path,value in ((("strict","fingerprint"),"sha256:"+"1"*64),
                           (("tools","reviewed",trial.LIVE),self.rows[0]["tools"]["original"][trial.CLIENT]),
                           (("builds","reviewed","commit"),run.BASE),
                           (("builds","original","instrumented"),True),
                           (("history",4),builds.PARENT),(("seed",),fresh.RECHECK)):
            h = deepcopy(self.rows[0])
            ref = h
            for name in path[:-1]:
                ref = ref[name]
            ref[path[-1]] = value
            with self.assertRaises(ValueError):
                reader.header(h,"review")

    def test_edited_archive_with_new_sidecar(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"review.jsonl"
            raw = (ARCHIVE/path.name).read_bytes().replace(b'"prior":',b'"other":',1)
            path.write_bytes(raw)
            path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archive"):
                reader.read(path.parent,"review")


class Complete(unittest.TestCase):
    def test_diagnostic_rows_are_separate_from_decisions(self):
        checks = reader.read(ARCHIVE,"holdout")[1:-1]
        answers = [r["result"] for r in checks]
        cases = reader.questions("holdout",checks)["cases"]
        costs = reader.read(ARCHIVE,"cost")
        rows = costs[1:-1]
        def validate(items):
            reader.costs(items,cases,answers,costs[-1]["seconds"])
        self.assertEqual(len(rows),144)
        validate(rows)
        # Give the series enough time so only the per-process cap applies.
        for ms in (0,True,12000.01):
            sample = [dict(rows[0],process_ms=ms),*rows[1:]]
            with self.assertRaisesRegex(ValueError,"process duration"):
                reader.costs(sample,cases,answers,60)
        for bad in (rows[:-1],rows[::-1],[dict(rows[0],response="0"*64),*rows[1:]],
                    [dict(rows[0],stages={}),*rows[1:]],
                    [*rows[:-1],dict(rows[-1],words=[True,22,11])]):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_gate_failures_and_omitted_groups(self):
        original = json.loads(gates.ARCHIVE.read_bytes())
        for name in gates.COMMANDS:
            for kind in ("fail","omit","one missing","duration"):
                data = deepcopy(original)
                check = data["checks"][name]
                if kind=="fail":
                    check["exit"] = 1
                elif kind=="omit":
                    check["output"] = []
                elif kind=="duration":
                    check["seconds"] = True
                else:
                    marker = {"runtest":"success (ran","oracle":"✓","differential":"[✓]"}[name]
                    lines = check["output"]
                    lines.remove(next(s for s in lines if s.startswith(marker)))
                with self.subTest(name=name,kind=kind), self.assertRaises(ValueError):
                    gates.validate(data)

    def test_seeded_gate_requires_all_exception_counts(self):
        original = json.loads(gates.ARCHIVE.read_bytes())
        lines = original["checks"]["differential"]["output"]
        first = lines.index("success (ran 18 tests)")+1
        for i in range(first,len(lines)):
            for replacement in ([],[lines[i],lines[i]],[lines[i]+"0"]):
                data = deepcopy(original)
                data["checks"]["differential"]["output"][i:i+1] = replacement
                with self.subTest(i=i,replacement=replacement), self.assertRaises(ValueError):
                    gates.validate(data)

    def test_gate_times_can_vary_but_must_fit_the_process(self):
        original = json.loads(gates.ARCHIVE.read_bytes())
        for name in ("oracle","differential"):
            data = deepcopy(original)
            row = data["checks"][name]
            # Fixed seeds constrain outcomes, but group times and
            # the runner's column padding can differ on another run.
            lines = row["output"]
            if name=="oracle":
                lines[1] = lines[1].replace("52.4s","42.4s")
                lines[-1] = lines[-1].replace("2268.4s","2258.4s")
            else:
                lines[7] = lines[7].replace("95.2s"," 5.2s")
            self.assertNotEqual(lines,original["checks"][name]["output"])
            row["seconds"] += 1
            gates.validate(data)
            row["seconds"] = 1
            with self.assertRaises(ValueError):
                gates.validate(data)
        lines = original["checks"]["oracle"]["output"]
        lines[-1] = "total 0.0s"
        with self.assertRaises(ValueError):
            gates.validate(original)

    def test_group_rounding_cannot_borrow_time_from_other_groups(self):
        # A process printed as 1s can run for at most 1.5s. Each group
        # is rounded independently to tenths. Zero has no negative tail.
        for name,n in (("oracle",7),("differential",18)):
            for first,other,valid in ((1.4,0.0,True),(1.9,0.0,False),
                                      (1.3,0.1,False),(0.1,0.1,True)):
                data = gates.reference()
                row = data["checks"][name]
                row["seconds"] = 1
                lines = row["output"]
                indices = [i for i,s in enumerate(lines) if s.startswith(("✓","[✓]"))]
                self.assertEqual(len(indices),n)
                for i in indices:
                    t = first if i==indices[0] else other
                    lines[i] = re.sub(r"[0-9]+\.[0-9]s",f"{t}s",lines[i],count=1)
                if name=="oracle":
                    lines[-1] = "total 1.5s"
                with self.subTest(name=name,first=first,other=other):
                    if valid:
                        gates.validate(data)
                    else:
                        with self.assertRaisesRegex(ValueError,"group durations"):
                            gates.validate(data)

    def test_validated_summary(self):
        data = reader.validate(ARCHIVE)
        self.assertEqual(list(data["history"]),list(builds.STEPS))
        self.assertEqual(data["archived_gates"]["oracle_groups"],7)
        self.assertEqual(data["archived_gates"]["differential_groups"],18)
        self.assertEqual(data["strict"]["frozen_per_build"],53)
        self.assertEqual(len(reader.FOCUS),8)
        for k in reader.FOCUS:
            x = data["history"][k]
            self.assertEqual(x["private"]["old_pin"],"different_build")
            self.assertNotEqual(x["private"]["fingerprint"],data["strict"]["fingerprint"])


if __name__=="__main__":
    unittest.main()
