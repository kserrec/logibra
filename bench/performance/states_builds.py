"""Apply the state experiment only to disposable exports of the locked parent."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lazy_builds
from lazy_builds import CLIENT,run,require,replace

PARENT = "bee45bf6c1672e9f3af4a53dbcf396e175cdd8c0"
BUILDS = ("original","reviewed","memo","collide","seen")


def prototype(lib,name):
    path = lib/"region_automaton.ml"
    source = path.read_text()
    memo = (HERE/"states_memo.ml").read_text()
    if name=="collide":
        memo = replace(memo,"Hashtbl.hash v land 255","0")
    source = replace(source,"let search b rhs columns =",memo+"\nlet search b rhs columns =")
    source = replace(source,"ignore (insert rhs);","""ignore (insert rhs);
  let step=unseen b rhs sums ~search:true insert in""")
    source = replace(source,"""let next=successor b state sum in
        if insert next then (""","""match step state sum with
        | None -> ()
        | Some next -> (""")
    source = replace(source,"let sums=digits b rhs kept ~search:false in",
                     """let sums=digits b rhs kept ~search:false in
  let step=unseen b rhs sums ~search:false (fun v -> not (mem v)) in""")
    source = replace(source,"mem (successor b v sum)","Option.is_none (step v sum)")
    path.write_text(observe(source) if name=="seen" else source)


def observe(source):
    # Trace the first ask. Letter tags shared by all modes include
    # ordered vectors, work balances, queue positions and index sizes.
    intro = """let trace = Array.length Sys.argv>2 && Sys.argv.(1)="trace"
let mode = if trace then int_of_string Sys.argv.(2) else 1
let event tag n = if trace then Printf.eprintf "%c%d\\n" tag n
let storage x = 8 * Obj.reachable_words (Obj.repr x)
let vector tag v =
  if trace then (
    output_char stderr tag;
    Array.iter (Printf.eprintf " %d") v;
    output_char stderr '\\n')
let index ?(states=false) b ="""
    for old,new in (
        ("let index b =",intro),
        ("s:=V.add v old; old != !s", """s:=V.add v old;
    if trace && states && old != !s then event 'I' (storage !s);
    old != !s"""),
        ("fold=index b and todo", "fold=index ~states:true b and todo"),
        ("fold=index b in", "fold=index ~states:true b in"),
        ("let search b rhs columns =", "let search b rhs columns = vector 'B' rhs;"),
        ("let verify b rhs columns proof =", "let verify b rhs columns proof = vector 'V' rhs;"),
        ("let state,path=Queue.take todo in","""event 'Q' (Queue.length todo);
    let state,path=Queue.take todo in vector 'A' state;"""),
        ("let reconstruct b columns path =", "let reconstruct b columns path = event 'R' (List.length path);"),
        ("if m>16 ||", "if mode=0 || m>16 ||"),
        ("if lookup v then Some", "vector 'T' v; event 'W' b.remaining; if lookup v then Some"),
        ("let pos=Hashtbl.hash", """vector 'T' v; event 'W' b.remaining;
      let pos=if mode=2 then 0 else Hashtbl.hash"""),
        ("let item=slots.(pos) in", """let item=slots.(pos) in
      if item.generation>=0 && item.key<>v then event 'c' pos;
      if item.generation>=0 && item.generation<> !epoch && item.key=v then event 's' item.charge;"""),
        ("pay b item.charge;", "event 'h' item.charge; pay b item.charge;"),
        ("if search then (incr epoch;", "if search then (event 'e' !epoch; incr epoch;"),
        ("let scratch=ref (Array.make m 0) in", """let scratch=ref (Array.make m 0) in
    let measure () = if trace then event 'p' (storage (slots,scratch,epoch)-32) in
    measure ();"""),
        ("scratch:=Array.make m 0;\n          None", """scratch:=Array.make m 0;
          if item==vacant then measure ();
          None"""),
        ("let search b rhs columns =", """let unseen b rhs sums ~search lookup =
  let step=unseen b rhs sums ~search lookup in
  fun state sum ->
    let result=step state sum in
    event (if Option.is_none result then 'D' else 'N') b.Derive.remaining;
    result

let search b rhs columns =""")):
        source = replace(source,old,new)
    return source


def client(root):
    lazy_builds.client(root)
    path = root/"regions/client.ml"
    # Require rejecting interior holes as well as truncated proofs,
    # after checking the valid certificate in the same process.
    path.write_text(replace(path.read_text(),"let wrong=Numerical_exact", """(match cert.answer with
   | Compared ({positive=Closed [states];_} as a) ->
       let length=List.length states in
       if length>=16 then List.iter (fun i ->
         let hole=List.filteri (fun j _ -> j<>i) states in
         reject (Compared {a with positive=Closed [hole]}))
         (if length<=50 then List.init length Fun.id else [1;length/2;length-1])
   | _ -> ());
  let wrong=Numerical_exact"""))
    subprocess.run(["dune","build",*run.FLAGS,"regions/client.exe"],cwd=root,check=True,timeout=600)


def finish(work,builds):
    clients,private = {},{}
    for name in BUILDS:
        root = work/name
        if name in BUILDS[2:]:
            prototype(root/"lib/tfl",name)
        client(root)
        item = builds[name]
        item["instrumented"] = name=="seen"
        clients[name] = run.digest((root/CLIENT).read_bytes())
        for path,old in item["executables"].items():
            digest = run.digest((root/path).read_bytes())
            require(name in BUILDS[2:] or digest==old,"release image drift")
            item["executables"][path] = digest
    controls,difference = run.check_processes([work/n for n in BUILDS[:2]])
    for name in BUILDS[2:]:
        strict,private[name] = run.check_processes([work/"original",work/name],True)
        require(strict==controls and difference is None,"process controls")
    return dict(clients=clients,builds=builds,strict=controls,private=private)


def prepare(work):
    subprocess.run(["git","diff","--exit-code",run.BASE,PARENT,"--",*run.build.INPUTS,
                    "test/evidence-v1.record",*run.build.EXCLUDE],check=True)
    builds = {n:run.prepare(work/n,run.BASE if n=="original" else PARENT) for n in BUILDS}
    return finish(work,builds)
