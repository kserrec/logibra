"""Step 42.1 additional correctness check registered after inspecting duplicates.

Replay the parent client once, requiring the same input and exact output hashes
as the first full pass. Check each serialized Written link against the original
source line in order, even when two lines have identical text. A swap of two
identically spelled, differently located occurrences must fail. Use the same
process limits and 900 s cap. No timings enter the primary measurements.
"""
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import history_cases as cases
import history_trial as trial
import run
from common import encode,require


def written(source,steps):
    def point(offset,line,column):
        return dict(codepoint_offset=offset,line=line,column=column)
    facts = []
    for n,text,start,end in cases.locations(source):
        if text.startswith("±"):
            facts.append(dict(id=n,text=text,span=dict(start_pos=point(*start),end_pos=point(*end))))
    actual = [[s["id"],s["reason"]] for s in steps if s["reason"][0]=="Written"]
    expected = [[i,["Written",fact]] for i,fact in enumerate(facts,1)]
    require(encode(actual)==encode(expected),"different written occurrence")
    return len(facts)


def verify(root,path):
    from capacity import record
    import history_report
    rows = history_report.read(HERE/"history","first")
    def series(emit):
        emit(dict(parent=trial.PARENT,client=run.digest((root/trial.CLIENT).read_bytes()),
                  verifier=run.digest(Path(__file__).read_bytes()),archive=history_report.FROZEN))
        for saved,(name,events,case) in zip(rows[2:-1],cases.histories(),strict=True):
            data = trial.messages(events)
            require(saved["name"]==name and saved["requests"]==run.digest(data),"history")
            output,_ = run.invoke(root,[trial.CLIENT,"check"],data)
            require(run.digest(output)==saved["answers"],"changed response "+name)
            total = 0
            for e,line in zip(events,output.splitlines(),strict=True):
                proof = trial.decode(trial.decode(line)["wire"])
                steps = proof["evidence"][1]["evidence"]["steps"]
                total += written(e["source"],steps)
            emit(dict(name=name,events=len(events),links=total))
    record(path,series)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as scratch:
        parent = Path(scratch)/"reviewed"
        run.prepare(parent,trial.PARENT)
        trial.link(parent)
        verify(parent,Path(sys.argv[1]))
