(* Run with no arguments to compare the same question twice. *)
open Tfl
open Moss
open Answer_policy
open Printf

let fragments = [
  "a",A; "s",S; "s-dagger",S_dagger; "r",R; "r-dagger",R_dagger;
  "rc",RC; "rc-dagger",RC_dagger; "rc-tr",RC_tr; "rc-tr-dagger",RC_tr_dagger;
  "rc-tr-opp",RC_tr_opp; "rc-tr-opp-dagger",RC_tr_opp_dagger
]

let name text=Notation.print_term (Ast.Atom {name=text;singular=false})

let fact = function
  | Binary_form.Class ((s,_),i) -> sprintf "%s(%d)" (name s) i
  | Edge (s,i,j) -> sprintf "%s(%d,%d)" (name s) i j

let structure label (m:Binary_form.model) =
  printf "  %s has %d individual%s" label m.size (if m.size=1 then "" else "s");
  if m.facts<>[] then printf " with %s" (String.concat ", " (List.map fact m.facts));
  print_endline "."

let refutation label proof =
  let rec count = function
    | Binary_tableau.Clash _ -> 1
    | Split (_,children) -> List.fold_left (fun n p -> n + count p) 0 children in
  let n=count proof in
  printf "  %s is impossible. Replay closed %d branch%s.\n" label n (if n=1 then "" else "es")

let evidence label = function
  | Model m -> structure label m
  | Closed p -> refutation label p

let explain = function
  | Inconsistent proof ->
      print_endline "Conflict. The premises cannot all hold.";
      refutation "The premise set" proof
  | Compared {base;positive;negative} as answer ->
      print_endline (match verdict answer with
          | Yes -> "Yes. The premises imply the conclusion."
          | No -> "No. The premises rule out the conclusion."
          | Open -> "Open. Both answers are possible."
          | Conflict -> assert false);
      structure "A model of the premises" base;
      evidence "The case with the conclusion denied" positive;
      evidence "The case with the conclusion affirmed" negative

let checked = function
  | Ok value -> value
  | Error e ->
      eprintf "%s in %s" (Safe.kind_name e.Safe.kind) (Option.value e.where ~default:"argument");
      Option.iter (fun s -> eprintf " at line %d, column %d"
          s.Source.start_pos.line s.start_pos.column) e.span;
      eprintf ". %s\n" e.message;
      exit 1

let run profile domain transitive premises goal =
  let fragment=List.assoc profile fragments in
  let report=checked (ask ~fragment ~domain ~transitive ~premises ~goal ()) in
  if not (checked (verify ~fragment ~domain ~transitive ~premises ~goal report))
  then failwith "Report failed verification";
  printf "%s, %s\n" profile (if domain=Nonempty then "nonempty universe" else "empty universe allowed");
  List.iter (fun r -> printf "  Assume %s is transitive.\n" (name r)) transitive;
  let line label s=printf "  %s  %s  →  %s\n" label s.written s.tfl in
  List.iteri (fun i -> line (string_of_int (i+1))) report.argument.premises;
  line "?" report.argument.goal;
  explain report.answer

let usage () =
  eprintf "Usage  moss PROFILE DOMAIN [--transitive VERB]... [PREMISE]... GOAL\n";
  eprintf "Profiles  %s\n" (String.concat ", " (List.map fst fragments));
  eprintf "Domains  nonempty, allow-empty\n";
  exit 2

let rec arguments comparisons = function
  | "--transitive"::r::more -> arguments (r::comparisons) more
  | [] | ["--transitive"] -> usage ()
  | formulas ->
      match List.rev formulas with
      | goal::ps -> List.rev comparisons,List.rev ps,goal
      | [] -> assert false

let () =
  match List.tl (Array.to_list Sys.argv) with
  | [] ->
      let premises=["all(Giraffe,all(Gnu,taller))";"some(Gnu,all(Lion,taller))";
                    "some(Lion,some(Zebra,taller))"] in
      let goal="all(Giraffe,some(Zebra,taller))" in
      run "rc" Nonempty [] premises goal;
      print_newline ();
      run "rc-tr" Nonempty ["taller"] premises goal
  | profile::d::args when List.mem_assoc profile fragments ->
      let domain=match d with
        | "nonempty" -> Nonempty | "allow-empty" -> Allow_empty | _ -> usage () in
      let tr,ps,q=arguments [] args in run profile domain tr ps q
  | _ -> usage ()
