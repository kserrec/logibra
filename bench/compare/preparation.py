"""Isolate preparation after warm-up. Query and disposal are outside timing."""
from contextlib import closing
import json
import sys

from baselines import SQL, TARGETS, database, edges, optimize, prepare
from common import HERE, environment, require, save, timed


def main(out):
    targets = json.loads((HERE.parent / "trials/expected.json").read_bytes())
    rows, plans = [], []
    for tool in ("python-classes", "z3-classes", "python-routes", "sqlite-routes", "z3-counts"):
        task = tool.split("-")[1]
        for stage, hand in enumerate(targets[task]):
            expected = TARGETS[task](stage, hand)

            def validate(query):
                answer = query()
                actual = optimize(stage, answer) if task == "counts" else answer
                require(actual == expected, (tool, stage, answer))

            validate(prepare(tool, stage))
            observations = []
            for _ in range(9):
                query, ms = timed(lambda: prepare(tool, stage))
                validate(query)
                observations.append(ms)
                del query
            rows.append(dict(tool=tool, stage=stage, setup=observations))
            if tool == "sqlite-routes":
                with closing(database(edges(stage))) as db:
                    plans.append(list(db.execute("EXPLAIN QUERY PLAN " + SQL)))
    save(out, "preparation.json", dict(env=environment(), runs=rows, plans=plans))


if __name__ == "__main__":
    main(sys.argv[1])
