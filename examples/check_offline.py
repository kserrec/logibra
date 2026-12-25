"""Exercise Term Logibra's examples with local build products and no credentials."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


TOUR, TFL, ENGINE, LIST, CLUB, MOSS = sys.argv[1:]
EXAMPLES = Path("examples")


def run(*args, data=b"", status=0, path="/dev/null"):
    process = subprocess.run(args, input=data, capture_output=True, timeout=30,
                             env={"PATH": path, "LC_ALL": "C.UTF-8"})
    if process.returncode != status:
        raise AssertionError((args, process.returncode, process.stderr[:500], process.stdout[:500]))
    return process.stdout


def tour():
    guide = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    names = re.findall(r"^\| `([a-z]+)` \|", guide, re.MULTILINE)
    assert names == [line.split()[0] for line in run(TOUR, "--list").decode().splitlines()]
    assert len(names) == len(set(names)) == 22
    assert not run(TOUR, "unknown", status=2)
    human = run(TOUR)
    assert human == b"".join(run(TOUR, name) for name in names)
    assert human.count(b"refused (resource_limit)") == 3
    assert human.count(b"refused (outside_fragment)") == 4
    records = run(TOUR, "--records")
    assert records == b"".join(run(TOUR, "--records", name) for name in names)
    # Compare coverage with the frozen v1 examples, independently of the tour list.
    reference = Path("test/evidence-v1.records").read_bytes().splitlines()
    expected = {json.loads(row)["request"][0] for row in reference}
    methods, synthetic, moss, clients = set(), set(), set(), set()
    paths = "stdlib/v1/paths.tfl"
    for row in records.splitlines():
        record = json.loads(row)
        request = record["request"]
        methods.add(request[0])
        checked = json.loads(run(TFL, "replay", "--json", data=row))
        assert checked["ok"] and checked["source_id"] == record["source_id"]
        assert checked["bytes"] == len(row)
        if request[0] == "Synthetic":
            synthetic.add(request[1][0])
        if request[0] == "Moss":
            moss.add(request[1][0])
        if request[0] == "Modules" and request[1]["entry"] in ("family.tfl", "organization.tfl"):
            entry = request[1]["entry"]
            clients.add(entry)
            assert request[1]["files"] == [
                [path, (EXAMPLES / path).read_bytes().decode()] for path in (paths, entry)]
            provenance = record["evidence"][1]["provenance"]
            assert [rule["site"]["owner"] for rule in provenance["rules"][:2]] == ["PathsV1"] * 2
            assert any(g["rule_id"] == 2 and g["round"] == 2 for g in provenance["groundings"])
    assert methods == expected and len(methods) == 52
    assert len(synthetic) == 8 and len(moss) == 11
    assert clients == {"family.tfl", "organization.tfl"}
    assert len(records.splitlines()) == human.count(b" replayed]") == 96
    print("22 examples, 96 replays, 52 operations, 8 synthetic profiles, 11 Moss fragments")


def files():
    for name in ("readers", "disputed", "library", "roster", "shared-reader"):
        path = EXAMPLES / (name + ".tfl")
        assert run(TFL, "format", path) == path.read_bytes()
    readers = "examples/readers.tfl"
    suite = json.loads(run(TFL, "--timeout-ms", "5000", "test", "--json", "--snapshot",
                           "examples/readers.snapshot.jsonl", readers, "examples/readers.test.jsonl"))
    assert (suite["passed"], suite["failed"]) == (7, 0)
    partial = suite["tests"][5]["actual"]
    assert partial["coverage"] == "work_limit" and partial["unchecked"] == ["Ben*", "Cal*"]
    dispute = json.loads(run(TFL, "test", "--json", "examples/disputed.tfl", "examples/disputed.test.jsonl"))
    assert (dispute["passed"], dispute["failed"]) == (6, 0)

    request = ["signed-ask", readers, "±Ada*+Reader"]
    proof = run(TFL, "evidence", *request)
    assert json.loads(run(TFL, "replay", "--json", *request, data=proof))["outcome"] == "yes"
    for args, data, kind in [
        (request[:-1] + ["±Ben*+Reader"], proof, "different_request"),
        (["signed-ask", "examples/shared-reader.tfl", request[-1]], proof, "different_request"),
        ([], proof[:-1], "invalid"),
        (["--max-work", "1"], proof, "resource_limit"),
    ]:
        reply = json.loads(run(TFL, "replay", "--json", *args, data=data, status=2))
        assert not reply["ok"] and reply["errors"][0]["class"] == kind
    assert not run(TFL, "evidence", "--max-bytes", "1", *request, status=2)

    for verb, filename, status, verdict in [
        ("why", "shared-book.json", 0, "yes"), ("why-not", "separate-books.json", 1, "open")
    ]:
        query = (EXAMPLES / filename).read_text(encoding="utf-8")
        explanation = json.loads(run(TFL, verb, "--json", "examples/shared-reader.tfl",
                                     query, status=status))["explanation"]
        answer = explanation["answer"]
        assert answer["verdict"] == verdict and not explanation["named_witness"]
        if verdict == "yes":
            assert answer["proof"]["positive"]
        else:
            assert answer["countermodel"] and answer["model_for_question"]
    print("Formatting, snapshots, disputed facts, scoped explanations and replay boundaries passed")


def family():
    manifest = "examples/logibra.json"
    build = json.loads(run(TFL, "build", "--json", manifest))
    for relation, status, verdict in [("Reach", 0, "yes"), ("Direct", 1, "open")]:
        request = ["project-ask", manifest, f"±Mei*+(PathsV1.{relation}±Eve*)"]
        answer = json.loads(run(TFL, "--json", *request, status=status))
        assert answer["verdict"] == verdict and answer["fingerprint"] == build["fingerprint"]
        record = run(TFL, "evidence", *request)
        checked = json.loads(run(TFL, "replay", "--json", *request, data=record))
        assert checked["inputs"] == "supplied" and checked["outcome"] == verdict
        assert checked["source_id"] == answer["source_id"]
    print("Recursive project and direct-edge questions replayed")


def session():
    question = "support ±a*+Reader"
    edits = [question, "retract 2", question, "replace 1 ±a*+", question,
             "add ±a*−Reader", question, "reload", "quit"]
    output = run(TFL, "repl", "--json", "examples/disputed.tfl", data=("\n".join(edits)+"\n").encode())
    replies = [json.loads(line) for line in output.splitlines()]
    assert replies[4]["operation"] == "replace" and replies[4]["errors"][0]["class"] == "syntactic"
    assert [r["state"] for r in replies if r["operation"] == "support"] == [
        "both", "supported-only", "supported-only", "both"]
    assert replies[-2]["operation"] == "reload" and replies[-2]["ok"]
    print("Retraction, rejected edit, addition and reload passed")


def clients():
    assert "Reads Gold*" in run(LIST).decode()
    assert run(CLUB).count(b"replayed") == 2
    comparison = run(MOSS)
    assert b"Open. Both answers are possible." in comparison
    assert b"Yes. The premises imply the conclusion." in comparison

    # Dune supplies the build name. Exercise bare-name lookup using only this engine.
    with TemporaryDirectory() as directory:
        (Path(directory) / "logibra-engine").symlink_to(Path(ENGINE).resolve(strict=True))
        actual = run(sys.executable, "-I", "-B", "examples/import_roster.py",
                     path=directory).decode().splitlines()
    expected = []
    for name in ("roster.csv", "roster.json"):
        expected.extend([name + " ±Ada*+Member supported-only", name + " ±Ben*+Member neither",
                         name + " ±Ben*+Reader opposed-only", name + " ±Ada*+(Knows±Ben*) supported-only",
                         "Rule 1 used " + name + " record 1 field reads"])
    assert actual == expected
    print("Reading list, reading club, Moss comparison and both roster proofs passed")


tour()
files()
family()
session()
clients()
