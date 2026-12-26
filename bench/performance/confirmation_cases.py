"""Term Logibra 44.4. Reuse earlier models without reusing their fresh questions."""
from random import Random
from unittest.mock import patch

from confirmation_gates import HERE, PARENT, run, require
import phase43_audit as audit
import phase43_audit_report as assessed
import reintegration_new as recent
from phase43_audit import digest, encode, fresh
from integration_builds import history
from integration_cases import scale

SEEDS = {name:int(run.digest(("logibra-"+name+"-44"+PARENT).encode())[:16],16)
         for name in ("holdout","final")}
PROTOCOL = "confirmation-protocol.md"
PRIOR = HERE/"reintegration"


def earlier():
    values = iter(r["new"] for r in run.report.read(assessed.ARCHIVE) if "new" in r)
    for name,spec,record in audit.inputs():
        yield spec,next(values) if name=="new" else record
    require(next(values,None) is None,"extra questions")


def questions():
    seen = {digest(j) for (_,_,j,_),_ in earlier()}
    for group,seed in SEEDS.items():
        for family,i,j,want in fresh.jobs(seed):
            # Keep the propositions used in the proof. Rename only the
            # generated vocabulary or unused premise names.
            raw = encode(j)
            for prefix in {"credentials":["Fresh"],"pairs":["-J"],"triples":["-V"]}.get(family,[]):
                raw = raw.replace(prefix,prefix+group)
            request = history.decode(raw)
            require(digest(request) not in seen,"repeated profile request")
            seen.add(digest(request))
            yield group,(family,i,request,want)


def cells():
    for group,bounds in zip(SEEDS,((53,54,55),(63,65,66)),strict=True):
        rng = Random(SEEDS[group])
        for i in range(3):
            for kind in rng.sample(scale.SERIES,len(scale.SERIES)):
                n = rng.randrange(3,7)
                if kind=="bound":
                    n = bounds[i]
                j = scale.fixture(kind,n)
                if "source" in j:
                    j["source"] = f"-- 44.4 {group} {i} {kind} 🦉\n"+j["source"]
                elif kind=="width":
                    j = history.decode(encode(j).replace("+C",f"+Last{group}{i}C"))
                yield group,kind,n,j


def histories():
    for group,seed in SEEDS.items():
        for index in Random(seed).sample(range(4000000,5000000),8):
            for case in history.cases.model.seeded(index):
                yield group,case.name,history.cases.graph(case),case


def clients():
    yield from recent.clients()
    with patch.object(recent,"SEEDS",SEEDS):
        for spec in recent.clients():
            if spec[0]!="previous":
                yield ("confirmation-"+spec[0],*spec[1:])


def previous():
    native = run.report.read(PRIOR/"native.jsonl")[33:-1]
    events = [r for r in run.report.read(PRIOR/"histories.jsonl") if r.get("stage")=="history"]
    other = run.report.read(PRIOR/"fresh.jsonl")
    return native+other[7:67],events+other[67:-1],other[1:7]


def predictions():
    old,prior,_ = previous()
    def check(specs,existing):
        seen = set(existing)
        keys = []
        for *_,value in specs:
            key = run.digest(history.messages(value))
            require(key not in seen,"duplicate fixture")
            seen.add(key)
            keys.append(key)
        return digest(keys)
    return dict(questions=digest(list(questions())),
                cells=check(cells(),(row["request"] for row in old)),
                histories=check((s[:3] for s in histories()),(row["requests"] for row in prior)),
                clients=digest([run.digest(j) for _,_,j,_ in clients()]))
