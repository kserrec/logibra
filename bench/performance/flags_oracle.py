"""Ordered work, path and evidence checks for Step 43.9."""
import json
import struct

import flags_cases as cases
import profiles_oracle
from regions_trial import require,encode,run,report

STAGES = ("setup","model","enumerate","generate","path","classify")


def compare(outputs,repeats):
    a,b = outputs
    require(a==b,"different ordered charges")
    length,rem = divmod(len(a),repeats)
    raw = a[:length]
    require(not rem and length%4==0 and a==raw*repeats,"different verification stream")
    words = (v for v, in struct.iter_unpack(">i",raw))
    stages = [dict(work=0,calls=0,opposed=0) for _ in STAGES]
    stack = [0]
    remaining = 8000000
    proofs = []
    stopped = False
    for code in words:
        if code==0:
            amount,old = next(words,None),next(words,None)
            require(old==remaining and amount>0 and not stopped,"ordered debit")
            stages[stack[-1]]["work"] += min(amount,old)
            remaining = max(0,old-amount)
            stopped = amount>old
        elif code==6:
            stages[stack[-1]]["opposed"] += 1
        elif 0<code<len(STAGES):
            require(stack[-1]==(2 if code==3 else 0),"nested phases")
            stack.append(code)
            stages[code]["calls"] += 1
            if code==4:
                start = remaining
        else:
            require(len(stack)>1 and stack.pop()==-code,"phase closure")
            if code==-5:
                proofs.append(start-remaining)
    require(stack==[0],"open phase")
    return dict(length=length,stream=run.digest(raw),work=8000000-remaining,stopped=stopped,
                stages=dict(zip(STAGES,stages,strict=True)),proofs=proofs)


def answer(name,j,want,result,trace):
    old,profiles = cases.history()
    if name in old:
        require(encode(old[name])==encode(result),"43.4 response")
        profiles_oracle.check(name,j,want,result)
    require(result["status"]==want,"status")
    stages,work = trace["stages"],trace["work"]
    require(set(stages)==set(STAGES) and report.hex_id(trace["stream"]) and trace["length"]%4==0
            and all(set(s)=={"work","calls","opposed"} and all(type(v) is int and v>=0 for v in s.values())
                    for s in stages.values()) and sum(s["work"] for s in stages.values())==work
            and trace["stopped"] is (name=="work-stop"),"trace totals")
    if want in ("outside_fragment","resource_limit"):
        require("wire" not in result and not trace["proofs"],"unexpected record")
        if name=="work-stop":
            require(work==8000000 and result["message"]==
                    "Inference search exceeded the 8000000-term-node work limit","work boundary")
        if name.startswith("limit-"):
            require(work==0 and result["message"]=="Expected a proof limit between 1 and 1024","proof cap")
        if name=="too-many":
            require(result["message"]=="Relevance accepts at most 64 premises","premise cap")
        return dict(work=work)
    wire = result["wire"]
    record = json.loads(wire)
    tag,d = record["evidence"]
    require(result["operation"]=="relevance" and record["request"]==profiles_oracle.request(j)
            and tag=="Relevance_report" and d["argument"]["profile"]=="relevance-0.1"
            and d["max_proofs"]==j["n"] and d["work"]==work,"request, work or operation")
    available,proofs,coverage,usage,judgment = cases.expected(j)
    require(d["coverage"]==coverage,"proof boundary")
    if name=="separate":
        require(not proofs and d["validity"]==["Countermodel",[["M","S"],["M","P"]]]
                and d["relevance"]==["Non_sequitur"] and not d["usage"] and not d["alternatives"],
                "independent witnesses")
    else:
        require(proofs and d["validity"]==["Valid",proofs[0]] and d["alternatives"]==proofs[1:],
                "ordered paths, dependencies or defects")
        require(d["usage"]==usage and d["relevance"]==judgment,"first uses or judgment")
    n = len(proofs)
    classify = sum(32*len(p["tips"])+16*(1+len(j["premises"])) for p in proofs)
    path = stages["path"]["work"]
    require(len(trace["proofs"])==n and sum(trace["proofs"])==path+classify and
            all(stages[k]["calls"]==n for k in ("path","classify","generate")) and
            stages["classify"]["work"]==stages["generate"]["work"]==classify,"per-proof accounting")
    if name in old:
        history = profiles[name]
        require(history["path_check"]["events"]==dict(work=path+classify,opposed=stages["path"]["opposed"])
                and history["path_check"]["calls"]==n and history["paths"]["events"]["work"]==
                stages["enumerate"]["work"]+classify,"43.4 search")
    return dict(work=work,proofs=n,available=available,path=path,classify=classify,
                opposed=stages["path"]["opposed"],bytes=len(wire.encode()))


def damage(wire):
    def edit(f):
        record = json.loads(wire)
        f(record["evidence"][1])
        return encode(record)
    d = json.loads(wire)["evidence"][1]
    def proof(v):
        return v["validity"][1]
    def swap(v):
        side = proof(v)["tips"][0][0][1]
        side[0] = "Right" if side[0]=="Left" else "Left"
    bad = [edit(lambda v:v.update(work=v["work"]+1)),
           edit(lambda v:v.update(coverage=["Complete" if v["coverage"]==["Partial"] else "Partial"]))]
    if d["validity"][0]=="Valid":
        bad += [edit(swap),edit(lambda v:proof(v)["flags"].pop()),
                edit(lambda v:proof(v)["tips"].pop()),
                edit(lambda v:proof(v)["defects"].append(["Explosion"])),
                edit(lambda v:v["usage"].pop())]
        if d["alternatives"]:
            bad.append(edit(lambda v:v["alternatives"].pop()))
        if proof(d)["defects"][::-1]!=proof(d)["defects"]:
            bad.append(edit(lambda v:proof(v)["defects"].reverse()))
    else:
        bad.append(edit(lambda v:v["validity"][1].pop()))
    require(len(set([wire,*bad]))==len(bad)+1,"mutation")
    return bad


def controls(j,wire):
    bad = damage(wire)
    return ("\n".join([encode(dict(j,damaged=len(bad))),wire,*bad])+"\n").encode()


def budgets(row,data,case,trace):
    expected = [v+trace["stages"]["setup"]["work"] for v in trace["proofs"]]
    require(row["input"]==run.digest(data) and row["work"]==case["work"] and
            row["proof_work"]==expected and row["omitted"] is (case["available"]>case["proofs"])
            and (row["rejected"]>=10 if expected else row["rejected"]==0),"proof controls")
