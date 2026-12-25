"""Term Logibra Step 41.3 private capacity and independent ground checks."""
import json
import re
from time import monotonic

import base_trial as trial
import report
import run
import signed_scan as scan
from common import require


def facts(case):
    # Exactly the two ground scales. No generalization to arbitrary TFL.
    lines = scan.fixture(case)["source"].splitlines()
    require(lines[0]=="@term Reader","wrong declaration")
    result = []
    for line in lines[1:]:
        match = re.fullmatch(r"±(u[0-9]+)\*([+−])(Reader|Person)",line)
        require(match,"unsupported fact")
        name,sign,predicate = match.groups()
        result.append((name,predicate,sign=="+"))
    return result


def predict(case):
    # For these inputs all negative facts directly contradict a positive
    # fact about the same name. Otherwise assigning the target one point
    # and every other name the second is complete for either goal sign.
    data = facts(case)
    names = list(dict.fromkeys(name for name,_,_ in data))
    require(all(v or (name,p,True) in data for name,p,v in data),"unsupported negative")
    rows = []
    for target in names:
        possible = set()
        for reader in range(4):
            for person in range(4):
                extension = dict(Reader=reader,Person=person)
                if all(bool(extension[p] & (1 if key==target else 2))==v for key,p,v in data):
                    possible.add(bool(reader & 1))
        rows.append([target,trial.verdict(possible)])
    return rows


def models(case, bindings, expected):
    # Interpret every supplied positive witness and countermodel in the
    # original ground language. A name denotes exactly one point.
    vocab = bindings["base"]["vocabulary"]
    positions = {tuple(key):i for i,key in enumerate(vocab,1)}
    data = facts(case)
    def check(model, goal=None):
        points = {}
        for i,row in enumerate(model):
            require(row==sorted(set(row)) and all(1<=v<=len(vocab) for v in row),"invalid point")
            for v in row:
                points.setdefault(v,set()).add(i)
        for key,idx in positions.items():
            if key[1]:
                require(len(points.get(idx,()))==1,"named object")
        for name,p,truth in data+([goal] if goal else []):
            subject = points[positions[name,True]]
            member = subject <= points.get(positions[p,False],set())
            require(member==truth,"wrong model")
    base = bindings["base"]["result"]
    conflict = expected[0][1]=="conflict"
    require(base[0]==("Closed" if conflict else "Model"),"wrong consistency")
    count = 0
    if not conflict:
        check(base[1])
        count += 1
    for row,(name,verdict) in zip(bindings["rows"],expected,strict=True):
        require(row["candidate"]["key"]==[name,True] and row["evidence"]["vocabulary"]==vocab,
                "candidate or vocabulary")
        tag,answer = row["evidence"]["result"]["answer"]
        if conflict:
            require(tag=="Inconsistent" and answer==base[1],"different conflict")
            continue
        require(tag=="Compared" and answer["base"]==base[1],"different base")
        for side,truth,closed in (("positive",False,"yes"),("negative",True,"no")):
            kind,value = answer[side]
            require(kind==("Closed" if verdict==closed else "Model"),"wrong polarity")
            if kind=="Model":
                check(value,(name,"Reader",truth))
                count += 1
    return count


def compare(case, partial, wire, result):
    full = json.loads(wire,object_pairs_hook=report.unique)
    request = scan.fixture(case)
    require(full["request"]==["Signed_find",dict(source=request["source"],query=request["query"],
                                                 limit=trial.CAP)],"wrong capacity request")
    bindings = full["evidence"][1]
    n = len(partial["rows"])
    expected = predict(case)
    rows = bindings["rows"]
    require(result==dict(rows=expected,unchecked=[],status="ok",work=bindings["spent"]) and
            bindings["limit"]==trial.CAP and bindings["coverage"]==["Complete"] and
            bindings["base"]==partial["base"] and bindings["template"]==partial["template"] and
            rows[:n]==partial["rows"] and [r["candidate"] for r in rows[n:]]==
            partial["coverage"][1]["unchecked"],"changed prefix, suffix or result")
    # Derive every additional transition from the strict reservation,
    # the stored standalone reports and the literal cost of each claim.
    work = partial["base"]["work"]+1025+16*len(request["query"].encode())
    work += sum(512+6*len(name.encode()) for name,_ in expected)
    thresholds = [work]
    for (name,_),row in zip(expected,rows,strict=True):
        work += 128+len(name.encode())+len(b"+Reader")+row["evidence"]["work"]
        thresholds.append(work)
    require(work==result["work"] and thresholds[n]<=scan.CAP<thresholds[n+1] and
            work<trial.CAP,"capacity accounting")
    return dict(case=case,work=work,models=models(case,bindings,expected),
                thresholds=thresholds,proof_bytes=len(wire),wire_sha256=run.digest(wire),rows=expected)


def schedule():
    for i in range(3):
        for name in trial.EXTENDED[i:]+trial.EXTENDED[:i]:
            yield dict(round=i,build=name)


def collect(work, emit, meta, outcomes):
    for case in trial.LARGE:
        print("capacity",case,flush=True)
        data = scan.payload(case)
        original,_ = run.invoke(work/"original",[run.PROBE,"profile"],data)
        old = json.loads(original)
        require(run.digest(old["wire"].encode())==outcomes[case]["wire_sha256"],"strict reference")
        partial = json.loads(old["wire"])["evidence"][1]
        wire = None
        for step in schedule():
            name = step["build"]
            start = monotonic()
            row = trial.client(work/name,"measure",data,True)
            duration = (monotonic()-start)*1000
            actual = row.pop("wire").encode()
            result = row.pop("result")
            if wire is None:
                wire = actual
                facts = compare(case,partial,wire,result)
                emit(facts)
            require(actual==wire and result==dict(status="ok",work=facts["work"],rows=facts["rows"],
                    unchecked=[]),"different capacity proof")
            emit(dict(step,case=case,probe=meta["builds"][name]["executables"][trial.CLIENT],
                      process_ms=duration,wire_sha256=facts["wire_sha256"],**row))
        joined = data+wire+b"\n"
        checks = {}
        for name in trial.EXTENDED:
            item = trial.client(work/name,"capacity",data,True)
            require(item==dict(default=old["result"],work=facts["work"],
                    shared=len(facts["rows"]) if name=="longmemo" else 0),"capacity boundaries")
            require(trial.client(work/name,"peer",joined,True)==old["result"],"private cross")
            checks[name] = item["shared"]
        for name in ("original","reusable","fragment"):
            require(trial.client(work/name,"strict",joined,True)==old["result"],"public clamp")
        emit(dict(case=case,shared=checks,strict=old["result"],work=facts["work"]))
