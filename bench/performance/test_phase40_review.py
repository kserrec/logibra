"""Adversarial checks for the Phase 40 measurements and follow-up."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report
import capacity
import capacity_report
import delta_report
import ground_report
import joins_report
import report
import rule_oracle
import run
import study
from common import encode


class Recordings(unittest.TestCase):
    def test_archived_build_headers_stay_with_their_samples(self):
        def lines(name):
            return (HERE/name).read_bytes().splitlines(keepends=True)

        delta = "delta/samples.jsonl"
        joins = "joins/samples.jsonl"
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory)/"copy.jsonl"
            for name in ("ground/path.jsonl", "bindings/samples.jsonl", joins, delta):
                raw = lines(name)
                copy.write_bytes(b"".join(raw))
                start = next(i for i,r in enumerate(report.read(copy)) if "subpair" in r)
                raw[start:start+288] = lines(joins if name == delta else delta)[-289:-1]
                reformatted = json.dumps(json.loads(raw[0]), sort_keys=True).encode()+b"\n"
                for header in (raw[0], b" "+raw[0], reformatted):
                    copy.write_bytes(header+b"".join(raw[1:]))
                    with self.subTest(name=name), self.assertRaisesRegex(ValueError, "archived"):
                        report.read(copy)

    def test_status_is_unambiguous_across_readers(self):
        for path, check in (
            ("blocks.jsonl", lambda rows: study.summarize(rows, True)),
            ("ground/path.jsonl", lambda rows: ground_report.validate(rows, HERE/"ground")),
            ("rule-private.jsonl", rule_oracle.summarize),
            ("bindings/samples.jsonl", lambda rows: bindings_report.validate(HERE/"bindings", rows)),
            ("joins/samples.jsonl", lambda rows: joins_report.validate(HERE/"joins", rows)),
            ("delta/samples.jsonl", lambda rows: delta_report.validate(HERE/"delta", rows))):
            rows = report.read(HERE/path)
            for field, value in (("timeout", True), ("error", "comparison stopped")):
                with self.subTest(path=path, field=field), self.assertRaisesRegex(ValueError, "completion"):
                    check(rows[:-1]+[dict(rows[-1], **{field: value})])

    def test_early_failures_cannot_be_overridden_by_success(self):
        import review_location
        folder = HERE/"phase40"
        first = (folder/"location-stop.jsonl").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"sample.jsonl"
            for source, index, check in (
                (HERE/"study.jsonl", 1, lambda r: study.summarize(r, False)),
                (HERE/"blocks.jsonl", 1, lambda r: study.summarize(r, True)),
                (folder/"locations.jsonl", 0, lambda r: review_location.summarize(r,first))):
                data = report.read(source)
                check(data)
                for key, value in (("completed",False),("timeout",True),("error","failed")):
                    rows = list(data)
                    rows[index] = dict(rows[index], **{key:value})
                    with self.subTest(source=source, key=key):
                        with self.assertRaises(ValueError):
                            check(rows)
                        path.write_text("".join(encode(r)+"\n" for r in rows))
                        with self.assertRaisesRegex(ValueError, "before end"):
                            report.read(path)

    def test_mixed_comparisons_with_valid_proofs(self):
        data = HERE/"capacity"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for name in ("rules", "extra", "arrivals", "holdout", "capacity", "grid", "paired"):
                shutil.copyfile(data/(name+".jsonl"), path/(name+".jsonl"))
            # Step 40.6 used 40.5 on side zero. All 288 proofs and
            # schedule positions also match the cumulative experiment.
            earlier = report.read(HERE/"delta/samples.jsonl")
            foreign = "".join(encode(r)+"\n" for r in earlier[73:])
            (path/"paired.jsonl").write_text(foreign)
            with self.assertRaisesRegex(ValueError, "different recording"):
                capacity_report.validate(path)

    def test_fresh_manifest_binds_every_file_without_resealing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for key in capacity.SERIES:
                row = {"name":key, "sources":{"capacity.py":"new"}}
                (path/(key+".jsonl")).write_text(encode(row)+"\n")
            with self.assertRaisesRegex(ValueError, "missing collection"):
                capacity_report.recordings(path)
            capacity.seal(path)
            with self.assertRaises(FileExistsError):
                capacity.seal(path)
            for key in capacity.SERIES:
                self.assertEqual(capacity_report.recordings(path)[key][0]["name"], key)
                f = path/(key+".jsonl")
                initial = f.read_bytes()
                f.write_bytes(initial+b"{}\n")
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "different recording"):
                    capacity_report.recordings(path)
                f.write_bytes(initial)


class Followup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import phase40_report
        cls.reader = phase40_report
        cls.folder = HERE/"phase40"
        cls.result = phase40_report.validate(cls.folder)

    def test_reference_cutover_proof_and_recovery_are_required(self):
        for key in ("path", "partial", "restored", "commit"):
            meta = json.loads((self.folder/"run.json").read_bytes())
            if key == "commit":
                meta["builds"]["control"] = meta["builds"]["delta"]
            elif key == "restored":
                meta["checks"][-1]["negative"][1][key] = False
            else:
                row = meta["checks"][1]["boundaries"][2]
                row[key] = "j"*12 if key == "path" else 0
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.reader.header(meta)

    def test_archive_keeps_its_builds_and_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            meta = json.loads((self.folder/"run.json").read_bytes())
            for name in meta["files"]:
                shutil.copyfile(self.folder/name, directory/name)
            for key in ("probe", "observer", "data"):
                row = deepcopy(meta)
                indexed = row["builds"]["indexed"]
                delta = row["builds"]["delta"]
                if key == "data":
                    row["layout"]["delta"]["data"] = 1
                elif key == "observer":
                    indexed["observer"] = delta["observer"]
                else:
                    indexed["build"]["executables"][run.PROBE] = delta["build"]["executables"][run.PROBE]
                (directory/"run.json").write_text(encode(row)+"\n")
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "archived review"):
                    self.reader.validate(directory)

    def test_random_coverage_and_both_observers(self):
        data = report.read(self.folder/"rules.jsonl")
        self.assertEqual(self.result["generated"]["count"],64)
        for key in ("inputs", "records", "native", "missing", "applications"):
            rows = deepcopy(data)
            for row in rows[3:5]:
                row[key] = "0"*64 if type(row[key]) is str else row[key]+1
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.reader.rules(rows)

    def test_control_replacement_wrong_proof_and_missing_samples(self):
        rows = report.read(self.folder/"routing.jsonl")
        for key in ("build", "response_sha256", "pair", "missing"):
            altered = deepcopy(rows)
            side = next(r for r in altered[:-1] if r["build"]=="control")
            if key == "missing":
                altered.pop(-2)
            else:
                side[key] = dict(build="delta", response_sha256="0"*64, pair=8)[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.reader.paired(altered, "routing", self.result["cases"]["routing"])

    def test_derive_timing_decisions_from_chronological_blocks(self):
        # Group by launch position. Ignore the comparison, pair and
        # side labels used by the main reader to form block averages.
        from statistics import fmean, median
        path8 = report.read(HERE/"capacity/paired.jsonl")[:-1]
        expected = {r["case"]: {k:v for k,v in r.items() if k not in ("case","batch","input_sha256")}
                    for r in report.baseline() if "wire_sha256" in r}
        runs = {"path-8": (path8, delta_report.grouped(path8, expected))}
        for case, result in self.result["results"].items():
            runs[case] = report.read(self.folder/(case+".jsonl"))[:-1], result["decisions"]
        self.assertEqual(set(runs), {"path-8", "supervision", "delegation", "routing"})
        metrics = {stage+"."+field for stage in ("solve","full")
                   for field in ("wall_ms","cpu_ms","allocated")}
        for case, (samples, decisions) in runs.items():
            self.assertEqual(set(decisions), metrics)
            for metric, decision in decisions.items():
                stage, field = metric.split(".")
                control = [[], []]
                tested = [[], []]
                for i in range(18):
                    group = samples[16*i:16*(i+1)]
                    for half, batch in enumerate((group[:8],group[8:])):
                        values = [r["stages"][stage][field] for r in batch]
                        a = fmean(values[k] for k in (0,3,5,6))
                        b = fmean(values[k] for k in (1,2,4,7))
                        ratio = a/b if i%2 else b/a
                        if half == i%2:
                            control[i//9].append(abs(ratio-1))
                        else:
                            tested[i//9].append(ratio)
                noise = max(sorted(values)[-2] for values in control)
                threshold = max(.05, noise)
                expected = "no confirmed gain"
                if noise > .10:
                    expected = "inconclusive"
                elif any(median(v)>1+threshold for v in tested):
                    expected = "investigate"
                elif all(median(v)<1-threshold and sorted(v)[7]<1 for v in tested):
                    expected = "gain"
                with self.subTest(case=case, metric=metric):
                    self.assertAlmostEqual(decision["control"]["noise"],noise)
                    self.assertEqual(decision["decision"],expected)
                    for actual, values in zip(decision["series"], tested, strict=True):
                        self.assertAlmostEqual(actual["median_ratio"],median(values))
                        self.assertEqual(actual["lower"], sum(x < 1 for x in values))

    def test_impossible_memory_components_and_reversed_heap(self):
        original = report.read(self.folder/"memory.jsonl")
        for key in ("anon_max", "file_max"):
            for invalid in (0, 999999999999, float("inf"), 11111.5):
                rows = deepcopy(original)
                rows[0]["diagnostic"][key] = invalid
                with self.subTest(key=key, invalid=invalid), self.assertRaisesRegex(ValueError, "resident"):
                    self.reader.memory(rows)
        for mode in ("external", "heap"):
            rows = report.read(self.folder/"memory.jsonl")
            diagnostic = next(r["diagnostic"] for r in rows if r["mode"]==mode)
            if mode == "external":
                # Leave the individual maxima untouched. Only the sum is wrong.
                diagnostic["high"]["RssShmem"] += 1
            else:
                diagnostic["high_words"] = diagnostic["final_words"]-1
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.reader.memory(rows)

    def test_resident_maxima_fit_the_available_observations(self):
        rows = report.read(self.folder/"memory.jsonl")
        d = rows[0]["diagnostic"]
        high = d["high"]
        for anon, file, shared, minimum in ((0,0,0,1), (1,0,0,2), (0,1,0,2),
                                             (1,1,0,3), (1,1,2,2)):
            high["RssShmem"] = shared
            high["RssAnon"] = high["VmRSS"] - high["RssFile"] - shared
            d.update(anon_max=high["RssAnon"]+anon, file_max=high["RssFile"]+file, samples=minimum)
            with self.subTest(anon=anon, file=file, shared=shared):
                self.reader.memory(rows)
                if minimum > 1:
                    d["samples"] -= 1
                    with self.assertRaisesRegex(ValueError, "resident sample count"):
                        self.reader.memory(rows)

    def test_relocation_keeps_the_first_observation_and_builds(self):
        import review_location
        first = (self.folder/"location-stop.jsonl").read_bytes()
        rows = report.read(self.folder/"locations.jsonl")
        meta = (self.folder/"run.json").read_bytes()
        for name in ("indexed", "delta"):
            self.assertEqual(rows[0]["builds"][name], json.loads(meta)["builds"][name]["build"])
        results = review_location.summarize(rows,first)
        self.assertEqual(sum(len(g) for a in results.values() for g in a.values()),36)
        changed = first.replace(b'"timeout":false', b'"timeout":true')
        self.assertNotEqual(first, changed)
        with self.assertRaisesRegex(ValueError, "missing initial observation"):
            review_location.summarize(rows,changed)
        rows[1]["probe"] = rows[0]["builds"]["indexed"]["executables"][run.PROBE]
        with self.assertRaises(ValueError):
            review_location.summarize(rows,first)


if __name__ == "__main__":
    unittest.main()
