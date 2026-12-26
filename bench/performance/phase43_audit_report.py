"""Verify the Step 43.11a comparison, including fresh reruns, offline."""
from collections import Counter
import importlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import phase43_audit as audit
import phase43_roles as roles
from phase43_audit import review,trial,run,require,encode,digest
from phase43_report import same,report

ARCHIVE = HERE/"phase43-audit/comparison.jsonl"
NEW = "d70472b28a772d33461c4eafb1bf824f43e29ea5eb69b27867d3f747822a93e0"


def header(meta):
    strict,changes = audit.references()
    report.check_load(meta)
    report.check_environment(meta)
    require(same(meta["strict"],strict) and same(meta["private"],changes)
            and meta["sources"]==audit.sources() and meta["flags"]==run.FLAGS
            and set(meta["builds"])==set(audit.NAMES)
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python")),"comparison metadata")
    owners = roles.known().copy()
    reference = report.baseline()[1]["builds"][0]
    for name,record in meta["builds"].items():
        image = dict(record)
        clients = image.pop("clients")
        require(set(clients)==set(audit.CLIENTS),"comparison clients")
        if name in changes:
            revision = importlib.import_module(name+"_builds").PARENT
            stamp = changes[name]["compiler"]
        else:
            revision = run.BASE if name=="original" else audit.PARENT
            stamp = roles.earlier.ORIGINAL
        # Every image in this comparison was built without profiling.
        report.check_builds([image],[revision],reference)
        roles.register(owners,image["executables"],stamp)
        roles.register(owners,clients,stamp)


def compare(rows):
    it = iter(rows)
    expected = []
    new = []
    requests = set()
    counts = {group:Counter() for group in audit.SETS}
    sizes = Counter()
    for group,spec,prior in audit.inputs():
        family,i,j,want = spec
        if prior is None:
            item = next(it,None)
            require(type(item) is dict and set(item)=={"new"},"missing new result")
            prior = item["new"]
            new.append(prior)
        result = prior["result"]
        require(encode(prior)==encode(dict(family=family,i=i,request=j,want=want,result=result))
                and result["status"]==want,"wrong request or result")
        audit.fresh.verify(spec,result)
        requests.add(digest(trial.decode(result["wire"])["request"]))
        counts[group][want] += 1
        sizes[group] += len(result["wire"].encode())
        answer = (encode(dict(result=result))+"\n").encode()
        key = dict(group=group,family=family,i=i,input=digest(j),response=run.digest(answer))
        expected.append(key)
        require(same(next(it,None),dict(key,repeat=0)),"first pass")
    require(len(requests)==len(expected)==216 and digest(new)==NEW,"coverage or new answer bytes")
    times = []
    for repeat in range(3):
        if repeat:
            for key in expected:
                require(same(next(it,None),dict(key,repeat=repeat)),"different repeat")
        end = next(it,None)
        require(type(end) is dict and set(end)=={"repeat","seconds"} and type(end["repeat"]) is int
                and end["repeat"]==repeat and report.number(end["seconds"],True) and end["seconds"]<900,
                "pass duration or coverage")
        times.append(end["seconds"])
    require(next(it,None) is None,"extra comparison")
    return dict(builds=list(audit.NAMES),distinct_requests=len(requests),outcomes=counts,
                evidence_bytes=sizes,seconds=times,answers=digest(expected))


def validate(path):
    raw = path.read_bytes()
    checksum = run.digest(raw)
    require(path.with_suffix(".sha256").read_bytes()==(checksum+"\n").encode(),"checksum")
    rows = [trial.decode(line) for line in raw.splitlines()]
    require(len(rows)>=3 and set(rows[-1])=={"completed","load"} and rows[-1]["completed"] is True,
            "incomplete comparison")
    archived = trial.decode(ARCHIVE.read_bytes().split(b"\n",1)[0])
    if path.resolve()==ARCHIVE or same(rows[0],archived):
        require(checksum==roles.AUDIT,"edited recording")
    report.check_load(dict(load=rows[-1]["load"]))
    report.check_observations(rows[:-1])
    header(rows[0])
    return compare(rows[1:-1])


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1]) if len(sys.argv)>1 else ARCHIVE),indent=2))
