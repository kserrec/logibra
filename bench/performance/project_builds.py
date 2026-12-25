"""Step 42.3. Only modify disposable release exports."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
import history_trial
from bindings import replace
from common import require

PARENT = "895224b170570e30eeda90e4afb2ddf74f2c312f"
TAG = "45080b706ded2882a49b04b39d6de4b44e9ad5d6"
BUILDS = ("original","reviewed","reuse","seen","seen_reuse")
CLIENT = "_build/default/projects/client.exe"


def reuse(lib):
    # Retain the value produced by successful validation on this immutable
    # snapshot. No lookup by path or digest. Module_link is a private module.
    path = lib/"module_link.ml"
    link = replace(path.read_text(),"  tuples : int list;",
                   "  tuples : int list;\n  compiled : Runtime.program option;")
    link = replace(link,"    Runtime.premises ctx.program |>","    ctx.program, (Runtime.premises ctx.program |>")
    link = replace(link,"| Unary _ -> None)","| Unary _ -> None))")
    link = replace(link,"tuples=[]} in\n  {t with tuples=validate budget t}",
                   """tuples=[];compiled=None} in
  let program,tuples=validate budget t in
  {t with tuples;compiled=Some program}""")
    path.write_text(link)

    # Generate a local specialization of the same evaluation loop so the
    # external Rule_engine API cannot accept a caller-supplied program.
    engine = (lib/"rule_engine.ml").read_text()
    prepare = engine[engine.index("let prepare_evaluation"):engine.index("type replay_strategy")]
    prepare = replace(prepare,"  let initial = context budget (program budget source) in",
                    """  pay budget (128 + String.length source);
  let initial = context budget compiled in""")
    evaluate = engine[engine.index("let evaluate_using"):engine.index("let evaluate =")]
    specialize = """let using compiled =
  let open Rule_syntax in
  let open Rule_engine in
  let open Answer_policy in
"""+prepare+"  in\n"+evaluate+"  in evaluate_using ~indexed:true\n\n"
    path = lib/"modules.ml"
    marker = "let evaluate budget cancelled (t:t)"
    body = replace(path.read_text(),marker,specialize+marker)
    body = replace(body,"try Rule_engine.evaluate t.entry.mode",
                   "try using (Option.get t.compiled) t.entry.mode")
    path.write_text(body)


def observe(lib):
    # Preserve normal stdout and make the trace opt-in in these exports.
    def insert(name,line,tag,expr):
        path = lib/(name+".ml")
        log = ('\n  (if Array.length Sys.argv>1 && Sys.argv.(1)="observe" then '
               'Printf.eprintf "'+tag+' %s\\n%!" ('+expr+'));')
        path.write_text(replace(path.read_text(),line,line+log))
    insert("module_graph","  | Ok contents ->","read",'path ^ " " ^ string_of_int (String.length contents)')
    insert("module_graph","let parse budget ~lines ~edges path contents =","parse","path")
    insert("module_link","let check_claim symbols field =","claim","field.linked")
    insert("rule_syntax","let parse budget ctx ~where text =","pattern","text")
    insert("runtime","let compile source =","compile",
           'string_of_int (String.length source) ^ " " ^ Digestif.SHA256.(to_hex (digest_string source))')
    for fmt in ("csv","json"):
        insert("data_import","let "+fmt+"_rows fields text emit =",fmt,"string_of_int (String.length text)")


def link(root):
    folder = root/"projects"
    folder.mkdir(exist_ok=True)
    p = (HERE/"probe.ml").read_text()
    prefix = p[:p.index("let request j")]+p[p.index("let bench n"):p.index("let record req")]
    prefix += p[p.index("let peak ()"):p.index("let sample j")]
    (folder/"client.ml").write_text(prefix+(HERE/"project_probe.ml").read_text())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"projects/client.exe","probe/probe.exe",
                    "bin/tfl_command.exe","bin/tfl_cli.exe"],cwd=root,check=True,timeout=600)


def install(work):
    root = work/"tag"
    root.mkdir()
    run.build.unpack_source(root,TAG)
    run.build.check_versions(root)
    prefix = work/"installed"
    subprocess.run(["dune","build",*run.FLAGS,"@install"],cwd=root,check=True,timeout=600)
    subprocess.run(["dune","install","--root",".","--profile","release","--prefix",str(prefix)],
                   cwd=root,check=True,timeout=600)
    return prefix/"bin/logibra-engine"


def finish(work,builds):
    clients,private = {},{}
    for name in BUILDS:
        root = work/name
        if name in ("reuse","seen_reuse"):
            reuse(root/"lib/tfl")
        if name.startswith("seen"):
            observe(root/"lib/tfl")
        link(root)
        clients[name] = run.digest((root/CLIENT).read_bytes())
        if name in BUILDS[:2]:
            history_trial.link(root)
        build = builds[name]
        build["instrumented"] = name.startswith("seen")
        for path,old in build["executables"].items():
            digest = run.digest((root/path).read_bytes())
            require(name in BUILDS[2:] or digest==old,"strict image drift")
            build["executables"][path] = digest
    strict,diff = run.check_processes([work/"original",work/"reviewed"])
    for name in BUILDS[2:]:
        controls,private[name] = run.check_processes([work/"original",work/name],True)
        require(diff is None and strict==controls,"different process controls")
    return dict(clients=clients,builds=builds,strict=strict,private=private,
                history={n:run.digest((work/n/history_trial.CLIENT).read_bytes()) for n in BUILDS[:2]},
                tag=TAG,installed=run.digest((work/"installed/bin/logibra-engine").read_bytes()))


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    install(work)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    return finish(work,builds)
