"""Physical sizes and edit counts. No inference about authoring time."""
import ast
from difflib import SequenceMatcher
from pathlib import Path
import sys
from common import HERE, save


def count(text):
    return dict(bytes=len(text.encode()), lines=sum(bool(s.strip()) for s in text.splitlines()))


def read(path):
    return (HERE / path).read_text(encoding="utf-8")


def functions(path, names):
    src = read(path)
    parts = {fn.name: ast.get_source_segment(src,fn) for fn in ast.parse(src).body
             if isinstance(fn, ast.FunctionDef)}
    return "\n".join(parts[name] for name in names.split())


def edits(before, after):
    add = drop = 0
    for op,i,j,k,l in SequenceMatcher(None,before.splitlines(),after.splitlines()).get_opcodes():
        if op != "equal":
            add += l-k
            drop += j-i
    return dict(added=add, removed=drop)


def main(out):
    paths = ["fixtures.py","rules.py","native.ml","policy.py","trust.py","withheld.py",
             "test_policy.py","common.py","baselines.py","scale.py","audit.py"]
    paths += ["../trials/"+f for f in ("trial.ml","run.py","checks.py","programs.py","datalog.rkt")]
    paths += ["attempts/"+f+".py" for f in ("A","B","A_change","B_change")]
    sizes = {p:count(read(p)) for p in paths}
    groups = {
        "shared grammar": functions("rules.py","translate validate"),
        "shared finite search": functions("rules.py","partition") + "\n" + functions("policy.py","tests search"),
        "Python rows": functions("rules.py","python_rows outcome"),
        "ZEN rows": functions("rules.py","source execute outcome"),
        "Logibra rows": functions("rules.py","policy native"),
        "Z3 search": functions("rules.py","expressions") + "\n" + functions("policy.py","symbolic"),
        "row receipt": functions("trust.py","receipt inspect"),
        "Z3 proof": functions("trust.py","proof"),
        "Logibra receipt": functions("trust.py","native_record"),
        "property generation": functions("policy.py","property_points"),
        "truth and cross-check": functions("policy.py","truth differential"),
    }
    changes = {a:edits(read(f"attempts/{a}.py"),read(f"attempts/{a}_change.py")) for a in "AB"}
    save(out,"inventory.json",dict(files=sizes, groups={k:count(v) for k,v in groups.items()},
                                  changes=changes))


if __name__ == "__main__":
    main(sys.argv[1])
