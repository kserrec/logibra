"""External request binding and limited semantic controls for the fixed cases."""
from collections import Counter
import json
from math import prod

import replay_trial
import report
import run
from common import require,encode


def js(root,j):
    def call(requests):
        data = "".join(encode(dict(fn=fn,args=args))+"\n" for fn,args in requests)
        raw,_ = run.invoke(root,["node","engine/shim.js"],data.encode())
        return [json.loads(s,object_pairs_hook=report.unique)["ok"] for s in raw.splitlines()]
    *ps,q = call([("parseProposition",[s]) for s in j["premises"]+[j["goal"]]])
    verdict,vocab = call([("checkArgument",[ps,q,{}]),("oracleVocab",[ps+[q]])])
    result = dict(verdict=verdict["verdict"],method=verdict["method"])
    if not any(p[t]["level"] for p in ps+[q] for t in ("subject","predicate")):
        def count(n):
            return (n**len(vocab["singular"])*2**(len(vocab["unary"])*n)
                    *prod(2**(n**r["arity"]) for r in vocab["rels"]))
        if count(2)<=300000:
            answer, = call([("oracleEntails",[ps,q,dict(maxN=2,cap=300000)])])
            result.update(spaces=[count(1),count(2)],bounded=answer)
    return result


def reference(name,want,row):
    if row==dict(timed_out=12,output=0):
        return
    verdict = "invalid" if name=="majorities" else want
    method = ("numerical" if name=="majorities" else
              "PZ" if name.startswith("chain-") else "derivation")
    sizes = {"chain-1":[4,16],"chain-4":[32,1024],"chain-8":[512,262144],
             "substitution-0":[16,1024],"abstain-0":[16,1024],"abstain-2":[256,262144]}
    expected = dict(verdict=verdict,method=method)
    if name in sizes:
        expected.update(spaces=sizes[name],bounded=want=="valid")
    require(encode(row)==encode(expected),("frozen reference",name,row))


def tour(answers):
    rows = [r for name,out in answers.items() if name.startswith("tour-") for r in out["rows"]]
    records = [(op,s,w) for op,s,w in rows if op!="refused"]
    require(len(records)==96 and len({op for op,_,_ in records})==52,"tour coverage")
    require(Counter(s for op,s,_ in rows if op=="refused")==dict(resource_limit=3,outside_fragment=4),
            "tour refusals")
    for _,_,wire in records:
        replay_trial.describe(wire)
    return "".join(w+"\n" for _,_,w in records).encode()


def request(j):
    op,n = j["op"],j["n"]
    ps,q = j["premises"],j["goal"]
    if op=="finite":
        ps,q = [["Plain",s] for s in ps],["Plain",q]
    tag = {"legacy":"Legacy_argument","carrier":"Counted_finite","general":"Counted_general"}
    args = [n] if op in ("relevance","finite","carrier") else [["Alpha"]] if op=="synthetic" else []
    return [tag.get(op,op.capitalize()),*args,dict(premises=ps,goal=q)]


def models(answer,open_case):
    tag,d = answer
    require(tag=="Compared" and d["negative"][0]=="Model","missing positive witness")
    require(d["positive"][0]==("Model" if open_case else "Closed"),"counterexample")
    yield d["base"],None
    yield d["negative"][1],True
    if open_case:
        yield d["positive"][1],False


def finite(j,d,converse):
    n = j["n"]
    named = j["op"]=="finite"
    slots = (n*n if named else 1)*2**(n*n+(0 if named else 2*n))
    require(d["size"]==n and d["count"]==slots,"finite interpretations")
    for witness,side in models(d["answer"],converse):
        m = witness["structure"]
        require(m["size"]==n and 0<=witness["rank"]<slots,"rank")
        if named:
            a,b = [dict((k,i) for (k,_),i in m["owners"])[s] for s in ("Ada","Ben")]
            edges = [pair for (verb,_),pair in m["tuples"] if verb=="Visits"]
            require([a,b] in edges and (side is None or ([b,a] in edges)==side),"visits")
        else:
            def has(c,i):
                return [[c,False],i] in m["members"]
            require(any(r==["R",2] and has("A",a) and has("B",b)
                        for r,(a,b) in m["tuples"]),"counted relation")
    if not converse:
        require(d["answer"][1]["positive"][1]==dict(exhausted=slots),"finite closure")


def general(n,d):
    for (tag,values),_ in models(d["answer"],False):
        require(tag=="Members" and any(k=="Members" and xs.count(["Edge",True])>=n
                                       for k,xs in values),"counted tree")
    # Zero or more children, saturated at n. A single success already
    # suffices for the goal. The parent uses the same attainable masks.
    masks = [[0],[0,3]] if n==1 else [[0],[0,2],[0,2,3]]
    require(d["answer"][1]["positive"][1]["layers"]==[masks,masks],"count layers")


