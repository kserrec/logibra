"""Compile only in temporary exports, from pinned sources."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_cases as cases
from bindings import replace
from regions_builds import run,require

BUILDS = ("original","reviewed","counts","timed")
CLIENT = "_build/default/profiles/client.exe"
CLOCK = "_build/default/profiles/clock.exe"
TOUR = "_build/default/examples/tour.exe"


def instrument(root,counts):
    lib = root/"lib/tfl"
    (lib/"profiles_meter.ml").write_bytes((HERE/"profiles_meter.ml").read_bytes())

    def edit(name,*changes):
        path = lib/name
        source = path.read_text()
        for old,new in changes:
            source = replace(source,old,new)
        path.write_text(source)

    def wrap(file,before,*functions):
        intro = "".join(f"let {args} = Profiles_meter.phase {i} (fun () -> {args})\n"
                        for i,args in functions)
        edit(file+".ml",(before,intro+"\n"+before))

    edit("dune",("(:inputs","(:inputs profiles_meter.ml"))
    edit("derive.ml",("let allow r =", "Profiles_meter.phase 0 (fun () ->\n  let allow r ="),
         ("    !hit )\n\n(* ── Tautology","    !hit ))\n\n(* ── Tautology"))
    wrap("decide","let check_closure ?",(1,"search_closure budget props"))
    wrap("decide","let check_closure ?",(15,"find_cancellation props"))
    edit("program.ml",("let rewrite () =","Profiles_meter.phase 2 (fun () ->\n  let rewrite () ="))
    with (lib/"program.ml").open("a") as f:
        print(")",file=f)
    wrap("finite","let search b space argument",(3,"search_with b space accepts side"))
    wrap("finite","let replay b space argument",(4,"replay_with b space accepts side proof"))
    wrap("counted_general","exception Invalid",(5,"expand b p"))
    wrap("binary_tableau","let solve = solve_with",(6,"solve_with policy b vocab claims"))
    wrap("binary_tableau","let verify = verify_with",(7,"verify_with policy b vocab claims proof"))
    wrap("modal_tableau","let run max_work",(8,"search b path"),(9,"check b path proof"))
    wrap("relevance","let run max_work",(10,"enumerate b ctx limit"),
         (11,"replay b ctx p"),(12,"model b a ctx"))
    wrap("synthetic","let search b a",(13,"find b a"),(14,"replay b a p"))
    if not counts:
        return

    def events(file,**points):
        edit(file+".ml",*((anchor,anchor+f' Profiles_meter.add "{key}" 1;')
                          for key,anchor in points.items()))

    edit("derive.ml",("let amount = max 1 amount in",'''let amount = max 1 amount in
  Profiles_meter.add "work" (min budget.remaining amount);
  if amount>budget.remaining then Profiles_meter.add "exhausted" 1;'''))
    events("derive",push="let push prop rule parents =",duplicate="| Some idx ->",
           pairs="let pair_work = li_work + lj_work in")
    events("decide",lookups="let pt_mem budget pt k =",nodes="let rec dfs i =")
    edit("decide.ml",("if !budget <= 0 then raise Budget_exhausted;",
         'if !budget <= 0 then (Profiles_meter.add "cap" 1; raise Budget_exhausted);'))
    events("program",rows="for m = 0 to (1 lsl n) - 1 do")
    edit("finite.ml",("let unrank b (space:space) rank =",
                      "let unrank b (space:space) rank = Profiles_meter.rank rank;"),
         ("let space_for b size ~names ~classes ~relations =",
          "let space_for b size ~names ~classes ~relations = Hashtbl.clear Profiles_meter.ranks;"))
    events("counted_general",children="let add_child counters child =",levels="let rec sizes states =",
           extend="let extend children =")
    events("binary_tableau",steps="let step_with policy b vocab state =")
    events("modal_tableau",paths="let rec search b path =",checks="let rec check b path proof =")
    events("relevance",tips="let rec visit tips path ((ref_x,x) as current) =",
           arms="let arm (ref_y,y) ((_,z) as next) =",finish="let finish point tips =",
           opposed="let opposed b x y =")
    events("synthetic",trials="let instantiate b a major minor substitution =")


def link(root,rev,name):
    folder = root/"profiles"
    folder.mkdir(exist_ok=True)
    for section in ("profiles","database","numbers","logic"):
        file = "tour_"+section+".ml"
        (folder/file).write_bytes((root/"examples"/file).read_bytes())
    tour = (root/"examples/tour.ml").read_text()
    (folder/"tour.ml").write_text(tour[:tour.index("let list ()")])
    checks = (root/"examples/tour_check.ml").read_text()
    checks = replace(checks,"let say line = if not !records then print_endline line",
                     "let collected : (string*string*string) list ref = ref []\nlet say _ = ()")
    checks = (checks[:checks.index("if !records then print_endline json")]
              +"collected:=(operation,outcome,json):: !collected\n\n"
              +checks[checks.index("let refusal "):])
    guard = "| Error e when e.Safe.kind = kind && e.message = reason ->"
    checks = replace(checks,guard,guard+'\n      collected:=("refused",Safe.kind_name kind,reason):: !collected;')
    (folder/"tour_check.ml").write_text(checks)
    harness = run.committed(rev,"test/harness.ml").decode()
    core = run.committed(rev,"test/test_conformance.ml").decode().split("\nlet () =")[0]
    (folder/"core.ml").write_text(replace(core,"open Harness","""let test _ f = f ()
