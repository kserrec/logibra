"""Rebuild the development draw manifest from input documents only.

Optional Hypothesis pin. No policy execution or recording reads.
Digests keep the draw order and multiplicity significant.
"""

from datetime import date
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from hypothesis import Phase, given, seed, settings, strategies as st

from baseline_inputs import jobs
from zen_graph import decode, encode


def schedule(job):
    domain = job["domain"]
    # Match the registered row interpretation, including the default
    # lower price bound. Its immediate neighbor is in the shipping domain.
    limits = {"cents": {0, 10001},
              "day_number": {date(2025, 1, 1).toordinal(), date(2026, 1, 1).toordinal()}}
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
    if sys.argv[1:] == ["one"]:
        # The pinned Hypothesis provider samples constants from loaded
        # Python modules. Expose the original search literals to it.
        # The draws themselves are rebuilt from the graph above.
        import python_search

        print(encode(schedule(decode(sys.stdin.buffer.read()))))
        sys.exit(0)
    expected = {}
    for task in ("discovery", "shipping"):
        for job in jobs(task):
            with TemporaryDirectory(prefix="northstar-draws-") as cwd:
                out = subprocess.check_output(
                    [sys.executable, "-EB", str(Path(__file__).resolve()), "one"],
                    cwd=cwd, input=encode(job).encode(), timeout=12)
            expected[job["domain"]["id"]] = decode(out)
    print(json.dumps(expected, sort_keys=True, indent=2))
