"""Grade frozen search results against complete, separately executed grids."""

from collections import Counter
from itertools import product

from check_external import replayer
from check_python import check
from check_symbolic import check_rows
from check_zen import require, same
from grade_symbolic import answer, check_attempt, events
from hybrid_check import original, requests
from logibra_records import read
from reserved_cases import SECOND, digest, file_record, filename, order
from review_native import Expected
from review_source import Rejected, Unsupported
from symbolic_cases import QUESTIONS
from zen_graph import decode, encode


def grid(job, family, answers):
    d = job["domain"]
    result = {}
    for cell, (day, cents) in zip(answers, product(d["days"], d["prices"]), strict=True):
        same([cell["day"], cell["cents"]], [day, cents], "cell order")
        violations = int(cell["violations"], 16)
        states = [tuple(int(cell[v][k], 16) for k in ("support", "opposition"))
                  for v in ("old", "new")]
        for mask in range(64):
            both = [answer(bits, mask) for bits in states]
            changes = events(family, d, day, cents, mask, *both, bool(violations >> mask & 1))
            result[day, cents, mask] = both, changes
    same(len(result), 576, "discovery population")
    return result


def attempt(job, row, path):
    raw = encode(job).encode()
    for field, value in dict(task="discovery", method=job["method"], id=job["domain"]["id"],
                             source_bytes=len(raw), assignment=digest(raw)).items():
        same(row[field], value, field)
    if row["status"] == "unattempted":
        require(row["children"] == 0 and "total_ns" not in row and not path.exists(), "unattempted")
        return
    wall = row["total_ns"]
    duration = [row[k] for k in ("producer_ns", "check_ns") if k in row]
    require(type(wall) is int and 0 < wall and sum(duration) <= wall
            and all(type(t) is int and t > 0 for t in duration), "elapsed times")
    if row["status"] == "complete":
        same(row["children"], 4 if job["method"] == "logibra" else 2, "child count")
        require(wall <= 12 * SECOND and len(duration) == 2, "deadline or missing worker")
    elif row["status"] == "timeout":
        require(wall >= 12 * SECOND and row["stopped"] in ("producer", "check"), "early timeout")
    if path.exists():
        same(row["record"], file_record(path), "retained bytes")
        if "file" in row:
            same([row["file"], row["evidence_bytes"]], [path.name, path.stat().st_size], "artifact")
    else:
        require(row["status"] != "complete" and "record" not in row, "missing output")


def native(job, path, row, replay):
    """Check every sealed proof against the source, including any unreplayed suffix.

    Each cell is a complete six-report truth table. Rebuild its eligible
    bodies with the external reader, keeping the discovery request binding.
    Only source-confirmed orders incur an extra offline OCaml replay.
    """
    d = job["domain"]
    stream = read(path)
    output = next(stream)
    maps = output.pop("maps")
    same(output["assignment"], digest(encode(job).encode()), "native assignment")
    records, witnesses = [], {}
    timed = row.get("replay_cpu_us", [])
    require(all(type(n) is int and n >= 0 for n in timed) and len(timed) <= 1152, "timed replays")
    if row["status"] == "complete":
        same([len(timed), sum(timed)], [1152, row["check"]["totals"]["replay_cpu_us"]], "replay coverage")
    totals = Counter()
    for day, cents in product(d["days"], d["prices"]):
        domain = dict(d, days=[day], prices=[cents], contract="complete_review")
        sides = [original(dict(job, task="review", domain=domain), i, False) for i in range(2)]
        for side in sides:
            side.assignment = output["assignment"]
        expected = list(map(Expected, sides))
        same(maps, [proof.mapping for proof in expected], "native source locations")
        for mask, pair in enumerate(zip(*map(requests, sides), strict=True)):
            index = len(records)
            point = [pair[0]["order"], day, cents, mask]
            items = []
            for i, req in enumerate(pair):
                entry = next(stream)
                same([entry["point"], entry["index"], entry["side"]], [point, index, i], "proof order")
                wire = entry["wire"]
                same(len(wire), entry["size"], "proof size")
                work = entry["work"]
                require(type(work) is int and 0 < work <= 8_000_000, "native work")
                query = expected[i].query(req)
                expected[i].verify(dict(mapping=maps[i], wire=wire), query, mask)
                items.append(entry["claim"])
                totals.update(calls=1, work=work, wire_bytes=len(wire))
            records.append(dict(point=point, outcomes=items))
    end = next(stream)["summary"]
    same(end.pop("edits"), [], "unexpected review edits")
    require(next(stream, None) is None, "trailing proof")
    output.update(end, records=records)
    # The archive dictionary is streamed twice to avoid retaining every expanded wire.
    wanted = set(output["first"].values())
    if wanted:
        with replayer(replay) as call:
            for entry in read(path):
                if entry.get("index") not in wanted:
                    continue
                wire = entry["wire"].decode()
                # Expected.verify already matched this request to the
                # reconstruction from the original order above.
                response = call(decode(wire)["request"][1], wire, False)["expected"]
                same(response, dict(status="accepted", work=entry["work"]), "witness replay")
                witnesses[entry["index"], entry["side"]] = True
        same(len(witnesses), 2 * len(wanted), "witness replay count")
    totals.update(timed_replays=len(timed), offline_witness_replays=len(witnesses))
    return output, totals


def enumerate_claims(job, output, cells, matches, draws):
    check(job, output, draws)
    first = {}
    for index, record in enumerate(output["records"]):
        name, day, cents, mask = record["point"]
        expected, changes = cells[day, cents, mask]
        for side, item in enumerate(record["outcomes"]):
            same([item["state"], item["reasons"]], expected[side], "independent signs and reasons")
            same(item["rows"], matches[output["versions"][side], name], "original ZEN rows")
        for event in changes - {"changed", *QUESTIONS[4:8]}:
            first.setdefault(event, index)
    same(output["first"], first, "events")
    return first


