"""Score frozen attempts on unseen tables using direct finite iteration."""
from itertools import product
from random import Random
from time import perf_counter_ns
import sys
from attempts import A, B, A_change, B_change
from common import require, save
from fixtures import FLAGS


def generate(flags):
    grant = dict(id="g", effect="allow")
    deny = dict(id="d", effect="deny")
    yield [], []
    yield [], [dict(grant, min=10000)]
    yield [dict(deny, max=1)], []
    yield [grant, deny], [deny]
    yield [grant], [grant, dict(deny, min=5, max=5)]
    yield [deny], [dict(deny, **{flags[-1]: True})]
    for i in range(128):
        rng = Random(37010 + i)

        def table():
            rows = []
            for j in range(rng.randrange(10)):
                row = dict(id=str(j), effect=rng.choice(["allow","deny"]))
                for k in ("min","max"):
                    if rng.randrange(3):
                        row[k] = rng.randrange(10002)
                for f in flags:
                    if rng.randrange(2):
                        row[f] = bool(rng.randrange(2))
                rows.append(row)
            return rows
        old = table()
        yield old, old[::-1] if i % 7 == 0 else table()


def accepts(row, p):
    return all(k in ("id","effect") or
               (p["amount"] >= v if k == "min" else p["amount"] < v if k == "max" else p[k] == v)
               for k,v in row.items())


def oracle(tables, flags):
    counts = dict(new=0, lost=0, changed=0)
    if "staff" in flags:
        counts["outside"] = 0
    for values in product([True,False], repeat=len(flags)):
        p = dict(zip(flags, values))
        states = []
        for table in tables:
            decisions = bytearray(10001)
            for row in table:
                if all(row.get(f,p[f]) == p[f] for f in flags):
                    effect = 1 if row["effect"] == "allow" else 2
                    for amount in range(row.get("min",0), row.get("max",10001)):
                        decisions[amount] |= effect
            states.append(decisions)
        outside = not p.get("staff", True) and not p["promo"]
        for before, after in zip(*states):
            if before != after:
                counts["changed"] += 1
                counts["new"] += after == 1
                counts["lost"] += before == 1
                if outside:
                    counts["outside"] += 1
    return counts


def valid(tables, flags, result, truth):
    require(result.keys() == truth.keys(), "missing searches")
    for name, witness in result.items():
        require((witness is None) == (truth[name] == 0), name)
        if witness is None:
            continue
        require(set(witness) == {"before","after","amount",*flags}
                and all(type(witness[k]) is bool for k in flags)
                and type(witness["amount"]) is int and 0 <= witness["amount"] <= 10000, witness)
        states = []
        for k, table in zip(("before","after"),tables):
            matching = [r for r in table if accepts(r,witness)]
            require([r["id"] for r in matching] == witness[k], witness)
            states.append({r["effect"] for r in matching})
        a,b = states
        yes = {"allow"}
        require(dict(new=a != yes == b, lost=b != yes == a, changed=a != b,
                     outside=a != b and not witness.get("staff",True) and not witness["promo"])[name],
                witness)


def main(out):
    results = []
    for flags, implementations in ((FLAGS,(A,B)), ((*FLAGS,"staff"),(A_change,B_change))):
        for i,tables in enumerate(generate(flags)):
            truth = oracle(tables,flags)
            for module in implementations:
                start = perf_counter_ns()
                result = module.compare(*tables)
                ms = (perf_counter_ns()-start)/1e6
                valid(tables, flags, result, truth)
                results.append(dict(attempt=module.__name__, index=i, expected=truth, ms=ms,
                                    actual=result))
    require(len(results)==536, "coverage")
    save(out,"attempts.json",results)


if __name__ == "__main__":
    main(sys.argv[1])
