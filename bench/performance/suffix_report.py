"""Step 42.2. Check private recordings and regenerate pass and timing comparisons."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import suffix_trial as trial
import suffix_longer as longer
from suffix_trial import BUILDS, cases, h, prior, run
from common import require
import ground_report
import phase41_records as records
import report

STAMPS = {
    "selective":"logibra-sha256:67129ff0144078fa790f58fc243c2990e21ef5eec55eca5b8c1bfeea29fc09e1",
    "collide":"logibra-sha256:9257edc23655cae7b674f1e8bd2cb0c000f05f2f8f0e4233e0d1378373fbb2b1",
}
ARCHIVES = {
    "checks":("7d93af0988122e48a5b2bac1b41863abbda662b25e7274e8371d99bde404e9e8",
              "24484d6a1edd897df8eda960bd06b86b9c9ee07bbe7aac4e835e3353f72a48cf"),
    "costs":("5b07e48c6c5f668476737cf584290d6205d363287c1b57ba8253d0ec651719da",
             "eeb00ef1de9b79a820c0c5298bd043b3ca7d3c7b3643477d26677f464b8d9518"),
    "longer":("11f76de1c46c3f74378894b7aa0e6d7db2c16f9605d92ab942f6db241479ded0",
              "c69bd13d8dfcd5e978774d85521d422634cc349d4ad816f404d29a92016c7463"),
}
SWAP = "decbf0a76ee69c80b7cd4ff7452551ab1edde9fa7a4f2a195c3a900e8ee575db"


def header(meta,mode):
    report.check_environment(meta)
    report.check_load(meta)
    base = report.baseline()
    strict = dict(base[2]["controls"])
    del strict["profile_fingerprint"]
    private = {n:dict(compiler=s,fingerprint=run.identity.fingerprint(s),old_pin="different_build")
               for n,s in STAMPS.items()}
    require(meta["mode"]==mode and meta["sources"]==trial.sources() and meta["flags"]==run.FLAGS
            and all(isinstance(meta[k],str) and meta[k] for k in ("cpu","python"))
            and prior.same(meta["strict"],strict) and prior.same(meta["private"],private)
            and meta["weak"]=="fresh or compiled drift","experiment metadata")
    builds,clients = meta["builds"],meta["clients"]
    require(set(builds)==set(clients)==set(BUILDS),"wrong builds")
    # check_builds expects the third build to be instrumented.
    report.check_builds([builds[n] for n in ("original","reviewed","collide","selective")],
                        [run.BASE]+[trial.PARENT]*3,base[1]["builds"][0])
    owners = records.known().copy()
    prior.register(owners,prior.read(HERE/"history","first")[0])
    for name in BUILDS:
        paths = {h.CLIENT}
        if name!="collide":
            paths.add(trial.TIMER)
        if name in STAMPS:
            paths.update(f"_build/default/{s}/{s}.exe" for s in trial.SUITES)
        require(set(clients[name])==paths,"wrong client set")
        for path,digest in {**clients[name],**builds[name]["executables"]}.items():
            role = path,STAMPS.get(name,records.ORIGINAL)
            require(report.hex_id(digest) and owners.setdefault(digest,role)==role,"image reassignment")
    return {k:v for k,v in meta.items() if k not in ("load","mode")}


def model(event,case):
    domain,reads,_ = prior.history(event,case)
    steps,_ = cases.predict(event,case)
    fired = [[] for _ in reads]
    for _,_,reason in steps:
        if reason[0]=="applied":
            _,turn,rule,assignment,*_ = reason
            fired[(turn-1)*len(event["rules"])+rule-1].append(assignment)
    return event["rules"],domain,reads,fired


def predict(previous,current):
    # Reconstruct the rule's entire firing history from the fresh derivation.
    # Once histories differ we cannot match any later prefix for this rule.
    rules,domain,reads,fired = current
    if previous is None or previous[1]!=domain:
        return "M"*len(reads)
    old,_,prior_reads,prior_fired = previous
    eligible = [i<len(old) and rule==old[i] for i,rule in enumerate(rules)]
    hits = []
    for j,observed in enumerate(reads):
        rule = j%len(rules)
        if j>=len(prior_reads) or not eligible[rule]:
            hits.append("M")
        else:
            hits.append("H" if observed==prior_reads[j] else "M")
            eligible[rule] = fired[j]==prior_fired[j]
    return "".join(hits)


def changes(before,after):
    # Only the first invalidated pass per rule has an aligned read list
    # guaranteed by earlier hits. Count fields, including repeated keys.
    counts = Counter()
    for (key,old),(now,new) in zip(before,after,strict=True):
        require(key==now,"unaligned field")
        if old!=new:
            kind = "first" if old is None else "lost" if new is None else "replaced"
            counts[kind] += 1
    require(counts,"missing dependency change")
    return counts


def compare(row,saved,events,case):
    name = saved["name"]
    require(set(row)=={"name","requests","answers","hits"} and
            all(row[k]==saved[k] for k in ("name","requests","answers")) and
            row["requests"]==run.digest(h.messages(events)),"changed request or response")
    previous = {}
    for event,hits,old in zip(events,row["hits"],saved["traces"],strict=True):
        client = event["client"]
        current = model(event,case)
        before = previous.get(client)
        require(predict(before,current)==hits,("pass decisions",name,event["kind"]))
        previous[client] = current
        result = Counter(events=1,passes=len(hits),old=old.count("H"),hits=hits.count("H"),
                         recovered=0,empty=0,reads=0)
        for j,(status,hit,reads) in enumerate(zip(old[1:],hits,current[2],strict=True)):
            if status=="R":
                result.update(changes(before[2][j],reads))
            if status=="H":
                require(hit=="H","lost hit")
            elif hit=="H":
                require(status=="S","hit outside suffix")
                result["recovered"] += 1
                result["empty"] += int(not reads)
                result["reads"] += len(reads)
        yield event["kind"],result


def checks(rows,reference):
    suites = dict(test_session_history=["session histories: 3 passed, 0 failed"],
                  test_session_integrity=["Random edits: 719 accepted, 81 rejected",
                                          "session integrity: 7 passed, 0 failed"])
    require(prior.same(rows[0],dict(cancelled=list(BUILDS),recovered=True,
                                   suites={n:suites for n in STAMPS})),"cancellation or suite failure")
    require(prior.same(rows[1],dict(name="swap",requests=run.digest(h.messages(trial.swap())),
                                   answers=SWAP,hits=["MMMMMM","MHMH"])),"assignment swap")
    families,kinds,total = defaultdict(Counter),defaultdict(Counter),Counter()
    for row,saved,(name,events,case) in zip(rows[2:],reference,cases.histories(),strict=True):
        require(saved["name"]==name,"history order")
        for kind,counts in compare(row,saved,events,case):
            families[case.family if case else "approval"].update(counts)
            kinds[kind].update(counts)
            total.update(counts)
    return dict(total=total,families=families,kinds=kinds)


def cohort(batch,reference,histories):
    # Aggregate exact work/bytes and pass counts only for this timed subset.
    work = []
    totals = Counter()
    states = Counter()
    for name,i,j,_,_ in batch:
        saved = reference[name]
        before,after = (saved["observations"][k] for k in (i,j))
        work.append([before[1],after[1]])
        old,new = saved["traces"][j],histories[name]["hits"][j]
        states[after[0]] += 1
        totals.update(dict(passes=len(new),old=old.count("H"),hits=new.count("H"),
                           work=after[1],proof_bytes=after[4]))
    return dict(requests=run.digest(trial.inputs(batch)),work=work),dict(totals,states=states,edits=len(batch))


def memory(live,peak):
    require(prior.positive(live) and prior.positive(peak) and live<=128*peak<=128*768*1024,
            "process memory")


def measurement(row,expected):
    require(set(row)==set(expected)|{"metrics","live","peak"} and
            prior.same({k:row[k] for k in expected},expected),"wrong job, order or work")
    memory(row["live"],row["peak"])
    metrics = row["metrics"]
    require(set(metrics)=={"edit","repeat"},"missing stage")
    values = dict(live=row["live"],peak=row["peak"])
    for name,stage in metrics.items():
        require(set(stage)=={"allocated","cpu_ms","wall_ms","major_gc","minor_gc"} and
                all(type(stage[k]) is int and stage[k]>=0 for k in ("major_gc","minor_gc")),
                "stage or GC counts")
        for k in ("wall_ms","cpu_ms","allocated"):
            require(report.number(stage[k],True),"invalid measurement")
            values[name+"."+k] = stage[k]/len(row["work"])
    elapsed = records.duration(metrics.values(),row["batch"])
    require(elapsed<=12000,"child duration")
    return elapsed,values


def heaps(rows):
    digest = run.digest(b"".join(map(h.messages,cases.long_run())))
    results = defaultdict(list)
    schedule = [(i,n) for i in range(3) for n in BUILDS[1:3][::1 if i%2==0 else -1]]
    for (i,n),row in zip(schedule,rows,strict=True):
        require(prior.same(row,dict(repeat=i,build=n,requests=digest,heap=row["heap"])),"heap order")
        for step,(k,live,peak) in zip(range(0,1025,64),row["heap"],strict=True):
            require(type(k) is int and k==step,"heap checkpoint")
            memory(live,peak)
        words = [x[1] for x in row["heap"]]
        results[n].append(dict(start=words[0],end=words[-1],max=max(words),
                               peak=max(x[2] for x in row["heap"])))
    return results


def costs(rows,seconds,reference,histories,extended=False):
    inputs,stats = {},{}
    for case,batch in trial.batches().items():
        inputs[case],stats[case] = cohort(batch,reference,histories)
    schedule = list(longer.schedule() if extended else trial.schedule())
    require(len(rows)==len(schedule)+(0 if extended else 6),"incomplete cost comparison")
    samples = {}
    total = 0
    for row,spec in zip(rows[:len(schedule)],schedule,strict=True):
        case = spec["case"]
        elapsed,values = measurement(row,dict(spec,**inputs[case]))
        total += elapsed
        samples[case,spec["group"],spec["series"],spec["repeat"],spec["build"]] = values
    require(total<=seconds*1000,"record shorter than stages")
    def pairs(case,metric,group,builds):
        return [[[samples[case,group,s,i,b][metric] for b in builds]
                 for i in range(9)] for s in range(2)]
    comparisons = {}
    for case in stats:
        comparisons[case] = {m:ground_report.decision(pairs(case,m,"control",BUILDS[:2]),
                                                      pairs(case,m,"trial",BUILDS[1:3]))
                             for m in next(iter(samples.values()))}
    if extended:
        return comparisons
    return dict(cohorts=stats,metrics=comparisons,heap=heaps(rows[len(schedule):]))


def read(directory,mode):
    path = directory/(mode+".jsonl")
    rows,digest = records.read(path)
    require(report.number(rows[-1]["seconds"],True) and rows[-1]["seconds"]<900,"run duration")
    key,archive = ARCHIVES[mode]
    if path.resolve()==HERE/"suffix"/path.name or prior.key(rows[0])==key:
        require(digest==archive,"changed archived recording")
    return rows


def check_longer(primary,extra):
    base = header(primary,"costs")
    expected = dict(base,affinity=[max(base["affinity"])],extra=longer.extra())
    require(prior.same(header(extra,"longer"),expected),"different repeat builds or affinity")


def validate(directory):
    a,b = (read(directory,mode) for mode in ("checks","costs"))
    require(prior.same(header(a[0],"checks"),header(b[0],"costs")),"mixed runs")
    reference = trial.reference()
    branches = checks(a[1:-1],reference)
    saved = {r["name"]:r for r in reference}
    observed = {r["name"]:r for r in a[3:-1]}
    seconds = dict(checks=a[-1]["seconds"],costs=b[-1]["seconds"])
    timings = costs(b[1:-1],seconds["costs"],saved,observed)
    if directory.resolve()==HERE/"suffix" or (directory/"longer.jsonl").exists():
        c = read(directory,"longer")
        check_longer(b[0],c[0])
        seconds["longer"] = c[-1]["seconds"]
        timings["longer"] = costs(c[1:-1],seconds["longer"],saved,observed,extended=True)
    return dict(**branches,**timings,seconds=seconds)


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1])),indent=2,allow_nan=False))
