"""Optional Z3 controls on separate synthetic tables, never the recorded trials."""

from copy import deepcopy
from datetime import date
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import z3 as z

from check_symbolic import check, replay
from policy_map import Row, START
from symbolic import Search, assumption, solve
from symbolic_cases import QUESTIONS, QUERY_MS, unresolved
from symbolic_worker import run
from zen_graph import Source, UnsupportedGraph, decode, document, encode


DAY = "2025-03-01"


def toy():
    stop = date(2026, 1, 1)
    flags = ["allow", "other", "refuse", "appeal"]

    def row(key, needs, head, low=0):
        return Row(key, key, tuple(needs.split()), head, low, 10001, START, stop)

    def graph(after):
        stages = ((row("A", "allow", "ok.support"), row("B", "other", "ok.support"),
                   row("C", "refuse", "ok.opposition")),
                  (row("D", "ok.support", "release.support", 20 if after else 19),
                   row("E", "ok.opposition", "release.opposition"),
                   row("F", "appeal" if after else "other", "release.support")))
        key = "later" if after else "earlier"
        return dict(version=key, graph=document(Source(key, frozenset(flags), stages, stop)))

    d = dict(days=[DAY], active_days=[DAY], prices=[18, 19, 20], flags=flags, fixed=[],
             id="toy", question="release", contract="same_states_and_reasons")
    return dict(task="discovery", method="z3", domain=d, sources=[graph(False), graph(True)])


class SolverTests(unittest.TestCase):
    def test_each_input_and_sign_against_independent_expressions(self):
        s = Search(toy())
        for price, mask in product((18, 19, 20), range(16)):
            old = bool(mask & 2 or (mask & 1 and price >= 19))
            new = bool(mask & 8 or (mask & 3 and price >= 20))
            expect = [int(bit) + 2 * bool(mask & 4) for bit in (old, new)]
            inputs = s.bind({"point": ["toy", DAY, price, mask]})
            self.assertEqual(s.solver.check(*inputs), z.sat)
            _, results = s.witness(s.solver.model())
            self.assertEqual([v["state"] for v in results], expect)
            self.assertEqual(s.solver.check(*inputs, assumption("changed", s.solver)), z.sat if old != new else z.unsat)

    def test_calendar_price_and_subset_bounds(self):
        job = toy()
        job["domain"]["prices"] = [18, 20]
        s = Search(job)
        for bad in (s.price == 19, s.day != date.fromisoformat(DAY).toordinal(),
                    z.And(s.sub[0], z.Not(s.flags[0]))):
            self.assertEqual(s.solver.check(bad), z.unsat)

    def test_one_rewrite_changes_reasons_without_a_state_change(self):
        s = Search(toy())
        args = s.bind(dict(point=["toy", DAY, 20, 9]))
        self.assertEqual(s.solver.check(assumption("changed", s.solver), *args), z.unsat)
        for key in ("violation", "reasons_only"):
            self.assertEqual(s.solver.check(assumption(key, s.solver), *args), z.sat)
            part, outcomes = s.witness(s.solver.model(), subset=True)
            self.assertEqual(part[-1], 8)
            self.assertEqual([o["state"] for o in outcomes], [0, 1])

    def test_empty_scope_and_both_permission_inclusions(self):
        job = toy()
        job["domain"].update(active_days=[], contract="no_new_permissions")
        s = Search(job)
        for name in ("outside_scope", "gain", "loss", "violation"):
            self.assertEqual(solve(s.solver, name)["status"], "sat")
        job["sources"][1]["graph"] = deepcopy(job["sources"][0]["graph"])
        s = Search(job)
        for name in QUESTIONS:
            self.assertEqual(solve(s.solver, name)["status"], "unsat")

    def test_unsupported_and_invalid_domains(self):
        j = toy()
        j["sources"][0]["graph"]["nodes"][1]["content"]["hitPolicy"] = "first"
        with self.assertRaises(UnsupportedGraph):
            Search(j)
        for update in (dict(fixed=["allow"]), dict(days=[]), dict(prices=[True])):
            j = toy()
            j["domain"].update(update)
            with self.assertRaises(ValueError):
                Search(j)

    def test_saved_assertions_survive_repeated_construction(self):
        self.assertEqual(len({Search(toy()).solver.sexpr() for _ in range(6)}), 1)

    def test_work_stop_does_not_imply_unsat_or_timeout(self):
        s = Search(toy())
        s.solver.set(rlimit=1)
        row = solve(s.solver, "violation")
        self.assertEqual(row["status"], "unknown")
        self.assertTrue(row["reason"])
        cap = QUERY_MS * 1_000_000
        self.assertEqual(unresolved("timeout", 1), "solver_timeout")
        self.assertEqual(unresolved("canceled", cap - 1), "unknown")
        self.assertEqual(unresolved("canceled", cap), "solver_timeout")
        self.assertEqual(unresolved("incomplete", cap + 1), "unknown")

    def test_timed_fresh_process_checks(self):
        from collect_symbolic import attempt
        from symbolic_cases import SECOND
        with TemporaryDirectory() as root:
            path = Path(root) / "toy.jsonl"
            self.assertEqual(attempt(toy(), path, 0)["status"], "unattempted")
            self.assertFalse(path.exists())
            result = attempt(toy(), path, 12 * SECOND)
            self.assertEqual(result["status"], "complete", result)
            self.assertEqual(result["children"], 2)
            self.assertEqual(len(result["check"]["checks"]), 14)

    def test_source_traces_and_replay_of_saved_formulas(self):
        job = toy()
        with TemporaryDirectory() as root:
            path = Path(root) / "trial.jsonl"
            with path.open("w") as stream:
                run(job, stream)
            text, answers, witnesses = check(job, path)
            self.assertTrue(witnesses)
            checks, stopped = replay(job, text, answers)
            self.assertEqual(len(checks), 14)
            self.assertIsNone(stopped)
            with self.assertRaisesRegex(ValueError, "SMT assertions"):
                replay(job, text + "(assert false)\n", answers)
            altered = deepcopy(answers)
            altered[0]["point"][-1] = 0
            with self.assertRaisesRegex(ValueError, "SMT replay"):
                replay(job, text, altered)
            raw = list(map(decode, path.read_text().splitlines()))
            raw[1]["fresh"][0]["versions"][0]["state"] ^= 1
            path.write_text("".join(encode(r) + "\n" for r in raw))
            with self.assertRaisesRegex(ValueError, "model signs"):
                check(job, path)


if __name__ == "__main__":
    unittest.main()
