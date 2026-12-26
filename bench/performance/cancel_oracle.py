"""Independent node positions and expected displays for the two finite grids."""
from functools import cache
from itertools import product
import json
import re

import profiles_cases as cases
import profiles_report
import replay_trial
from regions_trial import digest,encode,run,require

CAP = 500000
ALPHABET = ("+A-B","+A+A","-A+B","-B-B","-B+B","±Ada*+B")
CAPS = (1,2,5,6,21,22,CAP)
TARGETS = ("chain-8","chain-16","chain-32")
EDGES = {"edge-499999":(120,61),"edge-500000":(116,62),"edge-500001":(112,63)}


def jobs():
    for name,j,_,_ in cases.generated():
        if name.startswith("chain-"):
            yield name,j,{1:256,4:256,8:16,16:2,32:2}[len(j["premises"])]
    def job(name,ps,q,batch=0):
        return name,dict(op="legacy",premises=ps,goal=q,n=0),batch
    yield job("repeated",["-S+M","-M+T"]*2,"-S+T",256)
    yield job("several",["+U-V"]+[f"-P{i}+P{i+1}" for i in range(4)],"-P0+P4",256)
    junk = [f"-J{i}+K{i}" for i in range(8)]
    yield job("disconnected",["-B-B",*junk],"-A-B",2)
    yield job("invalid",["-U+V"],"-S+T",256)
    for n in (1,8,9):
        yield job(f"wild-{n}",["-S+Ada*"]+["±Ada*+T"]*n,"-S+T",256 if n==1 else 0)
    yield job("paths",["-S+M","-M+T","-S+N","-N+T"],"-S+T")
    yield job("double",["-S+T","-T-T"],"-S-S")
    for name,(p,k) in EDGES.items():
        ps = ["-S+Ada*","±Ada*+T",*junk[:4]]+["+U-V"]*k+["+S-T"]+["+U-V"]*(p-k-2)
        yield job(name,ps,"-U+V")


def tree(n):
    return (4**(n+1)-1)//3


def position(uses):
    # A lexicographically earlier child costs its full tree, including
    # the child's root. Count the chosen path itself once.
    return 1+len(uses)+sum(k*tree(i) for i,k in enumerate(reversed(uses)))


def display(p,universals,uses):
    return [p,[[u,k] for u,k in zip(universals,uses,strict=True) if k]]


def forecast(name,j,cap=CAP):
    """Closed forms for large grids. No call into either OCaml search."""
    ps = j["premises"]
    readings,attempts = 1,1
    shown = None
    if name=="invalid":
        return None,dict(calls=0,readings=0,attempts=0,nodes=0,stopped=False)
    if name.startswith("chain-") or name=="several":
        us = [p for p in ps if p.startswith("-")]
        n = len(us)
        attempts += name=="several"
        nodes = (attempts-1)*tree(n)+position([1]*n)
        shown = display(f"+P0-P{n}",us,[1]*n)
    elif name in ("paths","repeated"):
        nodes = position([0,0,1,1])
        shown = display("+S-T",ps,[0,0,1,1])
    elif name=="double":
        nodes = position([2,1])
        shown = display("+S+S",ps,[2,1])
    elif name=="disconnected":
        nodes = tree(len(ps))
    elif name in EDGES:
        p,k = EDGES[name]
        readings,attempts = 2,p+1+k+1
        nodes = (p+1)*tree(5)+k*tree(6)+position([1,1,0,0,0,0])
        shown = display("+S-T",["-S+Ada*","-Ada*+T"],[1,1])
    elif name=="wild-9":
        attempts = 10
        nodes = attempts*tree(1)
    else:
        require(name in ("wild-1","wild-8"),"case")
        n = len(ps)-1
        readings,attempts = 2,2*n+1
        nodes = (n+1)*tree(1)+(n-1)*tree(2)+position([1,1])
        shown = display("+S-T",["-S+Ada*","-Ada*+T"],[1,1])
    return (shown if nodes<cap else None),dict(calls=1,readings=readings,attempts=attempts,
                                              nodes=min(nodes,cap),stopped=nodes>=cap)


def census():
    for length in range(5):
        for props in product(ALPHABET,repeat=length):
            for cap in CAPS:
                yield dict(props=props,cap=cap),small(props,cap)
    for name,j,_ in jobs():
        if name in EDGES:
            for cap in (CAP-1,CAP,CAP+1,CAP+2):
                yield dict(props=j["premises"]+["+U-V"],cap=cap),forecast(name,j,cap)


@cache
def signed(p):
    parts = re.fullmatch(r"([+-])(\w+\*?)([+-])(\w+\*?)",p)
    require(parts is not None,p)
    a,x,b,y = parts.groups()
    return ((x,1 if a=="+" else -1),(y,1 if b=="+" else -1))


@cache
def winner(p,universals):
    for uses in product(range(4),repeat=len(universals)):
        totals = {}
        for prop,count in zip((p,*universals),(1,*uses),strict=True):
            for name,sign in signed(prop):
                totals[name] = totals.get(name,0)+sign*count
        if not any(totals.values()):
            return uses
    return None


