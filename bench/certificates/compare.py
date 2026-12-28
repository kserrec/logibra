"""Run the registered graph comparison. Print results before failing on discrepancies."""

from collections import Counter
from itertools import permutations, product
import json
import platform
import sys
from time import perf_counter_ns

import ordinary
from controls import controls

MODES = ("direct", "parent")
NAMES = "ABC"
PAIRS = [a + b for a in NAMES for b in NAMES]


def subset(items, mask):
    return [v for i, v in enumerate(items) if mask & (1 << i)]


def fixtures():
    for mask in range(512):
        for root in NAMES:
            q = dict(operation="reach", version=1, vertices=NAMES, entry=root,
                     rule="forward", question="all", edges=subset(PAIRS, mask))
            yield mask, q


def simple_paths(q):
    """Independent reference. Try all sequences of distinct vertices."""
    root = q["entry"]
    paths = {}
    for length in range(1, len(q["vertices"]) + 1):
        for path in permutations(q["vertices"], length):
            if path[0] == root and all(a + b in q["edges"] for a, b in zip(path, path[1:])):
                paths.setdefault(path[-1], []).append(path)
    return paths


def consistent(paths, answer, rows):
    """A path to each answer must match the entire supplied chain."""
    links = dict(zip(answer, rows))

    def matches(path):
        if tuple(links[path[0]]) != (None, 0):
            return False
        ranks = [links[x][1] for x in path]
        return (ranks == sorted(set(ranks)) and ranks[-1] < len(NAMES)
                and all(links[b][0] == a for a, b in zip(path, path[1:])))

    return all(any(matches(path) for path in paths[v]) for v in answer)


def assignments(root, answer):
    if root not in answer:
        yield [(v, 1) for v in answer]
        return
    choices = list(product(answer, (1, 2)))
    yield from product(*[[(None, 0)] if v == root else choices for v in answer])


def outcome(fn, *args):
    try:
        return fn(*args)
    except ordinary.Stop as error:
        return str(error)


def attempts(mode, q, answer, correct, paths):
    if mode == "direct":
        yield [q, answer], correct
    else:
        for rows in assignments(q["entry"], answer):
            yield [q, answer, rows], correct and consistent(paths, answer, rows)


def trial(mode):
    errors = []

    def expect(case, actual, expected):
        if actual != expected:
            errors.append(dict(case=case, actual=actual, expected=expected))

    sizes, built, checked = Counter(), Counter(), Counter()
    records, sets, roundtrips = Counter(), Counter(), Counter()
    for mask, q in fixtures():
        request = ordinary.encode(q)
        paths = simple_paths(q)
        truth = "".join(sorted(paths))
        key = [mask, q["entry"]]
        production, reception = ordinary.Work(), ordinary.Work()
        data = outcome(ordinary.build, request, mode, production)
        if isinstance(data, bytes):
            result = outcome(ordinary.check, request, data, mode, reception)
            sizes[len(data)] += 1
            if result == "accepted":
                decoded = json.loads(data)
                expect(key + ["producer"], decoded[1], truth)
                if mode == "parent" and decoded[1] == truth:
                    expect(key + ["producer paths"], consistent(paths, truth, decoded[2]), True)
        else:
            result = data
        expect(key + ["roundtrip"], result, "accepted")
        roundtrips[result] += 1
        built.update(production.counts)
        checked.update(reception.counts)

        for bits in range(8):
            answer = "".join(subset(NAMES, bits))
            correct = answer == truth
            passed = False
            for idx, (record, valid) in enumerate(attempts(mode, q, answer, correct, paths)):
                status = outcome(ordinary.check, request, ordinary.encode(record), mode, ordinary.Work())
                records[status] += 1
                expect(key + [bits, idx], status, "accepted" if valid else "rejected")
                passed |= status == "accepted"
            sets["accepted" if passed else "rejected"] += 1
            expect(key + [bits], passed, correct)

    expect("producer checks", sum(roundtrips.values()), 1536)
    expect("set decisions", dict(sets), {"accepted": 1536, "rejected": 10752})
    expect("attempts", sum(records.values()), 12288 if mode == "direct" else 75264)
    probes = controls(mode, expect)
    return dict(roundtrips=roundtrips, records=records, sets=sets, record_size_histogram=sizes,
                build=built, check=checked, controls=probes, discrepancies=errors)


def timed(requests, mode):
    start = perf_counter_ns()
    records = [ordinary.build(q, mode, ordinary.Work()) for q in requests]
    split = perf_counter_ns()
    states = [ordinary.check(q, data, mode, ordinary.Work()) for q, data in zip(requests, records)]
    end = perf_counter_ns()
    if states != ["accepted"] * len(requests):
        raise ValueError(states)
    return dict(mode=mode, build_ns=split - start, check_ns=end - split)


def timing():
    requests = [ordinary.encode(q) for _, q in fixtures()]
    for mode in MODES:
        timed(requests, mode)
    batches = []
    for i in range(6):
        for mode in MODES if i % 2 == 0 else reversed(MODES):
            batches.append(timed(requests, mode))
    return dict(python=sys.version, platform=platform.platform(), requests=len(requests),
                clock="perf_counter_ns", batches=batches)


if __name__ == "__main__":
    if sys.argv[1:] == ["--time"]:
        print(json.dumps(timing(), indent=2))
    elif len(sys.argv) == 1:
        result = {mode: trial(mode) for mode in MODES}
        print(json.dumps(result, indent=2, sort_keys=True))
        sys.exit(int(any(row["discrepancies"] for row in result.values())))
    else:
        sys.exit("usage: compare.py [--time]")
