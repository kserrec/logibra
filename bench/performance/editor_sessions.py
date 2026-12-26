"""Drive the unmodified server and a separate live-heap observer on the same frames."""
from pathlib import Path
import json
import random
import subprocess
import sys
from time import monotonic

sys.path.insert(0,str(Path(__file__).resolve().parent))
import editor_recheck as study
from editor_recheck import SIDES, builds, cases, encode, original, require, run
from bindings import replace

CYCLES = 32
WATCH = "_build/default/lspheap/observed.exe"
POINTS = ("opened","replaced","invalidated","errors","repaired","closed","reopened","closed_again")


def frame(obj):
    raw = encode(obj).encode()
    return f"Content-Length: {len(raw)}\r\n\r\n".encode()+raw


def transcript():
    frames, replies, marks = [], [], []
    def send(method, params, expected=None, request=False):
        msg = dict(jsonrpc="2.0",method=method,params=params)
        if request:
            msg["id"] = len(frames)+1
            replies.append(("result",msg["id"],expected))
        elif expected is not None:
            replies.append(("diagnostics",*expected))
        frames.append(frame(msg))

    doc = dict(uri=cases.URI)
    def update(op,version,text,checkpoint,outcome="ok",partial=False):
        if op == "didOpen":
            params = dict(textDocument=dict(doc,version=version,languageId="tfl",text=text))
        elif op == "didClose":
            params = dict(textDocument=doc)
        else:
            change = dict(text=text)
            if partial:
                change["range"] = cases.span(0,0,1)
            params = dict(textDocument=dict(doc,version=version),contentChanges=[change])
        send("textDocument/"+op,params,(version,outcome) if checkpoint else None)
        if checkpoint:
            marks.append((len(frames),checkpoint))

    def inspect(op,row,col,wanted):
        send("textDocument/"+op,dict(textDocument=doc,position=cases.point(row,col)),wanted,True)

    send("initialize",dict(capabilities={}),"init",True)
    send("initialized",{})
    rng = random.Random(study.SEED)
    small = study.fixtures()["fresh-small"]["texts"][0]
    for i in range(CYCLES):
        first,second = ("A","B") if i%2==0 else ("B","A")
        comment = "--"+study.mixed(rng,4096)+"\r\n"
        a = f'@term {first}\r\n'+comment+f'+"😀"+{first}'
        b = comment+f'+"😀"+{second}\r\n@term {second}'
        update("didOpen",1,a,"opened")
        inspect("definition",2,6,("definition",cases.span(0,6,7)))
        inspect("hover",2,6,("hover",cases.span(2,0,7)))
        inspect("hover",2,3,None)
        update("didChange",2,b,"replaced")
        update("didChange",1,cases.ERRORS,None)
        inspect("definition",1,6,("definition",cases.span(2,6,7)))
        update("didChange",3,small,"invalidated","sync",True)
        inspect("hover",1,6,None)
        update("didChange",4,cases.ERRORS,"errors","errors")
        inspect("hover",1,6,None)
        update("didChange",5,small,"repaired")
        inspect("hover",1,1,("hover",cases.span(1,0,4)))
        update("didClose",None,None,"closed")
        inspect("hover",1,1,None)
        update("didOpen",1,b,"reopened")
        inspect("definition",1,6,("definition",cases.span(2,6,7)))
        inspect("hover",2,0,("hover",cases.span(2,0,7)))
        update("didClose",None,None,"closed_again")
    send("shutdown",{},None,True)
    send("exit",{})
    require([p for _,p in marks] == list(POINTS)*CYCLES,"checkpoint order")
    return b"".join(frames),replies,marks


