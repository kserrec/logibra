"""Offline Step 41.6 reader. Check provenance and observations before pairing."""
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checker_report as prior
import codec_rules
import codec_trial as trial
import ground_report
from replay_report import fingerprint, integer
import report
import run
from shared_report import exact
from signed_report import distribution
from common import require

ARCHIVES = {
    "blocks":("02f75346aa3cf7d87514ed5a9c2e153b47ebda30d6546d29310f42ce968e5e81",
              "82b8442d554a43d9041add2d9b3473df30c49d14aee81f93c6abe08bbf8a2f24"),
    "grid":("8063a649cfe5282a9c901c2e5942682ee1aec8ac62f2cf6f721c9e0569cad655",
            "319ac15fec558734384aa2c90d44b35ebf176173ad75b9587199feb5ad57d343"),
    "rules":("cb30021e0402890e210918902cb2a933522c8f7944cb6d99d0f830b6bcd8e2ba",
             "255eb25eddb7700c607d8c390f5340a320dd6e1a320dfe929ce3543fbafcd401"),
    "controls":("761ceafeb0019ebb6e9f2cd3849881f2ef7e8cc16dd73f68c550568401e8358f",
                "7fefad6f6d779defb0ec4e8161b6028300d6fc3c60bbec60e945d4703b35a0de"),
}
FACTS = "e03d27996fb29d7b777b4213090ccfc5d22cc9e8a3808fb61334bc9ae63607e4"
RULES = "c36abd75ded1822f424ce8b80a2928edad66c9b1b4967e12a8dd7837df917ee4"
DIRECT = "308a77a45d5c91937cf72b5b63ca5f936d3bb0cc27987f216e7b87c8652a1a62"
METRICS = ("replay.allocated","replay.wall_ms","replay.cpu_ms","live_words","peak_kib")


def read(directory,mode):
    path = directory/(mode+".jsonl")
    require(path.is_file(),"missing recording "+mode)
    rows = report.read(path)
    prior.completion(rows)
    report.check_observations(rows[:-1])
    digest = run.digest(path.read_bytes())
    checksum = path.with_suffix(".sha256")
    require(checksum.is_file() and checksum.read_text()==digest+"\n","recording checksum")
    first,saved = ARCHIVES[mode]
    if path.resolve()==HERE/"codec"/path.name or fingerprint(rows[0])==first:
        require(digest==saved,"changed archive")
    return rows


def header(meta,mode,known):
    report.check_load(meta)
    report.check_environment(meta)
    sources = trial.sources()
    # An archived rule observer must never be reused as another
    # executable, even in a new trial without a rule series.
    known = dict(known,observers=read(HERE/"codec","rules")[0]["observers"])
    if mode=="rules":
        sources.update(codec_rules.sources())
        require(set(meta["observers"])==set(trial.BUILDS) and
                all(map(report.hex_id,meta["observers"].values())),"rule observers")
    else:
        require("observers" not in meta,"unexpected observers")
    require(meta["mode"]==mode and meta["sources"]==sources and meta["flags"]==run.FLAGS
            and exact(meta["strict"],known["strict"]) and set(meta["builds"])==set(trial.BUILDS)
            and all(type(meta[k]) is str and meta[k] for k in ("cpu","python")),"series identity")
    owners = {}
    for group in (known,meta):
        for name,build in group["builds"].items():
            stamp = "logibra-sha256:"+(DIRECT if name=="directly" else prior.ORIGINAL)
            change = None if name!="directly" else dict(
                compiler=stamp,fingerprint=run.identity.fingerprint(stamp),old_pin="different_build")
            require(build["compiler"]==stamp and build["difference"]==change and
                    build["commit"]==(run.BASE if name=="original" else trial.PARENT) and
                    build["instrumented"] is False and
                    all(build[k]==known["builds"][name][k] for k in ("locked","interfaces","codec")),
                    "compiler, lock, interface, codec or project drift")
            images = dict(build["executables"])
            require(set(images)=={run.PROBE,run.ENGINE,run.CLI,trial.CLIENT,trial.prior.CLIENT},
                    "image set")
            if "observers" in group:
                images[codec_rules.oracle.PROBE] = group["observers"][name]
            for path,digest in images.items():
                require(report.hex_id(digest) and owners.setdefault(digest,(path,stamp))==(path,stamp),
                        "executable reassignment")
    return {k:v for k,v in meta.items() if k not in ("sources","mode","observers","load")}


def controls(rows):
    require(fingerprint(rows[1:-1])==FACTS,"changed controls, allocation or holdout")
    return {r["case"]:r for r in rows[2:-1]}


