"""Build the private editor clients. Inject counters only into separate exports."""
from pathlib import Path
import subprocess

import run
from bindings import replace
from common import require

HERE = Path(__file__).resolve().parent
PARENT = "7fae2a5d14877681212153094891234032a343c3"
CLIENT = "_build/default/sourcebench/client.exe"
LSP = "_build/default/bin/tfl_lsp.exe"
SUITES = ("source_file", "program", "notation", "formatter", "lsp")
METER = """let totals : (string, int) Hashtbl.t = Hashtbl.create 16
let add k n =
  Hashtbl.replace totals k (n + Option.value ~default:0 (Hashtbl.find_opt totals k))
let reset () = Hashtbl.clear totals
let report () =
  `Assoc (Hashtbl.fold (fun k n xs -> (k,`Int n)::xs) totals [] |> List.sort compare)
"""
DENSE_MAP = """
let for_comparison text =
  let idx = index text in
  List.init (Array.length idx.cps + 2) (position idx), cursor idx
"""


def trace(root, sparse):
    lib = root/"lib/tfl"
    (lib/"traversal_meter.ml").write_text(METER)

    def before(path, anchor, call):
        path.write_text(replace(path.read_text(), anchor, call+";\n    "+anchor))

    dune = lib/"dune"
    dune.write_text(replace(dune.read_text(), "(:inputs", "(:inputs traversal_meter.ml"))
    before(lib/"source.ml", "  !count\n", 'Traversal_meter.add "length" !byte')
    before(lib/"source.ml", "{ codepoint_offset = !offset;", 'Traversal_meter.add "position" !byte')
    before(lib/"source_file.ml", "if not (Uchar.utf_decode_is_valid decoded)",
           'Traversal_meter.add "validate" (Uchar.utf_decode_length decoded)')
    before(lib/"notation.ml", "i := 0;", 'Traversal_meter.add "decode" (2*n)')
    before(lib/"program.ml", "let code, start =\n    Notation.decode raw",
           'Traversal_meter.add "line_input" (String.length raw)')
    before(lib/"safe.ml", "String.fold_left", 'Traversal_meter.add "line_count" (String.length src)')
    for module in ("program", "safe"):
        before(lib/(module+".ml"), r"String.split_on_char '\n' src",
               f'Traversal_meter.add "{module}_split" (String.length src)')
    path = root/"bin/editor.ml"
    before(path, "let cps = Notation.decode text",
           'Traversal_meter.add "array_passes" (2 * String.length text)')
    before(path, "if cps.(i) <> 13 then",
           'Traversal_meter.add "dense_position" (Uchar.utf_8_byte_length (Uchar.of_int cps.(i)))')
    path.write_text(replace(path.read_text(), "else advance (i+1) (left - units cps.(i))",
                            """else (
      Traversal_meter.add "dense_cursor" (Uchar.utf_8_byte_length (Uchar.of_int cps.(i)));
      advance (i+1) (left - units cps.(i)))"""))
    if sparse:
        before(path, "let width = Uchar.utf_decode_length d in",
               'Traversal_meter.add "sparse" (Uchar.utf_decode_length d)')


def client(root, sparse=False, counted=False):
    if counted:
        trace(root, sparse)
    client = root/"sourcebench"
    client.mkdir()
    (client/"dune").write_text("(executable (name client) (libraries tfl tfl_format yojson unix))\n")
    (client/"client.ml").write_bytes((HERE/"traversal_probe.ml").read_bytes())
    (client/"meter.ml").write_text("include Tfl.Traversal_meter\n" if counted else
                                   "let reset () = ()\nlet report () = `Assoc []\n")
    (client/"editor.ml").write_text((root/"bin/editor.ml").read_text() +
                                    (SPARSE_MAP if sparse else DENSE_MAP))
    binaries = [CLIENT, LSP, run.CLI, run.ENGINE, run.PROBE]
    subprocess.run(["dune", "build", *run.FLAGS, *(b.removeprefix("_build/default/") for b in binaries)],
                   cwd=root, check=True, timeout=600)
    return {name: run.digest((root/name).read_bytes()) for name in binaries}


def suites(root, rev):
    raw = subprocess.check_output(["git", "archive", "--format=tar", rev, "--",
                                   "test", *run.build.EXCLUDE])
    subprocess.run(["tar", "-xf", "-"], input=raw, cwd=root, check=True)
    targets = ["test/test_"+s+".exe" for s in SUITES]
    subprocess.run(["dune", "build", *run.FLAGS, *targets], cwd=root, check=True, timeout=600)
    return {s: run.invoke(root, ["_build/default/"+t])[0].decode().strip()
            for s, t in zip(SUITES, targets)}

SPARSE_MAP = """
let for_comparison text =
  let idx,_ = Sparse.index text ~line:0 ~character:0 in
  List.init (idx.length + 2) (Sparse.position idx),
  (fun ~line ~character -> snd (Sparse.index text ~line ~character))
"""


def candidate(original):
    text = replace(original, "let hover idx s text =", "let hover location text =")
    text = replace(text, '["range",span idx s;', '["range",location;')
    text = replace(text, "let reading idx", "let reading span idx")
    for which in ("d", "s"):
        text = replace(text, f"hover idx {which}.span", f"hover (span idx {which}.span)")
    text = replace(text, "let definition ~uri idx", "let definition ~uri span idx")
    start, end = text.index("let inspect ~line"), text.index("(* Isolate the line")
    return text[:start] + (HERE/"traversal_sparse.ml").read_text() + """
let inspect_at ~action ~uri loaded span idx = function
  | None -> `Null
  | Some offset ->
      match action with
      | `Hover -> reading span idx offset loaded
      | `Definition -> definition ~uri span idx offset loaded

let inspect ~line ~character ~action = function
  | Error _ -> `Null
  | Ok loaded ->
      let uri = Source_file.path loaded and text = Source_file.source loaded in
      if String.length text < 1024 then
        let idx = index text in
        inspect_at ~action ~uri loaded span idx (cursor idx ~line ~character)
      else
        let idx, offset = Sparse.index text ~line ~character in
        inspect_at ~action ~uri loaded Sparse.span idx offset

""" + text[end:]
