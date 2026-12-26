"""Step 44.4a. Test private join admission without rewriting earlier experiments."""
from itertools import product
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bindings
import delta
import ground
import joins
import rule_model as model
import rule_oracle as oracle
import run
from common import encode, require

REV = "308e0cf7336bdf5fa41575626d7826ac4c6bb301"
PROTOCOL = "reliability-protocol.md"
VARIANTS = ("release","slots","indexed","delta")
GUARDED = ("indexed-fallback","delta-fallback")
# The usual observer demands complete agreement between traversal and
# proof. Capture the answer first so a failed proof cannot hide a miss.
ASK = r"""
let () =
  let j = J.from_string (read_line ()) in
  let answer =
    try describe (solve (request j) (compile (member "source" j |> to_string)))
    with Failure s -> ["failure",`String s] in
  print_endline (J.to_string (`Assoc answer))
"""


def cases():
    x,y,z = model.X,model.Y,model.Z
    for n,sign,loop,shared,shape in product((3,4,5),"+-",(True,False),(False,True),
                                             ("separate","joined","swapped")):
        first,second = sign+"Direct",sign+"Spare"
        facts = [(first,"u0","u0" if loop else "u1"),(second,"u0" if shared else "u1","u2")]
        body = [(first,x,y if shape=="joined" else x),(second,y,z)]
        if shape=="swapped":
            body.reverse()
        name = f"{shape}-{n}{sign}{int(loop)}{int(shared)}"
        yield model.Case(shape,name,[f"u{i}" for i in range(n)],facts,[(body,(sign+"Reach",x,z))])


def source(side):
    if side in GUARDED:
        original = source(side.removesuffix("-fallback"))
        # Only the disposable copy changes. Exit sends this entire rule
        # to the ordinary traversal before any indexed price is computed.
        return bindings.replace(original,
            b"let _,_,first = edge p in\n      let a,b,",
            b"let u,v,first = edge p in\n      if u=v then raise Exit;\n      let a,b,")
    return {"release":lambda:run.committed(REV,ground.SUPPORT),
            "slots":lambda:bindings.prototype(True),"indexed":joins.prototype,
            "delta":delta.prototype}[side]()


def build(root,data):
    root.mkdir()
    run.build.unpack_source(root,REV)
    lock = run.build.check_versions(root)
    require(lock==run.report.baseline()[1]["builds"][0]["locked"],"switch")
    (root/ground.SUPPORT).write_bytes(data)
    src = (HERE/"probe.ml").read_text()
    split = src.index("let () =\n  if Sys.argv")
    client = root/"ask"
    client.mkdir()
    (client/"ask.ml").write_text(src[:split]+ASK)
    (client/"dune").write_text("(executable (name ask) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"ask/ask.exe"],cwd=root,check=True,timeout=600)
    return dict(support=run.digest(data),observer=oracle.link(root),
                ask=run.digest((root/"_build/default/ask/ask.exe").read_bytes()))


def expected(case):
    prediction = model.predict(case)
    return [[" ".join(row[0]),row[-1]] for row in prediction["groups"]]


def inspect(root,reference,case):
    request = case.request()
    data = (encode(dict(task="routes",**request))+"\n").encode()
    raw,_ = run.invoke(root,["_build/default/ask/ask.exe"],data)
    answer = json.loads(raw,object_pairs_hook=run.report.unique)
    if answer.get("rows")!=expected(case):
        return dict(answer=answer)
    row, = oracle.invoke(root,"solve",[request])
    oracle.compare(case,row,model.predict(case))
    require(row["work"]==answer["work"] and len(row["steps"])==answer["steps"],"observer")
    wire = row["wire"]
    require(oracle.invoke(reference,"cross",[dict(request,wire=wire)])==[True],"cross replay")
    return dict(answer=answer,proof=run.digest(wire.encode()),bytes=len(wire.encode()))


def collect(base,variants,filename):
    with (base/filename).open("x") as out:
        for side,data in variants.items():
            root = base/side
            print("building",side,flush=True)
            meta = build(root,data)
            for case in cases():
                row = inspect(root,base/"release",case)
                print(encode(dict(side=side,case=case.name,request=run.digest(encode(case.request()).encode()),
                                  **row)),file=out,flush=True)
            print(encode(dict(completed=side,build=meta)),file=out,flush=True)


if __name__=="__main__":
    base = Path(sys.argv[1]).resolve()
    collect(base,{s:source(s) for s in VARIANTS},"joins.jsonl")
    collect(base,{s:source(s) for s in GUARDED},"fallback.jsonl")
