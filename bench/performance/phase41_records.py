"""Checks common to the six Term Logibra Phase 41 recording formats."""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path

import report
from common import require

HERE = Path(__file__).resolve().parent

# The later experiments recorded the source of the earlier readers.
# Accept exactly the original set or exactly the current set. Keep
# every measured input and every collector pinned in both cases.
HISTORICAL = {
    "signed_report.py":"7951430288db9e512558a052a8a6880632ed2aa73a80f0ff27f380af98911e37",
    "replay_report.py":"79b1381758644f3bc8f726fdb51eda36d6bbc83eebfbd81068cf548cc06761a8",
    "checker_report.py":"359f41f4a62b24258b0277209df7db64f561010482fbc1ce4207083e4edb4fa2",
}


def same_sources(saved,current):
    original = {k:HISTORICAL.get(k,v) for k,v in current.items()}
    return saved==original or saved==current


def duration(stages,batch=1):
    # A single-threaded child runs all batches sequentially. Both
    # clocks provide lower bounds on its total process lifetime.
    return batch*sum(max(stage["wall_ms"],stage["cpu_ms"]) for stage in stages)


def check_duration(row):
    elapsed = duration(row["stages"].values(),row.get("batch",1))
    require(elapsed<=row["process_ms"],"process shorter than sequential stages")


# Each distinct set of native clients. Multi-file studies use the same
# builds for all their series. The rule recording adds three observers.
REFERENCES = {
    "signed":"ed3ed5b13c8a6cd20160aa619ce44bea38e581ddb5d44dc42872bdacb38da8aa",
    "shared":"0e9bc46f2958640bc73ae3532902c2df99d9d0bb7529fdec091839b021be60b5",
    "shared-blocks":"ae6605a8e7f953d4bece497efb86ba1ee32ae417fe935967d39437c231db6b32",
    "base/blocks":"75980cdc4fb6b840e2bd3b44b0eb7cab586643d9cae9bf4071670cc58fc53076",
    "replay":"8b0a621635fba679e2e015310904a7e1ab4b5e19d87abb2ec7227ad1318bc826",
    "checker/controls":"696b195c5ef9e50011e33f0f39bc94f603018edd4cea0bbae19501efab4a894b",
    "codec/rules":"255eb25eddb7700c607d8c390f5340a320dd6e1a320dfe929ce3543fbafcd401",
}
ORIGINAL = "logibra-sha256:3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec"


def register(owners,meta,study):
    client = {"signed":"catalog","replay":"replay"}.get(study)
    for name,item in meta["builds"].items():
        if study not in ("signed","shared","replay"):
            stamp = item["compiler"]
        elif name in ("original","reviewed"):
            stamp = ORIGINAL
        else:
            private = meta["private"]
            stamp = (private if client=="catalog" else private[name])["compiler"]
        images = dict(item["executables"])
        if client:
            images[f"_build/default/{client}/client.exe"] = meta["clients"][name]
        if study=="codec" and "observers" in meta:
            images["_build/default/observer/rule_probe.exe"] = meta["observers"][name]
        for path,digest in images.items():
            owner = path,stamp
            require(report.hex_id(digest) and owners.setdefault(digest,owner)==owner,
                    "executable reassignment between roles or different compilers")


@cache
def known():
    owners = {}
    for name,digest in REFERENCES.items():
        raw = (HERE/(name+".jsonl")).read_bytes()
        require(sha256(raw).hexdigest()==digest,"changed executable reference "+name)
        meta = json.loads(raw.split(b"\n",1)[0],object_pairs_hook=report.unique)
        register(owners,meta,name.split("/")[0].split("-")[0])
    return owners


def executables(meta,study):
    # A fresh path can produce a new digest. We can rule out inconsistent
    # assignments, never authenticate a previously unseen executable.
    register(known().copy(),meta,study)


def read(path):
    # capacity.record only creates a sidecar after the last sample.
    # Diagnose a stopped experiment before looking for that sidecar.
    require(path.is_file(),"missing recording "+path.name)
    raw = path.read_bytes()
    try:
        rows = [json.loads(line,object_pairs_hook=report.unique) for line in raw.splitlines()]
    except (json.JSONDecodeError,UnicodeDecodeError) as error:
        raise ValueError("incomplete or malformed recording "+path.name) from error
    require(len(rows)>2 and type(rows[-1]) is dict,"incomplete recording "+path.name)
    final = rows[-1]
    reason = "timeout" if final.get("timeout") is True else "missing or unsuccessful completion"
    require(final.get("completed") is True,"incomplete recording "+path.name+" ("+reason+")")
    report.check_load(final)
    report.check_observations(rows[:-1])
    digest = sha256(raw).hexdigest()
    sidecar = path.with_suffix(".sha256")
    require(sidecar.is_file() and sidecar.read_bytes()==(digest+"\n").encode(),
            "changed recording checksum "+path.name)
    return rows,digest
