"""Sparse signed answers and immediate applications from two finite relations."""

from collections import defaultdict, deque
from contextlib import closing
from pathlib import Path
import subprocess
import sys

from zen_graph import decode, encode


METHODS = ("sqlite", "logic")
PROGRAM = Path(__file__).with_name("delegation.pl")
REACH = """WITH RECURSIVE reach(x,y,s) AS (
    SELECT x,y,s FROM report
    UNION
    SELECT r.x,e.b,r.s FROM reach AS r JOIN edge AS e ON e.a=r.y
)
SELECT x,y,s FROM reach"""
GROUNDS = """SELECT e.id,r.x,r.s FROM reached AS r JOIN edge AS e ON e.a=r.y"""


def relations(graph):
    # Numeric positions identify original occurrences, even with identical facts.
    return [[[i, x, y, s] for i, (_, x, y, s) in enumerate(graph["reports"])],
            [[i, a, b] for i, (a, b) in enumerate(graph["edges"])],
            list(range(len(graph["flags"])))]


def sqlite(graph, timed, trace=None):
    import sqlite3

    def load():
        reports, edges, flags = relations(graph)
        db.executescript("""
            CREATE TABLE report(id INTEGER PRIMARY KEY, x, y, s);
            CREATE TABLE edge(id INTEGER PRIMARY KEY, a, b);
            CREATE INDEX outgoing ON edge(a,b);
            CREATE TABLE flag(id INTEGER PRIMARY KEY);
            CREATE TABLE context(holder INTEGER PRIMARY KEY);
            INSERT INTO context VALUES (0);
        """)
        db.executemany("INSERT INTO report VALUES (?,?,?,?)", reports)
        db.executemany("INSERT INTO edge VALUES (?,?,?)", edges)
        db.executemany("INSERT INTO flag VALUES (?)", [(i,) for i in flags])

    def rows(sql):
        return [list(row) for row in db.execute(sql)]

    def answer():
        db.execute("CREATE TEMP TABLE reached AS " + REACH)
        return rows("SELECT x,y,s FROM reached")

    def explain():
        return [rows(GROUNDS), rows("SELECT id,x,y,s FROM report ORDER BY id"),
                [i for i, in db.execute("SELECT id FROM flag,context WHERE holder=0 ORDER BY id")]]

    with closing(sqlite3.connect(":memory:")) as db:
        timed("prepare", load)
        if trace is not None:
            trace["plan"] = rows("EXPLAIN QUERY PLAN " + REACH)
            db.set_trace_callback(trace.setdefault("statements", []).append)
        facts = timed("answer", answer)
        if trace is not None:
            db.set_trace_callback(None)
        return [facts, *timed("explain", explain)]


def prolog(exe, graph, timed, info, *, probe=False):
    data = timed("prepare", lambda: (encode(relations(graph)) + ".\n").encode("ascii"))
    goal = "load_graph,probe" if probe else "main"
    command = [exe, "-q", "-f", "none", "-s", PROGRAM, "-g", goal, "-t", "halt"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as child:
        if not probe:
            print("started", flush=True)
        output, errors = child.communicate(data)
        if child.returncode:
            raise RuntimeError(f"SWI-Prolog exited {child.returncode}: {errors.decode(errors='replace')}")
    if probe:
        return dict(facts=decode(output), trace=errors.decode().splitlines())
    if errors:
        info["diagnostic"] = errors.decode()
    raw, costs = decode(output)
    info["prolog"] = {phase: dict(cpu_us=us, inferences=count)
                      for phase, (us, count) in zip(("load", "answer", "explain"), costs, strict=True)}
    return raw


def normalize(graph, raw):
    """Order only returned claims. Preserve duplicates and unfounded facts for rejection."""
    facts, applications, reports, flags = raw
    n = graph["names"]
    table = [[0] * n for _ in range(n)]
    positions = defaultdict(list)
    for i, (x, y, s) in enumerate(facts):
        table[x][y] |= s
        positions[x, y, s].append(i)

    children = defaultdict(list)
    for idx, x, s in applications:
        a, b = graph["edges"][idx]
        children[x, a, s].append((x, b, s))
    queue = deque((x, y, s) for _, x, y, s in reports)
    ordered = []
    while queue:
        fact = queue.popleft()
        if fact in positions:
            ordered.extend(facts[i] for i in positions.pop(fact))
            queue.extend(children[fact])
    ordered.extend(facts[i] for remaining in positions.values() for i in remaining)

    def source(items, i):
        if type(i) is not int or not 0 <= i < len(items):
            raise ValueError("unknown source occurrence")
        return items[i]

    return dict(facts=ordered, applications=sorted(applications),
                reports=[[source(graph["reports"], i)[0], x, y, s] for i, x, y, s in reports],
                flags=[source(graph["flags"], i) for i in flags],
                table=["".join(map(str, row)) for row in table])


def produce(method, graph, exe, timed, info):
    if method == "logic":
        raw = timed("engine", prolog, exe, graph, timed, info)
    elif method == "sqlite":
        raw = sqlite(graph, timed)
    else:
        raise ValueError("unregistered graph method")
    info["relations"] = raw
    return timed("normalize", normalize, graph, raw)


def trace_control(exe):
    graph = dict(id="trace", names=4, edges=[[0, 1], [1, 2], [2, 1], [0, 2]],
                 reports=[["A", 3, 0, 1], ["B", 3, 0, 1], ["C", 3, 2, 2]], flags=[])

    def untimed(_, fn, *args):
        return fn(*args)

    plan = {}
    plan["relations"] = sqlite(graph, untimed, plan)
    return dict(graph=graph, sqlite=plan, logic=prolog(exe, graph, untimed, {}, probe=True))


if __name__ == "__main__":
    print(encode(trace_control(sys.argv[1])))
