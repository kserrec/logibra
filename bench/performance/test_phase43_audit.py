"""Offline cross-study, reproducibility and measurement controls for Step 43.11a."""
from copy import deepcopy
import importlib
import tempfile
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_audit as audit
import phase43_roles as roles
import phase43_recount as recount
import phase43_audit_report as reader
from phase43_audit import builds,review,run


class Roles(unittest.TestCase):
    def test_permutation_of_known_programs(self):
        for study in (*builds.STEPS,"phase43"):
            reader = importlib.import_module(study+"_report")
            mode = "review" if study=="phase43" else "check"
            header = reader.read(HERE/study,mode)[0]
            header["sources"] = builds.sources() if study=="phase43" else reader.trial.sources()
            reader.header(header,mode)
            for name in header["builds"]:
                with self.subTest(study=study,build=name):
                    changed = deepcopy(header)
                    files = changed["builds"][name]["executables"]
                    files[run.CLI],files[run.ENGINE] = files[run.ENGINE],files[run.CLI]
                    with self.assertRaisesRegex(ValueError,"image role"):
                        reader.header(changed,mode)

    def test_identity_across_studies(self):
        import lazy_report
        header = review.read(review.ARCHIVE,"holdout")[0]
        header["sources"] = builds.sources()
        old = lazy_report.read(HERE/"lazy","check")[0]
        clients = header["tools"]["reviewed"]
        for build in ("wide","wide_lazy","lazy","seen"):
            clients[builds.states.CLIENT] = old["clients"][build]
            with self.subTest(build=build), self.assertRaisesRegex(ValueError,"image role"):
                review.header(header,"holdout")
        clients[builds.states.CLIENT] = old["clients"]["original"]
        review.header(header,"holdout")
        a,b = builds.CLIENT,builds.LIVE
        clients[a],clients[b] = clients[b],clients[a]
        with self.assertRaisesRegex(ValueError,"image role"):
            review.header(header,"holdout")

    def test_cumulative_client_assignment(self):
        reader = builds.profiles
        rows = reader.read(HERE/"profiles","review")
        header = reader.read(HERE/"profiles","check")[0]
        rows[0]["sources"] = reader.review.sources()
        reader.cumulative(rows,header)
        clients = rows[0]["clients"]["reviewed"]
        a,b = builds.states.CLIENT,builds.lazy.EXTRA
        clients[a],clients[b] = clients[b],clients[a]
        with self.assertRaisesRegex(ValueError,"image role"):
            reader.cumulative(rows,header)

    def test_clock_is_a_distinct_timed_program(self):
        import regions_report as regions
        rows = regions.read(HERE/"regions","clock")
        clock = rows[0]["client"]
        header = regions.read(HERE/"regions","check")[0]
        meta = audit.trial.decode(reader.ARCHIVE.read_bytes().splitlines()[0])
        meta["builds"]["original"]["executables"][run.CLI] = clock
        with self.assertRaisesRegex(ValueError,"image role"):
            reader.header(meta)
        for role in ("original","timed"):
            rows[0]["client"] = header["clients"][role]
            with self.assertRaisesRegex(ValueError,"image role"):
                regions.overhead(rows,header)

    def test_unseen_digest_cannot_take_two_roles_across_files(self):
        import regions_report as regions
        profiles = builds.profiles
        fresh = "2"*64
        self.assertNotIn(fresh,roles.known())
        for study,module,extra in (("regions",regions,"clock"),("profiles",profiles,"review")):
            header = module.read(HERE/study,"check")[0]
            header["clients"]["reviewed"] = fresh
            module.header(header,"check")
            rows = module.read(HERE/study,extra)
            if study=="regions":
                rows[0]["client"] = fresh
            else:
                rows[0]["clients"]["reviewed"][builds.states.CLIENT] = fresh
            with self.subTest(study=study), self.assertRaisesRegex(ValueError,"image role"):
                (regions.overhead if study=="regions" else profiles.cumulative)(rows,header)

    def test_extra_clients_cannot_mask_a_conflicting_program(self):
        profiles = builds.profiles
        for mode in ("check","supplement"):
            header = profiles.read(HERE/"profiles",mode)[0]
            stamps = profiles.STAMPS if mode=="check" else profiles.SPLIT
            original = header["builds"]["original"]["executables"]
            header["extra"] = {"original":dict(original)}
            original.update(header["builds"]["timed"]["executables"])
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError,"image role"):
                profiles.images(header,stamps)

    def test_only_complete_reader_revisions(self):
        saved = review.read(review.ARCHIVE,"review")[0]["sources"]
        current = builds.sources()
        for generation in (current,saved):
            self.assertTrue(roles.sources(generation,current))
        mixed = dict(saved)
        mixed["regions_report.py"] = current["regions_report.py"]
        self.assertFalse(roles.sources(mixed,current))
        for key in ("regions_report.py","phase43_cases.py","regions_oracle.py"):
            changed = dict(current)
            changed[key] = "0"*64
            self.assertFalse(roles.sources(saved,changed))


