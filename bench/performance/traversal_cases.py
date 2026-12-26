"""Fixed 44.1 workloads and external UTF-16 expectations."""
from common import require

URI = "file:///traversal.tfl"
TARGETS = ("ascii", "astral")
ERRORS = '--first\r\n  +"A😀é" + ?\r\n@term A*\r\n+A+(\r\n'
MESSY = "-- 😀\r\n  - A + B --😀"
CLEAN = "-- 😀\r\n−A+B --😀"


def point(line, character):
    return dict(line=line, character=character)


def span(line, a, b):
    return dict(start=point(line, a), end=point(line, b))


def fixtures():
    cases = {}

    def add(name, source, batch, action="hover", line=0, character=1):
        texts = source if isinstance(source, list) else [source]
        cases[name] = dict(texts=texts, action=action, line=line,
                           character=character, batch=batch)

    ascii_doc = "--" + "a"*49152 + "\n+A+B"
    astral = "@term A\r\n--" + "😀"*12288 + '\r\n+"😀"+A'
    add("tiny", "+A+B", 65536)
    add("unicode", '@term A\r\n+"😀"+A', 16384, "definition", 1, 6)
    for n in (1023, 1024, 1025):
        add(str(n), " "*(n-4) + "+A+B", 2048, character=n-3)
    add("ascii", ascii_doc, 48, line=1)
    add("astral", astral, 128, "definition", 2, 6)
    add("early", "+A+B\n--" + "z"*49152, 48)
    add("single", " "*65532 + "+A+B", 32, character=65533)
    add("statements", "+A+B\n"*512, 512, line=511)
    cap = ("--" + "x"*65533 + "\n")*15 + " "*65532 + "+A+B"
    add("cap", cap, 2, line=15, character=65533)
    add("compile", ascii_doc, 12, "compile")
    add("errors", ERRORS, 1024, "compile")
    add("invalid", "+A+B\n--", 32768, "invalid")  # append an invalid byte in OCaml
    add("over", cap+" ", 65536, "compile")
    add("format", MESSY, 1024, "format")
    add("stable", CLEAN, 1024, "format")
    add("complete", "@term Apple\n+A+Ap", 2048, "complete", 1, 5)
    add("edits", [ascii_doc, ERRORS, astral, "+A+B"], 8, "edit")
    return cases


def validate(name, case, answer):
    if name in ("unicode", "astral"):
        expected = dict(uri=URI, range=span(0, 6, 7))
    elif case["action"] == "hover":
        start = case["character"]-1
        require(answer["range"] == span(case["line"], start, start+4) and
                answer["contents"]["value"].startswith("+A+B\n"), name)
        return
    elif name in ("errors", "edits"):
        if name == "edits":
            require([bool(v["errors"]) for v in answer] == [False, True, False, False]
                    and answer[1]["hover"] is None and answer[3]["hover"]["range"] == span(0, 0, 4),
                    name)
            answer = answer[1]["errors"]
        expected = [span(1, 13, 14), span(2, 6, 8), span(3, 4, 4)]
        answer = [d["range"] for d in answer]
    elif name == "invalid":
        expected = ["lexical", 2, 3]
    elif name == "over":
        expected = ["resource_limit"]
        answer = [d["code"] for d in answer]
    elif name == "format":
        expected = [dict(range=dict(start=point(0, 0), end=point(1, 14)), newText=CLEAN)]
    elif name == "complete":
        require(any(item["label"] == "Apple" for item in answer), name)
        return
    else:
        require(name in ("stable", "compile"), name)
        expected = []
    require(answer == expected, (name, str(answer)[:200]))


