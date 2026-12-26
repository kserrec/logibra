"""Validate Step 43.8 observations without invoking the solver."""
import json

import transitions_cases as cases
import pairs_oracle
import profiles_oracle
from regions_trial import run,encode,require,digest

EVENTS = ("work","charges","counts","families","masks","levels","extend",
          "vectors","steps","stable","same_masks")
ALLOC = {"transition_bytes":"steps","cons_bytes":"steps","members_bytes":"vectors"}


def compare(outputs):
    (a,left),(b,right) = map(pairs_oracle.split,outputs)
    require(a==b,"different ordered expansion")
    length,rem = divmod(len(a),max(1,len(left["passes"])))
    require(not rem and a==a[:length]*len(left["passes"]),"different replay events")
    return dict(length=length,stream=run.digest(a[:length]),before=left,after=right)


def counts(side,phases):
    require(type(side["blank"]) is int and side["blank"]>0,"empty probe")
    passes = side["passes"]
    require([p["phase"] for p in passes]==phases,"fresh expansions")
    event = {k:v for k,v in passes[0].items() if k!="phase"}
    require(set(event)==set(EVENTS)|set(ALLOC)|{"built","collisions"} and
            all(type(v) is int and v>=0 for v in event.values()),"invalid counters")
    require(all(p==dict(event,phase="check") for p in passes[1:]),"changed reconstruction")
    require(0<event["built"]<=event["steps"] and event["collisions"]<event["built"]
            and event["stable"]==event["extend"] and event["same_masks"]<event["levels"]
            and event["charges"]>=event["steps"]+event["vectors"]+event["counts"]+event["families"],
            "transition accounting")
    for k,metric in ALLOC.items():
        event[k] -= side["blank"]*event[metric]
        require(event[k]>=0,"probe calibration")
    return event


def damage(wire):
    def change(f):
        value = json.loads(wire)
        f(value["evidence"][1])
        return encode(value)
    def parts(d):
        return d["answer"][1]
    def layers(d):
        a = parts(d)
        if "layers" in a:
            return a["layers"]
        return next(a[k][1]["layers"] for k in ("positive","negative") if a[k][0]=="Closed")
    d = json.loads(wire)["evidence"][1]
    bad = [change(lambda v:v.update(profile="counted-universe-0.1")),
           change(lambda v:v["argument"]["goal"]["claim"]["subject"].update(role=2))]
    a = parts(d)
    if "base" in a:
        bad.append(change(lambda v:parts(v).update(base=["Edge",False])))
        for k in ("positive","negative"):
            if a[k][0]=="Model":
                bad.append(change(lambda v:parts(v)[k].__setitem__(1,["Edge",True])))
    if "base" not in a or any(a[k][0]=="Closed" for k in ("positive","negative")):
        for i in range(len(layers(d))):
            bad.append(change(lambda v:layers(v).pop(i)))
            bad.append(change(lambda v:layers(v)[i][0].__setitem__(0,layers(v)[i][0][0]^1)))
        bad.append(change(lambda v:layers(v).append(layers(v)[-1])))
    require(all(json.loads(v)["evidence"][1]!=d for v in bad),"ineffective mutation")
    # Removing either of two identical adjacent layers gives one record.
    return list(dict.fromkeys(bad))


def answer(name,j,want,result,trace):
    old,profiles = cases.history()
    if name in old:
        require(encode(result)==encode(old[name]),"43.4 result")
        profiles_oracle.check(name,j,want,result)
    require(result["status"]==want,"wrong outcome")
    a,b = trace["before"],trace["after"]
    require(a["totals"]==b["totals"] and a["blank"]==b["blank"],"work or probe")
    if want in ("resource_limit","outside_fragment"):
        require("wire" not in result and not trace["length"] and not a["totals"] and
                not a["passes"] and not b["passes"] and trace["stream"]==run.digest(b""),"refusal")
        if name=="width-62":
            require(result["message"]=="Too many simultaneous truth bits","bit cutoff")
        if name=="wrong-role":
            require(result==old["general-mix"],"role diagnostic")
        return {}
    phases = ["search"]+([] if want=="open" else ["check"]*3)
    left,right = counts(a,phases),counts(b,phases)
    require(trace["length"]>0 and len(trace["stream"])==64 and
            left["built"]==left["steps"] and left["collisions"]==0 and
            all(left[k]==right[k] for k in (*EVENTS,"cons_bytes","members_bytes")),"event counts")
    work,verify,replay = a["totals"]
    require(0<verify==replay<=work<=8000000 and work>left["work"],"verification work")
    if name in old:
        for k in ("counts","rebuild"):
            expected = profiles[name][k]["events"]
            require(expected==dict(children=left["steps"],extend=left["extend"],
                                   levels=left["levels"],work=left["work"]),"43.4 expansion")
        require(work==left["work"]*2+profiles[name]["other"]["events"]["work"],"43.4 total")
    if name in ("residual-3","residual-65"):
        require(right["same_masks"]>0,"equal masks hid progress")
    if name=="residual-65":
        require(right["collisions"]>0 and right["built"]>128,"no collision")
    wire = result["wire"]
    record = json.loads(wire)
    tag,d = record["evidence"]
    require(tag=="Counted_decision" and result["operation"]=="counted-general" and
            record["request"]==profiles_oracle.request(j) and d["profile"]=="counted-aligned-0.1",
            "evidence request or profile")
    alt,ans = d["answer"]
    if want=="conflict":
        require(alt=="Inconsistent" and ans["layers"],"conflict")
    else:
        require(alt=="Compared" and [ans[k][0] for k in ("positive","negative")]==
                {"yes":["Closed","Model"],"no":["Model","Closed"],"open":["Model","Model"]}[want],
                "obligations")
    if name.startswith("residual-"):
        profiles_oracle.general(int(name.split("-")[1]),d)
    return dict(work=work,verify=verify,bytes=len(wire.encode()),before=left,after=right,
                passes=len(phases),hits=right["steps"]-right["built"])


def controls(j,wire,case):
    damaged = damage(wire)
    info = dict(j,work=case["work"],verify=case["verify"],damaged=len(damaged))
    return ("\n".join([encode(info),wire,*damaged])+"\n").encode()


def budgets(row,data):
    require(row["input"]==run.digest(data),"control request")
    job = json.loads(data.splitlines()[0])
    for k,limit in (("ask",job["work"]),("verify",job["verify"])):
        errors = [f"Inference search exceeded the {n}-term-node work limit"
                  for n in (1,limit//2,limit-1)]
        require(row[k]==errors+["ok","ok"],"budget neighbors")