def small(props,cap):
    readings = attempts = nodes = 0
    def answer(hit):
        return hit,dict(calls=1,readings=readings,attempts=attempts,nodes=min(cap,nodes),
                        stopped=nodes>=cap)
    options = [("+"+p[1:],"-"+p[1:]) if p.startswith("±") else (p,) for p in props]
    for reading in product(*options):
        readings += 1
        us = tuple(p for p in reading if p[0]=="-")
        for p in reading:
            if p[0]!="+": continue
            attempts += 1
            uses = winner(p,us)
            nodes += position(uses) if uses is not None else tree(len(us))
            if nodes>=cap:
                return answer(None)
            if uses is not None:
                return answer(display(p,us,uses))
    return answer(None)


def compare(left,right,expected):
    for i,stats in enumerate((left,right)):
        require(set(stats)=={"calls","readings","attempts","physical","skipped","stopped","charges"}
                and all(type(stats[k]) is int and stats[k]>=0
                        for k in ("calls","readings","attempts","physical","skipped"))
                and type(stats["stopped"]) is bool,"observer data")
        require((i or stats["skipped"]==0) and stats["physical"]>=stats["attempts"],"skipped visits")
        values = {k:stats[k] for k in ("calls","readings","attempts","stopped")}
        require(dict(values,nodes=stats["physical"]+stats["skipped"])==expected,"logical visits")
    require(encode(left["charges"])==encode(right["charges"]),"ordinary work stream")


def direct(inputs,original,candidate):
    out = dict(cases=0,hits=0,stops=0,absent=0,nodes=0,executed=0)
    for (j,(want,stats)),(a,left),(b,right) in zip(inputs,original,candidate,strict=True):
        # The direct client uses Notation.print_proposition's minus sign.
        require(encode(a)==encode(b)==encode(want).replace("-","−"),("direct display",j))
        compare(left,right,stats)
        require(left["charges"]==[],"direct inference work")
        out["cases"] += 1
        out["hits" if a is not None else "stops" if stats["stopped"] else "absent"] += 1
        out["nodes"] += left["physical"]
        out["executed"] += right["physical"]
    return out


@cache
def history():
    path = cases.HERE/"profiles"
    answers = {row["name"]:row["result"] for row in profiles_report.read(path,"check")
               if row.get("name","").startswith("chain-")}
    counts = {row["name"]:row["stages"] for row in profiles_report.read(path,"profile")
              if row.get("build")=="counts"}
    return answers,counts


def proposition(p):
    def term(name,coeff):
        atom = ["Atom",dict(name=name.removesuffix("*"),singular=name.endswith("*"))]
        return dict(sign=["Plus" if coeff==1 else "Minus"],term=atom,level=0)
    x,y = signed(p)
    return dict(subject=term(*x),predicate=term(*y))


def decoration(found):
    if found is None:
        return []
    p,us = found
    return [dict(particular=proposition(p),universals=[[proposition(u),k] for u,k in us])]


def answer(name,j,value):
    shown,stats = forecast(name,j)
    valid = name!="invalid"
    require(value["operation"]=="legacy-argument" and value["status"]==("valid" if valid else "invalid"),
            "legacy verdict")
    wire = value["wire"]
    replay_trial.describe(wire)
    record = json.loads(wire)
    require(record["request"]==["Legacy_argument",dict(premises=j["premises"],goal=j["goal"])],
            "different request")
    tag,d = record["evidence"]
    require(tag=="Argument_result" and d["verdict"]==[value["status"].capitalize()] and
            d["meth"]==["PZ"] and d["proof"]==d["decision"]==[],"method")
    if valid:
        cert, = d["certificate"]
        require(encode(cert["cancellation"])==encode(decoration(shown)),"first display")
    else:
        require(d["certificate"]==[],"invalid argument certificate")
    if name.startswith("chain-"):
        require(encode(history()[0][name])==encode(value),"changed chain answer")
    return stats


def damage(name,j,wire):
    def changed(f):
        record = json.loads(wire)
        f(record["evidence"][1])
        return encode(record)
    def cert(d):
        return d["certificate"][0]
    def altered(d):
        c = cert(d)
        c["cancellation"] = [] if c["cancellation"] else decoration(display("+A-A",[],[]))
    bad = [changed(lambda d:d.update(verdict=["Valid" if name=="invalid" else "Invalid"]))]
    if name!="invalid":
        bad.append(changed(altered))
        bad.append(changed(lambda d:cert(d)["point"].reverse() if len(cert(d)["point"])>1
                           else cert(d).update(point=[])))
    if name in ("edge-500000","edge-500001","chain-16","chain-32"):
        # The true algebraic solution must still be rejected after the cap.
        hit,_ = forecast(name,j,cap=4**34)
        bad.append(changed(lambda d:cert(d).update(cancellation=decoration(hit))))
    if name=="paths":
        hit = display("+S-T",j["premises"],[1,1,0,0])
        bad.append(changed(lambda d:cert(d).update(cancellation=decoration(hit))))
    require(len(set([wire,*bad]))==len(bad)+1,"redundant damage")
    return bad
