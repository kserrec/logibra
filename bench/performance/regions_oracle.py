"""Independent, fixture-specific decisions and certificate checks for Step 43.1."""
from itertools import product
import json

import regions_cases as cases
import replay_trial
import report
from common import encode,require


def statement(s):
    kind,n,text = s
    fields = dict(value=n,body=text)
    if kind=="count":
        fields["denied"] = False
    return [kind.capitalize(),fields]


def located(i,s):
    def point(offset):
        return dict(codepoint_offset=offset,line=1,column=offset+1)
    span = dict(start_pos=point(0),end_pos=point(len(s[2])))
    return dict(id=i,written=statement(s),span=span,second_span=[])


def model(j,people,side):
    seen = set()
    vocabulary = set(cases.names(j))
    for region in people:
        size,names = region["size"],region["classes"]
        mask = frozenset(names)
        require(type(size) is int and size>0 and mask<=vocabulary and len(names)==len(mask)
                and mask not in seen,"model size or label")
        seen.add(mask)
    require(sum(r["size"] for r in people)<2**62,"model overflow")
    def holds(s):
        count = sum(r["size"] for r in people if cases.member(s[2],set(r["classes"])))
        return cases.satisfied(s,count)
    require(all(map(holds,j["premises"])) and (side is None or holds(j["goal"])==side),
            "model premise or polarity")


def rows(s):
    kind,n,text = s
    low,high = (-1,text,-n),(1,text,n)
    if kind=="exactly":
        return [low,high] if n else [high]
    return [high if text.startswith("−") else low]


def closure(atoms,branch,states):
    # Compute the minimal columns by a set comprehension, independent
    # of traversal order. Enumerate every bit selection on these columns.
    rhs = tuple(n for _,_,n in branch)
    columns = {tuple(sign*int(cases.member(text,p)) for sign,text,_ in branch)
               for p in cases.patterns(atoms)}
    forced = [i for i,n in enumerate(rhs) if n==0 and all(c[i]>=0 for c in columns)]
    allowed = {c for c in columns if min(c)<0 and all(c[i]==0 for i in forced)}
    keep = [v for v in allowed if not any(w!=v and all(a<=b for a,b in zip(w,v)) for w in allowed)]
    sums = {tuple(sum(c[i] for c,bit in zip(keep,bits) if bit) for i in range(len(rhs)))
            for bits in product((0,1),repeat=len(keep))}
    require(all(len(v)==len(rhs) and all(type(x) is int for x in v) and min(v)<0
                for v in states),"accepting or malformed state")
    visited = {rhs}
    todo = [rhs]
    while todo:
        v = todo.pop()
        for digit in sums:
            child = tuple((x-y)//2 for x,y in zip(v,digit))
            if child not in visited:
                require(len(visited)<len(states),"incomplete closure")
                visited.add(child)
                todo.append(child)
    require(states==[list(v) for v in sorted(visited)],"wrong reachable states")
    return len(states),len(sums),len(keep)


def certificate(j,want,wire):
    sizes = replay_trial.describe(wire)
    record = json.loads(wire,object_pairs_hook=report.unique)
    request = ["Numerical_exact",dict(premises=list(map(statement,j["premises"])),goal=statement(j["goal"]))]
    require(encode(record["request"])==encode(request),"wrong request")
    tag,c = record["evidence"]
    expected = dict(procedure="exact-monadic-0.1",profile="numerical-terms-0.1",
                    domain=["Unrestricted"],many=[],
                    premises=[located(i,s) for i,s in enumerate(j["premises"],1)],goal=located(0,j["goal"]))
    kind,answer = c["answer"]
    require(tag=="Numerical_decision" and encode(c)==encode(dict(expected,answer=c["answer"])),
            "profile or source")
    facts = [r for s in j["premises"] for r in rows(s)]
    query = rows(j["goal"])
    closures = []
    def check(branches,proofs):
        for branch,proof in zip(branches,proofs,strict=True):
            closures.append(closure(cases.names(j),facts+branch,proof))
    if want=="conflict":
        require(kind=="Inconsistent","conflict proof")
        check([[]],answer)
    else:
        require(kind=="Compared" and set(answer)=={"base","positive","negative"},"answer shape")
        model(j,answer["base"],None)
        for key,side,proves in (("positive",False,"yes"),("negative",True,"no")):
            shape,proof = answer[key]
            if want==proves:
                require(shape=="Closed","missing refutation")
                check([query] if side else [[(-a,t,-n-1)] for a,t,n in query],proof)
            else:
                require(shape=="Model","missing model")
                model(j,proof,side)
    return dict(sizes,certificate_bytes=len(encode(c).encode()),closures=closures)


def verify(name,j,want,out):
    cases.historical(name,out)
    exhaustive = cases.exhaustive(name,j,want)
    state = out["status"]
    if state in ("resource_limit","outside_fragment"):
        allowed = name.startswith(("tight-width-","tight-bound-","width-","repeat-")) and not exhaustive
        require((state==want or (allowed and state=="resource_limit")) and out["message"]
                and set(out)=={"status","message","where","line","span","pos","end_pos"},"refusal")
        return dict(status=state,reason=out["message"])
    require(state==want and state in ("yes","open","no","conflict"),"wrong answer")
    require(set(out)=={"status","work","verify_work","wire"} and
            type(out["verify_work"]) is type(out["work"]) is int and
            1<out["verify_work"]<out["work"]<=8000000,"work")
    return dict(status=state,work=out["work"],verify_work=out["verify_work"],
                exhaustive=exhaustive,**certificate(j,want,out["wire"]))
