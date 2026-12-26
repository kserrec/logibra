(* Place either local printer after the count binding. *)
open Tfl
open Ast

let observe print arg =
  try Ok (print arg) with
  | Notation.Parse_error {message;pos;end_pos} -> Error (message,pos,end_pos)
  | Invalid_argument s -> Error (s,-1,-1)

let () =
  let count = ref 0 in
  (* INSERT *)
  let checks = ref 0 and errors = ref 0 in
  let compare a b arg =
    incr checks;
    let expected = observe a arg in
    if Result.is_error expected then incr errors;
    if expected <> observe b arg then
      failwith (Printf.sprintf "spelling mismatch %d" !checks) in
  let check x y =
    compare Notation.print_signed_term Printed.signed x;
    compare Notation.print_proposition Printed.proposition {subject=x;predicate=y} in
  let signs = [Plus;Minus;Wild] in
  let atom ?(singular=false) name = Atom {name;singular} in
  let names = ["x"; "y"; ""; "A₀"; "a b"; "é"; "a'"; "R₂₁"; "x\xff"; "🙂xx\xff"]
    @ List.init 12 (fun i -> String.make (249+i) 'x') in
  let atoms = List.concat_map (fun n -> [atom n; atom ~singular:true n]) names in
  let random = Random.State.make [|44402|] in
  let draw n = Random.State.int random n in
  let pick xs = List.nth xs (draw (List.length xs)) in
  let rec tree depth =
    let child () = tree (depth-1) in
    let list () = List.init (draw 4) (fun _ -> signed (depth-1)) in
    match if depth = 0 then 0 else draw 7 with
    | 0 | 1 -> pick atoms
    | 2 -> Neg (child ())
    | 3 -> Compound (list ())
    | 4 -> Rel {head=child (); objects=list ()}
    | 5 -> PropTerm (Inner_term (child ()))
    | _ -> PropTerm (Inner_prop {subject=signed (depth-1); predicate=signed (depth-1)})
  and signed depth =
    let level = match draw 16 with 0 -> -1 | 1 -> 123 | _ -> 0 in
    {sign=pick signs;term=tree depth;level} in
  List.iter (fun board ->
    count := board;
    List.iter (fun t ->
      List.iter (fun sign ->
        let s = Infer.st sign t in
        check s (Infer.st Minus (atom "xxx\xff"));
        check (Infer.st Plus (Compound [s;s])) s;
        check (Infer.st Wild (Rel {head=t;objects=[s]})) s) signs) atoms;
    for _=1 to 4000 do check (signed 4) (signed 3) done)
    [15;16;17;401];
  Printf.printf "%d %d\n" !checks !errors
