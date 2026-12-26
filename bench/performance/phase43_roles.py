"""Bind Phase 43 images to their known client path and compiler, across studies."""
from functools import cache
import importlib
import json
from pathlib import Path

import run
import phase41_records as earlier
from run import require

HERE = Path(__file__).resolve().parent
STUDIES = ("regions","lazy","states","profiles","ranks","cancel","pairs","transitions","flags","triples")
AUDIT = "e9cb66d35b80c5a02d78296c951959773ea6bf95a7e21ac9db935fa597c24027"
CLOCK = "_build/default/empty/main.exe"

# The measured sources include earlier offline readers. Permit a full
# historical set only for the exact revisions reviewed here. Never mix
# generations or substitute any solver, collector or protocol digest.
UPDATED = {
    "regions_report.py":"7b1badbc4c8652fe372538e7a75938ed09267398f460889df50f1b57f9023387",
    "lazy_report.py":"7f2fadeee0f6ed175bb4e8a3077069d724ccdef428751ec56d35d10cf61b17f1",
    "states_report.py":"55b99cd1196e2c82f6cedcbfe75cc43723b3f14b660ba9739db816e05cdb2ad7",
    "profiles_report.py":"dc0ac255196a529a093613222347da6d92edae418eb3898417056ddece55aff3",
    "ranks_report.py":"dbf7bc264cf4615d271e399a0b7a466b83aa173df4e281bf6d6b6818d7e13b30",
    "cancel_report.py":"1de3011122cfb1fab5032f2bf79b247418c26047995d96f496f624a6a6158096",
    "pairs_report.py":"a901e485ff7b01fc2df4d1d4379ff11a9afeffb503d2f048c589146ddc3c567b",
    "transitions_report.py":"dfefcb829021385e3e6765657252173c22394f4269573b956da71352dedce70a",
    "flags_report.py":"3a1d1e6c0a2554d2b58567ff07830d2bc06a7c55ec2ab96d5cb07771b688a160",
    "triples_report.py":"42b8a9641f11406c764e44535bd253bd74aa932302f8f1fbf20bf0d8576682e8",
}


def pinned(study,mode):
    reader = importlib.import_module(study+"_report")
    raw = (HERE/study/(mode+".jsonl")).read_bytes()
    require(run.digest(raw)==reader.ARCHIVES[mode][1],"changed image reference "+study)
    return json.loads(raw.split(b"\n",1)[0],object_pairs_hook=run.report.unique)


@cache
def original():
    return pinned("phase43","review")["sources"]


def sources(saved,current):
    if saved==current:
        return True
    keys = UPDATED.keys() & current.keys()
    return (all(current[k]==UPDATED[k] for k in keys) and
            saved==dict(current,**{k:original()[k] for k in keys}))


def register(owners,images,compiler=earlier.ORIGINAL):
    for path,image in images.items():
        role = path,compiler
        require(run.report.hex_id(image) and owners.setdefault(image,role)==role,"image role")


def collect(owners,study,meta):
    # These formats predate the cumulative comparison's path-to-hash map.
    # Register disjoint programs directly. An auxiliary map must never
    # be able to replace a program assignment before it is checked.
    trial = importlib.import_module(study+"_trial")
    for name,build in meta["builds"].items():
        compiler = meta["private"][name]["compiler"] if name in meta["private"] else earlier.ORIGINAL
        register(owners,build["executables"],compiler)
        register(owners,{trial.CLIENT:meta["clients"][name]},compiler)
        if study=="lazy" and name in meta["extra"]:
            register(owners,{trial.EXTRA:meta["extra"][name]},compiler)
        if study=="ranks" and name in meta["extra"]:
            register(owners,meta["extra"][name],compiler)
        if study in ("cancel","pairs","transitions","flags","triples"):
            path = trial.LIVE if name in trial.BUILDS[:3] else trial.EXTRA
            register(owners,{path:meta["tools"][name]},compiler)
        if study=="profiles":
            if name=="timed":
                register(owners,{trial.builds.CLOCK:meta["clock"]},compiler)
            if name in meta["tours"]:
                register(owners,{trial.builds.TOUR:meta["tours"][name]},compiler)
                if "live" in meta:
                    register(owners,{"_build/default/live/client.exe":meta["live"][name]},compiler)


@cache
def known():
    owners = earlier.known().copy()
    for study in STUDIES:
        collect(owners,study,pinned(study,"check"))
    clock = pinned("regions","clock")
    register(owners,{CLOCK:clock["client"]},clock["compiler"])
    collect(owners,"profiles",pinned("profiles","supplement"))
    for study,key in (("profiles","clients"),("phase43","tools")):
        meta = pinned(study,"review")
        for name,build in meta["builds"].items():
            register(owners,build["executables"])
            register(owners,meta[key][name])
    raw = (HERE/"phase43-audit/comparison.jsonl").read_bytes()
    require(run.digest(raw)==AUDIT,"changed audit recording")
    audit = json.loads(raw.split(b"\n",1)[0],object_pairs_hook=run.report.unique)
    for name,build in audit["builds"].items():
        stamp = audit["private"][name]["compiler"] if name in audit["private"] else earlier.ORIGINAL
        register(owners,build["executables"],stamp)
        register(owners,build["clients"],stamp)
    return owners
