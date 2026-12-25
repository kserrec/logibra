"""Step 43.5. Change only private copies of the locked parent."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profiles_builds as old
import profiles_supplement as retention
from profiles_builds import run,require,replace,CLIENT,TOUR

PARENT = "e81af97aa547ff0868ab275eaf7d86f7866ad7d5"
BUILDS = ("original","reviewed","rank","before","after")
CHECKS = "_build/default/checks/client.exe"


def edit(path,*changes):
    text = path.read_text()
    for a,b in changes:
        text = replace(text,a,b)
    path.write_text(text)


def module(lib,name,text):
    (lib/(name+".ml")).write_text(text)
    edit(lib/"dune",("(private_modules","(private_modules "+name),
         ("(:inputs","(:inputs "+name+".ml"))


def prototype(lib):
    # Generate from the same interpreter so every connective, guard and
    # short circuit keeps its original implementation and work charge.
    original = (lib/"finite_structure.ml").read_text()
    source = original[original.index("let interpretation b m"):original.index("let evaluate ?")]
    for a,b in (
        ("""let args=if v.reverse then [y;x] else [x;y] in
    Tuples.mem ((v.base,2),args) m.edges""",
         """let offset=if v.reverse then y*m.n+x else x*m.n+y in
    edge m (v.base,2) offset"""),
        ("Atomic.Atoms.find a m.owner=i","owner m a=i"),
        ("Members.mem (a,i) m.unary","unary m a i"),
        ("Tuples.mem (r,Array.to_list tuple) m.edges","has_tuple m r tuple")):
        source = replace(source,a,b)
    module(lib,"rank_view",(HERE/"ranks_view.ml").read_text()+source)

    layout = """let make (space:space) () =
    let position = function
      | Member (a,i) -> Rank_view.Class (a,i)
      | Edge (r,t) -> Rank_view.Relation (r,t) in
    Rank_view.prepare ~counted:false ~size:space.size ~count:space.count ~names:space.names
      (Array.of_list (List.map position space.bits)) in"""
    ordinary = """let search, replay =
  """+layout+"""
  let accepts b argument side view =
    let truth s=Rank_view.holds b view s.formula in
    List.for_all truth argument.premises &&
    match side with Base -> true | With_query -> truth argument.goal
                  | With_denial -> not (truth argument.goal) in
  let search b space argument side =
    Rank_view.search b (make space ()) (accepts b argument)
      (fun rank structure -> {rank;structure}) (fun exhausted -> {exhausted}) side in
  let replay b space argument =
    Rank_view.replay b (make space) (accepts b argument)
      (replay_with b space (eligible b argument)) (fun p -> p.exhausted) in
  search,replay"""
    edit(lib/"finite.ml",
         ("let search b space argument = search_with b space (eligible b argument)",""),
         ("let replay b space argument = replay_with b space (eligible b argument)",ordinary),
         ("let valid b space argument = valid_with b space (eligible b argument)",
          "let valid b space argument = Rank_view.valid (replay b space argument)"))

    path = lib/"counted_finite.ml"
    old_text = path.read_text()
    quantify = old_text[old_text.index("let quantify b"):old_text.index("type tail")]
    holds = old_text[old_text.index("let holds b"):old_text.index("let run ~max_work")]
    quantify = replace(quantify,"m.F.n","m.Rank_view.n")
    holds = replace(holds,"let holds b","let ranked b")
    holds = replace(holds,"F.interpretation","Rank_view.interpretation")
    holds = replace(holds,"F.Tuples.mem (key,Array.to_list tuple) m.edges","Rank_view.has_tuple m key tuple")
    layout = layout.replace("space:space","space:Finite.space").replace("counted:false","counted:true")
    layout = layout.replace("| Member","| Finite.Member").replace("| Edge","| Finite.Edge")
    edit(path,
         ("let decide ~max_work",quantify+holds+"let decide ~max_work"),
         ("f b a space accepts)",layout+"""
      let direct side m =
        List.for_all (ranked b m) ps &&
        match side with Base -> true | With_query -> ranked b m q | With_denial -> not (ranked b m q) in
      let search side =
        Rank_view.search b (make space ()) direct
          (fun rank structure -> Finite.{rank;structure}) (fun exhausted -> Finite.{exhausted}) side in
      let replay=Rank_view.replay b (make space) direct
          (Finite.replay_with b space accepts) (fun p -> p.Finite.exhausted) in
      f b a space search (Rank_view.valid replay))"""),
         ("fun b argument space accepts ->\n      let answer",
          "fun b argument space search valid ->\n      let answer"),
         ("fun b argument space accepts ->","fun _ argument space _ valid ->"),
         ("Finite.search_with b space accepts side","search side"),
         ("Finite.valid_with b space accepts answer","valid answer"),
         ("Finite.valid_with b space accepts report.answer","valid report.answer"))


def observer(lib,candidate):
    module(lib,"rank_trace",(HERE/"ranks_trace.ml").read_text())
    edit(lib/"derive.ml",("let amount = max 1 amount in",
                         "let amount = max 1 amount in Rank_trace.emit amount;"))
    edit(lib/"finite.ml",("let unrank b (space:space) rank =",
                         "let unrank b (space:space) rank = Rank_trace.emit (-19);"),
         ("| Model {rank;structure} ->","| Model {rank;structure} -> Rank_trace.visit 2 side rank;"),
         ("let verify ?limit ~size ~premises ~goal report =",
          "let verify ?limit ~size ~premises ~goal report = Rank_trace.emit (-20);"))
    edit(lib/"counted_finite.ml",("let verify ?(max_work=Derive.default_max_work) ~size ~premises ~goal report =",
         "let verify ?(max_work=Derive.default_max_work) ~size ~premises ~goal report = Rank_trace.emit (-20);"))
    end = """in
    value,m.size,m.owners,m.members,m.tuples);"""
    if candidate:
        edit(lib/"rank_view.ml",
             ("let materialize m : Finite_structure.t =",
              "let materialize m : Finite_structure.t = Rank_trace.emit (-19);"),
             ("let rec loop rank =", """Rank_trace.enumerate layout.count (fun side rank ->
    let v=decode b layout rank in
    let m=materialize v in
    let value=accepts side v """+end+"\n  let rec loop rank ="),
             ("let m=decode b layout rank in","let ()=Rank_trace.visit 0 side rank in let m=decode b layout rank in"),
             ("not (accepts side (decode b layout rank))",
              "not (Rank_trace.visit 1 side rank; accepts side (decode b layout rank))"))
    else:
        edit(lib/"finite.ml",
             ("let rec loop rank =", """Rank_trace.enumerate space.count (fun side rank ->
    let m=unrank b space rank in
    let value=accepts side m """+end+"\n  let rec loop rank ="),
             ("let structure=unrank b space rank in",
              "let ()=Rank_trace.visit 0 side rank in let structure=unrank b space rank in"),
             ("not (accepts side (unrank b space i))",
              "not (Rank_trace.visit 1 side i; accepts side (unrank b space i))"))


SUITES = ("finite","finite_structure","counted_finite","counted","scoped","polyadic","evidence")


def native(work):
    # Keep the test-only modules outside the locked release inputs.
    inputs = subprocess.check_output(["git","archive","--format=tar",PARENT,"--","test",*run.build.EXCLUDE])
    targets = ["test/test_"+s+".exe" for s in SUITES]
    results = {}
    for n in ("reviewed","rank"):
        root = work/n
        subprocess.run(["tar","-xf","-","--exclude=.env","--exclude=*.env","--exclude=.env.*",
                        "--exclude=*.env.*","--exclude=tfl-proof-survey.html"],
                       cwd=root,input=inputs,check=True)
        subprocess.run(["dune","build",*run.FLAGS,*targets],cwd=root,check=True,timeout=600)
        results[n] = {}
        for suite,path in zip(SUITES,targets,strict=True):
            raw,err = run.invoke(root,["_build/default/"+path],stderr_expected=True)
            results[n][suite] = dict(stdout=raw.decode(),stderr=err.decode())
    require(results["rank"]==results["reviewed"],"maintained test outputs")
    return results["rank"]


def link_controls(root):
    live = retention.link(root)
    folder = root/"checks"
    folder.mkdir()
    p = (HERE/"probe.ml").read_text()
    prefix = p[:p.index("let compile text")]+p[p.index("let describe ="):p.index("let bench n")]
    (folder/"client.ml").write_text(prefix+(HERE/"ranks_checks.ml").read_text())
    (folder/"dune").write_text("(executable (name client) (libraries tfl yojson unix))\n")
    subprocess.run(["dune","build",*run.FLAGS,"checks/client.exe"],cwd=root,check=True,timeout=600)
    return {retention.LIVE:live,CHECKS:run.digest((root/CHECKS).read_bytes())}


def finish(work,images):
    clients,extra,private = {},{},{}
    for n in BUILDS:
        root = work/n
        image = images[n]
        image["instrumented"] = n in BUILDS[2:]
        old.link(root,image["commit"],n)
        clients[n] = run.digest((root/CLIENT).read_bytes())
        for path,prior in image["executables"].items():
            current = run.digest((root/path).read_bytes())
            require(image["instrumented"] or current==prior,"changed release")
            image["executables"][path] = current
        if n in BUILDS[:3]:
            extra[n] = link_controls(root)
    strict,diff = run.check_processes([work/n for n in BUILDS[:2]])
    for n in BUILDS[2:]:
        controls,private[n] = run.check_processes([work/"original",work/n],True)
        require(strict==controls and diff is None,"process controls")
    return dict(builds=images,clients=clients,extra=extra,strict=strict,private=private)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record","test/test_conformance.ml","test/harness.ml",
                    *run.build.EXCLUDE],check=True)
    images = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    for n in BUILDS[2:]:
        lib = work/n/"lib/tfl"
        if n in ("rank","after"):
            prototype(lib)
        if n in ("before","after"):
            observer(lib,n=="after")
    return finish(work,images)
