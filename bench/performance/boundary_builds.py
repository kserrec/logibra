"""44.2 locked exports. Keep the compiler, private APIs and launch policy intact."""
from pathlib import Path
import subprocess

import run
from bindings import replace
from common import require

HERE = Path(__file__).resolve().parent
PARENT = "8840a32b0d9b90b804232886551670e9ebd253c9"
CLIENT = "_build/default/boundary/client.exe"
LSP = "_build/default/bin/tfl_lsp.exe"
BINS = (CLIENT, run.ENGINE, run.CLI, LSP, run.PROBE)
SUITES = ("operation", "cli", "tfl_command", "embedding", "lsp")
SOURCE = "bin/runtime_json.ml"


def candidate(original):
    a = original.index("(* Bound the accumulated wire representation")
    b = original.index("let option_json", a)
    return original[:a]+(HERE/"boundary_writer.ml").read_text()+"\n"+original[b:]


def build(root, trial):
    runtime = root/SOURCE
    if trial:
        runtime.write_text(candidate(runtime.read_text()))
    client = root/"boundary"
    client.mkdir()
    for name in ("embedding_json", "program_suite", "program_snapshot", "program_test"):
        (client/(name+".ml")).write_bytes((root/"bin"/(name+".ml")).read_bytes())
    for name, src in (("engine", "tfl_cli"), ("command", "tfl_command")):
        text = (root/"bin"/(src+".ml")).read_text()
        require(text.count("\nlet () =") == 1, src)
        (client/(name+".ml")).write_text(text.split("\nlet () =")[0]+"\n")
    template = (HERE/"traversal_probe.ml").read_text()
    timer = template[template.index("let peak ()"):template.index("let maps j")]
    (client/"client.ml").write_text(replace((HERE/"boundary_probe.ml").read_text(),
                                           "(* TIMER *)", timer))
    (client/"dune").write_text("""(executable (name client)
 (libraries tfl tfl_verify tfl_format tfl_cli_support tfl_repl_support terminal_field yojson unix))
""")
    subprocess.run(["dune", "build", *run.FLAGS, *(b.removeprefix("_build/default/") for b in BINS)],
                   cwd=root, check=True, timeout=600)
    return {b: run.digest((root/b).read_bytes()) for b in BINS}


def suites(root, rev):
    raw = subprocess.check_output(["git", "archive", "--format=tar", rev, "--",
                                   "test", *run.build.EXCLUDE])
    subprocess.run(["tar", "-xf", "-"], input=raw, cwd=root, check=True)
    targets = ["test/test_"+name+".exe" for name in SUITES]
    subprocess.run(["dune", "build", *run.FLAGS, *targets], cwd=root, check=True, timeout=600)
    outcomes = {}
    for suite, target in zip(SUITES, targets):
        p = subprocess.run(["_build/default/"+target], cwd=root, capture_output=True, timeout=600)
        require(p.returncode == 0 and not p.stderr,
                (suite, p.returncode, p.stdout[-500:], p.stderr[-500:]))
        outcomes[suite] = p.stdout.decode().strip()
    return outcomes
