"""Independent expectations for untrusted byte sequences and fresh engine text."""
import random
import json
import utf8_trial as trial
from utf8_trial import cases, run, require, encode


def sequences():
    for i in range(256):
        yield bytes([i])
    for text in (b"",bytes(range(256)),b"\xc0\x80",b"\xe0\x80\x80",b"\xed\xa0\x80",
                 b"\xf4\x90\x80\x80",b"\xf5\x80\x80\x80",b"\xf0\x9f\x92",
                 b"\xe2\x82",b"\xc2",b"a\xf0\x80\x80\x80\x00b",b"x"*4096+b"\xff",
                 "\x7f\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff".encode(),
                 "�\\xFF😀\r\né".encode()):
        yield text
    rng = random.Random(trial.SEED)
    for _ in range(128):
        yield rng.randbytes(rng.randint(2,512))
        yield "".join(rng.choices("☀a😀é�\t\r\n\"\\\x7f読",k=rng.randint(1,256))).encode()


def escaped(raw):
    # Python keeps individual undecodable bytes in the low surrogate range.
    text = raw.decode("utf-8","surrogateescape")
    return "".join(f"\\x{ord(c)-0xdc00:02X}" if 0xdc80<=ord(c)<=0xdcff else c for c in text)


def scalar_bytes():
    data,answers = [],[]
    for string in sequences():
        data.append(string.hex().encode()+b"\n")
        value = cases.wire(escaped(string)).replace(b"\x7f",b"\\u007f")
        # Keep duplicate keys in the wire, never via a Python dictionary.
        answers.append(b"{"+value+b":["+value+b",{"+value+b":"+value+b"}],"+value+b":null}\n")
    return b"".join(data),b"".join(answers)+b'"recovered"\n'


def example():
    rng = random.Random(trial.SEED)
    return "+A+B -- "+"".join(rng.choice('a😀é讀"\\\t�') for _ in range(4096))


def fresh():
    line = example()
    request = cases.wire(dict(cmd="compile",program=line))
    statement = dict(next(cases.statements()),source_line=line)
    schema = "logibra-runtime-0.1"
    valid = cases.wire(dict(ok=True,schema=schema,operation="compile",statements=[statement]))
    n = len(line)
    point = dict(codepoint_offset=n,line=1,column=n+1)
    error = {"class":"lexical","message":f"Source is not well-formed UTF-8 (at position {n})",
             "position":n,"end_position":n,"where":"line 1","span":dict(start=point,end=point),
             "source_line":line+"\\xFF"}
    bad = cases.wire(dict(ok=False,schema=schema,errors=[error]))
    return {"valid":(request+b"\n",valid+b"\n"),
            "malformed":(request[:-2]+b'\xff"}\n',bad+b"\n")}


def engine_cases(raw):
    result = fresh()
    for name in ("tiny","large"):
        result["engine-"+name] = cases.wire(cases.request("engine-"+name))+b"\n",raw[name]
    return result


def inspect_names(raw):
    lines = raw.split(b"\n")
    require(len(lines)==4 and lines[2]==cases.TINY_WIRE and not lines[3],"lost recovery")
    a,b = map(json.loads,lines[:2])
    require(a["ok"] is False and [e["class"] for e in a["errors"]]==["lexical"] and
            a["errors"][0]["source_line"]=='+A+"\\xFF"' and
            b["ok"] is True and b["statements"][0]["source"]=='+A+"�"', "replacement character")


def names():
    valid = cases.wire(dict(cmd="compile",program='+A+"�"'))
    return b"\n".join([valid.replace("�".encode(),b"\xff"),valid,cases.wire(cases.TINY),b""])


def controls(roots,client):
    data,want = scalar_bytes()
    requests = names()
    result = None
    for root in roots:
        require(run.invoke(root,[client],data)[0]==want,"scalar oracle")
        out = run.invoke(root,[run.ENGINE],requests)[0]
        inspect_names(out)
        if result is None:
            result = out
        require(out==result,"quoted name drift")
    return dict(cases=data.count(b"\n"),input=run.digest(data),answers=run.digest(want),
                names=result.decode(),fresh={k:dict(input=run.digest(x),output=run.digest(y),
                bytes=len(y)) for k,(x,y) in fresh().items()})
