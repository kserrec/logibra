"""Check source roles, historical work, evidence and refusal boundaries."""
import json

import triples_cases as cases
import triples_trace as observer
import profiles_oracle
from regions_trial import require,encode,run,report


def proof(name,j,p,roles):
    major,minor,*rule = roles
    profile = cases.PROFILES[j["n"]]
    ps = j["premises"]
    require((p["major"],p["minor"],p["substitution"])==(major,minor,rule),"first proof")
    flags = [["Premise",i] for i in sorted(roles)]+[["Conclusion"]]
    unused = [i for i in range(1,len(ps)+1) if i not in roles]
    repeated = [i for i,s in enumerate(ps,1) if s==j["goal"]]
    participation = ["Untracked"]
    if "rho" in profile.lower():
        participation = (["Irrelevant",dict(unused=unused,repeated=repeated)]
                         if unused or repeated else ["Relevant"])
    require(p["flags"]==flags and p["participation"]==participation,"occurrences")
    common = name=="common"
    world = ["Common",["Premise",major]] if common else ["Actual"]
    indices = []
    if "mu" in profile.lower():
        indices = [dict(subject_world=world,middle_world=world,predicate_world=world,
                        strength=["Ordered"],possible_premises=int(common),
                        possible_conclusion=int(j["goal"].startswith("◇")))]
    names = "SMP" if not rule else "ADGDAC" if name=="distinct" else "ADGBEC"
    require(p["indices"]==indices and [t["name"] for t in p["tips"]]==list(names)
            and all(t["world"]==world for t in p["tips"]),"tips and alignment")
    vector = []
    if "Nu" in profile:
        vector = {"distinct":[0,0,1,0,-1],"full":[1,0,1,-1,-1]}.get(name,[5,-2,4,-3,-4])
    require([v["value"] for v in p["vector"]]==vector,"subject and object charges")


def answer(name,j,want,result,trace):
    old,counts = cases.history()
    if name in old:
        require(encode(old[name])==encode(result),"43.4 response")
        profiles_oracle.check(name,j,want,result)
    work = trace["work"]
    n = len(j["premises"])
    require(result["status"]==want and report.hex_id(trace["stream"])
            and trace["stopped"] is (name=="work-stop")
            and trace["groups"]<=trace["rejected_pairs"]<=trace["failed"]<=trace["attempts"]
            and trace["skipped"]==trace["groups"]*(n-1),"trials")
    summary = {k:trace[k] for k in ("work","attempts","rejected_pairs","skipped")}
    if want in ("resource_limit","outside_fragment"):
        require("wire" not in result and not trace["replay"],"unexpected record")
        if name=="work-stop":
            require(work==observer.LIMIT and trace["last"] and result["message"]==
                    "Inference search exceeded the 8000000-term-node work limit","work boundary")
        if name=="too-many":
            require(work==0 and result["message"]=="Synthetic TFL accepts at most 64 premises","premise cap")
        return summary
    wire = result["wire"]
    record = json.loads(wire,object_pairs_hook=report.unique)
    tag,d = record["evidence"]
    profile = [cases.PROFILES[j["n"]]]
    req = ["Synthetic",profile,dict(premises=j["premises"],goal=j["goal"])]
    require(result["operation"]=="synthetic" and record["request"]==req
            and tag=="Synthetic_report" and d["argument"]["profile"]==profile and d["work"]==work,
            "request, work or operation")
    roles = cases.expected()[name]
    relation = "(G+" in j["goal"]
    if roles:
        require(want=="derived" and d["outcome"][0]=="Derived" and trace["replay"]>0,"proof")
        proof(name,j,d["outcome"][1],roles)
        m,s,*r = roles
        pair = (m-1)*n+s-1
        trials = pair*n+r[0] if r else pair+1
        require(tuple(trace["last"])==(m,s,r[0] if r else 0),"proof replay order")
    else:
        require(want=="not derived" and d["outcome"]==["Not_derived"] and not trace["replay"],"open miss")
        trials = n**(3 if relation else 2)
    require(trace["attempts"]==trials and trace["failed"]==trace["rejected_pairs"]*(n if relation else 1)
            and trace["groups"]==(trace["rejected_pairs"] if relation and n>1 else 0),"group coverage")
    setup = sum(128+16*len(s.encode()) for s in [*j["premises"],j["goal"]])
    require(trace["setup"]==setup,"input cost")
    if name in counts:
        history = counts[name]
        require(history["synthetic"]["events"]==dict(trials=trials,work=work-setup-trace["replay"])
                and history.get("instantiate",{}).get("events",{}).get("work",0)==trace["replay"]
                and trace["rejected_pairs"]==trials//n-1,"43.4 trials and work")
    return dict(summary,bytes=len(wire.encode()))


def damage(wire):
    def edit(f):
        record = json.loads(wire)
        f(record["evidence"][1])
        return encode(record)
    def change(f):
        return edit(lambda d:f(d["outcome"][1]))
    d = json.loads(wire)["evidence"][1]
    bad = [edit(lambda v:v.update(work=v["work"]+1)),
           edit(lambda v:v["argument"]["goal"].update(written="−X+Y"))]
    if d["outcome"][0]=="Derived":
        p = d["outcome"][1]
        bad += [edit(lambda v:v.update(outcome=["Not_derived"])),
                change(lambda v:v.update(major=v["minor"])),
                change(lambda v:v["flags"].pop()),change(lambda v:v["tips"].pop()),
                change(lambda v:v["tips"][0].update(left=v["tips"][0]["right"])),
                change(lambda v:v["tips"][0].update(world=["Common",["Conclusion"]]))]
        if p["substitution"]:
            bad.append(change(lambda v:v.update(substitution=[])))
        if p["indices"]:
            bad.append(change(lambda v:v["indices"].clear()))
        if p["vector"]:
            bad.append(change(lambda v:v["vector"][0].update(value=v["vector"][0]["value"]+1)))
    require(len(set([wire,*bad]))==len(bad)+1,"mutation")
    return bad


def controls(j,wire):
    bad = damage(wire)
    return ("\n".join([encode(dict(j,damaged=len(bad))),wire,*bad])+"\n").encode()


def budgets(row,data,case,trace):
    expected = trace["setup"]+trace["replay"] if trace["replay"] else None
    require(row["input"]==run.digest(data) and row["work"]==case["work"]
            and row["proof_work"]==expected and (row["rejected"]>=18 if expected else row["rejected"]==0),
            "proof controls")