def position_checks():
    """UTF-16 oracle independent of the OCaml decoding and indexing paths."""
    import re
    examples = ["", "\r\n\r\n", "😸\rX\nZ\r\n", "😀"*128, "a"*1024,
                ("é😀\t\r\nx\r😀\n"*173)]
    for n in (126, 127, 128, 129, 1022, 1023, 1024, 1025):
        examples.append("é"*n + '\r\n😀\r+"\u0308"+B\n')
    for text in examples:
        lines = re.split(r"(\r\n|\r|\n)", text)
        positions, queries, answers = [], [], []
        for row, content in enumerate(lines[::2]):
            start = len(positions)
            boundaries = {}
            col = 0
            for i, c in enumerate(content):
                positions.append(point(row, col))
                boundaries[col] = start+i
                col += len(c.encode("utf-16-le"))//2
            boundaries[col] = start+len(content)
            sep = lines[2*row+1] if 2*row+1 < len(lines) else ""
            positions.extend([point(row, col)] * max(1, len(sep)))
            for c in (-1, *range(col+1), col+17):
                queries.append(point(row, c))
                answers.append(boundaries.get(min(c, col)))
        queries.extend([point(-1, 1), point(row+1, 0)])
        answers.extend([None, None])
        positions.append(positions[-1])
        require(len(positions) == len(text)+2, "oracle length")
        yield dict(text=text, cursors=queries), [positions, answers]


def transcript():
    """Version changes, stale data, invalid edits and recovery on one connection."""
    from common import encode
    frames, expected = [], []

    def send(method, params, response=None, request=False):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if request:
            msg["id"] = len(frames)+1
            expected.append(("result", msg["id"], response))
        elif response is not None:
            expected.append(("publish", *response))
        payload = encode(msg).encode()
        frames.append(f"Content-Length: {len(payload)}\r\n\r\n".encode()+payload)

    send("initialize", dict(capabilities={}), "init", True)
    send("initialized", {})
    doc = dict(uri=URI)
    send("textDocument/didOpen",
         dict(textDocument=dict(doc, version=1, languageId="tfl", text=ERRORS)), (1, "errors"))
    for version, n in enumerate((1016, 1017, 1018, 1151, 16383), 2):
        source = " "*n + '+"😀"+A\r\n@term A'
        send("textDocument/didChange", dict(textDocument=dict(doc, version=version),
                                            contentChanges=[dict(text=source)]), (version, "ok"))
        send("textDocument/didChange", dict(textDocument=dict(doc, version=version-1),
                                            contentChanges=[dict(text=ERRORS)]))
        for delta in range(-1, 10):
            for op in ("hover", "definition"):
                if op == "definition":
                    location = span(1, 6, 7) if delta == 6 else None
                else:
                    location = span(0, n, n+7) if 0 <= delta < 7 and delta != 3 else None
                send("textDocument/"+op, dict(textDocument=doc, position=point(0, n+delta)),
                     location, True)
    for version, text, outcome in ((7, ERRORS, "errors"), (8, MESSY, "format"), (9, CLEAN, "stable")):
        send("textDocument/didChange", dict(textDocument=dict(doc, version=version),
                                            contentChanges=[dict(text=text)]), (version, outcome))
        send("textDocument/formatting", dict(textDocument=doc, options={}), outcome, True)
    send("shutdown", {}, None, True)
    send("exit", {})
    return b"".join(frames), expected


def check_frames(raw, expected):
    import json
    for kind, key, wanted in expected:
        header, data = raw.split(b"\r\n\r\n", 1)
        require(header.startswith(b"Content-Length: "), "header")
        n = int(header.split(b": ")[1])
        obj, raw = json.loads(data[:n]), data[n:]
        if kind == "publish":
            params = obj["params"]
            require(obj["method"] == "textDocument/publishDiagnostics" and
                    params["uri"] == URI and params["version"] == key, key)
            errors = params["diagnostics"]
            if wanted == "errors":
                validate("errors", {"action": "compile"}, errors)
            else:
                require(not errors, (key, errors))
            continue
        require(obj["id"] == key and "error" not in obj, key)
        result = obj["result"]
        if wanted == "init":
            require(result["capabilities"]["positionEncoding"] == "utf-16", key)
        elif wanted in ("format", "stable"):
            validate(wanted, {"action": "format"}, result)
        elif wanted is None or wanted == "errors":
            require(result is None, (key, result))
        else:
            require(result["range"] == wanted, (key, result))
    require(not raw, "unexpected output")
