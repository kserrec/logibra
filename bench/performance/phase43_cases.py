"""Fresh, fixed questions for the cumulative Phase 43 comparison."""
from hashlib import sha256
import json
from random import Random

from phase43_builds import PARENT,profiles,ranks,cancel,flags,triples,require
from profiles_trial import encode,report

SEED = int.from_bytes(sha256(("logibra-holdout-43"+PARENT).encode()).digest()[:8],"big")
RECHECK = int.from_bytes(sha256(("logibra-holdout-43"+PARENT+"-reconfirmation-1").encode()).digest()[:8],"big")
FAMILIES = ("ranks","cancel","pairs","transitions","flags","triples")


def jobs(seed=SEED):
    rng = Random(seed)
    for i in range(24):
        n = rng.randint(2,5)
        limits = [rng.randint(1,3) for _ in range(n)]
        labels = [f"Fresh{i}X{k}" for k in range(n)]
        ps = [["count",limits[k],"−Applicant+"+labels[k]] for k in rng.sample(range(n),n)]
        goal = ["count",sum(limits)-i%2,"−Applicant+("+"".join("+"+s for s in labels)+")"]
        yield "credentials",i,dict(task="counts",premises=ps,goal=goal),"open" if i%2 else "yes"

    def case(op,ps,q,n=0):
        return dict(op=op,premises=ps,goal=q,n=n)

    for i in range(8):
        label = f"Visits{rng.randrange(10000,100000)}X"
        p = f"±Ada*+({label}±Ben*)"
        q = f"±Ben*+({label}±Ada*)" if i%2 else p
        yield "ranks",i,case("finite",[p],q,2),"open" if i%2 else "yes"

    for i in range(8):
        key = rng.randrange(1000,10000)
        labels = [f"L{key}X{k}" for k in range(rng.randint(3,7))]
        ps = [f"-{x}+{y}" for x,y in zip(labels,labels[1:])]
        rng.shuffle(ps)
        yield "cancel",i,case("legacy",ps,"-"+labels[0]+"+"+labels[-1]),"valid"

    for i in range(8):
        junk = [f"-J{i}X{k}+K{i}Z{k}" for k in range(rng.randint(1,6))]
        ps = [*junk,"+S+(Lov+Girl)","-Girl+Human"]
        rng.shuffle(ps)
        yield "pairs",i,case("legacy",ps,"+S+(Lov+Human)"),"valid"

    for i in range(8):
        subject = "A"+str(rng.randrange(1000,10000))
        atom = subject+"+(R+1B)"
        p = "+1"+atom
        stronger = f"+1{subject}+(R+{rng.randint(2,7)}B)"
        ps,q,want = (([stronger],p,"yes"),([p],stronger,"open"),
                     (["−0"+subject+"−(R+1B)"],p,"no"),
                     ([p,"+=0"+atom],stronger,"conflict"))[i%4]
        yield "transitions",i,case("general",ps,q),want

    for i in range(8):
        key = str(rng.randrange(1000,10000))
        ps = ["-S+M"+key,"-M"+key+"+N"+key,"-N"+key+"+P"]*2
        rng.shuffle(ps)
        limit = rng.randint(1,8) if i%2 else 256
        yield "flags",i,case("relevance",ps,"-S+P",limit),flags.trial.cases.PART if i%2 else flags.trial.cases.BAD

    for i,profile in enumerate(triples.trial.cases.PROFILES):
        ps,q = triples.trial.cases.projection(profile)
        ps.extend(f"-V{i}X{k}+W{i}Z{k}" for k in range(rng.randint(1,5)))
        rng.shuffle(ps)
        missing = i in (1,2,5,6)
        yield "triples",i,case("synthetic",ps,q.replace("E","F") if missing else q,i),(
            "not derived" if missing else "derived")


def finite(j,d):
    # The new relation name changes neither the bit positions nor
    # the owners. Regenerate the complete expected first structures.
    verb = j["premises"][0].split("(")[1].split("±")[0]
    def model(k):
        m = ranks.oracle.witness(j,k)
        for rel,_ in m["structure"]["tuples"]:
            rel[0] = verb
        return m
    def side(k):
        return ["Closed",dict(exhausted=64)] if k is None else ["Model",model(k)]
    base,pos,neg = ranks.oracle.first(j)
    require(d["count"]==64 and d["size"]==2 and
            d["answer"]==["Compared",dict(base=model(base),positive=side(pos),negative=side(neg))],
            "first finite witnesses")


