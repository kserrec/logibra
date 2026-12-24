"""Regressions for false passes in the private comparison drivers."""
import json
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

import run
from programs import encode


class TrialChecks(unittest.TestCase):
    def test_ambiguous_answers(self):
        replies = [
            r'{"answer":{"ada":"no","ad\u0061":"yes"},"work":1}',
            '{"answer":{},"answer":{"ada":"yes"},"work":1}',
        ]
        for reply in replies:
            with self.subTest(reply=reply), patch.object(run, "run", return_value=(reply, 1)):
                with self.assertRaises(ValueError):
                    run.logibra("input", [], {"ada": "yes"})

        with patch.object(run, "run", return_value=('{"answer":null,"answer":[[],[]]}', 1)):
            with self.assertRaises(ValueError):
                target = dict.fromkeys(("ada", "ben", "cal", "dia"), "open")
                run.alternative([""], [], "classes", 0, target)

    def test_replay_status_agrees_with_process(self):
        wire = encode({"source_id": "id", "schema": "logibra-evidence-1"})
        result = encode(dict(answer="yes", work=1, record=wire))
        success = dict(operation="replay", schema="tfl-cli-0.1", ok=True, exit_status=0,
                       status="success", evidence_schema="logibra-evidence-1", source_id="id",
                       inputs="embedded", method="numerical-exact", outcome="yes", bytes=len(wire))
        diagnostic = {"class": "invalid", "message": "Evidence did not verify", "source": "replay",
                      "line": None, "column": None, "span": None, "source_line": None}
        failure = dict(operation="replay", schema="tfl-cli-0.1", ok=False, exit_status=2,
                       status="input-failure", errors=[diagnostic])

        def check(valid, truncated, *, encoding="utf-8", stderr=b"", code=0, indent=None):
            replies = [
                CompletedProcess([], 0, result.encode(), b""),
                CompletedProcess([], code, json.dumps(valid, indent=indent).encode(encoding), stderr),
                CompletedProcess([], 2, encode(truncated).encode(), b""),
            ]
            with patch("subprocess.run", side_effect=replies):
                run.replay("counts", "input", "yes")

        check(success, failure)
        for change in (dict(encoding="utf-16"), dict(stderr=b"Internal error"), dict(code=2),
                       dict(indent=2)):
            with self.subTest(process=change), self.assertRaises(ValueError):
                check(success, failure, **change)
        for malformed in (None, [], 42):
            with self.subTest(summary=malformed), self.assertRaises(ValueError):
                check(malformed, failure)
            with self.subTest(error=malformed), self.assertRaises(ValueError):
                check(success, dict(failure, errors=[malformed]))
        for bad in (dict(ok="false"), dict(exit_status=2), dict(exit_status=False),
                    dict(operation="ask"), dict(status="input-failure"), dict(source_id="other"),
                    dict(method="selection"), dict(outcome="no"), dict(inputs="supplied"),
                    dict(evidence_schema="wrong"), dict(errors=[{"class": "invalid"}])):
            with self.subTest(valid=bad), self.assertRaises(ValueError):
                check({**success, **bad}, failure)
        for bad in (dict(ok=True), dict(exit_status=0), dict(status="success"),
                    dict(outcome="yes"), dict(errors=[diagnostic, diagnostic]),
                    dict(errors=[{"class": "invalid", "source": "replay"}])):
            with self.subTest(truncated=bad), self.assertRaises(ValueError):
                check(success, {**failure, **bad})
        for bad in ({"class": "resource_limit"}, dict(source="ask"), dict(message=[]),
                    dict(message=""), dict(span=42), dict(line=1), dict(column=2),
                    dict(source_line="unrelated")):
            with self.subTest(diagnostic=bad), self.assertRaises(ValueError):
                check(success, dict(failure, errors=[{**diagnostic, **bad}]))

    def test_numbers_have_their_declared_types(self):
        for value in (False, True, 0.0, 1.0):
            stage = int(value)
            expected = ["yes", value, 4] if stage else ["open", value, 5]
            with self.subTest(target=value), self.assertRaises(ValueError):
                run.TARGETS["counts"](stage, expected)
        for value in (True, 1.0, -1, 0):
            raw = encode(dict(answer="yes", work=value))
            with self.subTest(work=value), patch.object(run, "run", return_value=(raw, 1)):
                with self.assertRaises(ValueError):
                    run.logibra("input", [], "yes")
        for value in (True, False, 0, -1, float("nan"), float("inf")):
            with self.subTest(time=value), self.assertRaises(ValueError):
                run.timing([[1] * 9, [value] + [1] * 8])

    def test_required_workloads(self):
        for task in list(run.PROGRAMS):
            with self.subTest(missing=task), patch.dict(run.PROGRAMS):
                del run.PROGRAMS[task]
                with patch.object(run, "check"), patch("sys.argv", ["run.py", "--recorded"]):
                    with self.assertRaises(ValueError):
                        run.main()

    def test_recorded_report(self):
        report = (run.HERE / "README.md").read_text(encoding="utf-8")
        raw = (run.HERE / "classes.json").read_bytes()
        saved = json.loads(raw)
        row = next(line for line in report.splitlines() if line.startswith("| classes 0 |"))
        run.verify_table("classes", saved, report)
        edits = {
            "extra row inside": report.replace(row, "| classes 0 | stale |\n" + row),
            "extra row outside": report + "\n| classes 0 | stale |\n",
            "extra range": report + "\n| Sample range | — | — | — | 0–1 / 0–1 | 0–1 / 0–1 |\n",
            "second table": report.replace("## Escalation routes",
                                           "| Revision | Input bytes | Work | Evidence bytes | Fresh ms | Warm ms |\n"
                                           "|---|---:|---:|---:|---:|---:|\n"
                                           "| Sample range | — | — | — | 0–1 / 0–1 | 0–1 / 0–1 |\n\n"
                                           "## Escalation routes"),
            "wrong task": report.replace("## Eligibility", "## Other task"),
            "duplicate heading": report + "\n## Eligibility\n",
            "wrong values": report.replace(row, row.replace(" / ", " + ")),
        }
        for name, edit in edits.items():
            with self.subTest(change=name), self.assertRaises(ValueError):
                run.verify_table("classes", saved, edit)
        # Leave the median intact and invalidate only the reported range.
        for mode in ("warm", "cold"):
            for side in (0, 1):
                changed = json.loads(raw)
                values = changed[0][mode][side]
                values[values.index(max(values))] = 1_000_000
                with self.subTest(mode=mode, side=side), self.assertRaises(ValueError):
                    run.verify_table("classes", changed, report)

    def test_partial_reply_with_the_right_answer(self):
        target = dict(ada="yes", ben="no", cal="open", dia="yes")
        for mode in ([], ["batch"]):
            extra = {"samples": [1] * 9} if mode else {}
            signed = encode(dict(answer=target, work=1, errors=["partial"], **extra))
            other = encode(dict(answer=[[["ada"], ["dia"]], [["ben"]]], error="partial", **extra))
            with patch.object(run, "run", return_value=(signed, 1)), self.assertRaises(ValueError):
                run.logibra("input", mode, target)
            with patch.object(run, "run", return_value=(other, 1)), self.assertRaises(ValueError):
                run.alternative(["input"], mode, "classes", 0, target)

    def test_recording_requires_actual_measurements(self):
        saved = json.loads((run.HERE / "counts.json").read_bytes())[0]
        current = {key: saved[key] for key in ("inputs", "work", "bytes")}
        run.verify_record("counts", 0, "open", current, saved)
        for edit in (dict(error="partial"), dict(warm=[]), dict(work=float(saved["work"])),
                     dict(bytes=saved["bytes"] + 1), dict(inputs=["", []]),
                     dict(alternative=[[0, 0, 0, 0], [4, 1, 3, 0]])):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                run.verify_record("counts", 0, "open", current, {**saved, **edit})

    def test_feasible_suboptimal_solutions_with_correct_verdict(self):
        # All three pairs imply yes. Only the first spans the attainable range.
        low, high = [1, 0, 0, 1], [4, 1, 2, 1]
        run.check_other("counts", 1, "yes", [low, high])
        for pair in ([[2, 1, 0, 1], high], [low, [3, 1, 1, 1]]):
            with self.subTest(bounds=pair), self.assertRaises(ValueError):
                run.check_other("counts", 1, "yes", pair)

    def test_solver_status_and_message_must_agree(self):
        infeasible = b"This problem is infeasible\n"
        sources = run.PROGRAMS["counts"](3)[1]

        def compare(status, output):
            reply = CompletedProcess(["lp_solve"], status, output, b"")
            with patch("subprocess.run", return_value=reply):
                run.alternative(sources, [], "counts", 3, "conflict")

        compare(2, infeasible)
        for code, output in [(0, infeasible), (1, infeasible), (2, b""), (2, b"timeout"),
                             (2, infeasible + b"partial output")]:
            with self.subTest(code=code, output=output), self.assertRaises(ValueError):
                compare(code, output)

    def test_duplicate_and_missing_tuples(self):
        target = dict(ada="yes", ben="no", cal="open", dia="yes")
        yes, no = [["ada"], ["dia"]], [["ben"]]
        run.check_other("classes", 0, target, [yes, no])
        for rows in ([yes * 2, no], [yes, no * 2], [yes, []], [yes[:1], no]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                run.check_other("classes", 0, target, rows)


if __name__ == "__main__":
    unittest.main()
