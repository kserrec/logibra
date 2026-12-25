"""Step 43.4. Individual cases, with no timing-driven fixture selection."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = "3aa137b6e45fb1c6e3ff673713bf10c9631737ab"
SEED = int.from_bytes(sha256(("logibra-holdout-43"+PARENT).encode()).digest()[:8],"big")
CORPUS = json.loads((ROOT/"data/conformance/core-0.1.json").read_bytes())["cases"]
TOUR = re.findall(r'^  "([a-z]+)",', (ROOT/"examples/tour.ml").read_text(),re.M)


def generated():
    def case(name,op,ps,q,want,batch=16,n=0):
        return name,dict(op=op,premises=ps,goal=q,n=n),want,batch
    for n in (1,4,8,16,32):
        chain = [f"-P{i}+P{i+1}" for i in range(n)]
        yield case(f"chain-{n}","legacy",chain,f"-P0+P{n}","valid")
    for n in (0,4,12,24):
        extra = [f"-X{i}+Y{i}" for i in range(n)]
        yield case(f"substitution-{n}","legacy",extra+["+S+(Lov+Girl)","-Girl+Human"],
                   "+S+(Lov+Human)","valid",4)
    for n in (0,2,4,8):
        extra = [f"-X{i}+Y{i}" for i in range(n)]
        yield case(f"abstain-{n}","legacy",extra+["+Boy+(Lov+Girl)","-Boy-(Lov+Coward)"],
                   "+Girl+Coward","unknown",1)
    yield case("majorities","legacy",["+S^2+P","+S^2+Q"],"+P+Q","unknown")
    visit = "±Ada*+(Visits±Ben*)"
    count = "+1A+(R+1B)"
    for n in range(1,5):
        for op,q in (("finite",visit),("carrier",count)):
            yield case(f"{op}-{n}",op,[q],q,"yes" if n<4 else "resource_limit",1 if n>=3 else 8,n)
    yield case("converse","finite",[visit],"±Ben*+(Visits±Ada*)","open",8,2)
    for n in (1,2,4,8,16,32):
        yield case(f"general-{n}","general",[f"+1A+(R+{n}B)"],count,"yes",4)
    yield case("general-mix","general",["+1A+(L+2B)"],count,"outside_fragment")
    for n in (1,4,16,32):
        ps = ["±Ada*+Reader"]+["−Reader+(Reads+Book)"]*n
        yield case(f"binary-{n}","binary",ps,"±Ada*+(Reads+Book)","yes",4)
    yield case("anonymous","binary",["±Ada*+Reader","−Reader+(Reads+Book)"],
               "±Ada*+(Reads±Ada*)","open")
    yield case("regroup","binary",["+Reader+(Reads+Book)"],"+(Reads₂₁+Reader)+Book","resource_limit")
    for label,ps,q,want in (
        ("transfer",["-M+[]P","-S+M"],"-S+[]P","derived"),
        ("worlds",["-M+P","-S+[]M"],"-S+[]P","countermodel"),
        ("mix",["[](-M+P)","-S+[]M"],"-S+[]P","outside_fragment")):
        yield case("modal-"+label,"modal",ps,q,want)
    for n in (1,2,4,8):
        ps = ["-S+M","-M+N","-N+P"]*n
        yield case(f"copies-{n}","relevance",ps,"-S+P",
                   "relevant, complete" if n==1 else
                   ("unresolved, partial" if n==8 else "irrelevant, complete"),2,256)
    yield case("first","relevance",["-M+P","-S+M","-M+P"],"-S+P","unresolved, partial",16,1)
    yield case("labels","relevance",["-M+P","+[M]"],"-S+P","outside_fragment",4,256)
    for n in (0,4,12,24):
        ps = [f"-X{i}+Y{i}" for i in range(n)]+["-A+(G+B+C)","+D+A","-B+E"]
        for predicate,want in (("E","derived"),("F","not derived")):
            yield case(f"transfer-{predicate}-{n}","synthetic",ps,f"+D+(G+{predicate}+C)",want,
                       2 if n>=12 else 8)
    yield case("quantity","synthetic",["-2A+P"],"-A+P","outside_fragment")


def jobs():
    for name in TOUR:
        yield "tour-"+name,dict(op="tour",name=name),"checked",1
    for item in CORPUS:
        name = item["id"]
        yield "core-"+name,dict(op="core",name=name),"checked",1 if "equivalence" in name else 4
    yield from generated()


def holdout():
    # Each fresh label is also part of the externally bound request.
    rng = Random(SEED)
    for i in range(24):
        n = rng.randint(2,5)
        limits = [rng.randint(1,3) for _ in range(n)]
        order = rng.sample(range(n),n)
        label = lambda k:f"C{i}X{k}"
        ps = [["count",limits[k],"−Applicant+"+label(k)] for k in order]
        q = ["count",sum(limits)-i%2,"−Applicant+("+"".join("+"+label(k) for k in range(n))+")"]
        yield f"hold-{i}",dict(task="counts",premises=ps,goal=q),"yes" if i%2==0 else "open"
