"""Step 43.2. Apply only to clean, disposable release exports."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import regions_builds as base
from regions_builds import CLIENT,run,require,replace

PARENT = "519f7321f596cda527cdedf40b7728c35f138987"
BUILDS = ("original","reviewed","lazy","seen","wide","wide_lazy")
PUBLIC = 8_000_000
PRIVATE = 64_000_000


def prototype(lib,observe=False):
    path = lib/"counting_decision.ml"
    marker = "let solve_branch b names rows ="
    source = replace(path.read_text(),"Region_automaton.solve b rhs (matrix b names rows)",
                     "solve_matrix b names rows rhs")
    source = replace(source,marker,(HERE/"lazy_columns.ml").read_text()+"\n"+marker)
    if observe:
        source = replace(source,"module Positions", """let mark c =
  if Array.length Sys.argv>1 && Sys.argv.(1)="trace" then output_char stderr c

module Positions""")
        for old,new in (
            ("let matrix b names rows =", "let matrix b names rows = mark 'M';"),
            ("Array.init n (fun mask ->", "Array.init n (fun mask -> mark 'V';"),
            ("Array.map (fun r -> r.coefficient mem) rows)",
             "let v=Array.map (fun r -> r.coefficient mem) rows in mark 'C'; v)"),
            ("let test mask =", "let test mask = mark 'P';"),
            ("single:= !single", "mark 'S'; single:= !single"),
            ("if !fuel=0 ||", "if !fuel=0 then mark 'F';\n          if !fuel=0 ||"),
            ("if !amount> !left/copies", "mark 'L'; if !amount> !left/copies"),
            ("Model witness in", "mark 'H'; Model witness in"),
            ("Derive.Work_limit_exceeded _) -> dense ()", "Derive.Work_limit_exceeded _) -> mark 'D'; dense ()"),
            ("let verify b p (cert:_ certificate) =", "let verify b p (cert:_ certificate) = mark 'K';")):
            source = replace(source,old,new)
    path.write_text(source)


def capacity(lib):
    # Specialize only Numerical.Exact.ask. Keep the default, all
    # verifiers, evidence handling and every other profile unchanged.
    counts = (lib/"counts.ml").read_text()
    run_body = counts[counts.index("let run ?"):counts.index("let mentioned a")]
    run_body = replace(run_body,"min max_work Derive.default_max_work",f"min max_work {PRIVATE}")
    path = lib/"numerical.ml"
    source = path.read_text()
    setup = source[source.index("let run ?"):source.index("let compile ?")]
    setup = replace(setup,"Counts.run ?max_work","wide ?max_work")
    setup = replace(setup,"let run ?","let extended ?")
    marker = "module Exact = struct"
    source = replace(source,marker,marker+"\n"+replace(run_body,"let run ?","let wide ?")+setup)
    path.write_text(replace(source,"run ?max_work ~premises ~goal (fun b a ->\n        Counting_decision.ask",
                            "extended ?max_work ~premises ~goal (fun b a ->\n        Counting_decision.ask"))


def client(root):
    base.link(root,False)
    folder = root/"regions"
    path = folder/"client.ml"
    source = replace(path.read_text(),"let solve () = X.ask ~premises ~goal ()",
                     """let limit = to_int_option (member "budget" j)
let solve () = X.ask ?max_work:limit ~premises ~goal ()""")
    source = replace(source,"let initial=solve () in",
                     """let initial=solve () in
  if mode="trace" then prerr_endline "@end";""")
    source = replace(source,'| "check" -> []','| "check" | "trace" -> []')
    path.write_text(source)
    subprocess.run(["dune","build",*run.FLAGS,"regions/client.exe"],cwd=root,check=True,timeout=600)


def finish(work,builds):
    clients,private = {},{}
    for name in BUILDS:
        root = work/name
        client(root)
        meta = builds[name]
        meta["instrumented"] = name=="seen"
        clients[name] = run.digest((root/CLIENT).read_bytes())
        for path,old in meta["executables"].items():
            digest = run.digest((root/path).read_bytes())
            require(name in BUILDS[2:] or digest==old,"release image drift")
            meta["executables"][path] = digest
    controls,difference = run.check_processes([work/n for n in BUILDS[:2]])
    for name in BUILDS[2:]:
        strict,private[name] = run.check_processes([work/"original",work/name],True)
        require(strict==controls and difference is None,"process controls")
    return dict(clients=clients,builds=builds,strict=controls,private=private)


def modify(work):
    for name in ("lazy","seen","wide_lazy"):
        prototype(work/name/"lib/tfl",name=="seen")
    for name in BUILDS[4:]:
        capacity(work/name/"lib/tfl")


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    modify(work)
    return finish(work,builds)
