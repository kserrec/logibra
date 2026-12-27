"""Rebuild the development draw manifest from input documents only.

Optional Hypothesis pin. Does not import or execute a candidate or read
any recording. Digests keep the draw order and multiplicity significant.
"""

from datetime import date
from hashlib import sha256
from importlib.metadata import version
import json

from hypothesis import Phase, given, seed, settings, strategies as st

from baseline_inputs import jobs
from zen_graph import encode


def schedule(job):
    domain = job["domain"]
    limits = {"cents": set(), "day_number": set()}
    for source in job["sources"]:
        for node in source["graph"]["nodes"][1:-1]:
            table = node["content"]
            for column in table["inputs"]:
                field = column["field"]
                if field in limits:
                    for row in table["rules"]:
                        guard = row[column["id"]]
                        if guard:
                            limits[field].add(int(guard.split()[1]))

    def choices(name, values):
        lo, hi = min(values), max(values)
        sample = {lo, hi}
        for cutoff in limits[name]:
            if lo <= cutoff <= hi:
                sample.update(range(max(lo, cutoff - 1), min(hi, cutoff + 1) + 1))
        return st.one_of(st.sampled_from(sorted(sample)), st.integers(lo, hi))

    days = [date.fromisoformat(day).toordinal() for day in domain["days"]]
    points = []

    @seed(job["seed"])
    @settings(database=None, deadline=None, max_examples=64, phases=(Phase.generate,))
    @given(choices("day_number", days), choices("cents", domain["prices"]),
           st.integers(0, 2 ** len(domain["flags"]) - 1))
    def collect(day, cents, mask):
        points.append([date.fromordinal(day).isoformat(), cents, mask])

    collect()
    return dict(seed=job["seed"], count=len(points), digest=sha256(encode(points).encode()).hexdigest())


if __name__ == "__main__":
    if version("hypothesis") != "6.178.0":
        raise SystemExit("use the registered Hypothesis release")
    expected = {job["domain"]["id"]: schedule(job)
                for task in ("discovery", "shipping") for job in jobs(task)}
    print(json.dumps(expected, sort_keys=True, indent=2))
