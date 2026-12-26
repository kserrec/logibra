"""Fixed requests and source positions for Step 43.10."""
from functools import cache
from itertools import permutations

import profiles_cases as prior
import profiles_report

PROFILES = ("Alpha","Nu","Mu","Rho","Nu_mu","Nu_rho","Mu_rho","Nu_mu_rho")
TARGETS = ("transfer-E-24","transfer-F-24")
EDGES = ("transfer-E-0","transfer-F-24","early")


@cache
def history():
    def rows(mode):
        return profiles_report.read(prior.HERE/"profiles",mode)
    answers = {r["name"]:r["result"] for r in rows("check")
               if r.get("result",{}).get("operation")=="synthetic" or r.get("name")=="quantity"}
    counts = {r["name"]:r["stages"] for r in rows("profile")
              if r.get("build")=="counts" and r["name"] in answers}
    return answers,counts


def projection(profile):
    numeric = "Nu" in profile
    modal = "mu" in profile.lower()
    major = "-2A+(G+4B+C)" if numeric else "-A+(G+B+C)"
    minor = "+5D+" if numeric else "+D+"
    rule = "-0B+E" if numeric else "-B+E"
    goal = "+3D+(G+4E+" if numeric else "+D+(G+E+"
    if modal:
        return ["□("+major+")",minor+"□A",rule],"◇("+goal+"◇C))"
    return [major,minor+"A",rule],goal+"C)"


def fixtures():
    for name,j,want,_ in prior.jobs():
        if j["op"]=="synthetic":
            k = len(j["premises"])
            roles = (k-2,k-1,k) if want=="derived" else ()
            batch = 64 if name=="quantity" else {3:128,7:64,15:16,27:8}[k]
            yield (name,j,want,batch),roles

    def case(name,ps,q,roles=(),n=0,batch=0,status=None):
        j = dict(op="synthetic",premises=ps,goal=q,n=n)
        return (name,j,status or ("derived" if roles else "not derived"),batch),roles

    # Assign roles by construction, before permuting the three statements.
    for n,profile in enumerate(PROFILES):
        ps,q = projection(profile)
        for order in permutations(range(3)):
            roles = tuple(order.index(i)+1 for i in range(3))
            label = "".join(str(i) for i in roles)
            batch = 64 if n==7 and label=="123" else 0
            yield case(f"roles-{n}-{label}",[ps[i] for i in order],q,roles,n,batch)
        yield case(f"wrong-object-{n}",ps,q.replace("E","F"),n=n)
        yield case(f"duplicate-{n}",ps[:2]+ps,q,(1,2,5),n)

    ps,q = projection("Alpha")
    yield case("class",["-M+P","+S+M"],"+S+P",(1,2),batch=64)
    yield case("class-miss",["-M+P","+S+M"],"+S+X")
    extras = [f"-X{i}+Y{i}" for i in range(61)]
    yield case("early",ps+extras[:24],q,(1,2,3),batch=64)
    yield case("full",ps+extras,q,(1,2,3),7)
    yield case("work-stop",extras+ps,q,status="resource_limit")
    yield case("too-many",ps+extras+["-X+Y"],q,status="resource_limit")
    yield case("empty",[],q)
    yield case("singleton",[ps[0]],q)
    yield case("repeated-goal",[q]+ps+[ps[2]],q,(2,3,4),3)
    yield case("no-substitution",ps[:2],q)
    yield case("late-rule",ps[:2]+["-B+X","-E+B","-X+E",ps[2],ps[2]],q,(1,2,6),3)
    shared = ["-A+(G+D+C)","-D+A"]
    yield case("shared",shared,"-D+(G+A+C)",n=7)
    yield case("distinct",shared+shared[1:],"-D+(G+A+C)",(1,2,3),7)
    ps,q = projection(PROFILES[7])
    yield case("subject-count",ps,q.replace("3D","4D"),n=7)
    yield case("object-count",ps,q.replace("4E","3E"),n=7)
    yield case("offsetting",ps,q.replace("3D","4D").replace("4E","3E"),n=7)
    yield case("lossy",ps[:2]+["-1B+E"],q,n=7)
    yield case("strength",ps,q.replace("◇(","□("),n=7)
    possible = ["◇(-2A+(G+4B+C))","□(+5D+A)"]
    yield case("actual-rule",possible+["-B+E"],q,n=7)
    yield case("common",possible+["□(-B+E)"],q,(1,2,3),7)
    yield case("diamonds",[possible[0],"◇(+5D+A)","□(-B+E)"],q,n=7)


def jobs():
    for job,_ in fixtures():
        yield job


@cache
def expected():
    return {job[0]:roles for job,roles in fixtures()}