def binary(d,anonymous):
    for m,side in models(d["answer"],anonymous):
        (owner,a), = m["owners"]
        require(owner==["Ada",True],"name")
        def has(c,i):
            return ["Class",[c,False],i] in m["facts"]
        def reads(i,k):
            return ["Edge",["Reads",i,k]] in m["facts"]
        people = range(m["size"])
        require(a in people and has("Reader",a) and
                all(any(has("Book",k) and reads(i,k) for k in people)
                    for i in people if has("Reader",i)),"anonymous witness")
        if anonymous and side is not None:
            require(reads(a,a)==side,"self edge")


def modal(outcome,worlds):
    if not worlds:
        require(outcome[0]=="Derived","modal transfer")
        return
    tag,m = outcome
    require(tag=="Countermodel" and m["worlds"]==2 and m["size"]==1,"two worlds")
    def holds(cls,w):
        return [cls,w,0] in m["members"]
    require(holds("S",0) and (not holds("M",0) or holds("P",0))
            and holds("M",0) and holds("M",1) and not holds("P",1),"modal counterexample")


def relevance(j,d):
    size = len(j["premises"])
    copies = size//3
    # One choice from each triple position in either direction.
    proofs = [d["validity"][1],*d["alternatives"]]
    total = 2*copies**3
    partial = total>j["n"]
    require(len(proofs)==min(total,j["n"]) and d["coverage"]==["Partial" if partial else "Complete"],
            "proof coverage")
    expected = [["Premise",i+1] for i in range(size)]+[["Conclusion"]]
    require([flag for flag,_ in d["usage"]]==expected,"occurrences")
    for flag,state in d["usage"]:
        uses = [i for i,p in enumerate(proofs,1) if flag in p["flags"]]
        require(state==(["Used_in",uses[0]] if uses else ["Unknown"]),"proof dependencies")
    for proof in proofs:
        require(all(x in expected for x in proof["flags"]),"proof flag")
        selected = sorted(j["premises"][x[1]-1] for x in proof["flags"] if x[0]=="Premise")
        path = ["-M+P","-S+M"] if j["n"]==1 else ["-S+M","-M+N","-N+P"]
        require(["Conclusion"] in proof["flags"] and selected==sorted(path),"relevance path")


def check(name,j,want,result):
    require(result["status"]==want,("unexpected outcome",name,result["status"]))
    op = j["op"]
    if op in ("tour","core"):
        require(set(result)==({"status","rows"} if op=="tour" else {"status"}),"assertions")
        return
    if want in ("resource_limit","outside_fragment"):
        require(set(result)=={"status","message","where","span","line","pos","end_pos"}
                and result["message"],"diagnostic")
        return
    wire = result["wire"]
    replay_trial.describe(wire)
    rec = json.loads(wire)
    require(encode(rec["request"])==encode(request(j)),"external request")
    tag,d = rec["evidence"]
    tags = dict(legacy="Argument_result",carrier="Counted_carrier",general="Counted_decision",
                finite="Finite_answer",binary="Binary_answer",modal="Modal_tableau",
                relevance="Relevance_report",synthetic="Synthetic_report")
    require(tag==tags[op] and result["operation"]==request(j)[0].lower().replace("_","-"),"operation")
    if op=="legacy":
        require(d["verdict"]==[want.capitalize()],"legacy")
        if name.startswith("chain-"):
            require(bool(d["certificate"][0]["cancellation"])==(len(j["premises"])<=8),"display")
        if name.startswith("substitution"):
            require(d["proof"][0]["lines"][-1]["text"]=="+(Lov+Human)+S","substitution")
        if want=="unknown":
            require(not d["proof"] and not d["certificate"],"incomplete")
    elif op in ("finite","carrier"):
        finite(j,d,name=="converse")
    elif op=="general":
        general(int(name.split("-")[-1]),d)
    elif op=="binary":
        binary(d,name=="anonymous")
    elif op=="modal":
        modal(d["outcome"],name=="modal-worlds")
    elif op=="relevance":
        relevance(j,d)
    elif op=="synthetic":
        if want=="derived":
            k = len(j["premises"])
            tag,p = d["outcome"]
            require(tag=="Derived" and [p["major"],p["minor"],p["substitution"]]==[k-2,k-1,[k]],
                    "synthetic flags")
        else:
            require(d["outcome"]==["Not_derived"],"synthetic miss")
    else:
        raise ValueError(op)