let check cond msg = if not cond then failwith msg
let check_eq x y = check (x=y) "different value"
"""+harness[harness.index("let verdict_name"):harness.index("let expect_verdict")]))
    p = (HERE/"probe.ml").read_text()
    prefix = (p[:p.index("let compile text")]+p[p.index("let describe ="):p.index("let record req")]
              +p[p.index("let peak ()"):p.index("let sample j")])
    meter = "module M = Profiles_meter\n" if name in BUILDS[2:] else """
module M = struct
  let reset () : unit = invalid_arg "uninstrumented"
  let read _ = invalid_arg "uninstrumented"
end
"""
    (folder/"client.ml").write_text(prefix+meter+(HERE/"profiles_probe.ml").read_text())
    dune = """(executable (name client)
 (modules client core tour tour_check tour_database tour_logic tour_numbers tour_profiles)
 (libraries tfl terminal_field yojson unix))\n"""
    targets = [CLIENT,TOUR,run.CLI,run.ENGINE,run.PROBE]
    if name=="timed":
        clock = replace((HERE/"regions_clock.ml").read_text(),"Tfl.Regions_meter","Tfl.Profiles_meter")
        (folder/"clock.ml").write_text(clock)
        dune += "(executable (name clock) (modules clock) (libraries tfl yojson))\n"
        targets.append(CLOCK)
    (folder/"dune").write_text(dune)
    subprocess.run(["dune","build",*run.FLAGS,*(t.removeprefix("_build/default/") for t in targets)],
                   cwd=root,check=True,timeout=600)


def finish(work,builds):
    clients,private = {},{}
    for name in BUILDS:
        root = work/name
        meta = builds[name]
        meta["instrumented"] = name in BUILDS[2:]
        link(root,meta["commit"],name)
        clients[name] = run.digest((root/CLIENT).read_bytes())
        for path,old in meta["executables"].items():
            digest = run.digest((root/path).read_bytes())
            require(meta["instrumented"] or digest==old,"changed release executable")
            meta["executables"][path] = digest
    strict,diff = run.check_processes([work/"original",work/"reviewed"])
    for name in BUILDS[2:]:
        controls,private[name] = run.check_processes([work/"original",work/name],True)
        require(strict==controls and diff is None,"process controls")
    return dict(builds=builds,clients=clients,strict=strict,private=private,
                clock=run.digest((work/"timed"/CLOCK).read_bytes()),
                tours={n:run.digest((work/n/TOUR).read_bytes()) for n in BUILDS[:2]})