def sample(meta,fact,row,spec):
    expected = dict(spec,case=fact["case"],outcome=fact["outcome"],wire_sha256=fact["wire_sha256"],
                    batch=16 if fact["case"] in ("v1","aliases") else 1,
                    probe=meta["builds"][spec["build"]]["executables"][trial.CLIENT])
    require(set(row)==set(expected)|{"process_ms","peak_kib","live_words","delta_bytes","stages"} and
            exact({k:row[k] for k in expected},expected),"sample order, probe, outcome or wire")
    require(set(row["stages"])=={"replay"} and integer(row["live_words"],1) and
            integer(row["peak_kib"],1) and type(row["delta_bytes"]) is int and
            row["delta_bytes"]%8==0 and row["delta_bytes"]<=8*row["live_words"],"memory metrics")
    stage = row["stages"]["replay"]
    require(set(stage)=={"wall_ms","cpu_ms","allocated","minor_gc","major_gc"} and
            all(integer(stage[k]) for k in ("minor_gc","major_gc")),"collection counts")
    values = dict(report.measures(row))
    before = 8*row["live_words"]-row["delta_bytes"]
    require(all(report.number(x,True) for x in values.values()) and
            stage["wall_ms"]*row["batch"]<=row["process_ms"]<=12000 and
            stage["cpu_ms"]*row["batch"]<=12000 and
            0<before<=row["peak_kib"]*1024 and
            row["live_words"]*8<=row["peak_kib"]*1024<=768*1024**2,"invalid measurement")
    values.update(delta_bytes=row["delta_bytes"],temporary=stage["allocated"]-row["delta_bytes"])
    require(values["temporary"]>=0,"retained more than allocated")
    return values


def timing(rows,mode,facts):
    cases = {}
    offset = 1
    elapsed = 0
    for case in ((trial.TARGET,) if mode=="blocks" else trial.SECONDARY):
        steps = list(trial.schedule(case))
        observations = rows[offset:offset+len(steps)]
        offset += len(steps)
        require(offset<len(rows),"missing sample")
        groups = {k:[] for k in trial.BUILDS}
        for spec,row in zip(steps,observations,strict=True):
            data = sample(rows[0],facts[case],row,spec)
            elapsed += data["process_ms"]
            groups[row["build"]].append(data)
        result = {n:{m:distribution(row[m] for row in group) for m in group[0]}
                  for n,group in groups.items() if group}
        if mode=="blocks":
            def compare(metric):
                return ground_report.decision(*(ground_report.pairs(observations,kind,metric)
                                                for kind in ("control","prototype")))
            result["metrics"] = {m:compare(m) for m in METRICS}
        else:
            ratios = {m:median(b[m]/a[m] for a,b in zip(groups["original"],groups["directly"],strict=True))
                      for m in METRICS}
            result.update(ratios=ratios,alerts=[m for m,x in ratios.items() if x>1.05])
        cases[case] = result
    require(offset==len(rows)-1 and elapsed<=rows[-1]["seconds"]*1000,"series length or duration")
    return cases


def rules(rows):
    deterministic = []
    for row in rows[1:-1]:
        values = row["observations"]
        require(integer(row["count"],1) and len(values)==2 and
                all(len(pair)==2 for pair in values),"missing rule comparison")
        unit = 1 if row["count"]%2 else 0.5
        for pair in values:
            for obs in pair:
                require(set(obs)=={"wall_ms","cpu_ms","allocated","live_words","peak_kib"} and
                        all(report.number(x,True) for x in obs.values()) and
                        integer(obs["peak_kib"],1) and obs["peak_kib"]<=768*1024 and
                        1<=obs["live_words"]<=128*obs["peak_kib"] and obs["live_words"]%unit==0 and
                        max(obs["wall_ms"],obs["cpu_ms"])<=12000,"rule observer metrics")
        deterministic.append({k:v for k,v in row.items() if k!="observations"})
    require(fingerprint(deterministic)==RULES,"changed model, charges or records")
    return sum(row["count"] for row in deterministic)


def validate(directory,*,cumulative=False):
    # A trial-only run can omit the separate rule study. Require it
    # on the committed archive and in the phase review command.
    raw = (HERE/"codec/controls.jsonl").read_bytes()
    require(run.digest(raw)==ARCHIVES["controls"][1],"changed executable reference")
    known = json.loads(raw.split(b"\n",1)[0])
    saved = read(directory,"controls")
    meta = header(saved[0],"controls",known)
    facts = controls(saved)
    result = dict(strict_v1=False,change=meta["builds"]["directly"]["difference"],
                  seed=trial.SEED,allocation=facts[trial.TARGET]["allocation"])
    full = cumulative or directory.resolve()==HERE/"codec" or (directory/"rules.jsonl").exists()
    for mode in (("rules","blocks","grid") if full else ("blocks","grid")):
        rows = read(directory,mode)
        require(exact(header(rows[0],mode,known),meta),"mixed builds")
        result[mode] = rules(rows) if mode=="rules" else timing(rows,mode,facts)
    return result


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1]),cumulative=True),indent=2,allow_nan=False))
