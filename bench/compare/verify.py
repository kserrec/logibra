"""Offline validation of recorded observations. No optional Python packages."""
from collections import Counter
import json
import math
import subprocess
import sys
from common import HERE, encode, require
from fixtures import FLAGS, fixtures, specification
import holdout
import receipts
from rules import STATES, partition, policy, python_rows, translate, validate
from scale import COUNTS, GRAPHS, SERIES
from withheld import A, B, A_change, B_change, generate, oracle, valid
from baselines import TARGETS, optimize


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate key")
    return dict(pairs)


def load(name):
    return json.loads((HERE/"results"/(name+".json")).read_text(encoding="utf-8"),
                      object_pairs_hook=unique)


def timings(data, count):
    require(isinstance(data, list) and len(data)==count and
            all(type(t) in (int,float) and math.isfinite(t) and t>=0 for t in data), data)


def originals():
    hand = json.loads((HERE.parent/"trials/expected.json").read_bytes())
    pending = {(t,s) for t in ("python-classes","z3-classes","python-routes","sqlite-routes","z3-counts")
               for s in range(4)}
    added = load("preparation")
    require(len(added["plans"])==4, "missing query plan")
    for plan in added["plans"]:
        detail = [step[3] for step in plan]
        require("SCAN link" in detail and "SEARCH l USING PRIMARY KEY (a=?)" in detail, detail)
    for r, extra in zip(load("baselines")["runs"], added["runs"], strict=True):
        require((r["tool"], r["stage"]) == (extra["tool"], extra["stage"]), extra)
        timings(extra["setup"],9)
        timings([r["setup"]],1)
        stage = r["stage"]
        pending.remove((r["tool"], stage))
        task = r["tool"].split("-")[1]
        expected = TARGETS[task](stage, hand[task][stage])
        answer = r["answer"]
        require((optimize(stage,answer) if task=="counts" else answer) == expected, task)
        for k in ("warm","rebuilt","cold"):
            timings(r[k],9)
    require(not pending,pending)


def effects(case, point):
    before, after, flag = specification(*case["name"].split("/"), **point)
    change = before != after
    gain = before != 1 and after == 1
    loss = before == 1 and after != 1
    violation = {"same":change,"expand":loss,"restrict":gain,
                 "outside":change and not flag}[case["intent"]]
    return dict(new=gain,lost=loss,changed=change,violation=violation)


def policies(fresh=False):
    stats = {}
    cases = holdout.cases() if fresh else ((c,None) for c in fixtures())
    data = load("holdout" if fresh else "policies")
    if not fresh:
        require(data["unsupported"] == ["hitPolicy","extra","amount","member","_id"] +
                ["invalid amount"]*6, "unsupported probes")
    for r,(case,reference) in zip(data["cases"], cases, strict=True):
        require(r["name"]==case["name"], r["name"])
        tables = [translate(case[k]) for k in ("before","after")]
        points = partition(tables)
        if fresh:
            require(tables==reference, case["name"])
            counts = holdout.expected(case,reference)
        else:
            counts = dict(new=0,lost=0,changed=0,violation=0)
            cuts = sorted({p["amount"] for p in points} | {10001})
            for p in points:
                size = cuts[cuts.index(p["amount"])+1]-p["amount"]
                for k,yes in effects(case,p).items():
                    counts[k] += size*yes
            require(r["checked"]==len(partition(tables,True)),case["name"])
            timings([r[k] for k in ("oracle_ms","translate_ms","load_ms","check_ms")],4)
        require(counts==r["counts"],case["name"])
        require(set(r["arms"]) == {"ZEN","Z3","Logibra","Python","Hypothesis","examples"},r["name"])
        for tool,arm in r["arms"].items():
            size = {"examples":8,"Hypothesis":64,"Z3":None}.get(tool,len(points))
            require(arm["examined"]==size,(tool,case["name"]))
            score = stats.setdefault(tool,Counter())
            witnesses = arm["witnesses"]
            for key,w in witnesses.items():
                p = w["input"]
                validate(p)
                if tool=="examples":
                    require(p["amount"] in (0,2500,7500,10000)
                            and len({p[f] for f in FLAGS})==1, p)
                elif tool not in ("Hypothesis","Z3"):
                    require(p in points, p)
                if fresh:
                    a,b = (python_rows(t,p)[0] for t in reference)
                    changes = dict(new=a!=1 and b==1, lost=a==1 and b!=1,
                                   changed=a!=b, violation=a!=b)
                else:
                    changes = effects(case,p)
                require(changes[key], (tool,key,p))
                for side, table in zip(("before","after"), tables):
                    require(encode(w[side]) == encode(python_rows(table,p)),w)
            complete = tool not in ("examples","Hypothesis")
            if complete:
                require(set(witnesses)=={k for k,n in counts.items() if n},tool)
            status = ("detected" if "violation" in witnesses else
                      "preserved" if complete else "inconclusive")
            require(status==arm["status"],arm)
            timings([arm["ms"]],1)
            score[status] += 1
            score["witnesses"] += len(witnesses)
            score["missed"] += int(counts["violation"]>0 and status!="detected")
    return stats


