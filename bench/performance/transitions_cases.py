"""Step 43.8. Named controls and direct small-matrix oracle."""
from functools import cache
from itertools import product

import profiles_cases as prior
import profiles_report
from common import require

BOUNDS = (1,2,4,8,16,32)
TARGETS = ("general-16","general-32")


@cache
def history():
    def rows(mode):
        return profiles_report.read(prior.HERE/"profiles",mode)
    answers = {r["name"]:r["result"] for r in rows("check") if r.get("name","").startswith("general-")}
    profiles = {r["name"]:r["stages"] for r in rows("supplement") if r.get("build")=="counts"}
    return answers,profiles


def request(ps,q):
    return dict(op="general",premises=ps,goal=q,n=0)


def jobs():
    for name,j,want,_ in prior.jobs():
        if j["op"]=="general":
            yield name,j,want,{"general-8":64,"general-16":32,"general-32":16}.get(name,128)
    q = "+1A+(R+1B)"
    two = "+1A+(R+2B)"
    zero = "+=0A+(R+1B)"
    yield "exact",request(["+1A+(R+=2B)"],two),"yes",128
    yield "exception",request([q,"+2A+(R−0B)"],"+2A+(R+1B)"),"yes",128
    yield "negated",request(["−0A−(R+1B)"],q),"no",128
    yield "open",request([q],two),"open",128
    yield "conflict",request([q,zero],two),"conflict",128
    for n in (3,65):
        yield f"residual-{n}",request([f"+1A+(R+{n}B)"],q),"yes",0
    yield "wrong-role",request([q],"+1A+(R₂₁+1B)"),"outside_fragment",0
    yield "reverse",request(["+1T+(G₃₂₁+=2B+1S)"],"+1T+(G₃₂₁+1B+1S)"),"yes",0
    yield "shared",request(["+1T+(G+1B+1S)","+2T+(G+1B−0S)"],"+2T+(G+1B+1S)"),"yes",0
    yield "width-61",request([q]*60,q),"yes",0
    yield "width-62",request([q]*61,q),"resource_limit",0


# Direct ordered trees. Evaluate all row assignments without counters,
# saturation, relabeling or representatives from the engine.
QUANTITIES = ("+1","+=0","−0")
CLAIMS = list(product(QUANTITIES,("+","−"),QUANTITIES))


def spelling(c):
    outer,sign,inner = c
    return outer+"A"+sign+"(R"+inner+"B)"


def truth(q,values):
    if q=="+1":
        return any(values)
    if q=="+=0":
        return not any(values)
    require(q=="−0","quantity")
    return all(values)


def holds(claim,tree):
    outer,sign,inner = claim
    return truth(outer,(truth(inner,row)==(sign=="+") for row in tree))


def matrices():
    for width in range(3):
        rows = list(product((False,True),repeat=width))
        for height in range(5):
            yield width,height,rows,list(product(rows,repeat=height))


@cache
def questions():
    small = list(matrices())
    def evaluate(claim):
        return [[truth(claim[2],row) for row in rs] for _,_,rs,_ in small], [
            [holds(claim,t) for t in trees] for _,_,_,trees in small]
    answers = {c:evaluate(c) for c in CLAIMS}
    result = []
    for p,q in product(CLAIMS,repeat=2):
        def families(left,right):
            return sorted({tuple(sorted({int(a)+2*int(b) for a,b in zip(x,y,strict=True)}))
                           for x,y in zip(left,right,strict=True)})
        layers = [[list(row) for row in families(a,b)]
                  for a,b in zip(answers[p],answers[q],strict=True)]
        masks = sorted(set().union(*layers[1]))
        want = {(False,False):"conflict",(False,True):"yes",
                (True,False):"no",(True,True):"open"}[1 in masks,3 in masks]
        result.append((request([spelling(p)],spelling(q)),p,q,layers,masks,want))
    return result


def check_small(spec,result,trace):
    _,p,q,layers,masks,want = spec
    require(result["status"]==want and type(result["work"]) is int and 0<result["work"]<=8000000,
            "direct verdict")
    require(trace["layers"]==layers and [k for k,_ in trace["roots"]]==masks,"direct families")
    for mask,tree in trace["roots"]:
        require(isinstance(tree,list) and all(isinstance(row,list) for row in tree)
                and len({len(row) for row in tree})<=1
                and all(type(v) is bool for row in tree for v in row),"tree shape")
        require(holds(p,tree)+2*holds(q,tree)==mask,"direct witness")
