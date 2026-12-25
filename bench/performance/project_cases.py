"""Deterministic Step 42.3 inputs. Documents use LF, hashes frame UTF-8 bytes."""
from hashlib import sha256
from random import Random

from project_builds import PARENT,run
from common import encode

SEED = int.from_bytes(sha256(("logibra-holdout-42"+PARENT).encode()).digest()[:8],"big")
PROFILE = "positive-rules-0.1"
ENTRY = "club/main.tfl"
FILES = [("People","people.tfl"),("Members","club/members.tfl"),("Main",ENTRY)]
MANIFEST = "logibra.json"
CAP = 1048576
TIMED = {"small":8,"shared":8,"large":2,"edited":8,"relocated":8,"data":8,"json":8,
         "csv-16":8,"json-16":8}


def dataset(fmt,n,flip=False):
    names = ["Ada*","Ben*",*(f"User{i}*" for i in range(2,n))]
    rows = [dict(person=name,reads=(i%2==0)^(flip and i==0),friend="Ben*" if i==0 else None)
            for i,name in enumerate(names)]
    if fmt=="csv":
        text = "person,reads,friend\n"+"".join(
            f"{r['person']},{str(r['reads']).lower()},{r['friend'] or ''}\n" for r in rows)
    else:
        text = encode(rows)
    return dict(label="roster."+fmt,format=fmt,contents=text)


def imports():
    for n in (2,16,64):
        base = "\n".join(["@object Ada*","@object Ben*",*(f"@object User{i}*" for i in range(2,n)),
                          "@term Reader","@term Member","@relation Knows 2"])
        for fmt in ("csv","json"):
            good = dict(dataset(fmt,n),base=base,changed=dataset(fmt,n,True))
            yield f"{fmt}-{n}",good,n
            if n==2:
                yield fmt+"-changed",dict(good,**dataset(fmt,n,True),changed=dataset(fmt,n)),-n
                bad = 'person,reads,friend\nAda*,true,\nBen*,xxx,\n' if fmt=="csv" else (
                    '[{"person":"Ada*","reads":true},{"person":"Ben*","reads":2}]')
                yield fmt+"-bad",dict(good,contents=bad),"syntactic"
                if fmt=="json":
                    padded = good["contents"].ljust(CAP)
                    yield "import-limit",dict(good,contents=padded),n
                    yield "import-over",dict(good,contents=padded+" "),"resource_limit"


def files(n=16,signs="+",order=(0,1,2),prefix="",fmt="csv",flip=False,entry=ENTRY,extra=()):
    people = ["@export object Ada*","@export term Reader","@term Staff"]
    facts = ["±Ada*"+s+"Reader" for s in signs]+["±Ada*+Staff"]*n
    data = dataset(fmt,2,flip)
    doc = dict(schema="logibra-project-0.1",language="core-0.1",profile=PROFILE,entry=entry,
               data=[data["label"],*extra])
    return {MANIFEST:encode(doc),data["label"]:data["contents"],
            "people.tfl":prefix+"\n".join(["@module People "+PROFILE,*(people[i] for i in order),*facts]),
            "club/members.tfl":"\n".join(["@module Members "+PROFILE,'@import People "../people.tfl"',
                "@export term Member","@rule ±?who+People.Reader => ±?who+Member"]),
            ENTRY:"\n".join(["@module Main "+PROFILE,'@import People ".././people.tfl"',
                             '@import Members "./members.tfl"'])}


def projects():
    yield "small",files(0),"yes"
    yield "shared",files(),"yes"
    yield "large",files(64),"yes"
    yield "edited",files(signs=""),"open"
    yield "relocated",files(),"yes"
    yield "normalized",files(entry="./club/../club/main.tfl"),"yes"
    yield "data",files(flip=True),"yes"
    yield "json",files(fmt="json"),"yes"
    yield "moved",files(prefix="-- 🦉 λ\n"),"yes"
    yield "reordered",files(order=(1,0,2)),"yes"
    for label,path in (("manifest",MANIFEST),("import","people.tfl"),("data","roster.csv")):
        f = files()
        del f[path]
        yield "missing-"+label,f,"file"
    yield "duplicate",files(extra=["./roster.csv"]),"name_resolution"
    yield "overlap",files(extra=["./people.tfl"]),"name_resolution"
    yield "outside",files(entry="../main.tfl"),"file"
    bad = files()
    bad["people.tfl"] += "\n±Ada*+Missing"
    del bad["roster.csv"]
    yield "precedence",bad,"name_resolution"
    for label,path,limit in (("manifest",MANIFEST,65536),("data","roster.csv",CAP)):
        f = files()
        f[path] = f[path].ljust(limit)
        yield label+"-limit",f,"yes"
        yield label+"-over",{**f,path:f[path]+" "},"resource_limit"
    rng = Random(SEED)
    for i in range(8):
        order = [0,1,2]
        rng.shuffle(order)
        yield f"holdout-{i}",files(rng.randrange(1,24),("+","","−","+−")[i%4],order,
                                    prefix=f"-- holdout {i} λ\n"),("yes","open","no","conflict")[i%4]


def job(name):
    question = "People.Reader" if name.startswith("holdout") else "Members.Member"
    root = "moved/λ/club-copy" if name=="relocated" else "samples/"+name
    j = dict(path=root+"/"+MANIFEST,goal="±People.Ada*+"+question)
    if name=="shared":
        j.update(edit=files(signs="")["people.tfl"])
    return j