class Reruns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [audit.trial.decode(s) for s in reader.ARCHIVE.read_bytes().splitlines()]

    def test_complete_comparison(self):
        summary = reader.validate(reader.ARCHIVE)
        self.assertEqual(len(summary["builds"]),10)
        self.assertEqual(summary["distinct_requests"],216)
        self.assertEqual(len(summary["seconds"]),3)
        self.assertEqual(summary["evidence_bytes"],dict(holdout=188620,recheck=186901,new=187762))
        for counts in summary["outcomes"].values():
            self.assertEqual(counts,{"yes":18,"open":18,"no":2,"conflict":2,"valid":16,
                "irrelevant, complete":4,"unresolved, partial":4,"derived":4,"not derived":4})

    def test_lost_or_changed_result_and_budget(self):
        rows = self.rows[1:-1]
        for index in (0,1,2):
            changed = deepcopy(rows)
            rec = next(r for r in changed if r.get("repeat")==index and "response" in r)
            rec["response"] = "a"*64
            with self.assertRaisesRegex(ValueError,"pass|repeat"):
                reader.compare(changed)
        for items in (rows[:-1],rows+rows[-1:],[*rows[:-1],dict(rows[-1],seconds=900)]):
            with self.assertRaisesRegex(ValueError,"pass duration|extra"):
                reader.compare(items)

    def test_fresh_build_cannot_reuse_a_private_executable(self):
        meta = deepcopy(self.rows[0])
        client = builds.CLIENT
        meta["builds"]["reviewed"]["clients"][client] = meta["builds"]["flags"]["clients"][client]
        with self.assertRaisesRegex(ValueError,"image role"):
            reader.header(meta)

    def test_recomputed_sidecar_and_new_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"comparison.jsonl"
            def write(rows,header=None):
                first = audit.encode(rows[0]) if header is None else header
                raw = (first+"\n").encode()+b"".join((audit.encode(r)+"\n").encode() for r in rows[1:])
                path.write_bytes(raw)
                path.with_suffix(".sha256").write_text(run.digest(raw)+"\n")
            rows = deepcopy(self.rows)
            rows[-2]["seconds"] += 2
            for kind,header in (("plain",None),("space",audit.encode(rows[0])+" "),
                                ("reordered",audit.encode(dict(reversed(rows[0].items()))))):
                write(rows,header)
                with self.subTest(kind=kind), self.assertRaisesRegex(ValueError,"edited recording"):
                    reader.validate(path)
            rows[0]["load"] = [0,0,0]
            write(rows)
            self.assertEqual(reader.validate(path)["seconds"][-1],rows[-2]["seconds"])
            rows[-1]["completed"] = False
            write(rows)
            with self.assertRaisesRegex(ValueError,"incomplete"):
                reader.validate(path)


class Recalculation(unittest.TestCase):
    def test_all_studies_and_separate_capacity(self):
        result = recount.recount()
        self.assertEqual(result["processes"],14724)
        self.assertEqual(result["counts"],{"control":1851,"capacity":18,"gain":203,
            "no confirmed gain":460,"investigate":17,"inconclusive":990})
        self.assertEqual(sum(result["studies"]["profiles"]["hits"].values()),18)

    def test_missing_sample_launch_order_and_wrong_measurement(self):
        source = builds.triples
        directory = HERE/"triples"
        rows = source.read(directory,"repeat")[1:-1]
        data = source.validate(directory)
        with self.assertRaisesRegex(ValueError,"launch order"):
            recount.check("triples","repeat",[rows[1],rows[0],*rows[2:]],data)
        with self.assertRaisesRegex(ValueError,"missing or extra pair"):
            recount.check("triples","repeat",rows[2:],data)
        # The eighth of nine deviations resists one outlier. Two
        # independent outliers in the same order change that statistic.
        original = next(r for r in rows if r["build"]=="original")
        original["stages"]["ask"]["allocated"] *= 100
        recount.check("triples","repeat",rows,data)
        another = next(r for r in rows if r["build"]=="original"
                       and r["order"]==original["order"] and r["name"]==original["name"]
                       and r["i"]!=original["i"])
        another["stages"]["ask"]["allocated"] *= 100
        with self.assertRaisesRegex(ValueError,"paired result"):
            recount.check("triples","repeat",rows,data)


if __name__=="__main__":
    unittest.main()