def scales():
    rows = load("scale")
    timings(rows["startup"],9)
    records = iter(rows["series"])
    statuses = {}
    for series in SERIES:
        tools = ["Logibra"] + (["SQLite"] if series in GRAPHS else ["Z3"] if series in COUNTS else [])
        for tool in tools:
            n = 2 if series in GRAPHS else 1
            failed = 0
            while n <= (32 if series=="width" else 256) and failed<2:
                row = next(records)
                group = row["samples"]
                require((row["tool"],row["series"],row["n"],len(group))==(tool,series,n,3),row)
                states = [s["status"] for s in group]
                statuses.setdefault(tool,Counter()).update(states)
                failed = 0 if "ok" in states else failed+1
                for s in group:
                    status = s["status"]
                    timings([s["wall"]],1)
                    if status=="timeout":
                        require(tool=="SQLite" and s["wall"]>=12000, s)
                        continue
                    timings([s["first"],s["peak_kib"]],2)
                    if series not in COUNTS or tool!="Logibra":
                        timings([s["compile"]],1)
                    if tool=="Logibra":
                        timings([s["prepare"]],1)
                    if status=="ok":
                        timings(s["warm"],2)
                        if tool=="Logibra":
                            timings([s[k] for k in ("work","check","export","replay","bytes")],5)
                            expected = n*n if series in GRAPHS else n if series in ("people","conflict") else 1
                            require(s["answer_count"]==expected,s)
                            if series in ("people","chain","body","fan"):
                                require(s["edit_status"]=="ok",s)
                                keys = ("session_edit","after_edit","rebuild") if series=="people" else ("replace_rule",)
                                timings([s[k] for k in keys],len(keys))
                    elif status=="partial-work":
                        require(tool=="Logibra" and series in ("people","conflict") and
                                0 <= s["answer_count"] < n and s["work"]==8000000,s)
                        timings(s["warm"],2)
                    else:
                        require(tool=="Logibra" and status=="resource_limit" and
                                s["phase"]=="first" and s["reason"],s)
                n *= 2
    require(next(records,None) is None,"unexpected series")
    return statuses


def witnesses():
    entries = iter(load("attempts"))
    counts = Counter()
    for flags, names in ((FLAGS,("A","B")), ((*FLAGS,"staff"),("A_change","B_change"))):
        for i, pair in enumerate(generate(flags)):
            expected = oracle(pair,flags)
            for name in names:
                row = next(entries)
                require(row["attempt"]=="attempts."+name and row["index"]==i
                        and row["expected"]==expected, row)
                valid(pair,flags,row["actual"],expected)
                timings([row["ms"]],1)
                module = dict(A=A, B=B, A_change=A_change, B_change=B_change)[name]
                require(module.compare(*pair)==row["actual"], (name,i))
                counts[name]+=1
    require(next(entries,None) is None, "extra attempt")
    return counts


def records(exe):
    evidence = load("trust")
    cases = {c["name"]:c for c in fixtures()}
    messages = []
    for edit, cents, promo in [("bypass",4900,True),("exception",5000,True),("correct",5000,False)]:
        case = cases["shipping/"+edit]
        p = dict(amount=cents,member=False,promo=promo,approved=False)
        for version in ("before","after"):
            t = translate(case[version])
            row = evidence[edit][version]
            state = receipts.inspect(case[version],p,row)
            for tool,k in (("python","check"),("zen","check"),("zen","answer")):
                timings(row[tool][k],9)
            native = row["logibra"]
            require(native["status"]=="ok" and native["answer"]=={"case":STATES[state]}
                    and native["bytes"]==len(native["wire"].encode()),edit)
            for k in ("checks","exports","replays","warm"):
                timings(native[k],9)
            for tool in ("zen","python","z3"):
                artifact = row[tool]
                require(artifact["bytes"]==len(encode(artifact["value"]).encode()),tool)
                timings(artifact["generate"],9)
                timings(artifact["serialize"],9)
            messages.append(encode(dict(expected=policy(t,p),wire=native["wire"])))
    verified = subprocess.check_output([exe],input=("\n".join(messages)+"\n").encode(),timeout=20)
    require(verified.splitlines()==[b"verified"]*6,verified)


if __name__ == "__main__":
    originals()
    records(sys.argv[1])
    report = dict(policy=policies(),holdout=policies(True),scale=scales(),attempts=witnesses())
    print(encode(report))
