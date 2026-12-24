"""Two fixed revisions of a synthetic payment approval. No runtime dependencies."""
from common import encode, require

FLAGS = ("Invoice", "Match", "Waiver", "Finance", "Director", "Hold", "Cleared", "Refuted")
CASES = {"dispute": 255 - 16, "exception": 255 - 16 - 2, "pending": 255 - 8 - 32}
SIGNS = ("Release", "Oppose")
STATES = ("neither", "supported-only", "opposed-only", "both")


def facts(mask):
    require(type(mask) is int and 0 <= mask < 256, "outside payment domain")
    return {name: bool(mask & (1 << i)) for i, name in enumerate(FLAGS)}


def rows(version):
    require(type(version) is int and version in (1, 2), "unsupported version")
    waiver = ["Invoice", "Waiver"] + (["Director"] if version == 2 else [])
    return [(["Invoice", "Match"], "Validated"), (waiver, "Validated"),
            (["Hold", "Refuted"], "Blocked"),
            (["Validated", "Finance", "Cleared"], "Release"), (["Blocked"], "Oppose")]


def evaluate(rules, observation):
    present = {name for name, yes in observation.items() if yes}
    fired = []
    for number, (body, result) in enumerate(rules, 1):
        if present.issuperset(body):
            present.add(result)
            fired.append(number)
    return fired


def receipt(version, mask, rules, observation):
    return dict(version=version, mask=mask, question="Release", fired=evaluate(rules, observation))


def request(version, mask):
    def term(name):
        return {"Refuted":"−Cleared", "Oppose":"−Release"}.get(name, "+" + name)

    def variable(name):
        return "±?x" + term(name)

    declarations = [*FLAGS[:-1], "Validated", "Blocked", "Release"]
    source = ["@term " + f for f in declarations] + ["±pay*+Payment"]
    source += ["±pay*" + term(f) for f, yes in facts(mask).items() if yes]
    rules = [dict(body=list(map(variable, body)), head=variable(head)) for body, head in rows(version)]
    return dict(task="routes", source="\n".join(source), rules=rules,
                conditions=[variable("Release")], columns=["?x"])


def document(version):
    """ZEN computes the second stage from the first table's actual output."""
    def table(key, fields, ids):
        def expr(f):
            return f"some(hits, #.result == '{f}')" if f in ("Validated", "Blocked") else f

        rules = []
        for i in ids:
            body, head = rows(version)[i-1]
            literal = f"'R{i}'"
            rules.append(dict(_id=f"R{i}", row=literal, result=f"'{head}'",
                              **{f:"true" if f in body else "" for f in fields}))
        content = dict(hitPolicy="collect", rules=rules,
                       inputs=[dict(id=f, field=expr(f)) for f in fields],
                       outputs=[dict(id=f, field=f) for f in ("row", "result")])
        if key == "screen":
            content.update(passThrough=True, outputPath="hits")
        return dict(id=key, name=key, type="decisionTableNode", content=content)

    nodes = [dict(id="in", name="input", type="inputNode"),
             table("screen", FLAGS, (1,2,3)),
             table("decision", ("Validated","Finance","Cleared","Blocked"), (4,5)),
             dict(id="out", name="output", type="outputNode")]
    edges = [dict(id=str(i), sourceId=a["id"], targetId=b["id"], type="edge")
             for i, (a,b) in enumerate(zip(nodes, nodes[1:]))]
    return dict(nodes=nodes, edges=edges)


def engine(version):
    import zen
    return zen.ZenEngine().create_decision(encode(document(version)))
