"""Checks independent of host timing for Step 43.7."""
import json
import struct

import pairs_cases as cases
import replay_trial
from regions_trial import require,encode,digest,run,report

EVENTS = ("work","debits","stops","pairs","don","don_outputs","add","add_outputs",
          "push","duplicate","oversize","stored","hits","lookups")
SKIPS = ("empty","no_key","stream")
PROBES = {"don_bytes":"don","add_bytes":"add","lookup_bytes":"lookups"}


def split(raw):
    require(len(raw)>=4,"truncated trace")
    n, = struct.unpack(">I",raw[-4:])
    require(0<n<=len(raw)-4,"summary size")
    return raw[:-n-4],json.loads(raw[-n-4:-4],object_pairs_hook=report.unique)


def compare(outputs,repeats=1):
    (a,left),(b,right) = map(split,outputs)
    require(a==b,"different ordered trace")
    length,rem = divmod(len(a),repeats)
    require(not rem and a==a[:length]*repeats,"different verification stream")
    for stats in (left,right):
        ps = stats["passes"]
        n,rem = divmod(len(ps),repeats)
        require(not rem and ps==ps[:n]*repeats,"different verification counters")
        stats["passes"] = ps[:n]
    row = dict(stream=run.digest(a[:length]),length=length,before=left,after=right)
    inspect(row)
    return row


def inspect(row):
    a,b = row["before"],row["after"]
    blank = a["blank"]
    require(type(blank) is int and blank>0 and b["blank"]==blank,"probe overhead")
    require(report.hex_id(row["stream"]) and type(row["length"]) is int and row["length"]>=0
            and bool(row["length"])==bool(a["passes"]),"stream")
    for left,right in zip(a["passes"],b["passes"],strict=True):
        for v in (left,right):
            require(set(v)==set(EVENTS)|set(SKIPS)|set(PROBES) and
                    all(type(x) is int and x>=0 for x in v.values()),"counters")
            require(v["lookups"]==v["stored"]+v["duplicate"]+v["oversize"] and
                    v["lookups"]<=v["push"]<=v["lookups"]+v["stops"] and
                    v["stops"]<=1 and v["hits"]<=1 and v["don"]<=2*v["pairs"]
                    and v["add"]<=v["pairs"] and sum(v[k] for k in SKIPS)<=v["don"],"accounting")
            require(all(v[k]>=blank*v[m] for k,m in PROBES.items()),"invalid allocation")
        require(not any(left[k] for k in SKIPS) and all(left[k]==right[k] for k in EVENTS),
                "changed semantic events")
    return {k:sum(p[k] for p in b["passes"]) for k in (*EVENTS,*SKIPS)}


def profile(trace):
    result = inspect(trace)
    for n in ("before","after"):
        stats = trace[n]
        result[n] = {k:sum(p[k]-stats["blank"]*p[m] for p in stats["passes"])
                     for k,m in PROBES.items()}
    result["calls"] = len(trace["before"]["passes"])
    return result


