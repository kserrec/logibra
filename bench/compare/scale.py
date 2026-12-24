"""Geometric tests. Start one capped process per observation."""
import json
from pathlib import Path
import subprocess
import sys
from common import NATIVE, child, encode, environment, limits, require, save, timed

GRAPHS = ("path", "cycle", "dense")
COUNTS = ("bound", "width")
SERIES = ("people", "conflict", "chain", "fan", "body", *GRAPHS, *COUNTS)


def graph(kind, n):
    names = [f"u{i}" for i in range(n)]
    if kind == "dense":
        links = [(a,b) for a in names for b in names if a != b]
    else:
        links = list(zip(names, names[1:]))
        if kind == "cycle":
            links.append((names[-1], names[0]))
    return names, links


def graph_answer(kind, n):
    return {f"u{i} u{j}": "supported-only" if kind != "path" or i < j else "neither"
            for i in range(n) for j in range(n)}


def fixture(kind, n):
    if kind in ("people", "conflict"):
        lines = ["@term Reader"]
        for i in range(n):
            lines.append(f"±u{i}*+" + ("Reader" if i % 2 else "Person"))
        if kind == "conflict":
            lines.extend(("±u0*+Reader", "±u0*−Reader"))
        return dict(task="classes", source="\n".join(lines), query="±?who+Reader",
                    add="±u0*+Reader" if kind == "people" else None)
    if kind in COUNTS:
        if kind == "bound":
            return dict(task="counts", premises=[["count",2*n,"−Applicant+Badge"],
                                                  ["count",3*n,"−Applicant+Diploma"]],
                        goal=["count",4*n,"−Applicant+(+Badge+Diploma)"])
        terms = [f"+C{i}" for i in range(n)]
        goal = terms[0] if n == 1 else "+(" + "".join(terms) + ")"
        return dict(task="counts", premises=[["count",1,"−Applicant"+t] for t in terms],
                    goal=["count",0,"−Applicant"+goal])
    if kind in GRAPHS:
        _, links = graph(kind, n)
        facts = [f"±{a}*+(Direct±{b}*)" for a,b in links]
        return dict(task="routes", source="\n".join(["@relation Reach 2", *facts]),
                    rules=[dict(body=["±?x+(Direct±?y)"], head="±?x+(Reach±?y)"),
                           dict(body=["±?x+(Reach±?m)", "±?m+(Direct±?y)"], head="±?x+(Reach±?y)")],
                    conditions=["±?x+(Reach±?y)"], columns=["?x","?y"])
    facts = ["±u0*+Active", "@term Absent"]
    if kind == "body":
        facts += [f"±u0*+C{i}" for i in range(n)] + ["@term End"]
        rules = [dict(body=[f"±?x+C{i}" for i in range(n)], head="±?x+End")]
    else:
        facts += [f"@term C{i}" for i in range(n)]
        rules = []
        for i in range(n):
            prev = f"C{i-1}" if kind == "chain" and i else "Active"
            rules.append(dict(body=["±?x+"+prev], head=f"±?x+C{i}"))
    query = dict(task="routes", source="\n".join(facts), rules=rules,
                 conditions=[rules[-1]["head"]], columns=["?x"])
    disabled = dict(rules[-1], body=rules[-1]["body"][:-1] + ["±?x+Absent"])
    return dict(query, replacement=dict(query, rules=rules[:-1]+[disabled]))


