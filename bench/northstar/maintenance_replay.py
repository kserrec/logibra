"""Challenge archived evidence under a different policy with the old identifiers."""

from pathlib import Path
import resource
import sys

from check_external import inspect, replayer
from hybrid_cases import archive, artifact
from hybrid_check import original, requests
from review_native import Expected
from review_source import decode, encode, match


def challenge(job, revised, directory, exe):
    old = job["sources"][0]
    # Only change side zero's policy. Keep the trusted version and order names
    # so that merely comparing labels cannot detect the stale assignment.
    target = dict(job, sources=[dict(revised, version=old["version"]), job["sources"][1]])
    flags = job["domain"]["flags"]
    masks = (0, sum(1 << flags.index(key) for key in ("director_credit", "stock_reserved")))
    with replayer(exe) as replay:
        for stage in ("python", "logibra", "index", "replace", "extra"):
            header, records = archive(directory, old["version"], stage)
            indexed = stage in ("python", "index")
            review = original(target, 0, indexed)
            reqs = list(requests(review))
            for mask in masks:
                item = artifact(header, records[mask])
                req = reqs[mask]
                if stage == "extra":
                    status, _ = inspect(match, item["assignment"], review.assignment, "assignment")
                else:
                    status, _ = inspect(review.check, item, review.coordinate(req))
                result = dict(stage=stage, mask=mask, business=status,
                              old=item["claim"]["state"], new=review.states[mask])
                if not indexed:
                    proof = Expected(review)
                    query = proof.query(req)
                    result.update(translation=inspect(proof.verify, item, query, mask)[0],
                                  replay=replay(query, item["wire"], True))
                yield result


if __name__ == "__main__":
    job, revised = decode(sys.stdin.buffer.read())
    for result in challenge(job, revised, Path(sys.argv[1]), sys.argv[2]):
        print(encode(result), flush=True)
    print(encode(dict(status="complete", peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      native_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)))
