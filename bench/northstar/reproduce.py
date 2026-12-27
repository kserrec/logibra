"""Verify this archive and rebuild the Northstar study without collecting new observations."""

from fnmatch import fnmatchcase
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
RUNS = ("zen", "history", "challenge", "python", "logibra", "symbolic", "graph",
        "alternatives", "reason", "edit", "external", "hybrid", "reserved", "timing",
        "maintenance")
INPUTS = (
    "tasks.csv", "protocol.md", "challenge-ledger.md", "history-ledger.md",
    "challenge-controls.md", "zen-controls.md", "graph-inputs.jsonl",
    "property-draws.json", "property-replay-initial.json", "property-replay-isolated.json",
    "../compare/requirements.txt",
    *(f"{name}-protocol.md" for name in (
        "python", "logibra", "symbolic", "graph", "alternatives", "reasons",
        "edits", "external", "hybrid", "reserved", "timing", "maintenance")),
)
COMPONENTS = {
    **{name: f"{name}_run/summary.json" for name in RUNS if name not in
       ("python", "graph", "reason", "edit", "reserved")},
    "baseline": "python_run/summary.json",
    "graphs": "graph_run/summary.json",
    "reasons": "reason_run/summary.json",
    "edits": "edit_run/summary.json",
    "controls": "challenge_run/controls/summary.json",
    **{f"{task}-{split}": f"reserved_run/{task}-{split}.json"
       for task in ("review", "discovery") for split in ("heldout", "confirmation")},
}


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file: {path}")
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def include(name):
    return not any(fnmatchcase(name, pat) for pat in (".env", "*.env", ".env.*", "*.env.*"))


def inventory(root, group):
    """Bind relative names as well as bytes. Never follow links in a recording tree."""
    def files(directory):
        if directory.is_symlink():
            raise ValueError(f"unexpected link: {directory}")
        for path in directory.iterdir():
            if not include(path.name):
                continue
            if path.is_symlink():
                raise ValueError(f"unexpected link: {path}")
            if path.is_dir():
                yield from files(path)
            else:
                yield path

    entries = [(p.relative_to(root).as_posix(), digest(p)) for p in sorted(files(root / group))]
    return dict(files=len(entries), sha256=sha256(json.dumps(entries).encode()).hexdigest(),
                environments=[name for name, _ in entries if name.endswith("/environment.json")])


def archive(root):
    groups = ("fixtures", "policies", "maintenance", *(f"{name}_run" for name in RUNS))
    trees = {group: inventory(root, group) for group in groups}
    return dict(trees=trees, inputs={path: digest(root / path) for path in INPUTS},
                components={name: dict(path=path, sha256=digest(root / path))
                            for name, path in COMPONENTS.items()})


def formatted(value):
    return json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"


def verify(root):
    expected = (root / "study-pins.json").read_bytes()
    current = archive(root)
    if formatted(current).encode() != expected:
        pins = json.loads(expected)
        changed = [name for section, group in current.items() for name in group
                   if group[name] != pins.get(section, {}).get(name)]
        raise ValueError(f"archive differs from study-pins.json: {changed or 'manifest'}")


def main():
    verify(ROOT)
    with TemporaryDirectory(prefix="northstar-") as build:
        subprocess.run(["opam", "exec", "--", "dune", "build", "@bench/northstar/verify",
                        "--sandbox=copy", "--force", "--cache=disabled", "--build-dir", build],
                       cwd=ROOT.parent.parent, check=True)
    verify(ROOT)
    print("Northstar archive, component grades, study.json and study.md verified.")


if __name__ == "__main__":
    main()
