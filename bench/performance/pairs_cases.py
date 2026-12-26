"""Step 43.7. Fixed 43.4 grid, legacy controls and restricted boards."""
from functools import cache
from itertools import product

import profiles_cases as prior
import profiles_report

GROUND = "core-program-ground-query-search-unknown"
TARGETS = (GROUND,"abstain-0","abstain-8")
HEAVY = (GROUND,"core-relational-search-abstains","core-relational-contradicted",
         "core-non-atomic-consistency-abstains","indirect","contradicted","distributed")


@cache
def history():
    folder = prior.HERE/"profiles"
    checks = {r["name"]:r["result"] for r in profiles_report.read(folder,"check") if "name" in r}
    counts = {r["name"]:r["stages"]["saturate"] for r in profiles_report.read(folder,"profile")
              if r.get("build")=="counts" and "saturate" in r["stages"]}
    return checks,counts


def jobs():
    for name,j,want,_ in prior.jobs():
        if name=="tour-core" or j["op"]=="core" or name.startswith(("substitution-","abstain-")):
            if name=="tour-core" or name not in history()[1]:
                batch = 0
            elif name=="core-term-description-query":
                batch = 16
            else:
                batch = 1 if name in HEAVY or name.startswith("abstain-") else 64
            yield name,j,want,batch
    for name,premises,goal,want in (
        ("contradicted",["+S+(Lov+Girl)","-Girl+Human"],"-S-(Lov+Human)","contradicted"),
        ("passive",["-Dog+(Sees-Cat)"],"-Cat+(Sees₂₁-Dog)","valid"),
        ("double",["+Student-(Reads-Manuscript)","-Manuscript+Document"],"+Student-(Reads-Document)","valid"),
        ("indirect",["+Boy+(Lov-Girl)","+Girl+Rebel"],"+Boy+(Lov+Rebel)","valid"),
        ("premise",["+S+(Lov+Girl)"],"+S+(Lov+Girl)","valid"),
        ("wild",["±Owl'+(Watches±Mouse')","±Mouse'+Rodent"],"±Owl'+(Watches+Rodent)","valid"),
        ("distributed",["+Editor-(Rejects+Manuscript)","-Manuscript+Submission"],
         "+Editor-(Rejects+Submission)","resource_limit")):
        yield name,dict(op="legacy",premises=premises,goal=goal,n=0),want,1 if name in HEAVY else 64


def board(ps,goal,rules=("DON",),lines=3,size=64,work=8000000):
    return dict(premises=ps,goal=goal,rules=list(rules),lines=lines,size=size,work=work)


def boards():
    # At two seeds and a three-line bound, only the first pair runs if
    # it adds anything. Expect the designated occurrence independently.
    for outer,inner,reverse in product("+-","+-",range(2)):
        name = "signed-"+outer+inner+str(reverse)
        host = "+S"+outer+"(R"+inner+"M)"
        ps = [host,"-M+Z"][::1-2*reverse]
        target = host.replace("M","Z")
        yield name,board(ps,target),("DON" if outer==inner else None)
    for name,ps,q,rule in (
        ("identity",["+A+M","-M+M"],"+A+Z",None),
        ("obverse",["+A+M","-M-Z"],"+A+(-Z)","DON"),
        ("wild",["+S-(R±Ada*)","±Ada*+Zoo"],"+S-(R-Zoo)","DON"),
        ("twice",["+S+(R+M+M)","-M+Z"],"+S+(R+Z+M)","DON"),
        ("second",["+S+(R+M+M)","-M+Z"],"+S+(R+M+Z)","DON"),
        ("alias",["+S+(+A+B)","-(+B+A)+Z"],"+S+Z","DON"),
        ("role",["+S+(R₁₂+M)","-M+Z"],"+S+(R+Z)","DON"),
        ("different",['+A+"M*"',"±M*+Z"],"+A+Z",None),
        ("setup",["+S+M","+M+S","-M+Z"],"+M+S","premise"),
        ("duplicate",["+S+M","+M+S","-M+Z"],"+S+Z","DON"),
        ("large",["+S+(R+M"+"+Q"*30+")","-M+Z"],"+S+(R+Z"+"+Q"*30+")","DON"),
        ("long",["+S+(R+M+"+"Q"*512+")","-M+Z"],"+S+(R+Z+"+"Q"*512+")","DON")):
        yield name,board(ps,q),rule
    for n in (399,400):
        ps = ["-M+Z"]+[f"+A+X{i}" for i in range(n-1)]+["+S+(R+M)"]
        yield f"index-{n}",board(ps,"+S+(R+Z)",lines=n+2),"DON"
    simple = ["+A+M","-M+Z"]
    for limit in (2,3,4):
        yield f"line-{limit}",board(simple,"+A+Z",lines=limit),"DON" if limit>2 else None
    for work in (1,3,4,7,8,11,12,13,14,15):
        yield f"work-{work}",board(simple,"+A+Z",work=work),"DON" if work>=14 else "limit"
    for size in (3,4,5):
        yield f"size-{size}",board(["-S+A","-S+B"],"-S+(+A+B)",["Add"],size=size),("Add" if size>=4 else None)
    for i,rules in enumerate(([],["DON"],["Add"],["DON","Add"])):
        yield f"rules-{i}",board(["-S+A","-S+B"],"-X+Y",rules),None
    yield "both",board(["-S+A","-A+B"],"-S+B",["Add","DON"]),"DON"
    yield "pass",board(["-Dog+(Sees-Cat)"],"-Cat+(Sees₂₁-Dog)",["Pass"]),"Pass"
    yield "blocked-pass",board(["-Dog+(Sees-Cat)"],"-Cat+(Sees₂₁-Dog)",[]),None
    yield "simp",board(["-S+(+A+B)"],"-S+A",["Simp"]),"Simp"
    yield "recovery",board(simple,"+A+Z"),"DON"