def validate(kind, n, row):
    if kind in GRAPHS:
        expected = graph_answer(kind, n)
    elif kind in COUNTS:
        expected = "open"
    elif kind in ("people", "conflict"):
        expected = {f"u{i}": "conflict" if kind == "conflict" else "yes" if i%2 else "open"
                    for i in range(n)}
    else:
        expected = {"u0":"supported-only"}
    answer = row.pop("answer", None)
    if answer is not None:
        if row["status"].startswith("partial"):
            require(len(answer) < n and all(expected[k]==v for k,v in answer.items()), row)
        else:
            require(answer == expected, (kind,n, str(answer)[:150]))
        row["answer_count"] = len(answer) if isinstance(answer, dict) else 1
    if row["status"] == "ok":
        require(answer is not None and len(row["warm"]) == 2, row)
        if kind in ("people", "chain", "body", "fan"):
            target = dict(expected, u0="yes") if kind == "people" else {"u0":"neither"}
            if row["edit_status"] == "ok":
                require(row.pop("edited") == target, target)
            else:
                require(row["edit_status"].startswith("partial"), row)
        require(row["bytes"] > 0 and row["replay"] >= 0, row)


def run_native(kind, n):
    data = (encode(dict(mode="bench", peak=True, **fixture(kind,n)))+"\n").encode()
    try:
        p, wall = timed(lambda: subprocess.run([NATIVE], input=data, capture_output=True,
                                              preexec_fn=limits, timeout=12))
    except subprocess.TimeoutExpired:
        return dict(status="timeout")
    if p.returncode:
        return dict(status="error", error=p.stderr.decode()[:300], code=p.returncode, wall=wall)
    row = dict(json.loads(p.stdout), wall=wall, input_bytes=len(data))
    validate(kind, n, row)
    return row


def z3_projection(kind,n):
    import z3 as z
    solver = z.Solver()
    solver.set(timeout=2000)
    # Nonnegative disjoint exceptions suffice to witness both sides.
    sizes = [2*n, 3*n] if kind=="bound" else [1]*n
    variables = [z.Int(f"x{i}") for i in range(len(sizes))]
    solver.add(*[z.And(x >= 0, x <= cap) for x,cap in zip(variables,sizes)])
    test = z.Sum(variables) <= (4*n if kind == "bound" else 0)
    return lambda: [str(solver.check(test)), str(solver.check(~test))]


def alternative(kind,n):
    if kind in GRAPHS:
        from baselines import database, SQL
        names, links = graph(kind,n)
        db, setup = timed(lambda: database(links))

        def query():
            reach = set(db.execute(SQL))
            return {a+" "+b:"supported-only" if (a,b) in reach else "neither"
                    for a in names for b in names}
        expected = graph_answer(kind,n)
    else:
        query, setup = timed(lambda: z3_projection(kind,n))
        expected = ["sat","sat"]
    times = []
    for _ in range(3):
        value, ms = timed(query)
        if value != expected and "unknown" in value:
            return dict(status="unknown")
        require(value == expected, kind)
        times.append(ms)
    peak = next(int(s.split()[1]) for s in Path("/proc/self/status").read_text().splitlines()
                if s.startswith("VmHWM:"))
    return dict(status="ok", compile=setup, first=times[0], warm=times[1:], peak_kib=peak)


def run_other(kind,n):
    row, ms = timed(lambda: child("scale.py", kind, n))
    return dict(row, wall=ms)


def main(out):
    data = []
    startup = [timed(lambda: subprocess.run([NATIVE], input=b"", check=True, timeout=12,
                                             preexec_fn=limits))[1] for _ in range(9)]
    for kind in SERIES:
        for tool in ["Logibra"] + (["SQLite"] if kind in GRAPHS else ["Z3"] if kind in COUNTS else []):
            n = 2 if kind in GRAPHS else 1
            failures = 0
            while n <= (32 if kind == "width" else 256) and failures < 2:
                run = run_native if tool == "Logibra" else run_other
                rows = [run(kind,n) for _ in range(3)]
                data.append(dict(tool=tool, series=kind, n=n, samples=rows))
                states = [r["status"] for r in rows]
                print(tool,kind,n,*states,flush=True)
                failures = 0 if "ok" in states else failures+1
                n *= 2
    save(out,"scale.json",dict(env=environment(),startup=startup,series=data))


if __name__ == "__main__":
    if len(sys.argv)==3:
        print(encode(alternative(sys.argv[1],int(sys.argv[2]))))
    else:
        main(sys.argv[1])
