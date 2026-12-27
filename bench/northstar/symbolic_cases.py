"""Shared assignment and record conventions for Step 45.9."""

from datetime import date
from hashlib import sha256

from baseline_inputs import jobs
from zen_graph import UnsupportedGraph, encode


DESIGN = "58081264163136e154ff4a456d8b3a096d212b71"
PINS = {"zen-engine": "2.1.8", "z3-solver": "5.5.0.0"}
LIMIT = 768 * 1024**2
SECOND = 1_000_000_000
QUERY_MS = 2000
QUESTIONS = ("violation", "gain", "loss", "changed",
             "neither", "support_only", "opposition_only", "both",
             "support_added", "support_removed", "opposition_added", "opposition_removed",
             "outside_scope", "reasons_only")


def assignments():
    for task in ("discovery", "shipping"):
        for pair in jobs(task):
            yield dict(task=task, method="z3", **pair)


def filename(job):
    return f'{job["task"]}-z3-{job["domain"]["id"]}.jsonl'


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def unresolved(reason, elapsed_ns):
    # Z3 5.5.0 reports "canceled" both for a work stop and for some
    # check-with-assumption timeouts. Preserve the literal reason too.
    expired = elapsed_ns >= QUERY_MS * 1_000_000
    if "timeout" in reason.lower() or (reason.lower() == "canceled" and expired):
        return "solver_timeout"
    return "unknown"


def ordinal(text):
    day = date.fromisoformat(text)
    if day.year != 2025 or day.isoformat() != text:
        raise ValueError("expected a canonical day in 2025")
    return day.toordinal()


def validate(job):
    task, d = job["task"], job["domain"]
    if task not in ("discovery", "shipping") or job["method"] != "z3":
        raise UnsupportedGraph("outside symbolic tasks")
    if len(job["sources"]) != 2 or len({s["version"] for s in job["sources"]}) != 2:
        raise ValueError("expected two versions")
    flags = d["flags"] + d["fixed"]
    if len(set(flags)) != len(flags) or any(not f or "." in f for f in flags):
        raise ValueError("invalid or repeated report")
    if len(d["flags"]) > 6:
        raise UnsupportedGraph("more than six variable observations")
    days, prices = d["days"], d["prices"]
    if (not days or days != sorted(set(days)) or not set(d["active_days"]) <= set(days)
            or not prices or prices != sorted(set(prices))
            or any(type(p) is not int or not 0 <= p <= 10000 for p in prices)):
        raise ValueError("invalid calendar or price domain")
    for day in days:
        ordinal(day)
    if task == "shipping" and prices != [0, 10000]:
        raise ValueError("expected whole shipping range")


def point(domain, day, price, mask):
    return [f'{domain["id"]}-{day}-{price}-{mask}', day, price, mask]


def write(stream, record):
    stream.write(encode(record) + "\n")
    stream.flush()
