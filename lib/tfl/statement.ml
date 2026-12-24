(* Explicit syntax for one-world statements. Keep the written tree, even
   when two readings differ only by a double negation. *)
open Ast
let profile = "statements-0.1"
type syntax = One of signed_term | Pair of prop
type component = Label of string | Claim of prop
type 'a formula =
  | Leaf of 'a
  | Not of 'a formula
  | And of 'a formula * 'a formula
  | If of 'a formula * 'a formula
  | Or of 'a formula * 'a formula

type t = {
  source : string;
  span : Source.span;
  written : syntax;
  formula : component formula;
  canonical : string;
  reading : string;
}

let tokens stream =
  let open Notation in
  let state = state_of_tokens stream in
  let start = (peek state).pos in
  let subject = parse_signed state in
  let written =
    if (peek state).kind = Tok_eof then One subject
    else Pair {subject; predicate = parse_signed state}
  in
  at_end state "statement";
  located state start written

let print = function
  | One s -> Notation.print_signed_term s
  | Pair p -> Notation.print_proposition p

let rec bracket = function
  | Neg t -> bracket t
  | PropTerm _ -> true
  | _ -> false

let check_sign s =
  if s.sign = Wild || s.level <> 0 then
    Infer.engine_error "A statement needs a level-zero plus or minus"

let signed s x = check_sign s; if s.sign = Minus then Not x else x

let rec operand validate = function
  | Neg t -> Not (operand validate t)
  | PropTerm (Inner_term (Atom {name; singular=false}))
    when not (Infer.is_proterm_name name) -> Leaf (Label name)
  | PropTerm (Inner_prop p) ->
      if bracket p.subject.term && bracket p.predicate.term then pair validate p
      else (validate p; Leaf (Claim p))
  | _ -> Infer.engine_error "Expected a bracketed statement or general label"
and pair validate {subject;predicate} =
  check_sign subject;
  check_sign predicate;
  let a = operand validate subject.term and b = operand validate predicate.term in
  match subject.sign, predicate.sign, a, b with
  | Minus, Minus, Not x, Not y -> Or (x,y)
  | Minus, _, _, _ -> If (a,signed predicate b)
  | _ -> And (a,signed predicate b)

let rec read read_claim = function
  | Leaf (Label name) ->
      Notation.print_term (PropTerm (Inner_term (Atom {name;singular=false})))
  | Leaf (Claim p) -> "“" ^ read_claim p ^ "”"
  | Not x -> "not (" ^ read read_claim x ^ ")"
  | And (x,y) -> "(" ^ read read_claim x ^ " and " ^ read read_claim y ^ ")"
  | If (x,y) -> "(if " ^ read read_claim x ^ " then " ^ read read_claim y ^ ")"
  | Or (x,y) -> "(" ^ read read_claim x ^ " or " ^ read read_claim y ^ " or both)"

let parse_with ?where ~validate ~read_claim source =
  let ( let* ) = Result.bind in
  match Safe.source_too_large ?where source with
  | Some failure -> Error failure
  | None ->
      let* code =
        match Notation.decode source with
        | exception Notation.Parse_error _ -> Safe.parse_with ?where (fun _ -> "") source
        | cps ->
            let rec newline i = if i = Array.length cps then None else
              if cps.(i)=10 || cps.(i)=13 then Some i else newline (i+1) in
            match newline 0 with
            | None -> Ok (Program.cps_to_string (Program.strip_comment cps))
            | Some pos ->
                Error (Safe.locate source (Source.range ~start_offset:pos ~end_offset:(pos+1))
                  { (Safe.resource_failure ?where "Use one statement per line") with
                    kind = Syntactic; pos=Some pos; end_pos=Some (pos+1) })
      in
      let* {Source.range; value=written} = Safe.parse_with ?where tokens code in
      let* result = Safe.guard ?where (fun () ->
          let formula = match written with
            | One s -> signed s (operand validate s.term)
            | Pair p -> pair validate p in
          let canonical = print written and reading = read read_claim formula in
          {source;span=Source.span_of_range source range;written;formula;canonical;reading})
        |> Result.map_error (Safe.locate source range) in
      let stop message = Error (Safe.locate source range (Safe.resource_failure ?where message)) in
      if String.length result.canonical > Safe.max_source_bytes then
        stop "Canonical statement exceeds the source byte limit"
      else if String.length result.reading > Limits.statement_reading_bytes then
        stop "Statement reading exceeds the display byte limit"
      else Ok result

(* A bracket used in a class is a constant set. Its truth can depend
   on a further Boolean formula but not on another class lift. *)
let lift select p =
  let empty = Compound [Infer.st Plus (Atom {name="";singular=false});
                        Infer.st Minus (Atom {name="";singular=false})] in
  let rec term = function
    | PropTerm _ as t ->
        if select (operand Signed_terms.validate t) then Neg empty else empty
    | Neg t -> Neg (term t)
    | Compound parts -> Compound (List.map part parts)
    | (Atom _ | Rel _) as t -> t
  and part s = {s with term=term s.term} in
  let subject=part p.subject in
  {subject;predicate=part p.predicate}

let parse ?where source =
  let validate p = Signed_terms.validate (lift (fun _ -> false) p) in
  let read_claim p =
    let lifted = ref false in
    ignore (lift (fun _ -> lifted:=true;false) p);
    if !lifted then "class claim " ^ Notation.print_proposition p else Render.read_prop p in
  parse_with ?where ~validate ~read_claim source
