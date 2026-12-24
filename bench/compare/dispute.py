"""Run live once into a fresh directory, or verify recorded payment trials offline."""
from collections import Counter
from itertools import product
import json
import math
from pathlib import Path
import subprocess
import sys

from common import HERE, NATIVE, encode, environment, limits, require, samples, save
from payment import CASES, FLAGS, SIGNS, STATES, engine, evaluate, facts, receipt, request, rows
from payment_check import check, expected, same


def subsets(mask):
    value = mask
    while value:
        yield value
        value = (value - 1) & mask
    yield 0


def minimal(masks):
    found = []
    for mask in sorted(set(masks)):
        if not any(m & mask == m for m in found):
            found.append(mask)
    return found


def truth(version, mask, target):
    if target not in expected(version, mask):
        return [], []
    reasons = minimal(s for s in subsets(mask) if target in expected(version, s))
    cuts = minimal(d for d in subsets(mask) if target not in expected(version, mask ^ d))
    return reasons, cuts


def explain(version, mask, fired):
    # Combine *all* producers of a signed condition, independent of step IDs.
    ways = {f:[1 << i] for i,f in enumerate(FLAGS) if mask & (1 << i)}
    for rid in fired:
        body, head = rows(version)[rid-1]
        for combination in product(*(ways[f] for f in body)):
            leaves = 0
            for bitset in combination:
                leaves |= bitset
            ways.setdefault(head, []).append(leaves)
    return [minimal(ways.get(sign, [])) for sign in SIGNS]


def withdrawals(reasons):
    # Minimal hitting sets, built by taking one observation from each path.
    if not reasons:
        return []
    cuts = [0]
    for path in reasons:
        cuts = minimal(d | (1 << i) for d in cuts for i in range(8) if path & (1 << i))
    return cuts


def state(fired):
    return STATES[(4 in fired) + 2*(5 in fired)]


def score(population):
    summary = {}
    for version in (1,2):
        counts = Counter()
        cases = population[str(version)]
        require(len(cases)==256, version)
        for mask, case in enumerate(cases):
            counts[state(case["Logibra"])] += 1
            for tool in ("Logibra","Python","ZEN"):
                same(case[tool], expected(version,mask))
            for index, target in enumerate((4,5)):
                reasons, cuts = truth(version,mask,target)
                counts["reasons"] += len(reasons)
                counts["cuts"] += len(cuts)
                counts["multiple"] += int(len(reasons) > 1)
                for tool in ("Logibra","Python","ZEN"):
                    paths = explain(version, mask, case[tool])[index]
                    same(paths, reasons)
                    same(withdrawals(paths), cuts)
                    for cut in cuts:
                        require(target not in cases[mask ^ cut][tool], (tool, version, mask, cut))
                linked = case["linked"][index]
                proposed = withdrawals(linked)
                counts["missed_reasons"] += len(set(reasons)-set(linked))
                counts["spurious_reasons"] += len(set(linked)-set(reasons))
                counts["missed_cuts"] += len(set(cuts)-set(proposed))
                counts["spurious_cuts"] += len(set(proposed)-set(cuts))
                counts["ineffective_cuts"] += sum(target in cases[mask ^ d]["Logibra"] for d in proposed)
        same([counts[k] for k in STATES], [174,18,58,6] if version==1 else [177,15,59,5])
        same(counts["multiple"], 8 if version==1 else 4)
        summary[str(version)] = dict(counts)

    def different(i, metric):
        a,b = (population[v][i]["Logibra"] for v in ("1","2"))
        return metric(1,i,a) != metric(2,i,b)

    changed = [i for i in range(256) if different(i,lambda v,m,h:state(h))]
    same(len(changed), 4)
    summary["changed"] = changed
    summary["same_state_changed_reasons"] = [
        i for i in range(256) if i not in changed and different(i,explain)]
    return summary


def native_batch(exe, messages):
    payload = "".join(encode(m)+"\n" for m in messages)
    result = subprocess.run([exe], input=payload.encode(), capture_output=True, timeout=12)
    require(result.returncode == 0 and not result.stderr, result.stderr[:300])
    output = result.stdout.decode().splitlines()
    require(len(output)==len(messages), "incomplete responses")
    return output


