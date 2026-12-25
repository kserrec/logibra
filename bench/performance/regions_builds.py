"""Step 43.1. Add observation points only in temporary release exports."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
from bindings import replace
from common import require

PARENT = "3abefa66627ff0a1930089e4983b13e88d5ddbac"
BUILDS = ("original","reviewed","observed","timed")
CLIENT = "_build/default/regions/client.exe"


def instrument(root,counts):
    lib = root/"lib/tfl"
    (lib/"regions_meter.ml").write_bytes((HERE/"regions_meter.ml").read_bytes())

    def edit(name,*changes):
        path = lib/name
        source = path.read_text()
        for old,new in changes:
            source = replace(source,old,new)
        path.write_text(source)

    edit("dune",("(:inputs","(:inputs regions_meter.ml"))
    edit("counts.ml",("let read ~where written =", "Regions_meter.attach b;\n      let read ~where written ="))
    edit("counting_decision.ml",
         ("let solve_branch b names rows =", """let matrix b names rows =
  Regions_meter.phase 0 (fun () -> matrix b names rows)

let solve_branch b names rows ="""),
         ("Model (List.rev_map region sparse)",
          "Regions_meter.phase 6 (fun () -> Model (List.rev_map region sparse))"),
         ("not (verify b p certificate)","not (Regions_meter.phase 7 (fun () -> verify b p certificate))"))
    edit("region_automaton.ml",
         ("let search b rhs columns =", """let reduce b rhs columns =
  Regions_meter.phase 2 (fun () -> reduce b rhs columns)
let digits b rhs kept ~search =
  Regions_meter.phase 3 (fun () -> digits b rhs kept ~search)
let reconstruct b columns path =
  Regions_meter.phase 5 (fun () -> reconstruct b columns path)

let search b rhs columns ="""),
         ("Array.iteri (single b rhs) columns;\n      search b rhs columns",
          """Regions_meter.phase 1 (fun () -> Array.iteri (single b rhs) columns);
      Regions_meter.phase 4 (fun () -> search b rhs columns)"""))
    if not counts:
        return
    edit("counting_decision.ml",
         ("let cost=12+4*m in", """Regions_meter.add "matrices" 1;
  Regions_meter.high "row_width" m;
  let cost=12+4*m in"""),
         ("pay b (n*cost);",'Regions_meter.add "reserved" n;\n  pay b (n*cost);'),
         ("let rec mem l =", 'Regions_meter.add "visited" 1;\n      let rec mem l ='),
         ("Array.map (fun r -> r.coefficient mem) rows)",
          """let v=Array.map (fun r -> r.coefficient mem) rows in
      Regions_meter.add "completed" 1; Regions_meter.vector v; v)"""),
         ("if Region_automaton.accepting rhs", """Regions_meter.add "branches" 1; Regions_meter.vector rhs;
  if Region_automaton.accepting rhs"""),
         ("let region (mask,size) =", """let region (mask,size) =
          Regions_meter.high "magnitude" size;"""),
         ("let holds r = pay b 8;",'let holds r = Regions_meter.add "holds" 1; pay b 8;'))
    edit("region_automaton.ml",
         ("let le x y = pay b m;",'let le x y = Regions_meter.add "dominance" 1; pay b m;'),
         ("List.rev !kept",'Regions_meter.add "kept" (List.length !kept);\n  List.rev !kept'),
         ("ignore (insert zero);",'ignore (insert zero); Regions_meter.add "sums" 1;'),
         ("if insert next then (\n            let bits", """Regions_meter.add "shifted" 1; Regions_meter.vector next;
          if insert next then (
            Regions_meter.add "sums" 1;
            let bits"""),
         ("Array.map2 (fun c d -> (c-d) asr 1) state sum", """let v=Array.map2 (fun c d ->
      Regions_meter.high "magnitude" (abs (c-d)); (c-d) asr 1) state sum in
  Regions_meter.vector v; Regions_meter.add "transitions" 1; v"""),
         ("let n=Array.length columns in", """Regions_meter.add "bits" (List.length path);
  let n=Array.length columns in"""),
         ("ignore (insert rhs);",'ignore (insert rhs); Regions_meter.add "states" 1;'),
         ("let state,path=Queue.take todo in", """Regions_meter.high "frontier" (Queue.length todo);
    Regions_meter.add "expanded" 1;
    let state,path=Queue.take todo in"""),
         ("if insert next then (\n          let path", """if insert next then (
          Regions_meter.add "states" 1;
          let path"""),
         ("Queue.add (next,path) todo)) sums", """Queue.add (next,path) todo)
        else Regions_meter.add "duplicates" 1) sums"""),
         ("let single b rhs mask col =", """let single b rhs mask col =
  Regions_meter.add "singles" 1;"""),
         ("let m=Array.length rhs in\n  let kept=reduce", """Regions_meter.vector rhs;
  let m=Array.length rhs in
  let kept=reduce"""),
         ("let v=Array.of_list xs in", """let v=Array.of_list xs in
        Regions_meter.add "states" 1; Regions_meter.vector v;"""))


def link(root,private):
    folder = root/"regions"
    folder.mkdir(exist_ok=True)
    probe = (HERE/"probe.ml").read_text()
    def part(a,b):
        return probe[probe.index(a):probe.index(b)]
    prefix = (part("(* Private client","let compile text")+part("let describe","let replay req")
              +part("let peak ()","let sample j"))
    meter = "module Meter = Regions_meter\n" if private else """
module Meter = struct
  let reset () : unit = invalid_arg "uninstrumented"
  let one f = f ()
  let read _ = `Null
end
"""
    (folder/"client.ml").write_text(prefix+meter+(HERE/"regions_probe.ml").read_text())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"regions/client.exe","probe/probe.exe",
                    "bin/tfl_command.exe","bin/tfl_cli.exe"],cwd=root,check=True,timeout=600)


def finish(work,builds):
    clients,private = {},{}
    for name in BUILDS:
        root = work/name
        meta = builds[name]
        meta["instrumented"] = name in BUILDS[2:]
        link(root,meta["instrumented"])
        clients[name] = run.digest((root/CLIENT).read_bytes())
        for path,old in meta["executables"].items():
            digest = run.digest((root/path).read_bytes())
            require(meta["instrumented"] or digest==old,"changed release executable")
            meta["executables"][path] = digest
    strict,diff = run.check_processes([work/"original",work/"reviewed"])
    for name in BUILDS[2:]:
        controls,private[name] = run.check_processes([work/"original",work/name],True)
        require(strict==controls and diff is None,"process controls")
    return dict(builds=builds,clients=clients,strict=strict,private=private)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    for name in BUILDS[2:]:
        instrument(work/name,name=="observed")
    return finish(work,builds)