def score(truth, decision, status, *, valid=True):
    complete = status == "complete"
    claimed = decision == "violation"
    detected = claimed and truth and valid
    absence = complete and decision == "preserved_on_grid"
    return Counter(violating=int(truth), compliant=int(not truth), detected=int(detected),
        partial_detections=int(detected and not complete), misses=int(truth and not detected),
        false_alarms=int(claimed and not truth), false_preservation=int(absence and truth),
        preserved=int(absence and not truth and valid),
        inconclusive=int(not claimed and not (absence and valid)),
        inconclusive_compliant=int(not truth and not claimed and not (absence and valid)),
        correct=int(detected or (absence and not truth and valid)),
        correct_complete=int(complete and valid and ((claimed and truth) or (absence and not truth))),
        incorrect=int(not valid or (claimed and not truth) or (absence and truth)))


def solver(job, path, row, cells, matches):
    raw = path.read_bytes().split(b"\n")[:-1]
    if not raw:
        require(row["status"] != "complete", "empty solver record")
        return None, [], {}, Counter()
    header, *rows = map(decode, raw)
    if rows and "name" not in rows[-1] and row["status"] != "complete":
        rows.pop()
    _, rows, confirmed = check_rows(job, header, rows, partial=row["status"] != "complete")
    if row["status"] in ("complete", "unknown", "solver_timeout"):
        check_attempt(row, rows)
    all_events = set().union(*(events for _, events in cells.values()))
    points = {}
    for result in rows:
        name = result["name"]
        if result["status"] == "sat":
            point = result["point"]
            require(name in cells[tuple(point[1:])][1], "invalid event model")
            points[name] = point[1:]
            for order in result["fresh"]:
                for side, item in enumerate(order["versions"]):
                    version = job["sources"][side]["version"]
                    same(item["rows"], matches[version, order["point"][0]], "model ZEN rows")
        elif result["status"] == "unsat" and name != "violation":
            require(name not in all_events, "false negative auxiliary query")
    breached = []
    for point, signs in confirmed.items():
        both, events_here = cells[tuple(point[1:])]
        same(signs, [s[0] for s in both], "model signs")
        if "violation" in events_here and (job["domain"]["contract"] != "same_states_and_reasons"
                                           or "changed" in events_here):
            breached.append(list(point[1:]))
    decision = "violation" if breached else None
    if not breached and rows and rows[0]["status"] == "unsat" and row["status"] == "complete":
        decision = "preserved_on_grid"
    return decision, [list(p[1:]) for p in confirmed], points, Counter(queries=len(rows), models=len(points))


def adjudicate(assignment, path, row, cells, matches, draws, replay):
    """Only complete confirmations can survive an interrupted search."""
    status, method = row["status"], assignment["method"]
    counters = Counter()
    if method == "z3":
        return solver(assignment, path, row, cells, matches)
    if method == "logibra":
        with path.open("rb") as stream:
            complete = any(line.startswith(b'{"summary":') and line.endswith(b"\n") for line in stream)
        if not complete:
            require(status != "complete", "missing native summary")
            with path.open("rb") as stream:
                counters["partial_calls"] = sum(b'"archive":' in line and line.endswith(b"\n")
                                                for line in stream)
            return None, [], {}, counters
        output, counters = native(assignment, path, row, replay)
    elif status == "complete" or row.get("stopped") == "check":
        output = decode(path.read_bytes())
    else:
        return None, [], {}, counters
    first = enumerate_claims(assignment, output, cells, matches, draws)
    records = output["records"]
    points = {k: records[i]["point"][1:] for k, i in first.items()}
    confirmed = [records[r["index"]]["point"][1:] for r in output["replays"]]
    counters["orders_checked"] = len(records)
    if method == "logibra" and "violation" in first:
        counters["breach_replayed_in_time"] = int(2*(first["violation"]+1) <= counters["timed_replays"])
    return output["decision"], confirmed, points, counters


def search(job, directory, attempts, reference, draws, replay):
    if reference:
        result, answers, matches = reference
        truth = result["label"] == "violation"
        cells = grid(job, result["family"], answers)
    methods = {}
    for method in order(job):
        assignment = dict(job, method=method)
        row = next(attempts)
        status = row["status"]
        path = directory / filename(assignment)
        attempt(assignment, row, path)
        counters = Counter(elapsed_ns=row.get("total_ns", 0), source_bytes=row["source_bytes"],
                           evidence_bytes=row.get("record", {}).get("size", 0),
                           children=row["children"], proposed=0, valid=0, invalid_witnesses=0)
        item = methods[method] = dict(status=status, counts=counters)
        if not reference:
            continue
        decision, points, confirmed = None, {}, []
        if path.exists() and status not in ("unsupported", "missing_tool", "invalid_input", "unattempted"):
            try:
                decision, confirmed, points, totals = adjudicate(
                    assignment, path, row, cells, matches, draws, replay)
                counters.update(totals)
            except (ValueError, Rejected, Unsupported, KeyError, IndexError, StopIteration) as exc:
                # A failed record cannot certify preservation or earn detection
                # credit. Preserve the reason and flag the pair for manual recount.
                item["disagreement"] = f"{type(exc).__name__} {exc}"
                counters.update(score(truth, None, status, valid=False))
                counters["unverified_records"] += 1
                continue
        counters.update(score(truth, decision, status))
        counters.update(proposed=len(confirmed), valid=len(confirmed))
        item.update(producer=decision, witnesses=confirmed, events=points)
    return methods
