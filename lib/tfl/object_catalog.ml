open Ast

type mention = { statement_id : int; span : Source.span }
type entry = { key : Atomic.atom; first : mention; later : mention list }

type t = {
  count : int;
  order_rev : Atomic.atom list;
  mentions_rev : mention list Atomic.Atoms.t;
}

let empty = { count = 0; order_rev = []; mentions_rev = Atomic.Atoms.empty }

let record catalog key span =
  let mention = { statement_id = catalog.count; span } in
  let order_rev, previous =
    match Atomic.Atoms.find_opt key catalog.mentions_rev with
    | Some mentions -> (catalog.order_rev, mentions)
    | None -> (key :: catalog.order_rev, [])
  in
  { catalog with order_rev;
    mentions_rev = Atomic.Atoms.add key (mention :: previous) catalog.mentions_rev }

(* The parser preserves atom order and multiplicity, including through
   transparent parentheses. Use the syntax tree for roles, and advance
   over every name token, even when the role excludes it. Never match
   source substrings or re-tokenize printed canonical forms. *)
let add catalog (entry : Program.program_entry) tokens =
  let current = ref { catalog with count = catalog.count + 1 } in
  let index = ref 0 in
  let rec next () =
    let token = tokens.(!index) in
    incr index;
    match token.Notation.kind with
    | Tok_name _ | Tok_eof -> token
    | _ -> next ()
  in
  let atom eligible name singular t =
    let token = next () in
    match token.kind with
    | Tok_name key when key.text = name && key.singular = singular ->
        if eligible && Infer.is_fixed_ref t then (
          let start = entry.span.start_pos in
          let indent = start.column - 1 in
          let span =
            Source.span_on_line ~line:start.line
              ~line_offset:(start.codepoint_offset - indent) ~column_offset:indent
              (Source.range ~start_offset:token.pos ~end_offset:token.end_pos)
          in
          current := record !current (name, singular) span)
    | _ -> failwith "Catalog atom does not match the parsed token"
  in
  let rec term eligible = function
    | Atom { name; singular } as t -> atom eligible name singular t
    | Neg t -> term eligible t
    | Compound parts -> List.iter (signed eligible) parts
    | Rel { head; objects } ->
        term false head;
        List.iter (signed eligible) objects
    | PropTerm (Inner_prop p) -> prop eligible p
    | PropTerm (Inner_term t) -> term false t
  and signed eligible s = term eligible s.term
  and prop eligible p =
    signed eligible p.subject;
    signed eligible p.predicate
  in
  prop true entry.prop;
  if (next ()).kind <> Tok_eof then failwith "Catalog has unconsumed names";
  !current

let entries catalog =
  List.rev_map (fun key ->
      match List.rev (Atomic.Atoms.find key catalog.mentions_rev) with
      | first :: later -> { key; first; later }
      | [] -> assert false)
    catalog.order_rev