def validate(raw,replies):
    start = 0
    for kind,key,wanted in replies:
        end = raw.index(b"\r\n\r\n",start)
        prefix = b"Content-Length: "
        size = int(raw[start+len(prefix):end])
        require(raw[start:end] == prefix+str(size).encode() and size>0,"byte count")
        payload = raw[end+4:end+4+size]
        require(len(payload)==size,"short message")
        obj = json.loads(payload,object_pairs_hook=run.report.unique)
        require(obj["jsonrpc"]=="2.0" and "error" not in obj,"protocol error")
        start = end+4+size
        if kind=="diagnostics":
            params = obj["params"]
            require(obj["method"]=="textDocument/publishDiagnostics" and "id" not in obj and
                    params["uri"]==cases.URI and params.get("version")==key and
                    ("version" in params)==(key is not None),"publication")
            errors = params["diagnostics"]
            if wanted=="errors":
                cases.validate("errors",{"action":"compile"},errors)
            elif wanted=="sync":
                require([d["code"] for d in errors]==["sync"] and
                        errors[0]["range"]==cases.span(0,0,0),"synchronization")
            else:
                require(wanted=="ok" and errors==[], "unexpected errors")
        else:
            require(type(obj["id"]) is int and obj["id"]==key,"reply order")
            result = obj["result"]
            if wanted is None:
                require(result is None,("stale answer",key))
            elif wanted=="init":
                require(result["capabilities"]["positionEncoding"]=="utf-16", "encoding")
            else:
                op,span = wanted
                require(result["range"]==span,("location",key,result["range"],span))
                if op=="definition":
                    require(result["uri"]==cases.URI,"declaration")
                else:
                    require(result["contents"]["kind"]=="plaintext","hover")
    require(start==len(raw),"extra frame")


def link(root,marks):
    # Take a sample at the next loop entry, after the parsed message
    # and its response have gone out of scope. Do not change the editor.
    folder = root/"lspheap"
    folder.mkdir()
    (folder/"dune").write_text(
        "(executable (name observed) (libraries tfl tfl_format tfl_cli_support yojson))\n")
    (folder/"editor.ml").write_bytes((root/"bin/editor.ml").read_bytes())
    pattern = " | ".join(str(i) for i,_ in marks)
    observer = f"""let dispatched = ref 0 in
    while true do
      (match !dispatched with
       | {pattern} ->
           Gc.full_major ();
           Printf.eprintf "%d %d\\n%!" !dispatched (Gc.stat ()).live_words
       | _ -> ());
      incr dispatched;"""
    source = replace((root/"bin/tfl_lsp.ml").read_text(),"while true do",observer)
    (folder/"observed.ml").write_text(source)
    subprocess.run(["dune","build",*run.FLAGS,"lspheap/observed.exe"],cwd=root,check=True,
                   timeout=600)
    return run.digest((root/WATCH).read_bytes())


def collect(work,raw,emit):
    images,_ = study.inspect(work,raw)
    inputs,expected,marks = transcript()
    visitors = {side:link(work/side,marks) for side in SIDES}
    wire = run.invoke(work/"fixed",[builds.LSP],inputs)[0]
    validate(wire,expected)
    emit(dict(request=run.digest(inputs),bytes=len(wire),outputs=len(expected),
              wire=run.digest(wire),responses=wire.decode(),observers=visitors))
    emit(study.bind())
    for key in original.schedule(["server"],0):
        side = key[-1]
        root = work/side
        start = monotonic()
        output,usage = run.invoke(root,["/usr/bin/time","-f","%M %U %S",builds.LSP],
                                  inputs,stderr_expected=True)
        elapsed = (monotonic()-start)*1000
        require(wire==output,("real server bytes",key))
        peak,user,system = usage.split()
        observed,measurements = run.invoke(root,[WATCH],inputs,stderr_expected=True)
        require(wire==observed,("observer bytes",key))
        live = []
        for line,(i,_) in zip(measurements.splitlines(),marks,strict=True):
            seq,words = map(int,line.split())
            require(seq==i and words>0,"live sample")
            live.append(words)
        emit(dict(key=key,server=images[side][builds.LSP],observer=visitors[side],
                  wire=run.digest(output),observed=run.digest(observed),live=live,
                  wall_ms=elapsed,user_s=float(user),system_s=float(system),peak_kib=int(peak)))
    study.inspect(work,raw)
    for side in SIDES:
        require(visitors[side]==run.digest((work/side/WATCH).read_bytes()),"changed observer")


if __name__=="__main__":
    base = Path(sys.argv[1])
    raw = base/"raw"
    study.record(raw/"sessions.jsonl","sessions",lambda emit:collect(base/"work",raw,emit))