def artifact(tool, make, answer, validate_answer, version, mask):
    def validate(value):
        check(tool, version, mask, encode(value))

    answer_ms = samples(answer, validate_answer)
    full_ms = samples(make, validate)
    value = make()
    wire = encode(value)
    serialization = samples(lambda: encode(value), lambda x:same(x,wire))
    return dict(wire=wire, bytes=len(wire.encode()), answer=answer_ms,
                generate=full_ms, serialize=serialization)


def detailed(version, mask, native, decision):
    point = facts(mask)
    inputs = dict(point, version=version)
    rules = rows(version)
    matches = expected(version,mask)
    outputs = [dict(row=f"R{i}", result=rules[i-1][1]) for i in matches if i>=4]
    py = artifact("Python", lambda:receipt(version,mask,rules,point),
                  lambda:state(evaluate(rules,point)), lambda a:same(a,state(matches)), version,mask)
    zen = artifact("ZEN", lambda:decision.evaluate(inputs, {"trace":True}),
                   lambda:decision.evaluate(inputs)["result"], lambda a:same(a,outputs), version,mask)
    records = dict(Logibra=native, ZEN=zen, Python=py)
    for tool, item in records.items():
        item["external"] = samples(lambda:check(tool,version,mask,item["wire"]),lambda _:None)
    return records


def observations(exe, version, decision=None):
    rules = rows(version)
    for start in range(0,256,16):
        batch = [dict(request(version,i),mode="bench",detail=True) for i in range(start,start+16)]
        for mask, line in enumerate(native_batch(exe,batch),start):
            native = json.loads(line)
            require(native["status"]=="ok", (version,mask,native))
            hits, linked = check("Logibra",version,mask,native["wire"])
            same(native["answer"], dict(pay=state(hits)))
            obs = dict(Logibra=hits, linked=linked, Python=evaluate(rules,facts(mask)))
            if decision is not None:
                trace = decision.evaluate(dict(facts(mask),version=version), {"trace":True})
                obs["ZEN"] = check("ZEN",version,mask,encode(trace))
            yield mask, obs, native


def measure(directory):
    limits()
    data = dict(env=environment(), population={}, records={})
    for version in (1,2):
        decision = engine(version)
        cases, records = [], {}
        for mask, obs, native in observations(NATIVE,version,decision):
            cases.append(obs)
            if mask in CASES.values():
                records[str(mask)] = detailed(version,mask,native,decision)
        data["population"][str(version)] = cases
        data["records"][str(version)] = records
    save(directory,"dispute.json",data)
    save(directory,"dispute_summary.json",score(data["population"]))


def verify(exe):
    data = json.loads((HERE/"results/dispute.json").read_bytes())
    replays = []
    for version in (1,2):
        cases = data["population"][str(version)]
        for mask, obs, _ in observations(exe,version):
            same(obs, {k:cases[mask][k] for k in obs})
        records = data["records"][str(version)]
        same(sorted(records), sorted(map(str,CASES.values())))
        for mask in CASES.values():
            for tool in ("Logibra","ZEN","Python"):
                item = records[str(mask)][tool]
                result = check(tool,version,mask,item["wire"])
                if tool=="Logibra":
                    same(result, [cases[mask][tool], cases[mask]["linked"]])
                    same(item["answer"], dict(pay=state(cases[mask][tool])))
                    same(item["status"], "ok")
                    names = ["warm","checks","exports","replays"]
                    replays.append(dict(expected=request(version,mask),wire=item["wire"]))
                else:
                    same(result, cases[mask][tool])
                    names = ["answer","generate","serialize"]
                same(len(item["wire"].encode()), item["bytes"])
                for key in names + ["external"]:
                    times = item[key]
                    require(len(times)==9 and all(type(t) in (int,float) and math.isfinite(t)
                                                 and t>=0 for t in times), key)
    same(native_batch(exe,replays), ["verified"]*6)
    print(encode(score(data["population"])))


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--verify":
        verify(sys.argv[2])
    else:
        measure(Path(sys.argv[1]))