def board(name,j,want,result,trace):
    stats = inspect(trace)
    require(len(trace["before"]["passes"])==1 and result["spent"]==stats["work"],"board work")
    if want=="limit":
        require(result==dict(status="work_limit",spent=j["work"]) and stats["stops"]==1,"work stop")
        return
    lines = result["lines"]
    hit = result["hit"]
    require(result["status"]=="complete" and not stats["stops"] and stats["stored"]==len(lines)
            and stats["hits"]==int(hit is not None),"board status")
    require(len({l[0] for l in lines})==len(lines),"duplicate line")
    for i,(_,_,parents) in enumerate(lines):
        require(all(type(x) is int and 0<=x<i for x in parents),"bad ancestry")
    if want is None:
        require(hit is None,"unexpected hit")
    else:
        require(type(hit) is int and 0<=hit<len(lines) and lines[hit][1]==want,("hit",name))
    if name.startswith("signed-"):
        reverse = name.endswith("1")
        require(stats["don"]==2 and stats["add"]==0 and stats["don_outputs"]==int(want is not None),
                "signed direction")
        if want:
            expected = "+(R+Z)+S" if "++" in name else "+S−(R−Z)"
            require(lines[hit]==[expected,"DON",[0,1] if reverse else [1,0]],"substitution sign")
    if name in ("large","long","index-400","index-399"):
        require(stats["stream"]==int(name!="index-399"),"streaming fallback")
    if name in ("second","twice"):
        require(hit==(3 if name=="second" else 2) and len(lines)==hit+1 and stats["don_outputs"]==2,
                "occurrence order or first hit")
    if name.startswith("rules-"):
        add = "Add" in j["rules"]
        require(stats["don"]==2*("DON" in j["rules"]) and stats["add"]==int(add) and
                stats["add_outputs"]==2*add and stats["duplicate"]==int(add),"restricted rules")
    if name=="setup":
        require(hit==0 and len(lines)==2 and not stats["pairs"],"first hit during setup")
    if name.startswith("size-"):
        require(stats["oversize"]==(2 if j["size"]<4 else 0),"size boundary")
    if name.startswith("work-") or name=="recovery":
        require(result["spent"]==14,"exact work")


def answer(name,j,want,result,trace):
    values = profile(trace)
    historical,counts = cases.history()
    if name in historical:
        require(encode(result)==encode(historical[name]),("43.4 response",name))
        previous = counts.get(name,dict(calls=0,events={}))
        require(values["calls"]==previous["calls"] and
                all(values[k]==previous["events"].get(k,0) for k in ("pairs","work","push","duplicate")),
                ("43.4 events",name))
    require(result["status"]==want,("status",name))
    if j["op"]!="legacy":
        return values
    if want=="resource_limit":
        require(result==dict(status=want,message="Inference search exceeded the 8000000-term-node work limit",
                             where="argument",line=None,span=None,pos=None,end_pos=None)
                and values["stops"]==1 and values["work"]==8000000,"work refusal")
        return values
    wire = result["wire"]
    replay_trial.describe(wire)
    record = json.loads(wire)
    tag,r = record["evidence"]
    require(record["request"]==["Legacy_argument",dict(premises=j["premises"],goal=j["goal"])]
            and result["operation"]=="legacy-argument" and tag=="Argument_result" and
            r["verdict"]==[want.capitalize()] and not values["stops"],"answer")
    require(r["meth"]==["Indirect" if name=="indirect" else "Derivation"],"proof method")
    if want=="unknown":
        require(not r["proof"] and values["calls"]==4,"bounded miss")
        return values
    proof, = r["proof"]
    lines = proof["lines"]
    require(proof["found"] is True and lines,"missing proof")
    for i,line in enumerate(lines,1):
        require(line["n"]==i and all(type(p) is int and 1<=p<i for p in line["parents"]),"parent")
    if name=="indirect":
        require(lines[-1]["text"]=="⊥" and lines[-1]["rule"]=="contradiction"
                and {"Pass","Pron","Anchor","DON"}<={l["rule"] for l in lines},"indirect")
    elif name=="passive":
        require(lines[-1]["rule"]=="Pass" and lines[-1]["parents"]==[1],"passive")
    elif name=="premise":
        require(len(lines)==1 and lines[0]["rule"]=="premise" and not values["pairs"],"setup")
    else:
        require(lines[-1]["rule"]=="DON" and lines[-1]["parents"]==[2,1],"donation")
    return values


def damage(wire):
    def edit(change):
        record = json.loads(wire)
        change(record["evidence"][1])
        return encode(record)
    result = json.loads(wire)["evidence"][1]
    bad = [edit(lambda d:d.update(verdict=["Invalid"]))]
    if result["proof"]:
        def last(d):
            return d["proof"][0]["lines"][-1]
        bad.append(edit(lambda d:last(d).update(text="−Wrong+Wrong")))
        bad.append(edit(lambda d:last(d).update(parents=[] if last(d)["parents"] else [1])))
    else:
        bad.append(edit(lambda d:d.update(meth=["Indirect"])))
    require(len(set([wire,*bad]))==len(bad)+1,"damage")
    return bad
