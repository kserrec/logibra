"""Checks for the difference between a witness and all sufficient reasons."""
import json
import sys
import unittest

from common import HERE, NATIVE, encode
from dispute import explain, native_batch, score, truth, withdrawals
from payment import CASES, request
from payment_check import check

EXE = sys.argv.pop() if len(sys.argv) > 1 else NATIVE
DATA = json.loads((HERE/"results/dispute.json").read_bytes())


def wire(tool, case="dispute", version=1):
    return DATA["records"][str(version)][str(CASES[case])][tool]["wire"]


def inspect_native_change(edit):
    obj = json.loads(wire("Logibra"))
    edit(obj["evidence"][1])
    return encode(obj)


class DisputedPayment(unittest.TestCase):
    def test_masked_change_and_redundancy(self):
        # 75 is the matched invoice path. 77 substitutes the waiver for Match.
        self.assertEqual(truth(1,239,4), ([75,77], [1,6,8,64]))
        self.assertEqual(truth(2,239,4), ([75], [1,2,8,64]))
        self.assertEqual(truth(1,239,5), ([160], [32,128]))
        for tool in ("Logibra","ZEN","Python"):
            old = DATA["population"]["1"]
            new = DATA["population"]["2"]
            self.assertIn(4, old[239 ^ 4][tool])       # Remove Waiver.
            self.assertIn(4, old[239 ^ 2][tool])       # Remove Match.
            self.assertNotIn(4, old[239 ^ 6][tool])    # Remove both.
            self.assertNotIn(4, new[239 ^ 2][tool])
            self.assertIn(5, new[239 ^ 2][tool])
            self.assertEqual(explain(1,239,old[239][tool]), [[75,77],[160]])
        linked = DATA["population"]["1"][239]["linked"][0]
        self.assertEqual(linked, [77])
        self.assertEqual(withdrawals(linked), [1,4,8,64])
        self.assertEqual(withdrawals([]), [])

    def test_stale_and_wrong_question(self):
        # Both versions of pending fire exactly the same rules.
        for tool in ("Python","ZEN","Logibra"):
            saved = wire(tool, "pending")
            check(tool, 1, 215, saved)
            for version, mask, query in ((2,215,"Release"), (1,199,"Release"),
                                         (1,215,"Validated")):
                with self.subTest(tool=tool, v=version, m=mask, q=query), self.assertRaises(ValueError):
                    check(tool, version, mask, saved, query)
        saved = wire("Logibra","pending")
        other = dict(request(1,215), conditions=["±?x+Validated"])
        messages = [dict(wire=saved,expected=req)
                    for req in (None, request(1,215), request(2,215), other)]
        self.assertEqual(native_batch(EXE,messages), ["verified","verified","different","different"])

    def test_native_evidence(self):
        def missing(selection):
            # R1 is unused in R4's recorded chain. Remove it and renumber
            # the later steps so that every remaining parent is still valid.
            steps = selection["evidence"]["steps"]
            removed = next(s for s in steps if s["reason"][0]=="Applied")
            steps.remove(removed)
            for step in steps:
                if step["id"] > removed["id"]:
                    step["id"] -= 1
                    for link in step["reason"][1]["parents"]:
                        if link[1] > removed["id"]:
                            link[1] -= 1
            root = selection["rows"][0]["checks"][0]
            root["support"][0] -= 1
            root["opposition"][0] -= 1

        def application(d):
            return d["evidence"]["steps"][-2]["reason"][1]

        edits = [missing, lambda d: application(d)["parents"].pop(),
                 lambda d: application(d)["parents"][0].__setitem__(1,1),
                 lambda d: application(d)["binding"][0][1].__setitem__(0,"other"),
                 lambda d: d["evidence"]["steps"][-1]["conclusion"].update(positive=True)]
        messages = []
        for i, edit in enumerate(edits):
            changed = inspect_native_change(edit)
            with self.subTest(edit=i), self.assertRaises(ValueError):
                check("Logibra",1,239,changed)
            messages.append(dict(wire=changed,expected=request(1,239)))
        self.assertEqual(native_batch(EXE,messages), ["invalid"]*len(messages))

    def test_alternative_records(self):
        for tool in ("Python","ZEN"):
            data = json.loads(wire(tool))
            if tool == "Python":
                data["fired"].remove(1)
            else:
                for node in ("screen","decision"):
                    side = "output" if node=="screen" else "input"
                    data["trace"][node][side]["hits"].pop(0)
                data["trace"]["screen"]["traceData"].pop(0)
            with self.assertRaises(ValueError):
                check(tool,1,239,encode(data))
        data = json.loads(wire("ZEN"))
        for hits in (data["result"], data["trace"]["decision"]["output"], data["trace"]["out"]["input"]):
            hits[0]["result"], hits[1]["result"] = "Oppose", "Release"
        with self.assertRaises(ValueError):
            check("ZEN",1,239,encode(data))

    def test_coverage(self):
        population = dict(DATA["population"])
        population["2"] = population["2"][:-1]
        with self.assertRaises(ValueError):
            score(population)


if __name__ == "__main__":
    unittest.main()
