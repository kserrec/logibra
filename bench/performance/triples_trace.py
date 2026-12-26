"""Compare complete ordered observers before reducing them to counts."""
import struct

from regions_trial import require,run

LIMIT = 8_000_000


def expand(raw,j,limit):
    """Expand only an affordable payment after rejection of slot one."""
    n = len(j["premises"])
    relational = "(G+" in j["goal"]
    width = n if relational else 1
    words = iter(v for v, in struct.iter_unpack(">i",raw))
    remaining = limit
    stream = bytearray()
    attempts = failed = skipped = groups = 0
    pairs = set()
    setup = replay = slot = last = None
    stopped = False

    def write(*values):
        stream.extend(struct.pack(">"+"i"*len(values),*values))

    for code in words:
        require(not stopped,"events after refusal")
        if code==-1:
            if setup is None:
                setup = limit-remaining
            slot = next(words),next(words),next(words)
            if replay is None:
                pair,rule = divmod(attempts,width)
                require(slot==(pair//n+1,pair%n+1,rule+1 if relational else 0)
                        and slot[0]<=n,"search order")
                attempts += 1
            write(code,*slot)
        elif code==-2:
            require(replay is None and slot and last and last>0,"unexpected rejection")
            failed += 1
            pairs.add(slot[:2])
            write(code)
        elif code==-3:
            require(replay is None,"replay count")
            replay = remaining
            write(code)
        elif code==-4:
            count,total,old = next(words),next(words),next(words)
            require(replay is None and slot and slot[2]==1 and prev==-2
                    and count==n-1>0 and total==count*last and old==remaining>=total,
                    "invalid grouped debit")
            groups += 1
            skipped += count
            for rule in range(2,n+1):
                write(-1,*slot[:2],rule,last,remaining,-2)
                remaining -= last
            slot = (*slot[:2],n)
            failed += count
            attempts += count
        else:
            old = next(words)
            require(code>0 and old==remaining,"balance before payment")
            write(code,old)
            last = code
            remaining = max(0,remaining-code)
            stopped = code>old
        prev = code
    work = limit-remaining
    return bytes(stream),dict(work=work,stopped=stopped,attempts=attempts,
        failed=failed,rejected_pairs=len(pairs),skipped=skipped,groups=groups,
        setup=work if setup is None else setup,replay=0 if replay is None else replay-remaining,
        last=slot,stream=run.digest(stream))


def compare(outputs,j,repeats,limit=LIMIT):
    def first(raw):
        n,r = divmod(len(raw),repeats)
        require(not r and raw==raw[:n]*repeats,"different verification stream")
        return raw[:n]
    a,b = map(first,outputs)
    original,before = expand(a,j,limit)
    expanded,after = expand(b,j,limit)
    require(original==a==expanded and before==dict(after,skipped=0,groups=0),"ordered charges or roles")
    return after


def cutoffs(j):
    # First pair is the same occurrence twice. All are Alpha ASCII
    # requests. The canonical minus is two bytes longer than ASCII.
    def weight(s):
        return 64+len(s.replace("-","−").encode())
    ps,q = j["premises"],j["goal"]
    setup = sum(128+16*len(s.encode()) for s in [*ps,q])
    cost = weight(ps[0])*2+weight(q)
    end = setup+len(ps)*cost
    return [setup+cost,setup+cost+1,end-1,end,end+1]


def boundaries(j,rows):
    n = len(j["premises"])
    for k,r in zip(cutoffs(j),rows,strict=True):
        fits = k>=cutoffs(j)[-2]
        require(r["stopped"] and r["work"]==k and r["groups"]==int(fits)
                and r["skipped"]==(n-1 if fits else 0)
                and r["attempts"]==(n+1 if fits else n if k==cutoffs(j)[2] else 2)
                and r["failed"]==r["attempts"]-1,"budget inside a pair")
