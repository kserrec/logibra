"""Step 43.10 offline replay, charge and archive checks."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import triples_report as reader
from triples_report import ARCHIVE,trial,oracle,encode,run

cases = trial.cases
observer = oracle.observer


class Trace(unittest.TestCase):
    def test_terminal_group(self):
        for n in (2,3,27,64):
            j = dict(premises=["-X+Y"]*n,goal="+D+(G+E+C)")
            def words(*xs):
                return struct.pack(">"+"i"*len(xs),*xs)
            slots = [words(-1,1,1,i+1,200,200*(n-i),-2) for i in range(n)]
            group = slots[0]+words(-4,n-1,200*(n-1),200*(n-1))
            def compare(raw):
                return observer.compare([b"".join(slots),raw],j,1,200*n)
            summary = compare(group)
            self.assertEqual(summary["last"],(1,1,n))
            self.assertEqual(summary["skipped"],n-1)
            self.assertFalse(summary["stopped"])
            for changed in (group[:-4]+words(200*n),group[:-8]+words(200*n,200*(n-1)),
                            slots[0]+words(-4,n,200*(n-1),200*(n-1)),slots[0]):
                with self.assertRaises(ValueError):
                    compare(changed)

    def test_same_total_different_order_or_remaining(self):
        j = dict(premises=[],goal="-S+P")
        def debits(a,b,c=100):
            return struct.pack(">iiii",a,100,b,c-a)
        stream = debits(20,40)
        self.assertEqual(observer.compare([stream]*2,j,1,100)["work"],60)
        for bad in (debits(40,20),debits(20,40,99),debits(20,41),debits(20,39)):
            with self.assertRaises(ValueError):
                observer.compare([stream,bad],j,1,100)
        with self.assertRaises(ValueError):
            observer.compare([stream*3,stream+debits(40,20)+stream],j,3,100)


class Proofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = reader.read(ARCHIVE,"check")[1:-1]
        cls.summary = reader.checks(cls.rows)
        cls.jobs = {r["name"]:r for r in cls.rows[1:]}
        cls.spec = {n:(j,want) for n,j,want,_ in cases.jobs()}

    def report_for(self,name):
        return json.loads(self.jobs[name]["result"]["wire"])["evidence"][1]

    def test_pair_savings_exclude_direct_replay(self):
        for n in (3,7,15,27):
            for tag,pairs in (("E",(n-3)*n+n-1),("F",n*n)):
                row = self.jobs[f"transfer-{tag}-{n-3}"]
                trace = row["trace"]
                self.assertEqual(trace["attempts"],n*pairs)
                self.assertEqual(trace["rejected_pairs"],pairs-1)
                self.assertEqual(trace["skipped"],(pairs-1)*(n-1))
                self.assertEqual(trace["replay"]>0,tag=="E")
        for name in ("class","class-miss","singleton","empty"):
            self.assertEqual(self.summary[name]["skipped"],0)

    def test_group_fit_and_first_failure(self):
        for name in cases.EDGES:
            ps = self.spec[name][0]["premises"]
            rows = self.jobs[name]["stops"]
            n = len(ps)
            self.assertEqual([r["last"] for r in rows],
                             [[1,1,2],[1,1,2],[1,1,n],[1,2,1],[1,2,1]])
            self.assertEqual([r["skipped"] for r in rows],[0,0,0,n-1,n-1])
            for k in ("work","groups","attempts","failed","skipped"):
                altered = deepcopy(rows)
                altered[2][k] += 1
                with self.assertRaises(ValueError):
                    observer.boundaries(self.spec[name][0],altered)
        self.assertEqual(self.jobs["work-stop"]["trace"]["last"],[9,57,9])

    def test_permutations_and_repeated_occurrences(self):
        for n,profile in enumerate(cases.PROFILES):
            ps,_ = cases.projection(profile)
            names = [name for name in self.jobs if name.startswith(f"roles-{n}-")]
            self.assertEqual(len(names),6)
            for name in names+[f"duplicate-{n}"]:
                p = self.report_for(name)["outcome"][1]
                positions = (p["major"],p["minor"],*p["substitution"])
                sources = self.spec[name][0]["premises"]
                self.assertEqual([sources[i-1] for i in positions],ps)
                self.assertEqual(positions,tuple(sources.index(s)+1 for s in ps))
        self.assertEqual(self.report_for("repeated-goal")["outcome"][1]["participation"],
                         ["Irrelevant",dict(unused=[1,5],repeated=[1])])
        self.assertEqual(self.report_for("shared")["outcome"],["Not_derived"])
        self.assertEqual(self.report_for("distinct")["outcome"][1]["substitution"],[3])

    def test_independent_accounting_and_request(self):
        for name in ("roles-7-321","distinct","common","repeated-goal","class","empty"):
            j,want = self.spec[name]
            row = self.jobs[name]
            for change in (dict(n=1),dict(goal=j["goal"]+" "),dict(premises=j["premises"]+["-X+Y"])):
                with self.assertRaises(ValueError):
                    oracle.answer(name,dict(j,**change),want,row["result"],row["trace"])
            data = oracle.controls(j,row["result"]["wire"])
            for delta in (-1,1):
                controls = deepcopy(row["controls"])
                controls["proof_work"] = (controls["proof_work"] or 0)+delta
                with self.assertRaises(ValueError):
                    oracle.budgets(controls,data,self.summary[name],row["trace"])

    def test_proof_and_record_mutations(self):
        for name in ("roles-7-321","distinct","common","repeated-goal","class","empty"):
            j,want = self.spec[name]
            row = self.jobs[name]
            wire = row["result"]["wire"]
            for bad in oracle.damage(wire):
                self.assertEqual(json.loads(bad)["request"],json.loads(wire)["request"])
                self.assertNotEqual(json.loads(bad)["evidence"],json.loads(wire)["evidence"])
            # Test the source-role checks separately from the archive digest.
            if want=="derived":
                for field in ("flags","tips","substitution","vector","indices"):
                    d = self.report_for(name)
                    values = d["outcome"][1][field]
                    if values:
                        values.pop()
                        with self.assertRaises(ValueError):
                            oracle.proof(name,j,d["outcome"][1],cases.expected()[name])

    def test_refusal_is_not_a_miss(self):
        for name in ("work-stop","too-many","quantity"):
            self.assertNotIn("bytes",self.summary[name])
        for name in ("subject-count","offsetting","object-count","empty","diamonds"):
            self.assertEqual(self.report_for(name)["outcome"],["Not_derived"])
        self.assertEqual(self.summary["work-stop"]["work"],8000000)
        self.assertEqual(self.summary["too-many"]["work"],0)

    def test_event_digest_substitution(self):
        rows = deepcopy(self.rows)
        rows[1]["trace"]["stream"] = "0"*64
        with self.assertRaisesRegex(ValueError,"deterministic"):
            reader.checks(rows)


class Recordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = reader.checks(reader.read(ARCHIVE,"check")[1:-1])
        cls.cost = reader.read(ARCHIVE,"cost")

    def test_wrong_signature_or_image_role(self):
        meta = self.cost[0]
        with self.assertRaises(ValueError):
            reader.header(dict(meta,signature="0"*64),"cost")
        for key in ("clients","tools"):
            changed = deepcopy(meta)
            changed[key]["guard"] = changed[key]["reviewed"]
            with self.assertRaises(ValueError):
                reader.header(changed,"cost")

    def test_archive_change_even_with_new_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cost.jsonl"
            raw = (ARCHIVE/path.name).read_bytes().replace(b'"order":0',b'"order":1',1)
            path.write_bytes(raw)
            path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            with self.assertRaisesRegex(ValueError,"changed archive"):
                reader.read(path.parent,"cost")

    def test_unpaired_reordered_and_stale_measurements(self):
        rows = self.cost[1:-1]
        for bad in (rows[:-1],[rows[1],rows[0],*rows[2:]],
                    [dict(rows[0],response="0"*64),*rows[1:]]):
            with self.assertRaises(ValueError):
                reader.costs(bad,self.cost[-1]["seconds"],deepcopy(self.cases),"cost")

    def test_missing_replay_or_invented_stage(self):
        for (_,spec),row in zip(trial.schedule("cost"),self.cost[1:-1],strict=True):
            if spec["name"] not in ("quantity","transfer-E-0") or spec["i"]!=0:
                continue
            stages = dict(row["stages"])
            if "replay" in stages:
                del stages["replay"]
            else:
                stages["replay"] = stages["ask"]
            with self.assertRaises(ValueError):
                reader.sample(dict(row,stages=stages),spec,self.cases[spec["name"]])

    def test_retention_is_a_separate_measurement(self):
        rows = reader.read(ARCHIVE,"live")
        rows[1]["words"][1] = True
        with self.assertRaises(ValueError):
            reader.live(rows[1:-1],rows[-1]["seconds"],deepcopy(self.cases))

    def test_private_patches(self):
        source = (HERE.parent.parent/"lib/tfl/synthetic.ml").read_text()
        candidate = trial.builds.guard(source)
        for text in (source,candidate):
            value = trial.builds.observe(text)
            self.assertEqual(value.count("Trace.replay ();"),1)
            self.assertEqual(value.count("Trace.group tail_count;"),int(text==candidate))
            self.assertEqual(value.count("s.predicate<>Class m.subject"),1)
            self.assertEqual(value.count("let instantiate b a major minor substitution ="),1)
        self.assertEqual(source[source.index("let replay b a p ="):],
                         candidate[candidate.index("let replay b a p ="):])

    def test_coverage_and_primary_metrics(self):
        result = reader.validate(ARCHIVE)
        self.assertFalse(result["strict_v1"])
        self.assertEqual(len(result["cases"]),94)
        for mode,n in (("cost",864),("repeat",144),("live",108)):
            self.assertEqual(len(list(trial.schedule(mode))),n)
        self.assertEqual("repeat" in result["targets"],reader.retry(result["cases"]))
        for name,_,_,batch in cases.jobs():
            case = result["cases"][name]
            self.assertEqual("cost" in case,bool(batch))
            self.assertEqual("live" in case,bool(batch))
            if batch:
                self.assertEqual("check.wall_ms" in case["cost"],"bytes" in case)
        for targets in result["targets"].values():
            self.assertEqual(sum(len(v) for v in targets.values()),12)
            self.assertEqual(set(targets),set(cases.TARGETS))


if __name__=="__main__":
    unittest.main()
