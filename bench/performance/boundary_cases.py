"""Deterministic inputs and independent checks on public and private outputs."""
import json
from pathlib import Path

import run
from boundary_builds import CLIENT
from common import encode, require

FILE = "boundary.tfl"
LINES = [f'+A+B -- row {n:03} 😀 é ' + '読"\\'*24 for n in range(1, 513)]
SOURCE = "\n".join(LINES)+"\n"
READERS = (Path(__file__).resolve().parents[2]/"examples/readers.tfl").read_text()
TINY = dict(cmd="parse", tfl="+A+B")
LARGE = dict(cmd="compile", program=SOURCE)
SEARCH = dict(cmd="signed-find", program=READERS, query="±?who+Reader")
TINY_WIRE = b'{"ok":true,"tfl":"+A+B","english":"some a is b"}'
CAP = 32*1024*1024


def wire(obj):
    return encode(obj).encode()


def request(name):
    if name.endswith("-large"):
        return LARGE
    if name.endswith("-tiny"):
        return TINY
    return SEARCH if name.endswith("search") else {}


def command(json_mode, repl=False):
    return [run.CLI, "repl" if repl else "check", *(["--json"] if json_mode else []), FILE]


def scalar_wire():
    # Python emits DEL literally. Yojson uses the six-byte escape.
    fields = [wire(v).replace(b"\x7f", b"\\u007f") for v in
              (None, True, False, -(2**62), 2**62-1, 10**27-1, -0., 1.25, "",
               'a\n\r\b\t\f\\"/😀読', "".join(map(chr, range(128))))]
    fields.append(b"{"+wire(r"\xFF")+b":"+wire([r"\xC0\x80", r"\xE2\x82", "é\\x80"])
                  + b',"k":{},"k":[]}')
    return b"\n".join([*fields, b"["+b",".join(fields)+b"]", b'"recovered"', b""])


def check_search(obj):
    answer = obj["answer"]
    rows = answer["rows"]
    require(obj["ok"] is True and answer["work"] == 39320 and
            answer["coverage"] == dict(status="complete", reason=None, unchecked=[]) and
            [(r["candidate"]["key"]["name"], r["evidence"]["verdict"]) for r in rows]
            == [("Ada", "yes"), ("Ben", "no"), ("Cal", "open")], "bindings")
    return dict(work=answer["work"], evidence_bytes=sum(len(wire(r["evidence"])) for r in rows))


def statements():
    offset = 0
    for line, source in enumerate(LINES, 1):
        yield dict(line=line, source="+A+B", source_line=source,
                   span=dict(start=dict(codepoint_offset=offset, line=line, column=1),
                             end=dict(codepoint_offset=offset+4, line=line, column=5)),
                   proposition=dict(tfl="+A+B", canonical="+A+B", english="some a is b"))
        offset += len(source)+1


def limits_input():
    tiny = wire(TINY)
    return b"\n".join([b"  ", b"{", tiny.ljust(2**20), tiny.ljust(2**20+1),
                       b"["*64+b"]"*64, b"["*65+b"]"*65, wire(dict(TINY, timeout_ms=0)),
                       wire(dict(TINY, timeout_ms=5000)), tiny])


def controls(roots):
    digests = {}

    def same(name, args, data=b"", code=0):
        runs = [run.invoke(root, args, data, code, stderr_expected=True) for root in roots]
        require(all(r == runs[0] for r in runs), ("process drift", name))
        out, err = runs[0]
        require(bool(err) == (name == "bad-human"), (name, err[:120]))
        digests[name] = dict(input=run.digest(data), size=len(out), stdout=run.digest(out),
                             stderr=run.digest(err), code=code)
        return out

    require(same("scalar", [CLIENT, "control"]) == scalar_wire(), "scalar encoding")
    item = b'"'+b'x'*65533+b'"'
    cap = same("cap", [CLIENT, "cap"])
    require(len(cap) == CAP+6 and cap == b"["+(item+b",")*511+b'"'+b'x'*65532+b'"' + b']\ntrue\n', "cap")
    del cap
    replies = same("limits", [run.ENGINE], limits_input()).splitlines()
    require(len(replies) == 8 and replies[1] == replies[-2] == replies[-1] == TINY_WIRE and
            [json.loads(v).get("class") for v in replies] ==
            [None, None, "resource_limit", None, "resource_limit", "usage", None, None]
            and json.loads(replies[0])["error"] == "line is not valid JSON"
            and json.loads(replies[3])["error"] == "request must be a JSON object", "framing")
    tiny, large, search = same("engine", [run.ENGINE],
                               b"".join(wire(v)+b"\n" for v in (TINY, LARGE, SEARCH))).splitlines()
    require(tiny == TINY_WIRE and large == wire(dict(ok=True, schema="logibra-runtime-0.1",
            operation="compile", statements=list(statements()))), "engine compile or parse")
    meta = check_search(json.loads(search))
    same("bad-human", [run.CLI, "check", "invalid.tfl"], code=2)
    bad = json.loads(same("bad-json", [run.CLI, "check", "--json", "invalid.tfl"], code=2))
    require(bad["ok"] is False and bad["errors"][0]["class"] == "lexical", "bad input")
    raw = dict(tiny=tiny+b"\n", large=large+b"\n", search=search+b"\n",
               help=same("help", [run.CLI, "--help"]))
    for mode in ("json", "human"):
        machine = mode == "json"
        checked = same("check-"+mode, command(machine))
        raw["check-"+mode] = checked
        session = same("repl-"+mode, command(machine, True), b"lines\nquit\n")
        if machine:
            ready, lines, bye = session.splitlines(keepends=True)
            for payload in (ready, checked):
                rows = json.loads(payload)["statements"]
                require(rows == [dict(s, column=1, source_path=FILE) for s in statements()], "source")
            require(json.loads(lines)["lines"] == LINES and json.loads(bye)["operation"] == "quit",
                    "REPL JSON")
        else:
            require(checked == b"boundary.tfl: OK (512 statements)\n", "human check")
            lines = "".join(f"{i}  {s}\n" for i, s in enumerate(LINES, 1)).encode()
            ready = b'Loaded boundary.tfl (512 statements).\nType "help" for commands.\n'
            bye = b"Goodbye.\n"
            require(session == ready+lines+bye, "human lines")
        raw.update({op+"-"+mode: v for op, v in zip(("ready", "lines", "bye"), (ready, lines, bye))})
    edited = same("edits", [run.CLI, "--timeout-ms", "5000", "repl", "--json", FILE],
                  b"lines\nadd +A\nlines\nadd +C+D\nlines\nquit\n").splitlines()
    require(len(edited) == 7 and edited[1] == edited[3] == raw["lines-json"][:-1]
            and json.loads(edited[2])["ok"] is False and json.loads(edited[4])["ok"] is True
            and json.loads(edited[5])["lines"] == LINES+["+C+D"], "edit recovery")
    return raw, dict(wires=digests, search=meta)


def files(root):
    (root/FILE).write_bytes(SOURCE.encode())
    (root/"invalid.tfl").write_bytes(b'+A+B\n--bad\xff\n')
