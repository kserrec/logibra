(* A complete census for small fixed binary problems. Share the test-only
   unary interpreter, never the production role decoder or tuple solver. *)
open Tfl.Ast
open Atomic_reference

type edge = { base : string; left : term; right : term; positive : bool }
type claim = Unary of prop | Edge of edge
type structure = { domain : model; tables : (string * int) list }
type report = {
  bound : int;
  examined : int;
  yes : int;
  no : int;
  example : structure option;
  counter : structure option;
}

let refuse () = raise (Refuse Unmodeled)
let decode name =
  let cut suffix = String.sub name 0 (String.length name - String.length suffix) in
  let base, reversed =
    if String.ends_with ~suffix:"₂₁" name then cut "₂₁", true
    else if String.ends_with ~suffix:"₁₂" name then cut "₁₂", false
    else name, false
  in
  if base = "" || String.ends_with ~suffix:"'" base ||
     List.exists (fun suffix -> String.ends_with ~suffix base)
       ["₀";"₁";"₂";"₃";"₄";"₅";"₆";"₇";"₈";"₉"] then refuse ();
  base, reversed

let claim p =
  if p.subject.level <> 0 || p.predicate.level <> 0 || p.predicate.sign = Wild
  then refuse ();
  let edge subject head objects positive =
    match head, objects with
    | Atom {name; singular = false}, [{term; level = 0; _}]
      when fixed subject && fixed term ->
        let base, reversed = decode name in
        let left, right = if reversed then term, subject else subject, term in
        Edge {base; left; right; positive}
    | _ -> refuse ()
  in
  match p.subject.term, p.predicate.term with
  | a, Rel {head; objects} -> edge a head objects (p.predicate.sign = Plus)
  | Rel {head; objects}, a when p.subject.sign = p.predicate.sign ->
      edge a head objects (p.subject.sign = Plus)
  | _ -> ignore (symbols_in Boolean p); Unary p

let holds m = function
  | Unary p -> Atomic_reference.holds m.domain p
  | Edge e ->
      let point a = List.assoc a m.domain.names in
      let bit = (point e.left * m.domain.size) + point e.right in
      (List.assoc e.base m.tables land (1 lsl bit) <> 0) = e.positive

(* A single census covers both values of the question. For a varying
   subject one side can require a witness, regardless of its sign. *)
let enumerate ~cap facts question =
  try
    let facts = List.map claim facts and question = claim question in
    let all = question :: facts in
    let names, predicates =
      List.concat_map (function
        | Unary p -> symbols_in Boolean p
        | Edge e -> [e.left; e.right]) all
      |> List.sort_uniq compare |> List.partition fixed
    in
    let relations = List.filter_map (function Edge e -> Some e.base | _ -> None) all
                    |> List.sort_uniq compare in
    let witness ~query = function
      | Unary p when not (fixed p.subject.term) && (query || p.subject.sign = Plus) -> 1
      | _ -> 0
    in
    let bound = List.fold_left (fun n p -> add n (witness ~query:false p))
        (add (List.length names) (witness ~query:true question)) facts in
    let total = ref 0 in
    let widths size =
      (if predicates = [] then 1 else subsets size),
      (if relations = [] then 1 else subsets (multiply size size))
    in
    for size = 0 to bound do
      let masks, tables = widths size in
      let count acc keys width = List.fold_left (fun n _ -> multiply n width) acc keys in
      let n = count (count (count 1 names size) predicates masks) relations tables in
      total := add !total n;
      if !total > cap then raise (Refuse Cap_exceeded)
    done;
    let yes = ref 0 and no = ref 0 and seen = ref 0 in
    let example = ref None and counter = ref None in
    for size = 0 to bound do
      let masks, tables = widths size in
      assign names size [] (fun names ->
        assign predicates masks [] (fun predicates ->
          let domain = {size; names; predicates} in
          assign relations tables [] (fun tables ->
            incr seen;
            let m = {domain; tables} in
            if List.for_all (holds m) facts then (
              let count, first = if holds m question then yes, example else no, counter in
              incr count;
              if !first = None then first := Some m))))
    done;
    assert (!seen = !total);
    Ok {bound; examined = !seen; yes = !yes; no = !no; example = !example; counter = !counter}
  with Refuse reason -> Error reason
