"""Read both Step 44.4b timing series. Never gate CI on the speed of the host."""
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import short_search as trial
from short_search import encode, require, run
from reliability_report import bounds, final, telemetry

ARCHIVE = HERE / "short-search"
# Original and specialized derive.ml inputs and independently computed stamps.
ORIGINAL = "13984a199615a42ab873da1488c14210d1d55db66a333daa64b9f0584c46c4ac"
# Reject known binaries in a different role, even on fresh recordings.
# A new linker may produce unfamiliar hashes, checked across both series.
ROLES = {
    "e1bd58311e25098ddf6366ed6af988641fadb4a07614021fd4d4913c65651709": "original",
    "d20440abe34887fa5be8f39906104b3dd5e3e5961b31f367d392198865017838": "cache",
    "b7e5ddd73463560b452139d38fe8414109cd76705cf0268eb52a86ceb9012e1c": "writer",
}
TRIALS = {
    "cache": (trial.PROTOCOL, "d10320d61ff3ad1ca23efecac63e0d8b270cf8f3ae473d3882545811846eab25",
              "fd1273257a46a3c1a89173352019571547d94253fe50d4c4b15a40cb667c0214"),
    "writer": ("short-writer-protocol.md", "0754a6cefcd7daaf4b3a4d067facb9428052386d7478ca797a00434aa15c53d3",
               "8c1ffbf601ff966692aad8e8d4e79fa722ebd9b7cae31c16f98085280b9417a5"),
}
FILES = ["counts.json", "replay.jsonl", "direct.json", "bound.jsonl", "ground.json",
         "cpu.jsonl", "checks.jsonl", "writer/cpu.jsonl", "writer/checks.jsonl"]


def seal(folder):
    return run.digest(encode([[n, run.digest((folder / n).read_bytes())] for n in FILES]).encode())


def controls(head, name):
    protocol, source, stamp = TRIALS[name]
    frozen = run.report.baseline()
    require(set(head) == {"revision","locked","platform","images","protocol","placement","cpu","sibling","controls"}
            and isinstance(head["platform"], str) and head["platform"].strip()
            and head["revision"] == trial.REV and head["locked"] == frozen[1]["builds"][0]["locked"]
            and head["protocol"] == run.digest((HERE / protocol).read_bytes()), "trial identity")
    stamp = "logibra-sha256:" + stamp
    ref, private = head["controls"]
    require(ref == {k:v for k,v in frozen[2]["controls"].items() if k != "profile_fingerprint"}
            and private == dict(compiler=stamp, fingerprint=run.identity.fingerprint(stamp),
                                old_pin="different_build"), "project checks")
    images = head["images"]
    require(set(images) == set("ABC") and images["A"] == images["B"]
            and images["A"][trial.EXE] != images["C"][trial.EXE]
            and all(set(images[k]) == {trial.EXE,"lib/tfl/derive.ml"}
                    and run.report.hex_id(images[k][trial.EXE]) for k in "ABC")
            and ROLES.get(images["A"][trial.EXE], "original") == "original"
            and ROLES.get(images["C"][trial.EXE], name) == name
            and images["A"]["lib/tfl/derive.ml"] == ORIGINAL
            and images["C"]["lib/tfl/derive.ml"] == source, "image roles")
    p = head["placement"]
    require(set(p) == {"ticks","selected","allowed"}
            and all(type(n) is int and n >= 0 for n in [*p["allowed"], p["selected"],
                                                         head["cpu"], head["sibling"]]), "CPU IDs")
    final.placement(p, p["allowed"])
    require(head["cpu"] == p["selected"]
            and head["sibling"] in p["allowed"] and head["cpu"] != head["sibling"], "placement")


def metric(rows, value):
    a, b, c = ([value(row) for row in rows if row["side"] == side] for side in "ABC")
    # An exact tie at the floor or control margin cannot clear the gate.
    def delta(y, x):
        return Fraction(str(y)) / Fraction(str(x)) - 1
    margin = max(Fraction(1,20), sorted(abs(delta(y,x)) for x,y in zip(a,b,strict=True))[7])
    ratios = [delta(y,x) for x,y in zip(a,c,strict=True)]
    change = median(ratios)
    wins = sum(r < 0 for r in ratios)
    return dict(reference=bounds(a), candidate=bounds(c), margin=float(margin), change=float(change), wins=wins,
                gain=change < -margin and wins >= 8, adverse=change > margin)


