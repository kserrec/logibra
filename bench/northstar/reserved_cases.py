"""Order and identity of reserved assignments. No labels or measured implementations."""

from hashlib import sha256

from challenge_cases import assignment, seed
from zen_graph import decode, encode


DESIGN = "e60a170a69b18cfd1c7351f52417f16cf6a0578b"
SPLITS = ("heldout", "confirmation")
SEARCH = ("examples", "property", "python", "logibra", "z3")
REVIEW = {"python": "python", "logibra": "logibra", "zen-python": "index",
          "zen-logibra": "replace", "zen-both": "extra"}
PINS = {"zen-engine": "2.1.8", "hypothesis": "6.178.0", "sortedcontainers": "2.4.0",
        "z3-solver": "5.5.0.0"}
SECOND = 10**9
LIMIT = 768 * 1024**2


def digest(raw):
    return sha256(raw).hexdigest()


def lines(file):
    with file.open("rb") as stream:
        yield from map(decode, stream)


def job_for(pair, revision):
    job = dict(assignment(pair), task=pair.task)
    if pair.task == "discovery":
        job["seed"] = seed(revision, pair.split, pair.task, pair.family, pair.index, "property")
    return job


def order(job):
    rank = int(job["domain"]["id"][3:], 16)
    if job["task"] == "discovery":
        i = rank % len(SEARCH)
        return SEARCH[i:] + SEARCH[:i]
    direct = ("python", "logibra") if rank & 1 else ("logibra", "python")
    branches = ("index", "extra", "replace") if rank & 2 else ("replace", "index", "extra")
    return (*direct, "zen", *branches)


def requires(stage):
    return {"index": ("zen",), "replace": ("zen",), "extra": ("zen", "index")}.get(stage, ())


def stages(job, done):
    # Use raw stage durations exactly once, including work on the old version.
    for stage in order(job):
        for side in (0, 1):
            prior = [done[k, i] for k in requires(stage) for i in (0, 1)]
            if side:
                prior.append(done[stage, 0])
            yield stage, side, prior


def filename(job):
    ext = "jsonl" if job["method"] in ("z3", "logibra") else "json"
    return f'discovery-{job["method"]}-{job["domain"]["id"]}.{ext}'


def file_record(path):
    raw = path.read_bytes()
    return dict(file=path.name, size=len(raw), sha256=digest(raw))


def save(file, obj):
    with file.open("x") as stream:
        print(encode(obj), file=stream)
