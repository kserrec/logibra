"""Fixed Step 43.9 requests and an independent signed path enumerator."""
from collections import Counter,defaultdict
from functools import cache
import re

import profiles_cases as prior
import profiles_report
from common import require

TARGETS = ("copies-4","copies-8")
GRID = {"copies-1":2,"copies-2":16,"copies-4":128,"copies-8":256}
GOOD = "relevant, complete"
BAD = "irrelevant, complete"
PART = "unresolved, partial"
MODEL = "countermodel, complete"


@cache
def history():
    def rows(mode):
        return profiles_report.read(prior.HERE/"profiles",mode)
    answers = {r["name"]:r["result"] for r in rows("check")
               if r.get("name") in (*GRID,"first","labels")}
    profiles = {r["name"]:r["stages"] for r in rows("profile")
                if r.get("build")=="counts" and r["name"] in answers}
    return answers,profiles


def jobs():
    for name,j,want,_ in prior.jobs():
        if j["op"]=="relevance":
            batch = {"copies-1":64,"copies-2":32,"copies-4":8,"copies-8":4}.get(name,128)
            yield name,j,want,batch

    def case(name,ps,q,want,n=256,batch=0):
        return name,dict(op="relevance",premises=ps,goal=q,n=n),want,batch

    ps,q = ["-M+P","-S+M","-M+P"],"-S+P"
    for n in (3,4,5):
        yield case("prefix-"+str(n),ps,q,PART if n<4 else BAD,n)
    yield case("unused",["-M+P","-S+M","-X+Y"],q,BAD,batch=128)
    yield case("separate",["+S+M","+M+P"],"+S+P",MODEL,batch=128)
    yield case("long",[f"-N{i}+N{i+1}" for i in range(64)],"-N0+N64",GOOD,batch=8)
    yield case("diamond",["-A+B","-B+C","-A+D","-D+C"],"-A+C",BAD)
    yield case("cycle",["-A+B","-B+A","-B+C"],"-A+C",BAD)
    yield case("same",["-S+P","−S+P"],q,BAD)
    yield case("explosion",["-A+B","+A-B"],"-X+Y",BAD)
    yield case("tautology",[],"-A+A",BAD)
    yield case("particular",["-M-P","+S+M"],"+S-P",GOOD)
    yield case("two-witnesses",["+S+M","-M+P","+X-X"],"+S+P",BAD)
    yield case("units",["-[A]+[B]","+[A]"],"+[B]",GOOD)
    yield case("conjunction",["+[A]+[B]","-[A]+[C]"],"+[C]",GOOD)
    yield case("unknown-goal",["+[A]","-[A]"],"+[X]",PART,1)
    yield case("unused-goal",["+[A]","-[A]"],"+[X]",BAD)
    for n in (1,2,3):
        yield case("later-"+str(n),["+[A]","-[A]-[B]"],"-[B]+[A]",
                   PART if n==1 else "relevant, partial" if n==2 else GOOD,n)
    for n in (0,1024,1025):
        yield case("limit-"+str(n),["-S+M","-M+N","-N+P"]*8,q,
                   BAD if n==1024 else "resource_limit",n)
    yield case("too-many",["-M+P"]*65,q,"resource_limit")
    branches = [f"-N{i}+N{i+1}" for i in range(13) for _ in range(2)]
    yield case("work-stop",branches+["-N0+P","-P+Q"],"-N0+Q","resource_limit")


def parse(s):
    # This small oracle knows only the unquoted atoms in this trial.
    pairs = re.findall(r"([+−-])(\[?[A-Z][0-9]*\]?)",s)
    require(len(pairs) in (1,2) and "".join(a+b for a,b in pairs)==s,"oracle grammar")
    return tuple((b.strip("[]"),a=="+") for a,b in pairs)


def flag(i):
    return ["Premise",i] if i else ["Conclusion"]


def origin(o):
    return [flag(o[0]),["Left" if o[1]==0 else "Right"]]


def opposite(l):
    return l[0],not l[1]


def enumerate_paths(j):
    """Build a graph on signed literals. Keep parallel arcs distinct."""
    classes = "[" not in j["goal"]
    claims = list(map(parse,j["premises"]))
    goal = parse(j["goal"])
    required = [*range(1,len(claims)+1),0]
    roots = dict(zip(required,[*claims,tuple(map(opposite,goal))],strict=True))
    literals = {(i,k):v for i,row in roots.items() for k,v in enumerate(row)}
    edges,facts = defaultdict(list),defaultdict(list)
    balance = Counter()
    for i,row in roots.items():
        if len(row)==2:
            for name,positive in row:
                balance[name] += 1 if positive else -1
            if not row[0][1]:
                for k,v in enumerate(row):
                    edges[opposite(v)].append(((i,k),(i,1-k)))
                continue
        facts[i if classes else None].extend((i,k) for k in range(len(row)))
    fixed = []
    repeats = [i for i in required if i and roots[i]==goal]
    if repeats:
        fixed.append(["Petition",repeats])
    if len(claims)<2:
        fixed.append(["Too_few_premises"])
    if classes and len(facts)!=1:
        fixed.append(["Particular_count"])
    if classes and any(balance.values()):
        fixed.append(["Unbalanced_terms"])

    def proof(site,tips):
        used = {i for tip in tips for i,_ in tip}
        ds = []
        if 0 not in used:
            ds.append(["Explosion"])
        if used=={0}:
            ds.append(["Verum_ad"])
        missing = [i for i in required if i and i not in used]
        if missing:
            ds.append(["Missing",missing])
        if any(a[0]==b[0] for a,b in tips):
            ds.append(["Same_origin"])
        return dict(point=["Witness",flag(site)] if classes else ["Valuation"],
                    tips=[[origin(x),origin(y)] for x,y in tips],
                    flags=[flag(i) for i in required if i in used],defects=ds+fixed)

    # Explicit stack in arc order. A path clash takes priority over
    # extensions. Other facts at this point are terminal choices only.
    for site,seeds in facts.items():
        for seed in seeds:
            own = [o for o in seeds if o[0]==seed[0] and o!=seed]
            external = [o for o in seeds if o[0]!=seed[0]]
            stack = [(seed,own,[])]
            while stack:
                here,past,tips = stack.pop()
                x = literals[here]
                for dest in [*reversed(past),*external]:
                    if literals[dest]==opposite(x):
                        yield proof(site,tips+[(here,dest)])
                seen = {literals[o] for o in past}
                if opposite(x) in seen:
                    continue
                for close,nxt in reversed(edges[x]):
                    if literals[nxt] not in seen|{x}:
                        stack.append((nxt,past+[here],tips+[(here,close)]))


def expected(j):
    paths = list(enumerate_paths(j))
    selected = paths[:j["n"]]
    partial = len(selected)<len(paths)
    first = next((i for i,p in enumerate(selected,1) if not p["defects"]),None)
    usage = []
    for i in [*range(1,len(j["premises"])+1),0]:
        use = next((["Used_in",k] for k,p in enumerate(selected,1) if flag(i) in p["flags"]),
                   ["Unknown" if partial else "Unused"])
        usage.append([flag(i),use])
    judgment = ["Relevant",first] if first else ["Unresolved" if partial else "Irrelevant"]
    return len(paths),selected,["Partial" if partial else "Complete"],usage,judgment