def summarize(rows):
    values = {f"{field}{i+1}":metric(rows, lambda row: row["args"][i][field])
              for field in ("cpu","allocated") for i in range(4)}
    for field in ("wall","peak_kib"):
        values[field] = metric(rows, lambda row: row[field])
    over = {side:sum(arg["cpu"] >= 1 for row in rows if row["side"] == side for arg in row["args"])
            for side in "ABC"}
    return dict(metrics=values, overruns=over, telemetry=telemetry(rows))


def sensors(before, after):
    counters = ("core_count","package_count","package_ms")
    for sample in (before, after):
        run.report.check_load(sample)
        require(set(sample) == {"load","khz","temp_mC",*counters}
                and (sample["temp_mC"] is None or type(sample["temp_mC"]) is int)
                and all(sample[k] is None or (type(sample[k]) is int and sample[k] >= 0)
                        for k in (*counters, "khz")), "sensor sample")
    for k in counters:
        require(before[k] is None or after[k] is None or before[k] <= after[k], "sensor interval")


def sensitivity(samples):
    # Post hoc only. Split whole triplets so each pair retains its control.
    rows = [row for row in samples if "side" in row]
    pairs = {"all":[], "counter_flat":[], "counter_rose":[]}
    for i in range(0, len(rows), 3):
        block = rows[i:i+3]
        triple = {row["side"]:row["args"] for row in block}
        pairs["all"].append(triple)
        changes = [(r["before"]["package_count"], r["after"]["package_count"]) for r in block]
        if all(a is not None and b is not None and a <= b for a,b in changes):
            key = "counter_rose" if any(b > a for a,b in changes) else "counter_flat"
            pairs[key].append(triple)
    def compare(group, side):
        changes = [p["C"][i]["cpu"]/p[side][i]["cpu"]-1 for p in group for i in (2,3)]
        return dict(pairs=len(changes), wins=sum(c < 0 for c in changes), change=bounds(changes))
    return {key:{s:compare(group, s) for s in "AB"} for key,group in pairs.items()}


def series(rows, name):
    head, *samples = rows
    controls(head, name)
    require(len(samples) == 110, "two complete series")
    entries = iter(samples)
    result = {}
    for reverse in (False, True):
        batches = {False:[], True:[]}
        elapsed = 0
        for group, sibling, side in trial.schedule(reverse):
            row = next(entries)
            require(set(row) == {"reverse","group","worker","side","args","wall","peak_kib","before","after"}
                    and row["reverse"] is reverse and type(row["group"]) is int
                    and row["group"] == group and row["side"] == side
                    and (row["worker"] is None or type(row["worker"]) is int)
                    and row["worker"] == (head["sibling"] if sibling else None), "trial schedule")
            sensors(row["before"], row["after"])
            args = row["args"]
            require(len(args) == 4 and all(set(a) == {"cpu","refusal","allocated"}
                    and a["refusal"] is True and run.report.number(a["cpu"],True)
                    and type(a["allocated"]) is int and a["allocated"] > 0 for a in args), "quartet")
            require(type(row["peak_kib"]) is int and 0 < row["peak_kib"] <= 768*1024
                    and run.report.number(row["wall"],True)
                    and sum(a["cpu"] for a in args) <= row["wall"] <= 30, "process costs")
            elapsed += row["wall"]
            batches[sibling].append(row)
        end = next(entries)
        require(set(end) == {"finished","seconds"} and end["finished"] is reverse
                and run.report.number(end["seconds"],True)
                and elapsed <= end["seconds"] <= 900, "series duration")
        order = "reverse" if reverse else "forward"
        for sibling, batch in batches.items():
            result[order + ("-sibling" if sibling else "-ambient")] = summarize(batch)
    return dict(conditions=result, posthoc=sensitivity(samples))


def compare(folder):
    if folder.resolve() == ARCHIVE.resolve():
        require(seal(folder) == "186a9f233092adb0aa6489259f7fcebca16cd98ca069ea9f41defdea1537b408",
                "changed archive")
    records = {name:run.report.read(path / "cpu.jsonl")
               for name,path in (("cache",folder),("writer",folder/"writer"))}
    result = {name:series(rows, name) for name,rows in records.items()}
    first, second = [rows[0]["images"] for rows in records.values()]
    require(first["A"] == second["A"] and first["C"][trial.EXE] != second["C"][trial.EXE],
            "comparison builds")
    diagnostic = (folder / "replay.jsonl").read_text().splitlines()
    trial.check_replays([json.loads(s) for s in diagnostic[1:]])
    for path in (folder, folder / "writer"):
        trial.check_exits(run.report.read(path / "checks.jsonl")[1:])
    return result


if __name__ == "__main__":
    print(encode(compare(Path(sys.argv[1]) if len(sys.argv) > 1 else ARCHIVE)))
