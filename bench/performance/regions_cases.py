"""Step 43.1. Fixed questions, prior observations and finite population controls."""
from functools import cache
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import re

import run
from common import require

HERE = Path(__file__).resolve().parent
ORIGINAL = json.loads((HERE/"../trials/counts.json").read_bytes())
SCALE = {f"{row['series']}-{row['n']}":row["samples"]
         for row in json.loads((HERE/"../compare/results/scale.json").read_bytes())["series"]
         if row["tool"]=="Logibra" and row["series"] in ("width","bound")}
LIMIT = 10**12


def jobs():
    for kind,sizes,state,threshold in (
        ("bound",[2**i for i in range(9)],"open",None),
        ("width",[1,2,4,8,10,12,13,14,15,16,32],"open",8),
        ("tight-bound",[1,4,16,64,256],"yes",16),
        ("tight-width",[1,2,3,4,5,6,8],"yes",4),
        ("repeat",[2,4,8,16,32,64,128],"yes",32)):
        for n in sizes:
            j = run.fixture("bound",1) if kind=="repeat" else run.fixture(kind.removeprefix("tight-"),n)
            if kind=="repeat":
                j["premises"] *= n
                j["goal"][1] = 5
            elif kind.startswith("tight-"):
                j["goal"][1] = 5*n if kind=="tight-bound" else n
            yield f"{kind}-{n}",j,state,2 if threshold and n>=threshold else 16
    for i,(old,state) in enumerate(zip(ORIGINAL,("open","yes","no","conflict"),strict=True)):
        yield "three-"+str(i),json.loads(old["inputs"][0]),state,16
    def exact(n,body):
        return ["exactly",n,body]
    parity = [exact(1,"+A+A"),exact(1,"+B+B")]
    xor = exact(1,"+(−(+A+B))+(−(−A−B))")
    both = exact(2,"+A+B")
    outside = exact(3,"+(−A)−B")
    for name,ps,q,want in (
        ("parity",parity,xor,"no"),
        ("impossible",[*parity,xor],exact(0,"+A+B"),"conflict"),
        ("equal",[both],both,"yes"),
        ("outside",[outside],outside,"yes"),
        ("large",[exact(LIMIT,"+A+A"),exact(1,"+B+B"),exact(0,"+A+B")],["count",1,"+B−A"],"yes"),
        ("over",[],exact(LIMIT+1,"+A+B"),"resource_limit"),
        ("singular",[],["count",1,"+A+a*"],"outside_fragment")):
        yield name,dict(task="counts",premises=ps,goal=q),want,16


def triples(i):
    def permitted(x,y,z):
        badge = x+z==5 if i>=2 else x+z<=2
        return badge and y+z<=3 and (not i or z>=1) and (i!=3 or x+z<=2)
    feasible = {t for t in product(range(6),repeat=3) if permitted(*t)}
    require(len(feasible)==(20,8,6,0)[i],"triple count")
    for select,result in zip((min,max),ORIGINAL[i]["alternative"],strict=True):
        if feasible:
            target = select(map(sum,feasible))
            require(tuple(result[1:]) in feasible and sum(result[1:])==result[0]==target,"historical assignment")
        else:
            require(result is None,"missing infeasibility")
    return feasible


def historical(name,out):
    if name.startswith("three-"):
        i = int(name[-1])
        triples(i)
        samples = [dict(ORIGINAL[i],status="ok")]
    else:
        samples = SCALE.get(name,[])
    for old in samples:
        if old["status"]=="resource_limit":
            require(out["status"]=="resource_limit" and old["reason"]==out["message"],"prior refusal")
        else:
            require(old["status"]=="ok" and old["work"]==out["work"] and
                    old["bytes"]==len(out["wire"].encode()),"prior work or record length")


def names(j):
    return sorted({a for _,_,s in [*j["premises"],j["goal"]] for a in re.findall("[A-Z][A-Za-z0-9]*",s)})


def member(text,person):
    # Only these fixtures. Direct set predicates, no production parser.
    if text.startswith("−Applicant+"):
        needed = set(re.findall("[A-Z][A-Za-z0-9]*",text))-{"Applicant"}
        return "Applicant" in person and not needed<=person
    if text=="+Applicant−Badge":
        return "Applicant" in person and "Badge" not in person
    if text=="+Applicant+(−Badge−Diploma)":
        return "Applicant" in person and not person.intersection({"Badge","Diploma"})
    a,b = "A" in person,"B" in person
    return {"+A+A":a,"+B+B":b,"+A+B":a and b,"+B−A":b and not a,
            "+(−A)−B":not a and not b,"+(−(+A+B))+(−(−A−B))":a!=b}[text]


def satisfied(statement,count):
    kind,n,text = statement
    if kind=="exactly":
        return count==n
    return count<=n if text.startswith("−") else count>=n


def patterns(atoms):
    for bits in product((False,True),repeat=len(atoms)):
        yield frozenset(a for a,on in zip(atoms,bits) if on)


def lower(statement,negative=False):
    kind,n,text = statement
    if negative:
        return n+1 if kind=="exactly" or text.startswith("−") else 0
    return n if text.startswith("+") else 0


@cache
def populations(atoms,ps,q,cap):
    people = list(patterns(atoms))
    table = [[int(member(s[2],p)) for p in people] for s in (*ps,q)]
    hits = [0,0]
    total = 0
    for size in range(cap+1):
        for sample in combinations_with_replacement(range(len(people)),size):
            total += 1
            def count(row):
                return sum(row[i] for i in sample)
            if all(satisfied(s,count(row)) for s,row in zip(ps,table[:-1],strict=True)):
                hits[int(satisfied(q,count(table[-1])))] += 1
    return dict(limit=cap,populations=total,denial=hits[0],question=hits[1])


def exhaustive(name,j,want):
    if name in ("singular","over","large"):
        return
    if "-" in name:
        kind,n = name.rsplit("-",1)
        if ("width" in kind and int(n)>4) or ("bound" in kind and int(n)>1):
            return
    ps = tuple(dict.fromkeys(map(tuple,j["premises"])))
    q = tuple(j["goal"])
    # Equal premises need only one common set of witnesses.
    cap = sum(map(lower,ps))+max(lower(q),lower(q,True))
    result = populations(tuple(names(j)),ps,q,cap)
    state = {(True,True):"open",(True,False):"yes",(False,True):"no",(False,False):"conflict"}
    require(state[bool(result["question"]),bool(result["denial"])]==want,("population control",name))
    return result
