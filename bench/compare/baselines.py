"""Stronger answers on the original snapshots. Times in milliseconds."""
from collections import defaultdict
import json
import sqlite3
import sys

from common import HERE, child, encode, environment, require, samples, save, timed

sys.path.insert(0, str(HERE.parent / "trials"))
from checks import TARGETS, optimize

PEOPLE = ("ada", "ben", "cal", "dia")
NODES = ("desk", "ops", "lead", "legal")
STATES = ("neither", "supported-only", "opposed-only", "both")


def classification(stage):
    # Specialized forward closure on this acyclic hierarchy.
    readers = {"dia"}
    if stage < 2:
        readers.add("ada")
    if stage >= 1:
        readers.add("cal")
    if stage == 3:
        readers.add("ben")
    suspended = {"ben"}
    if readers & suspended:
        return dict.fromkeys(PEOPLE, "conflict")
    return {p: "yes" if p in readers else "no" if p in suspended else "open" for p in PEOPLE}


def symbolic_classes(stage):
    import z3
    solver = z3.Solver()
    solver.set(timeout=2000)
    goals = {}
    for i, person in enumerate(PEOPLE):
        f, s, r, x, v, e = z3.Bools(" ".join(person + t for t in "fsrxve"))
        goals[person] = e
        solver.add((f, x, v, r)[i], z3.Implies(f, s), z3.Implies(r, e), z3.Implies(x, ~e))
        if stage < 2:
            solver.add(z3.Implies(s, r))
        if stage >= 1:
            solver.add(z3.Implies(v, r))
        if stage == 3 and person == "ben":
            solver.add(r)

    def sat(*assumptions):
        result = solver.check(*assumptions)
        require(result != z3.unknown, solver.reason_unknown())
        return result == z3.sat

    def answer():
        if not sat():
            return dict.fromkeys(PEOPLE, "conflict")
        return {p: "yes" if not sat(~goal) else "no" if not sat(goal) else "open"
                for p, goal in goals.items()}
    return answer


def edges(stage):
    codes = ["do ol dg gl", "do ol dg gl lo", "do dg gl lo", "do dg lo"][stage]
    names = dict(zip("dolg", NODES))
    return [(names[a], names[b]) for a, b in codes.split()]


def bfs(links):
    adjacent = defaultdict(set)
    for a, b in links:
        adjacent[a].add(b)

    def answer():
        reached = set()
        for start in adjacent:
            seen, pending = set(), list(adjacent[start])
            while pending:
                vertex = pending.pop()
                if vertex not in seen:
                    seen.add(vertex)
                    pending.extend(adjacent.get(vertex, ()))
            reached.update((start, b) for b in seen)
        return reached
    return answer


SQL = """WITH RECURSIVE reach(a,b) AS (
 SELECT a,b FROM link
 UNION
 SELECT r.a,l.b FROM reach r JOIN link l ON r.b=l.a
) SELECT a,b FROM reach"""


def database(links):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE link(a,b,PRIMARY KEY(a,b)) WITHOUT ROWID")
    db.executemany("INSERT INTO link VALUES (?,?)", links)
    db.commit()
    return db


def full(positive, nodes=NODES, denial=("lead", "ops")):
    return {a+" "+b: STATES[((a,b) in positive) + 2*((a,b) == denial)]
            for a in nodes for b in nodes}


def extrema(stage):
    import z3
    x, y, z = z3.Ints("x y z")
    engines = []
    for direction in ("minimize", "maximize"):
        opt = z3.Optimize()
        opt.set(timeout=2000)
        opt.add(x >= 0, y >= 0, z >= 0, y+z <= 3)
        if stage != 2:
            opt.add(x+z <= 2)
        if stage >= 1:
            opt.add(z >= 1)
        if stage >= 2:
            opt.add(x+z == 5)
        objective = getattr(opt, direction)(x+y+z)
        engines.append((opt, objective))

    def answer():
        solutions = []
        for opt, objective in engines:
            result = opt.check()
            require(result != z3.unknown, "unknown")
            if result == z3.unsat:
                solutions.append(None)
            else:
                m = opt.model()
                solutions.append([objective.value().as_long(), *(m[a].as_long() for a in (x,y,z))])
        return solutions
    return answer


def prepare(tool, stage):
    if tool == "python-classes":
        return lambda: classification(stage)
    if tool == "z3-classes":
        return symbolic_classes(stage)
    if tool == "python-routes":
        visit = bfs(edges(stage))
        return lambda: full(visit())
    if tool == "sqlite-routes":
        db = database(edges(stage))
        return lambda: full(set(db.execute(SQL)))
    if tool == "z3-counts":
        return extrema(stage)
    raise ValueError(tool)


def main(out):
    targets = json.loads((HERE.parent / "trials/expected.json").read_bytes())
    rows = []
    for tool in ("python-classes", "z3-classes", "python-routes", "sqlite-routes", "z3-counts"):
        task = tool.split("-")[1]
        for stage, hand in enumerate(targets[task]):
            target = TARGETS[task](stage, hand)

            def check(answer):
                value = optimize(stage, answer) if task == "counts" else answer
                require(value == target, (tool, stage, answer))

            query, setup = timed(lambda: prepare(tool, stage))
            warm = samples(query, check)
            rebuilt = samples(lambda: prepare(tool, stage)(), check)
            cold = []
            for _ in range(9):
                result, elapsed = timed(lambda: child("baselines.py", tool, stage))
                check(result)
                cold.append(elapsed)
            rows.append(dict(tool=tool, stage=stage, answer=result, setup=setup, cold=cold,
                             warm=warm, rebuilt=rebuilt))
    save(out, "baselines.json", dict(env=environment(), runs=rows))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(encode(prepare(sys.argv[1], int(sys.argv[2]))()))
    else:
        main(sys.argv[1])
