"""Independent coordinates, exhaustive finite answers, and evidence damage."""
from array import array
from functools import cache
import json
import sys

import profiles_cases as prior
import profiles_oracle
import profiles_report
from regions_trial import digest,run,encode,require


def jobs():
    for name,j,want,_ in prior.generated():
        if j["op"] in ("finite","carrier"):
            yield name,j,want,{1:128,2:16,3:1,4:128}[j["n"]]


@cache
def history():
    here = prior.HERE/"profiles"
    answers = {row["name"]:row["result"] for row in profiles_report.read(here,"check")[1:-2]}
    counts = {row["name"]:row["stages"] for row in profiles_report.read(here,"profile")
              if row.get("build")=="counts"}
    return answers,counts


def size(j):
    n = j["n"]
    return (n*n if j["op"]=="finite" else 2**(2*n))*2**(n*n)


def decode(j,rank):
    n = j["n"]
    if j["op"]=="finite":
        mask,digits = divmod(rank,n*n)
        ben,ada = divmod(digits,n)
        owners = [["Ada",True,ada],["Ben",True,ben]]
        members = []
        verb = "Visits"
    else:
        mask,digits = divmod(rank,2**(2*n))
        owners = []
        members = [[label,False,i] for k,label in enumerate(("A","B")) for i in range(n)
                   if digits & (1<<(k*n+i))]
        verb = "R"
    edges = [[verb,2,[i,k]] for i in range(n) for k in range(n) if mask & (1<<(i*n+k))]
    if owners:
        premise = [verb,2,[ada,ben]] in edges
        goal = premise if j["goal"]==j["premises"][0] else [verb,2,[ben,ada]] in edges
    else:
        goal = premise = any(["A",False,i] in members and ["B",False,k] in members for _,_,(i,k) in edges)
    return [rank,[n,owners,members,edges],premise,premise and not goal,premise and goal]


def witness(j,rank):
    n,owners,members,edges = decode(j,rank)[1]
    def group(entries):
        return [[[key,t],value] for key,t,value in entries]
    return dict(rank=rank,structure=dict(size=n,owners=group(owners),members=group(members),tuples=group(edges)))


def first(j):
    answers = [None]*3
    for rank in range(size(j)):
        for i,found in enumerate(decode(j,rank)[2:]):
            if found and answers[i] is None:
                answers[i] = rank
    return answers


def check_answer(name,j,want,value):
    require(encode(value)==encode(history()[0][name]),"historical response")
    profiles_oracle.check(name,j,want,value)
    if size(j)>131072:
        require(want=="resource_limit" and value["message"]=="More than 131072 finite interpretations",
                "capacity stop")
        return None
    ranks = first(j)
    def proof(rank):
        return ["Closed",dict(exhausted=size(j))] if rank is None else ["Model",witness(j,rank)]
    expected = ["Compared",dict(base=witness(j,ranks[0]),positive=proof(ranks[1]),negative=proof(ranks[2]))]
    result = json.loads(value["wire"])["evidence"][1]
    require(result["count"]==size(j) and encode(expected)==encode(result["answer"]),"first witnesses")
    return ranks


def damage(j,wire):
    def change(part,update):
        record = json.loads(wire)
        answer = record["evidence"][1]["answer"][1]
        answer[part] = update(answer[part])
        return encode(record)
    def structure(field):
        return change("base",lambda v:dict(v,structure=dict(v["structure"],**{field:[]})))
    return {
        "negative rank":change("base",lambda v:dict(v,rank=-1)),
        "outside space":change("base",lambda v:dict(v,rank=size(j))),
        "other rank":change("base",lambda v:dict(v,rank=0)),
        "wrong premise model":change("base",lambda _:witness(j,0)),
        "owners" if j["op"]=="finite" else "members":structure("owners" if j["op"]=="finite" else "members"),
        "tuples":structure("tuples"),
        "short closure":change("positive",lambda _:["Closed",dict(exhausted=size(j)-1)]),
        "false closure":change("negative",lambda _:["Closed",dict(exhausted=size(j))]),
        "wrong polarity":change("positive",lambda _:["Model",witness(j,first_base(wire))])
    }


def first_base(wire):
    return json.loads(wire)["evidence"][1]["answer"][1]["base"]["rank"]