def fingerprint(compiler,f):
    data = sorted(set(f)-{MANIFEST}-set(path for _,path in FILES))
    parts = ["logibra-project-0.1",compiler,"core-0.1",PROFILE,ENTRY,"max_work","8000000",str(len(FILES))]
    for owner,path in FILES:
        parts.extend([owner,path,f[path]])
    parts.append(str(len(data)))
    for path in data:
        parts.extend([path,f[path]])
    return "sha256:"+run.identity.framed(parts)


def snapshot(job):
    return "sha256:"+run.identity.framed(["logibra-embed-1",job["base"],job["format"],job["label"],
                                         "person","reads","flag","Reader","friend","positive","Knows",
                                         job["contents"]])


def linked(f):
    result = []
    for s in f["people.tfl"].splitlines():
        if s.startswith(("--","@module")):
            continue
        if s.startswith("±"):
            sign = "+" if "+" in s else "−"
            result.append('±"People.Ada"*'+sign+'"People.'+s.split(sign)[1]+'"')
        elif s.startswith("@export object"):
            result.append('@object "People.Ada"*')
        else:
            result.append('@term "People.'+s.split()[-1]+'"')
    return "\n".join([*result,'@term "Members.Member"'])


def expansion(j,n):
    names = ["Ada*","Ben*",*(f"User{i}*" for i in range(2,abs(n)))]
    text = [j["base"]]
    origins = []
    for i,name in enumerate(names):
        def add(fact,field,column):
            def cell(key,k):
                return [key,i+2,k] if j["format"]=="csv" else [key,None,None]
            text.append(fact)
            origins.append([abs(n)+len(text)+1,j["label"],i+1,name,cell("person",1),cell(field,column)])
        positive = i%2==0 and (n>0 or i!=0)
        add("±"+name+("+" if positive else "−")+"Reader","reads",2)
        if i==0:
            add("±Ada*+(Knows±Ben*)","friend",3)
    return "\n".join(text),origins


def jobs():
    for name,f,want in projects():
        yield name,job(name),f,want
    for name,j,n in imports():
        yield name,j,None,n


def outcome(want):
    if type(want) is int:
        return "supported-only" if want>0 else "neither"
    return want


def expected_request(j,f,want):
    if f:
        return ["Modules",dict(entry=ENTRY,files=[[p,f[p]] for _,p in FILES],goal=j["goal"])]
    return ["Support",dict(source=expansion(j,want)[0],rules=[dict(body=["±?x+Reader"],head="±?x+Member")],
                           goal="±Ada*+Member")]


def point(offset,line,column):
    return dict(codepoint_offset=offset,line=line,column=column)


def site(owner,path,lines,n,part=None):
    line = lines[n-1]
    text = part or line
    column = line.index(text)
    start = sum(len(s)+1 for s in lines[:n-1])+column
    span = dict(start_pos=point(start,n,column+1),end_pos=point(start+len(text),n,column+len(text)+1))
    return dict(owner=owner,path=path,span=span,text=text)


def provenance(j,f):
    sources,premises,names,rules = [],[],[],[]
    for owner,path in FILES:
        lines = f[path].splitlines()
        for i,line in enumerate(lines,1):
            if line.startswith(("--","@import")):
                continue
            loc = site(owner,path,lines,i)
            if line.startswith("@module"):
                sources.append(dict(header=loc,contents=f[path]))
            elif line.startswith("@rule"):
                rules.append(dict(site=loc,conditions=[site(owner,path,lines,i,"±?who+People.Reader")],
                                  head=site(owner,path,lines,i,"±?who+Member")))
            else:
                premises.append(loc)
                if line.startswith("@"):
                    names.append([loc,site(owner,path,lines,i,line.split()[-1])])
    return [sources,premises,names,rules,site("Main","<query>",[j["goal"]],1)]


def trace(j,f,want,shared):
    def size(s):
        return len(s.encode())
    def compile_line(s):
        return f"compile {size(s)} "+run.digest(s.encode())
    if not f:
        return ["@base",compile_line(j["base"]),"@load",j["format"]+" "+str(size(j["contents"])),
                compile_line(expansion(j,want)[0]),"@ask","pattern ±Ada*+Member",
                "pattern ±?x+Reader","pattern ±?x+Member"]
    def read(path):
        return f"read {path} {size(f[path])}"
    def parse(path):
        return "parse "+path
    paths = [ENTRY,"people.tfl","club/members.tfl"]
    files = [part for path in paths for part in (read(path),parse(path))]
    claims = ["claim "+l for l in linked(f).splitlines() if l.startswith("±")]
    program = compile_line(linked(f))
    patterns = ['pattern ±?who+"People.Reader"','pattern ±?who+"Members.Member"']
    validate = claims+[program]+patterns
    member = j["goal"].endswith("Member")
    goal = "Members.Member" if member else "People.Reader"
    ask = ['claim ±"People.Ada"*+"'+goal+'"']+([] if shared else [program])+patterns
    if "±Ada*+Reader" in f["people.tfl"] and want!="conflict":
        ask.append(compile_line(linked(f)+'\n±"People.Ada"*+"Members.Member"'))
    data = "roster.json" if "roster.json" in f else "roster.csv"
    return (["@build",read(MANIFEST)]+files+validate+[read(data),"@ask"]+ask+
            ["@check"]+list(map(parse,paths))+validate+ask)
