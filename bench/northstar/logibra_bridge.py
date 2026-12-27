"""One named-support request per source version and order. No labels."""

from contextlib import contextmanager
from datetime import date
from hashlib import sha256
import subprocess

from policy_map import START
from python_model import read
from zen_graph import UnsupportedGraph, decode, encode


STATES = ("neither", "supported-only", "opposed-only", "both")
STOPS = {"resource_limit": "work_refusal", "incomplete_search": "incomplete",
         "outside_fragment": "unsupported", "internal": "process_failure",
         "lexical": "invalid_input", "syntactic": "invalid_input", "name_resolution": "invalid_input",
         "different_request": "rejected", "invalid": "rejected", "incompatible": "unsupported"}


class Stopped(Exception):
    def __init__(self, report):
        super().__init__(report["detail"])
        self.report = report
        self.status = STOPS[report["failure"]]


@contextmanager
def driver(path, *, announce=False):
    """One synchronous stream per batch. A failed call has no evidence line."""
    with subprocess.Popen([path], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        if announce:
            print("started", flush=True)

        def call(query, wire=None):
            if wire is not None and b"\n" in wire:
                raise ValueError("expected one evidence line")
            proc.stdin.write(encode(dict(query, replay=wire is not None)).encode() + b"\n")
            if wire is not None:
                proc.stdin.write(wire + b"\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError(f"native process stopped ({proc.wait()})")
            meta = decode(line)
            if "failure" in meta:
                raise Stopped(meta)
            if wire is None:
                line = proc.stdout.readline()
                if not line.endswith(b"\n"):
                    raise RuntimeError("incomplete native export")
                wire = line[:-1]
            return meta, wire
        try:
            yield call
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"native exit {proc.returncode}")


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


class Translation:
    def __init__(self, job, side, assignment):
        d, source = job["domain"], job["sources"][side]
        declared = d["flags"] + d["fixed"]
        if len(set(declared)) != len(declared):
            raise ValueError("duplicate observation ID")
        self.model = read(source, job["task"] != "dispatch", declared)
        self.rows = {r.id: r for stage in self.model.stages for r in stage}
        heads = sorted({r.conclusion.split(".")[0] for r in self.rows.values()})
        if d["question"] not in heads:
            raise UnsupportedGraph("no such decision")
        self.flags = {f: f"F{i}" for i, f in enumerate(sorted(self.model.reports))}
        self.signs = {key: f"D{i}" for i, key in enumerate(heads)}
        self.goal = "±o*+" + self.signs[d["question"]]
        self.context = assignment, side
        ordered = list(self.flags.values()) + list(self.signs.values())
        self.preamble = [f"@term {name}" for name in ordered] + ["±o*+Here"]
        self.rules = {r.id: dict(body=[self.literal(k) for k in r.requires] or ["±?x+Here"],
                                 head=self.literal(r.conclusion)) for r in self.rows.values()}
        # Source row addresses include the node and zero-based offset within its table.
        locations = {cell["_id"]: [node["id"], i] for node in source["graph"]["nodes"][1:-1]
                     for i, cell in enumerate(node["content"]["rules"])}
        self.key = dict(reports=self.flags, decisions=self.signs, locations=locations,
                        version=self.model.version, first_report=len(self.preamble) + 1)

    def literal(self, key):
        if key in self.flags:
            return "±?x+" + self.flags[key]
        predicate, sign = key.split(".")
        return "±?x" + ("+" if sign == "support" else "−") + self.signs[predicate]

    def translate(self, request):
        point = self.model.point(request)
        day = date.fromordinal(point["day_number"]) if self.model.until else START
        eligible = [r.id for r in self.rows.values() if r.covers(point.get("cents", 0), day)]
        present = [k for k in self.flags if point["reports"][k]]
        facts = ["±o*+" + self.flags[k] for k in present]
        binding = "-- " + digest([*self.context, request])
        query = dict(source="\n".join(self.preamble + facts + [binding]), goal=self.goal,
                     rules=[self.rules[key] for key in eligible])
        return query, eligible

    def project(self, meta, eligible):
        """All applications, even if multiple rows yield the same signed key."""
        found = set()
        for index, assignment, binding, symbol, positive in meta["applications"]:
            if not 1 <= index <= len(eligible) or assignment != 0 or binding != [["?x", "o", True]]:
                raise ValueError("unexpected application or binding")
            row = eligible[index - 1]
            predicate, sign = self.rows[row].conclusion.split(".")
            if row in found or self.signs[predicate] != symbol or positive != (sign == "support"):
                raise ValueError("duplicate or mis-signed row")
            found.add(row)
        return [key for key in eligible if key in found], STATES.index(meta["state"])


def translations(job):
    if job["method"] != "logibra":
        raise ValueError("wrong method")
    assignment = digest(job)
    sides = [Translation(job, side, assignment) for side in range(len(job["sources"]))]
    if any(s.flags != sides[0].flags for s in sides):
        raise ValueError("different report rosters")
    return sides