def expected_visits(count,ranks,census):
    if ranks is None:
        return
    if census:
        for rank in range(count):
            for code in (-1,-2,-3):
                yield code,rank
        return
    for i,rank in enumerate(ranks):
        for r in range(count if rank is None else rank+1):
            yield -1-i,r
    # Automatic checking, public check and public replay.
    for _ in range(3):
        for i,rank in enumerate(ranks):
            if rank is None:
                for r in range(count):
                    yield -4-i,r
            else:
                yield -7-i,rank


def trace(raw,j,ranks,census):
    # Retain the exact ordered debit/rank digest. Only the independently
    # counted allocation-site marker -19 differs between the paths.
    words = array("i")
    require(words.itemsize==4,"native int width")
    words.frombytes(raw)
    if sys.byteorder=="little":
        words.byteswap()
    stream = array("i")
    parts = [dict(work=0,full=0,search=0,check=0,debits=0)]
    visits = iter(expected_visits(size(j),ranks,census))
    data = iter(words)
    for amount in data:
        row = parts[-1]
        if amount==-19:
            row["full"] += 1
            continue
        stream.append(amount)
        if amount==-20:
            parts.append(dict(work=0,full=0,search=0,check=0,debits=0))
        elif amount<0:
            rank = next(data,None)
            require(next(visits,None)==(amount,rank),"side or rank order")
            stream.append(rank)
            if amount<=-4 and "prefix" not in row:
                row["prefix"] = row["work"]
            row["search" if amount>=-3 else "check"] += 1
        else:
            require(amount>0,"debit")
            row["work"] += amount
            row["debits"] += 1
    require(next(visits,None) is None,"missed rank")
    if sys.byteorder=="little":
        stream.byteswap()
    return stream,parts


def compare(j,ranks,logs,census=False):
    left,a = trace(logs[0],j,ranks,census)
    right,b = trace(logs[1],j,ranks,census)
    require(left==right,"different work or visit stream")
    result = []
    for x,y in zip(a,b,strict=True):
        old,new = x.pop("full"),y.pop("full")
        require(x==y,"unequal segments")
        result.append(dict(x,baseline=old,prototype=new))
    return dict(stream=run.digest(left.tobytes()),segments=result)


def inspect(name,j,ranks,row,census=False):
    segments = row["segments"]
    require(run.report.hex_id(row["stream"]),"missing stream")
    if census:
        s, = segments
        require(s["search"]==s["baseline"]==s["prototype"]==3*size(j) and not s["check"],"census")
        return
    if ranks is None:
        s, = segments
        require(s["search"]==s["check"]==s["baseline"]==s["prototype"]==0,"refusal")
        return
    ask,verify,replay = segments
    old = history()[1][name]
    events = lambda stage:old.get(stage,{}).get("events",{})
    require(ask["work"]==sum(v["events"].get("work",0) for v in old.values()) and
            ask["search"]==events("finite")["unrank"] and ask["check"]==events("recheck")["unrank"]
            and ask["prefix"]==ask["work"]-events("recheck")["work"],"prior search, replay or work")
    hits = sum(r is not None for r in ranks)
    require(verify==replay and ask["check"]==verify["check"] and verify["search"]==0
            and ask["baseline"]==ask["search"]+ask["check"] and ask["prototype"]==2*hits
            and verify["baseline"]==verify["check"] and verify["prototype"]==hits,
            "materialization counts")


def limits(row):
    ask,verify,_ = row["segments"]
    a,v,p = ask["work"],verify["work"],ask["prefix"]
    return dict(ask=sorted({1,p//2,p,p+(a-p)//2,a-1,a,a+1}),
                verify=sorted({1,v//2,v-1,v,v+1}))


def controls(row,requests,result):
    ask,verify,_ = row["segments"]
    for budget,r in zip(requests["ask"],result["asks"],strict=True):
        if budget<ask["work"]:
            require(isinstance(r,dict) and r.get("status")=="resource_limit" and
                    isinstance(r.get("message"),str) and r["message"] and "wire" not in r,"ask stop")
        else:
            require(r=="ok","ask amount")
    require(result["checks"]==["limit" if k<verify["work"] else "ok" for k in requests["verify"]]
            and result["damaged"]==["invalid"]*9 and result["mismatch"] is result["recovered"] is True,
            "verification, mutation or recovery")
