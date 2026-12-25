"""Offline Phase 41 review. No assertion depends on the test host's speed."""
from collections import Counter
from copy import deepcopy
from itertools import batched
from math import fsum
from pathlib import Path
from statistics import mean, median
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import base_report as base
import checker_report as checker
import codec_report as codec
import phase41_records as records
import phase41_review as trial
import replay_report as replay
import report
import run
import shared_report as shared
import signed_report as signed
from common import encode


def load(name):
    return report.read(HERE/(name+".jsonl"))


class Readers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {k:load(k) for k in records.REFERENCES}

    def check_header(self,name,header):
        rows = self.files[name]
        if name=="signed":
            return signed.header(header)
        if name.startswith("shared"):
            return shared.header(header,rows[1],self.files["signed"])
        if name=="base/blocks":
            return base.check_series([header,*rows[1:]],"blocks",self.files["signed"][0])
        if name=="replay":
            return replay.header(header)
        if name=="checker/controls":
            return checker.series([header,*rows[1:]],"controls",self.files["replay"][0])
        self.assertEqual(name,"codec/rules")
        return codec.header(header,"rules",load("codec/controls")[0])

    def test_swap_roles_or_compilers(self):
        for name,rows in self.files.items():
            original = rows[0]
            self.check_header(name,original)
            for mode in ("swap","role","duplicate","new"):
                with self.subTest(name=name,mode=mode):
                    header = deepcopy(original)
                    one = header["builds"]["original"]["executables"]
                    other = list(header["builds"].values())[-1]["executables"]
                    if mode=="swap":
                        one[run.PROBE],other[run.PROBE] = other[run.PROBE],one[run.PROBE]
                    elif mode=="role":
                        other[run.PROBE] = other[run.CLI]
                    else:
                        one[run.PROBE] = "a"*64
                        other[run.PROBE] = ("a" if mode=="duplicate" else "b")*64
                    if mode=="new":
                        self.check_header(name,header)
                    else:
                        with self.assertRaisesRegex(ValueError,"executable reassignment"):
                            self.check_header(name,header)

    def test_standalone_clients_and_other_studies(self):
        for name in ("signed","replay"):
            header = deepcopy(self.files[name][0])
            clients = header["clients"]
            clients["original"],clients["observed" if name=="signed" else "stagecpu"] = (
                clients["observed" if name=="signed" else "stagecpu"],clients["original"])
            with self.assertRaisesRegex(ValueError,"executable reassignment"):
                self.check_header(name,header)
        for name,rows in self.files.items():
            header = deepcopy(rows[0])
            foreign = self.files["codec/rules"][0]["observers"]["directly"]
            header["builds"]["original"]["executables"][run.PROBE] = foreign
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"executable reassignment"):
                self.check_header(name,header)

    def test_no_partial_source_upgrade(self):
        old = self.files["codec/rules"][0]["sources"]
        current = codec.trial.sources() | codec.codec_rules.sources()
        self.assertTrue(records.same_sources(old,current))
        self.assertTrue(records.same_sources(current,current))
        for key in ("checker_report.py","replay_report.py","codec_trial.py"):
            changed = dict(old)
            changed[key] = current[key] if key in records.HISTORICAL else "1"*64
            self.assertFalse(records.same_sources(changed,current))

    def test_no_mixing_reader_versions_between_series(self):
        for name,reader,message in (("base",base,"different builds or host"),
                                    ("checker",checker,"mixed experiments"),
                                    ("codec",codec,"mixed builds")):
            read = reader.read
            sources = reader.trial.sources()
            # Keep the original file checks and each series' extra sources.
            def upgraded(path,mode):
                rows = read(path,mode)
                if all_current or mode=="grid":
                    rows[0]["sources"].update(sources)
                return rows
            with self.subTest(name=name),patch.object(reader,"read",upgraded):
                all_current = False
                with self.assertRaisesRegex(ValueError,message):
                    reader.validate(HERE/name)
                all_current = True
                reader.validate(HERE/name)

    def test_live_heap_fits_process(self):
        rows = deepcopy(self.files["signed"])
        row = next(x for x in rows if "stages" in x)
        row["live_words"] = 128*row["peak_kib"]+1
        with self.assertRaisesRegex(ValueError,"bounds"):
            signed.summarize(rows)

    def test_replay_units_and_whole_series_duration(self):
        rows = self.files["replay"]
        sample = next(r for r in rows if r.get("batch")==1)
        ref = next(r for r in rows if "controls" in r and r["case"]==sample["case"])
        for key,value in (("batch",True),("peak_kib",768*1024+1),
                          ("live_words",128*sample["peak_kib"]+1)):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"provenance"):
                replay.sample(dict(sample,**{key:value}),sample["repeat"],sample["build"],rows[0],ref,1)
        for size in (1,16):
            item = deepcopy(next(r for r in rows if r.get("batch")==size and r["build"]=="original"))
            ref = next(r for r in rows if "controls" in r and r["case"]==item["case"])
            for key in ("cpu_ms","wall_ms"):
                copy = deepcopy(item)
                for op in ("check","export","replay"):
                    copy[op][key] = 4001/size
                with self.subTest(size=size,key=key),self.assertRaisesRegex(ValueError,"duration"):
                    replay.sample(copy,item["repeat"],"original",rows[0],ref,size)
        for key in ("cpu_ms","wall_ms"):
            series = deepcopy(rows)
            for row in series:
                if row.get("build") in replay.trial.ORDINARY:
                    row["check"][key] = 10000/row["batch"]
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"series duration"):
                replay.analyze(series)

    def test_sequential_signed_and_codec_durations(self):
        facts = codec.controls(codec.read(HERE/"codec","controls"))
        for key in ("cpu_ms","wall_ms"):
            profiles = deepcopy(self.files["signed"])
            for row in profiles:
                if "profile" in row:
                    row["solve"]["total"][key] = 10000
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"impossible series"):
                signed.summarize(profiles)
            grid = codec.read(HERE/"codec","grid")
            item = next(r for r in grid if r.get("batch")==16)
            item["stages"]["replay"][key] = item["process_ms"]
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"invalid measurement"):
                codec.timing(grid,"grid",facts)
            rules = deepcopy(self.files["codec/rules"])
            for row in rules[1:-1]:
                for pair in row["observations"]:
                    for obs in pair:
                        obs[key] = 400
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"series duration"):
                codec.rules(rules)

    def test_separate_stages_bounded_by_different_clocks(self):
        for first,second in (("cpu_ms","wall_ms"),("wall_ms","cpu_ms")):
            profile = deepcopy(next(r for r in self.files["signed"] if "profile" in r))
            profile["solve"]["total"][first] = 7000
            profile["export"]["total"][second] = 7000
            with self.subTest(first=first),self.assertRaisesRegex(ValueError,"profile duration"):
                signed.check_costs(profile)
            rows = self.files["replay"]
            for size in (1,16):
                item = deepcopy(next(r for r in rows if r.get("batch")==size and r["build"]=="original"))
                ref = next(r for r in rows if "controls" in r and r["case"]==item["case"])
                item["check"][first] = 7000/size
                item["export"][second] = 7000/size
                with self.subTest(first=first,size=size),self.assertRaisesRegex(ValueError,"child duration"):
                    replay.sample(item,item["repeat"],"original",rows[0],ref,size)

    def test_series_account_for_every_sequential_child(self):
        # Include diagnostic builds. The signed raw samples already
        # include their stages in the measured process lifetime.
        profiles = [r for r in self.files["signed"] if "profile" in r]
        scans = [r["process_ms"] for r in self.files["signed"] if "stages" in r]
        checks = [r for r in self.files["replay"] if "build" in r]
        def lower_bound(op):
            return max(op["cpu_ms"],op["wall_ms"])
        scans.extend(lower_bound(p[k]["total"]) for p in profiles
                     for k in ("solve","check","export","replay"))
        calls = [r["batch"]*lower_bound(r[k]) for r in checks for k in ("check","export","replay")]
        for name,parts,reader in (("signed",scans,signed.summarize),("replay",calls,replay.analyze)):
            rows = self.files[name]
            # Straddle the lower bound without depending on summation order.
            bound = fsum(parts)/1000
            with self.subTest(name=name):
                reader([*rows[:-1],dict(rows[-1],seconds=bound+1e-7)])
                with self.assertRaisesRegex(ValueError,"impossible series|series duration"):
                    reader([*rows[:-1],dict(rows[-1],seconds=bound-1e-7)])

    def test_sequential_raw_stages_fit_their_process(self):
        facts = {r["case"]:r for r in self.files["signed"] if "boundaries" in r}
        readers = (("signed",signed.summarize),("shared",shared.summarize),
                   ("shared-blocks",lambda rows:shared.summarize(rows,True)),
                   ("base/blocks",lambda rows:base.strict(rows,"blocks",facts)),
                   ("base/capacity",lambda rows:base.funded(rows,facts)),
                   ("checker/blocks",lambda rows:checker.timing(rows,"blocks",facts)))
        for name,reader in readers:
            rows = load(name)
            row = next(r for r in rows if "check" in r.get("stages",{}))
            span = row["process_ms"]/row.get("batch",1)
            for stage in row["stages"].values():
                stage["cpu_ms"] = stage["wall_ms"] = .01*span
            # Each clock alone fits. Together the two sequential stages
            # would take at least 120% of the child lifetime.
            row["stages"]["check"]["wall_ms"] = .60*span
            row["stages"]["solve"]["cpu_ms"] = .60*span
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,"sequential stages"):
                reader(rows)

    def test_incomplete_before_checksum(self):
        readers = (signed.validate,shared.validate,lambda f:base.read(f.parent,"blocks"),
                   replay.validate,lambda f:checker.read(f.parent,"blocks"),
                   lambda f:codec.read(f.parent,"blocks"))
        with TemporaryDirectory() as folder:
            path = Path(folder)/"blocks.jsonl"
            for reader in readers:
                for tail in (b"",b"null",b'{"completed":tr',b'{"completed":false,"timeout":true}'):
                    path.write_bytes(b"{}\n{}\n"+tail)
                    with self.subTest(reader=reader,tail=tail),self.assertRaisesRegex(ValueError,"incomplete"):
                        reader(path)

    def test_signed_archive_copy_with_new_sidecar(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"copy.jsonl"
            path.write_bytes((HERE/"signed.jsonl").read_bytes().replace(b'"peak_kib":',b'"peak_kib": ',1))
            path.with_suffix(".sha256").write_text(run.digest(path.read_bytes())+"\n")
            with self.assertRaisesRegex(ValueError,"archived"):
                signed.validate(path)


class Results(unittest.TestCase):
    def test_recorded_followup(self):
        folder = HERE/"phase41"
        sums = (folder/"SHA256SUMS").read_bytes()
        self.assertEqual(run.digest(sums),"1ac4c782a55cfbd6d5d638796ff1bac6435b1518e4906c0c5bcbb8f855b18a17")
        for line in sums.decode().splitlines():
            digest,name = line.split()
            self.assertEqual(run.digest((folder/name).read_bytes()),digest)
        sources = [dict(source=s) for s,_ in trial.cases()]
        requests = [run.digest((encode(list(group))+"\n").encode()) for group in batched(sources,16)]
        for i in range(1,4):
            rows = load(f"phase41/pass-{i}")
            checker.completion(rows)
            self.assertEqual(set(rows[0]["clients"]),set(trial.BUILDS))
            self.assertEqual([row["requests"] for row in rows[1:-1]],requests)
            self.assertEqual(run.digest(encode(rows[1:-1]).encode()),trial.ANSWERS)
        for kind in ("alone","concurrent"):
            observations = (folder/(kind+".txt")).read_text().splitlines()
            self.assertEqual([line.split()[-1] for line in observations],["true"]*48)

    def test_independent_compound_predictions(self):
        cases = list(trial.cases())
        self.assertEqual(len({s for s,_ in cases}),512)
        counts = Counter()
        for _,(yes,no) in cases:
            for (a,x),(b,y) in zip(yes,no,strict=True):
                self.assertEqual(a,b)
                self.assertEqual(y,{"yes":"no","no":"yes","open":"open","conflict":"conflict"}[x])
                counts.update([x,y])
        self.assertEqual(counts,dict(yes=192,no=192,open=136,conflict=1528))
        # The totals above are unchanged if Reader and Staff trade places.
        source = ('@term Reader\n@term Staff\n@object "A λ"*\n@object "B 🦉"*\n'
                  '±"A λ"*+Reader\n±"A λ"*−Staff\n±"B 🦉"*−Reader\n±"B 🦉"*+Staff')
        self.assertEqual(dict(cases)[source],[[["A λ","yes"],["B 🦉","no"]],
                                             [["A λ","no"],["B 🦉","yes"]]])
        # The same person cannot be both a Reader and a nonreader.
        source,truth = next((s,q) for s,q in cases if s.endswith('±"A λ"*+"B 🦉"*\n±"A λ"*+Reader\n±"B 🦉"*−Reader'))
        self.assertEqual(truth[0],[["A λ","conflict"],["B 🦉","conflict"]])

    def test_cpu_attribution(self):
        scans = load("signed")
        calculated = signed.summarize(scans)
        for case in ("people-32","people-64","conflict-64"):
            calls = [r["solve"] for r in scans if r.get("case")==case and "profile" in r]
            self.assertEqual(len(calls),3)
            for field,keys in (("base",("base","replay_base")),
                               ("prepare",("compile","reserve_sources","reserve_find"))):
                share = median(sum(r[k]["cpu_ms"] for k in keys)/r["total"]["cpu_ms"] for r in calls)
                self.assertAlmostEqual(calculated[case]["shares"]["cpu_ms"][field],share)
        samples = load("replay")
        results = replay.analyze(samples)["cases"]
        for case in ("people-64","conflict-128","conflict-256"):
            parts = [r["replay"] for r in samples if r.get("case")==case and r.get("build")=="stagecpu"]
            self.assertEqual(len(parts),3)
            for key in ("verify","read_proof"):
                share = median(100*r["stages"][key]["cpu_ms"]/r["cpu_ms"] for r in parts)
                self.assertAlmostEqual(results[case]["stages"]["replay"]["cpu_ms"][key]["percent"],share)

    def test_paired_decisions(self):
        # Rebuild pairs from build names, independently of side flags,
        # collector schedules and the decision helper.
        primary = "people-32"
        tables = [
            ("shared",shared.validate(HERE/"shared.jsonl")["conflict-64"]["primary"],
             "original","reviewed","reusable",1),
            ("shared-blocks",shared.validate(HERE/"shared-blocks.jsonl",True),
             "original","reviewed","reusable",4),
            ("base/blocks",base.validate(HERE/"base")["blocks"][primary]["metrics"],
             "reusable","repeated","fragment",2),
            ("checker/blocks",checker.validate(HERE/"checker")["cases"][primary]["decisions"],
             "original","reviewed","memoized",2),
            ("codec/blocks",codec.validate(HERE/"codec")["blocks"]["conflict-256"]["metrics"],
             "original","reviewed","directly",2)]
        def expected(*stages):
            return {"live_words","peak_kib"} | {f"{stage}.{field}" for stage in stages
                                               for field in ("allocated","wall_ms","cpu_ms")}
        metrics = [expected("compile","solve","check","export","replay","full")|{"process_ms"},
                   expected("solve","full"),expected("solve","full"),
                   expected("check","replay","full"),expected("replay")]
        for (name,table,reference,control,prototype,repeats),keys in zip(tables,metrics,strict=True):
            self.assertEqual(set(table),keys,name)
            raw = load(name)
            for metric,entry in table.items():
                def pairs(order,other):
                    groups = {}
                    for row in raw:
                        if row.get("build") not in (reference,other):
                            continue
                        if name=="shared":
                            if row.get("reverse")!=order or row["mode"]!=("control" if other==control else "trial"):
                                continue
                        elif row["series"]!=order or row["comparison"]!=("control" if other==control else "prototype"):
                            continue
                        if "." in metric:
                            stage,field = metric.split(".")
                            value = row["stages"][stage][field]
                        else:
                            value = row[metric]
                        groups.setdefault((row["pair"],row["build"]),[]).append(value)
                    self.assertEqual(len(groups),18)
                    self.assertTrue(all(len(v)==repeats for v in groups.values()))
                    return [mean(groups[i,other])/mean(groups[i,reference]) for i in range(9)]
                noise = max(sorted(abs(x-1) for x in pairs(i,control))[7] for i in (0,1))
                margin = max(.05,noise)
                changes = [pairs(i,prototype) for i in (0,1)]
                self.assertAlmostEqual(noise,entry["control"]["noise"])
                for sample,ratios in zip(entry["series"],changes,strict=True):
                    self.assertAlmostEqual(median(ratios),sample["median_ratio"])
                    self.assertEqual(sum(x<1 for x in ratios),sample["lower"])
                decision = "no confirmed gain"
                if noise>.10:
                    decision = "inconclusive"
                elif any(median(xs)>1+margin for xs in changes):
                    decision = "investigate"
                elif all(median(xs)<1-margin and sum(v<1 for v in xs)>=8 for xs in changes):
                    decision = "gain"
                self.assertEqual(entry["decision"],decision,(name,metric))


if __name__=="__main__":
    unittest.main()