def general(j,want,d):
    tag,answer = d["answer"]
    if want=="conflict":
        require(tag=="Inconsistent" and answer["layers"],"conflicting bounds")
        return
    # A row's true edges count the related B. Inspect every supplied
    # model as a matrix, without running the production expansion.
    def model(m,side):
        kind,rows = m
        require(kind=="Members" and all(k=="Members" for k,_ in rows),"member model")
        largest = max((edges.count(["Edge",True]) for _,edges in rows),default=0)
        lower = lambda s:int(s.split("(R+")[1].split("B")[0])
        require(largest==0 if want=="no" else largest>=lower(j["premises"][0]),"premise")
        require(side is None or (largest>=lower(j["goal"]))==side,"goal polarity")
    require(tag=="Compared","consistent case")
    model(answer["base"],None)
    for key,closed,side in (("positive","yes",False),("negative","no",True)):
        kind,x = answer[key]
        if want==closed:
            require(kind=="Closed" and x["layers"],"bound closure")
        else:
            require(kind=="Model","missing witness")
            model(x,side)


def verify(spec,result):
    family,i,j,want = spec
    if family=="credentials":
        profiles.review.holdout(j,want,result)
        return
    require(result["status"]==want,"holdout verdict")
    wire = result["wire"]
    profiles.oracle.replay_trial.describe(wire)
    record = json.loads(wire,object_pairs_hook=report.unique)
    request = profiles.oracle.request(j)
    if family=="triples":
        request[1] = [triples.trial.cases.PROFILES[i]]
    tag,d = record["evidence"]
    require(encode(record["request"])==encode(request) and result["operation"]==request[0].lower().replace("_","-")
            and tag==dict(ranks="Finite_answer",cancel="Argument_result",pairs="Argument_result",
                          transitions="Counted_decision",flags="Relevance_report",triples="Synthetic_report")[family],
            "wrong request or operation")
    if family=="ranks":
        finite(j,d)
    elif family=="cancel":
        profiles.oracle.check("links",j,want,result)
        shown = cancel.oracle.display("+"+j["goal"][1:].replace("+","-"),j["premises"],[1]*len(j["premises"]))
        require(d["certificate"][0]["cancellation"]==cancel.oracle.decoration(shown),"chain cancellation")
    elif family=="pairs":
        profiles.oracle.check("substitution",j,want,result)
        # Extraction removes unused lines and renumbers the ancestry
        # from one, retaining source order. DON cites the donor first.
        donor,host = "-Girl+Human","+S+(Lov+Girl)"
        canonical = {donor:"−Girl+Human",host:"+(Lov+Girl)+S"}
        linked = [s for s in j["premises"] if s in canonical]
        expected = [(k,canonical[s],"premise",[]) for k,s in enumerate(linked,1)]
        expected.append((3,"+(Lov+Human)+S","DON",[linked.index(s)+1 for s in (donor,host)]))
        proof, = d["proof"]
        require(proof["found"] is True and [(l["n"],l["text"],l["rule"],l["parents"])
                for l in proof["lines"]]==expected,"extracted proof and parents")
    elif family=="transitions":
        general(j,want,d)
    elif family=="flags":
        _,ps,coverage,usage,judgment = flags.trial.cases.expected(j)
        require(d["max_proofs"]==j["n"] and d["validity"]==["Valid",ps[0]]
                and d["alternatives"]==ps[1:] and d["coverage"]==coverage
                and d["usage"]==usage and d["relevance"]==judgment,"enumerated paths")
    else:
        require(d["argument"]["profile"]==request[1],"synthetic profile")
        if want=="derived":
            ps,_ = triples.trial.cases.projection(request[1][0])
            roles = tuple(j["premises"].index(p)+1 for p in ps)
            require(d["outcome"][0]=="Derived","missing transfer")
            triples.oracle.proof("fresh",j,d["outcome"][1],roles)
        else:
            require(d["outcome"]==["Not_derived"],"underived transfer")
