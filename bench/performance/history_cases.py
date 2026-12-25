"""Term Logibra Step 42.1 fixtures and independent expectations."""
from dataclasses import replace
from itertools import chain
from random import Random

import run
import rule_model as model
from common import encode, require
import dispute
import payment
from payment_check import expected

TARGETS = ("dispute","diamond")
SIGNS = ["+","−"]
EMPTY = "-- withdrawn"
SEED = 42001


def change(n,text):
    return ["replace",n,text]


def invoice(version,mask,source=None):
    req = payment.request(version,mask)
    return dict(source=req["source"] if source is None else source,rules=req["rules"],
                goals=["±pay*"+s+"Release" for s in SIGNS],version=version,mask=mask)


def cuts(version,mask):
    singles = {1<<i for i in range(8) if mask & (1<<i)}
    return sorted(singles.union(*(dispute.truth(version,mask,k)[1] for k in (4,5))))


def payments(mask):
    # Start independent sessions, alternate clients even within a withdrawal.
    initial = invoice(1,mask)["source"]
    lines = initial.splitlines()
    present = [i for i in range(8) if mask & (1<<i)]
    positions = dict(zip(present,range(len(lines)-len(present),len(lines)),strict=True))

    def client(version):
        def event(label,edit=None,current=mask,src=initial,v=version):
            return dict(client=version-1,kind=label,edit=edit,**invoice(v,current,src))
        yield event("open")
        yield event("amend",v=3-version)
        yield event("restore")
        yield event("invalid",change(1,"±pay*+"))
        for drop in cuts(version,mask):
            values = lines.copy()
            removed = [i for i in present if drop & (1<<i)]
            now = mask
            for i in removed:
                pos = positions[i]
                values[pos] = EMPTY
                now ^= 1<<i
                yield event("withdraw" if now==mask^drop else "intermediate",
                            change(pos+1,EMPTY),now,"\n".join(values))
            for i in reversed(removed):
                pos = positions[i]
                values[pos] = lines[pos]
                now ^= 1<<i
                yield event("undo",change(pos+1,lines[pos]),now,"\n".join(values))

    from itertools import zip_longest
    return [event for pair in zip_longest(client(1),client(2)) for event in pair if event]


def graph(case):
    # Keep exactly one extra final LF after retracting the appended fact.
    req = case.request()
    text = "--\n"+req["source"]
    subject = case.names[0]+"*"
    target = case.names[-1]+"*"
    goals = ["±"+subject+s+"(Reach±"+target+")" for s in SIGNS]
    def event(label,source,edit=None):
        return dict(client=0,kind=label,source=source,rules=req["rules"],goals=goals,edit=edit)
    n = len(case.names)+4+2
    lines = text.splitlines()
    removed = lines.copy()
    removed[n-1] = EMPTY
    duplicate = lines[-1]
    moved = ["-- 🦉 λ",*lines[1:]]
    # A leading comment is present before its width changes.
    return [event("open",text),
            event("invalid",text,change(1,"±u0*+")),
            event("remove","\n".join(removed),change(n,EMPTY)),
            event("undo",text,change(n,lines[n-1])),
            event("duplicate",text+"\n"+duplicate,["add",duplicate]),
            event("retract",text+"\n",["retract",len(lines)+1]),
            event("relocate","\n".join(moved)+"\n",change(1,moved[0])),
            event("undo",text+"\n",change(1,lines[0]))]


def histories():
    for mask in range(256):
        yield f"pay-{mask}",payments(mask),None
    for seed in range(40031,40039):
        for case in model.seeded(seed):
            yield case.name,graph(case),case


def locations(source,declarations=False):
    result = []
    pos = 0
    for n,line in enumerate(source.split("\n"),1):
        selected = line.startswith("@") if declarations else not line.startswith(("--","@relation "))
        if line and selected:
            result.append([len(result)+1,line,[pos,n,1],[pos+len(line),n,len(line)+1]])
        pos += 1+len(line)
    return result


def approval(event):
    v,m = event["version"],event["mask"]
    def key(name):
        return [{"Refuted":"-Cleared","Oppose":"-Release"}.get(name,"+"+name),"pay"]
    names = ["Payment",*(s for i,s in enumerate(payment.FLAGS) if m & (1<<i))]
    ids = {}
    steps = []
    for i,name in enumerate(names,1):
        k = key(name)
        steps.append([i,k,["written","±pay*"+k[0].replace("-","−")]])
        ids[name] = i
    steps.append([len(steps)+1,["+=","pay","pay"],["reflexive","pay"]])
    fired = expected(v,m)
    for rid in fired:
        body,head = payment.rows(v)[rid-1]
        links = [[key(s),ids[s]] for s in body]
        ids[head] = len(steps)+1
        steps.append([ids[head],key(head),["applied",1 if rid<=3 else 2,rid,0,[["?x","pay"]],links]])
    return steps,[dispute.state(fired)]


def predict(event,case):
    if case is None:
        return approval(event)
    facts = case.facts
    if event["kind"]=="remove":
        facts = facts[1:]
    if event["kind"]=="duplicate":
        facts = [*facts,facts[-1]]
    result = model.predict(replace(case,facts=facts))
    return result["steps"],[row[-1] for row in result["rows"]]


def snapshot(event):
    return "sha256:"+run.identity.framed(["logibra-embed-1",event["source"]])


def target(name):
    if name=="dispute":
        seq = payments(payment.CASES[name])
        return [seq[0],next(e for e in seq if e["kind"]=="withdraw" and e["client"]==0)]
    require(name=="diamond","unknown workload")
    events = graph(next(model.seeded(40031)))
    return [events[0],events[2]]


def long_run():
    # Keep the 8 observation slots stable, including absent facts.
    rng = Random(SEED)
    edits = [(i%2,rng.randrange(8)) for i in range(512)]
    masks = [0,0]
    rows = []
    for client,flag in chain([(0,None),(1,None)],edits,reversed(edits)):
        previous = masks[client]
        m = previous if flag is None else previous^(1<<flag)
        masks[client] = m
        e = invoice(client+1,m)
        lines = invoice(1,255)["source"].splitlines()
        for i in range(8):
            if not (m & (1<<i)):
                lines[-8+i] = EMPTY
        e["source"] = "\n".join(lines)
        edit = None if flag is None else change(len(lines)-7+flag,lines[-8+flag])
        rows.append(dict(e,client=client,edit=edit,kind="toggle" if edit else "open"))
    return rows

def inspect(event,case,answer):
    steps,states = predict(event,case)
    require(encode(steps)==encode(answer["steps"]),"ordered steps or parents")
    require(encode(locations(event["source"]))==encode(answer["locations"]),"source locations")
    require(snapshot(event)==answer["snapshot"],"snapshot")
    if case is None:
        ids = [s[-1][2] for s in answer["steps"] if s[-1][0]=="applied"]
        version,mask = event["version"],event["mask"]
        ways = dispute.explain(version,mask,ids)
        for target,reasons in zip((4,5),ways,strict=True):
            require((reasons,dispute.withdrawals(reasons))==dispute.truth(version,mask,target),
                    "reasons or cuts")
        names = ["pay"]
        bindings = [[["?x","pay"]]]
    else:
        names = case.names
        bindings = [[["?x",a],["?y",b]] for a in names for b in names]
    violations = [[sign,i,bindings[i]] for sign in (1,2) for i,state in enumerate(states)
                  if payment.STATES.index(state) & sign]
    require(answer["assignments"]==2*len(states) and
            encode(answer["violations"])==encode(violations),"signed coverage or bindings")
    require(answer["state"]==states[len(names)-1],"embedding verdict")
    return answer["state"]
